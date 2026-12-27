"""Item 32: unusual applications detected and the admin alerted for verification."""

import importlib.util
import unittest

from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from notifications.models import Notification

from . import file
from .anomalies import detecter
from .models import AlerteAnomalie, ResultatIA, TacheIA
from .moteur import anomalies as moteur
from .outils_tests import MediaTemporaireMixin, candidature, encadrant_pro, etudiant, offre

CV_A = 'Python, Django, SQL. Projet de gestion de stocks. ' * 5
CV_B = 'Réseaux Cisco, VPN, Linux, supervision Zabbix. ' * 5
LETTRE = ('Madame, Monsieur, je souhaite rejoindre votre équipe pour ce stage car il correspond '
          'parfaitement à mon projet professionnel et à mes compétences.')


class MoteurTests(TestCase):
    def ligne(self, i, **k):
        return {'id': i, 'nb_24h': 1, 'nb_total': 2, 'cv_caracteres': 500, 'lettre_caracteres': 300,
                'nb_competences_cv': 4, 'cv_partage_avec': 0, 'lettre_partagee_avec': 0, **k}

    def test_normal(self):
        (r,) = moteur.detecter([self.ligne(1)])
        self.assertFalse(r['alerte'])
        self.assertEqual(r['raisons'], [])

    def test_cv_partage_et_rafale(self):
        (r,) = moteur.detecter([self.ligne(1, cv_partage_avec=2, nb_24h=6)])
        self.assertTrue(r['alerte'])
        self.assertEqual(r['score'], 90)
        self.assertIn('CV identique à celui de 2 autre(s) étudiant(s).', r['raisons'])

    @unittest.skipUnless(importlib.util.find_spec('sklearn'), 'scikit-learn non installé')
    def test_isolation_forest_si_assez_de_donnees(self):
        lignes = [self.ligne(i) for i in range(40)] + [self.ligne(99, nb_total=40, nb_24h=4, cv_caracteres=9000)]
        res = moteur.detecter(lignes)
        self.assertEqual(res[0]['source'], 'regles+isolation-forest')
        self.assertEqual(max(res, key=lambda r: r['score'])['id'], 99)


class PlateformeTests(MediaTemporaireMixin, TestCase):
    def setUp(self):
        pro = encadrant_pro()
        self.o1, self.o2 = offre(pro, 'Dev 1', 'Python'), offre(pro, 'Dev 2', 'Python')
        self.admin = User.objects.create_user('nadia', password='x', role=User.Role.ADMIN)
        self.normale = candidature(etudiant('ines'), self.o1, CV_B, lettre=LETTRE + ' Réseaux.')
        self.copie1 = candidature(etudiant('a'), self.o1, CV_A, lettre=LETTRE)
        self.copie2 = candidature(etudiant('b'), self.o2, CV_A, lettre=LETTRE)

    def test_detection_alerte_et_notification(self):
        res = detecter()
        self.assertEqual(res['nouvelles_alertes'], 2)
        self.assertEqual(set(AlerteAnomalie.objects.values_list('candidature_id', flat=True)),
                         {self.copie1.pk, self.copie2.pk})
        alerte = AlerteAnomalie.objects.get(candidature=self.copie1)
        self.assertIn('CV identique', ' '.join(alerte.raisons))
        self.assertIn('Lettre de motivation identique', ' '.join(alerte.raisons))
        self.assertTrue(Notification.objects.filter(user=self.admin, message__contains='inhabituelle').exists())
        self.assertEqual(ResultatIA.objects.filter(type=ResultatIA.Type.ANOMALIE).count(), 3)
        # Running again does not duplicate alerts.
        self.assertEqual(detecter()['nouvelles_alertes'], 0)

    def test_declenchee_apres_analyse_du_cv(self):
        file.executer_en_attente()
        file.executer_en_attente()
        self.assertEqual(AlerteAnomalie.objects.count(), 2)

    def test_verification_par_l_admin(self):
        detecter()
        alerte = AlerteAnomalie.objects.get(candidature=self.copie1)
        self.client.force_login(self.admin)
        rep = self.client.get(reverse('ia:anomalies'))
        self.assertContains(rep, 'CV identique')
        self.client.post(reverse('ia:anomalies'), {'alerte': alerte.pk, 'statut': 'FAUSSE_ALERTE',
                                                   'commentaire': 'Binôme autorisé'})
        alerte.refresh_from_db()
        self.assertEqual((alerte.statut, alerte.verifie_par, alerte.commentaire),
                         ('FAUSSE_ALERTE', self.admin, 'Binôme autorisé'))
        rep = self.client.get(reverse('ia:anomalies') + '?statut=FAUSSE_ALERTE')
        self.assertContains(rep, 'Binôme autorisé')
        self.assertContains(rep, LETTRE[:40])

        # Reopen resets verification metadata.
        self.client.post(reverse('ia:anomalies'), {'alerte': alerte.pk, 'statut': 'A_VERIFIER'})
        alerte.refresh_from_db()
        self.assertEqual(alerte.statut, 'A_VERIFIER')
        self.assertIsNone(alerte.verifie_par)
        self.assertIsNone(alerte.date_verification)

    def test_post_alerte_invalide_ne_plante_pas(self):
        self.client.force_login(self.admin)
        rep = self.client.post(reverse('ia:anomalies'), {'alerte': '', 'statut': 'FAUSSE_ALERTE'})
        self.assertEqual(rep.status_code, 302)

    def test_bouton_analyser_soumet_tache_et_affiche_etat(self):
        self.client.force_login(self.admin)
        with override_settings(PFE_IA_MODE='worker'):
            rep = self.client.post(reverse('ia:anomalies'), {'action': 'analyser'})
        self.assertEqual(rep.status_code, 302)
        self.assertTrue(TacheIA.objects.filter(type='detecter_anomalies', statut=TacheIA.Statut.EN_ATTENTE).exists())
        page = self.client.get(reverse('ia:anomalies'))
        self.assertContains(page, 'analyse des candidatures est en cours')

    def test_reserve_admin(self):
        self.client.force_login(self.normale.etudiant)
        self.assertEqual(self.client.get(reverse('ia:anomalies')).status_code, 403)
