"""Item 24: asynchronous AI service (queue, worker, fallback, admin page)."""

from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User

from . import file
from .models import TacheIA
from .moteur import vecteurs
from .taches import REGISTRE


def utilisateur(nom, role):
    return User.objects.create_user(nom, password='x', role=role)


class FileTests(TestCase):
    def test_soumettre_ne_bloque_pas(self):
        """In thread/worker mode the task is only queued: the request returns at once."""
        with override_settings(PFE_IA_MODE='worker'):
            tache = file.soumettre('diagnostic')
        self.assertEqual(tache.statut, TacheIA.Statut.EN_ATTENTE)
        self.assertIsNone(tache.resultat)

    def test_worker_execute_la_file(self):
        with override_settings(PFE_IA_MODE='worker'):
            tache = file.soumettre('diagnostic')
        sortie = StringIO()
        call_command('ia_worker', once=True, stdout=sortie)
        tache.refresh_from_db()
        self.assertEqual(tache.statut, TacheIA.Statut.TERMINEE)
        self.assertIn(tache.resultat['backend_vecteurs'], ('minilm', 'tfidf-hash', 'regles'))
        self.assertIsNotNone(tache.duree_ms)
        self.assertIn('1 tâche', sortie.getvalue())

    def test_mode_thread_lance_apres_commit(self):
        with override_settings(PFE_IA_MODE='thread'), \
                mock.patch.object(file, '_lancer_thread') as lancer, \
                self.captureOnCommitCallbacks(execute=True):
            tache = file.soumettre('diagnostic')
        lancer.assert_called_once_with(tache.pk)

    def test_mode_sync(self):
        with override_settings(PFE_IA_MODE='sync'):
            tache = file.soumettre('diagnostic')
        self.assertEqual(tache.statut, TacheIA.Statut.TERMINEE)

    def test_deduplication_par_cle(self):
        with override_settings(PFE_IA_MODE='worker'):
            a = file.soumettre('diagnostic', cle='x')
            b = file.soumettre('diagnostic', cle='x')
        self.assertEqual(a.pk, b.pk)

    def test_type_inconnu(self):
        with self.assertRaises(ValueError):
            file.soumettre('inexistante')

    def test_echec_ne_casse_rien_et_reessaie(self):
        REGISTRE['_boum'] = lambda: 1 / 0
        try:
            with override_settings(PFE_IA_MODE='worker'):
                tache = file.soumettre('_boum')
            with self.assertLogs('ia.file', level='ERROR'):
                for _ in range(file.MAX_TENTATIVES):
                    file.executer(tache.pk)
            tache.refresh_from_db()
            self.assertEqual(tache.statut, TacheIA.Statut.ECHEC)
            self.assertEqual(tache.tentatives, file.MAX_TENTATIVES)
            self.assertIn('ZeroDivisionError', tache.erreur)
        finally:
            del REGISTRE['_boum']

    def test_une_tache_prise_une_seule_fois(self):
        with override_settings(PFE_IA_MODE='worker'):
            tache = file.soumettre('diagnostic')
        file.executer(tache.pk)
        file.executer(tache.pk)
        tache.refresh_from_db()
        self.assertEqual(tache.tentatives, 1)


class SecoursTests(TestCase):
    def test_backend_regles_sans_bibliotheque(self):
        b = vecteurs.BackendRegles()
        v1, v2, v3 = b.encoder(['Python Django SQL', 'Django et Python', 'Comptabilité générale'])
        self.assertGreater(vecteurs.cosinus(v1, v2), vecteurs.cosinus(v1, v3))

    def test_encoder_retombe_sur_les_regles_si_le_modele_plante(self):
        casse = mock.Mock(nom='x', version='x')
        casse.encoder.side_effect = RuntimeError('modèle absent')
        with mock.patch.object(vecteurs, 'backend_actif', return_value=casse):
            nom, _, vecs = vecteurs.encoder(['Python'])
        self.assertEqual(nom, 'regles')
        self.assertEqual(len(vecs), 1)


class PagesTests(TestCase):
    def test_page_service_reservee_admin(self):
        self.client.force_login(utilisateur('etu', User.Role.ETUDIANT))
        self.assertEqual(self.client.get(reverse('ia:service')).status_code, 403)
        self.client.force_login(utilisateur('adm', User.Role.ADMIN))
        rep = self.client.get(reverse('ia:service'))
        self.assertContains(rep, 'Service IA')

    def test_diagnostic_depuis_la_page(self):
        admin = utilisateur('adm', User.Role.ADMIN)
        self.client.force_login(admin)
        with override_settings(PFE_IA_MODE='worker'):
            self.client.post(reverse('ia:diagnostic'))
        tache = TacheIA.objects.get()
        self.assertEqual(tache.demandeur, admin)
        self.client.post(reverse('ia:traiter'))
        rep = self.client.get(reverse('ia:etat_tache', args=[tache.pk]))
        self.assertEqual(rep.json()['statut'], 'TERMINEE')

    def test_etat_tache_prive(self):
        with override_settings(PFE_IA_MODE='worker'):
            tache = file.soumettre('diagnostic', demandeur=utilisateur('a', User.Role.ETUDIANT))
        self.client.force_login(utilisateur('b', User.Role.ETUDIANT))
        self.assertEqual(self.client.get(reverse('ia:etat_tache', args=[tache.pk])).status_code, 403)
