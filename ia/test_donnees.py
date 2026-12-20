"""Item 9: anonymised, structured data of the process for the AI."""

import shutil
import tempfile

from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from pfe.models import Livrable, ProjetPFE

from .donnees import exporter, jeu_candidatures, jeu_projets, en_csv, en_dataframe, pseudonyme
from .models import JeuDeDonnees, TacheIA
from .outils_tests import MediaTemporaireMixin, candidature, encadrant_pro, etudiant, offre


class DonneesTests(MediaTemporaireMixin, TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._donnees = tempfile.mkdtemp(prefix='pfe-donnees-')
        cls._donnees_override = override_settings(PFE_IA_DONNEES_DIR=cls._donnees)
        cls._donnees_override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._donnees_override.disable()
        shutil.rmtree(cls._donnees, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.etu = etudiant('sami', 'Python, Django', telephone='+216 20 123 456', bio='Passionné de web.')
        self.etu.first_name, self.etu.last_name, self.etu.email = 'Sami', 'Benali', 'sami@example.com'
        self.etu.save()
        pro = encadrant_pro()
        self.offre = offre(pro, 'Développeur Django', 'Python, Django')
        self.cand = candidature(self.etu, self.offre, 'CV de Sami Benali, sami@example.com', lettre='Lettre secrète')
        self.projet = ProjetPFE.objects.create(etudiant=self.etu, sujet='Sujet confidentiel', domaine='GENIE_LOGICIEL')

    def test_pseudonymes_stables_et_non_reversibles(self):
        a = pseudonyme('etudiant', 1)
        self.assertEqual(a, pseudonyme('etudiant', 1))
        self.assertNotEqual(a, pseudonyme('etudiant', 2))
        self.assertRegex(a, r'^E-[0-9a-f]{12}$')
        with override_settings(SECRET_KEY='autre-cle-' * 5):
            self.assertNotEqual(a, pseudonyme('etudiant', 1))

    def test_aucune_donnee_personnelle(self):
        csv = en_csv(jeu_candidatures()) + en_csv(jeu_projets())
        for secret in ('Sami', 'Benali', 'sami@example.com', '123 456', 'Lettre secrète',
                       'Sujet confidentiel', 'Passionné', 'Développeur Django'):
            self.assertNotIn(secret, csv)

    def test_structure_candidatures(self):
        (ligne,) = jeu_candidatures()
        self.assertEqual(ligne['etudiant'], pseudonyme('etudiant', self.etu.pk))
        self.assertEqual(ligne['nb_competences_profil'], 2)
        self.assertEqual(ligne['statut'], 'EN_ATTENTE')
        self.assertRegex(ligne['mois_candidature'], r'^\d{4}-\d{2}$')

    def test_structure_projets(self):
        from django.core.files.base import ContentFile
        l = Livrable(projet=self.projet, titre='Rapport', status=Livrable.Status.A_CORRIGER)
        l.fichier.save('r.pdf', ContentFile(b'%PDF'), save=True)
        (ligne,) = jeu_projets()
        self.assertEqual(ligne['nb_livrables'], 1)
        self.assertEqual(ligne['nb_a_corriger'], 1)
        self.assertEqual(ligne['jours_depuis_dernier_depot'], 0)
        self.assertFalse(ligne['a_encadrant'])

    def test_dataframe_pandas(self):
        df = en_dataframe(jeu_candidatures())
        self.assertEqual(len(df), 1)

    def test_export_hors_media(self):
        jeu = exporter('candidatures')
        self.assertTrue(jeu.fichier.path.startswith(self._donnees))
        self.assertEqual(jeu.nb_lignes, 1)
        self.assertEqual(len(jeu.empreinte), 64)

    def test_pages_admin(self):
        self.client.force_login(self.etu)
        self.assertEqual(self.client.get(reverse('ia:donnees')).status_code, 403)
        admin = User.objects.create_user('adm', password='x', role=User.Role.ADMIN)
        self.client.force_login(admin)
        rep = self.client.get(reverse('ia:donnees'))
        self.assertContains(rep, pseudonyme('etudiant', self.etu.pk))
        self.assertNotContains(rep, 'sami@example.com')
        self.client.post(reverse('ia:donnees'), {'jeu': 'projets'})
        tache = TacheIA.objects.get(type='exporter_donnees')
        from . import file
        file.executer(tache.pk)
        jeu = JeuDeDonnees.objects.get()
        rep = self.client.get(reverse('ia:telecharger_jeu', args=[jeu.pk]))
        self.assertIn(b'nb_livrables', b''.join(rep.streaming_content))
        self.client.force_login(self.etu)
        self.assertEqual(self.client.get(reverse('ia:telecharger_jeu', args=[jeu.pk])).status_code, 403)

    def test_commande(self):
        from io import StringIO
        from django.core.management import call_command
        sortie = StringIO()
        call_command('ia_exporter_donnees', 'projets', stdout=sortie)
        self.assertIn('projets : 1 lignes', sortie.getvalue())
