"""Item 31: risk of delay or difficulty, with its factors, for the academic supervisor."""

import importlib.util
import unittest
from datetime import timedelta

from django.core.files.base import ContentFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from pfe.models import Livrable, ProjetPFE

from .models import ResultatIA
from .moteur import risque as moteur
from .outils_tests import MediaTemporaireMixin, etudiant


def f(**k):
    base = {'statut': 'EN_COURS', 'nb_livrables': 2, 'nb_valides': 1, 'nb_a_corriger': 0,
            'jours_depuis_dernier_depot': 3, 'jours_depuis_creation': 60, 'jours_dans_statut': 50, 'note_stage': None}
    return {**base, **k}


class MoteurRisqueTests(TestCase):
    def test_projet_regulier(self):
        r = moteur.evaluer(f())
        self.assertEqual((r['score'], r['niveau']), (0, 'faible'))
        self.assertIn('Activité régulière', r['justification'][0])

    def test_facteurs_cumules_et_expliques(self):
        r = moteur.evaluer(f(jours_depuis_dernier_depot=40, nb_a_corriger=2, note_stage=8.0))
        self.assertEqual(r['score'], 30 + 24 + 20)
        self.assertEqual(r['niveau'], 'élevé')
        self.assertEqual(len(r['facteurs']), 3)
        self.assertIn('Dernier dépôt il y a 40 jours.', r['facteurs'])

    def test_aucun_depot(self):
        r = moteur.evaluer(f(nb_livrables=0, jours_depuis_dernier_depot=None, jours_depuis_creation=30))
        self.assertIn('Aucun livrable déposé', r['facteurs'][0])

    def test_projet_inactif_sans_risque(self):
        self.assertEqual(moteur.evaluer(f(statut='SOUTENU', nb_a_corriger=3))['score'], 0)

    @unittest.skipUnless(importlib.util.find_spec('sklearn'), 'scikit-learn non installé')
    def test_modele_appris_si_assez_de_donnees(self):
        lignes = []
        for i in range(30):
            difficile = i % 2 == 0
            lignes.append(f(nb_a_corriger=3 if difficile else 0, jours_depuis_dernier_depot=40 if difficile else 2,
                            note_soutenance=8 if difficile else 16))
        modele = moteur.entrainer(lignes)
        self.assertIsNotNone(modele)
        r = moteur.evaluer(f(nb_a_corriger=3, jours_depuis_dernier_depot=40), modele)
        self.assertEqual(r['source'], 'regles+logistique')
        self.assertIn('Le modèle appris sur 30 projets', ' '.join(r['justification']))
        self.assertGreater(r['score'], moteur.evaluer(f(), modele)['score'])

    def test_pas_de_modele_sans_historique(self):
        self.assertIsNone(moteur.entrainer([f(note_soutenance=15)] * 5))


class RisquePagesTests(MediaTemporaireMixin, TestCase):
    def setUp(self):
        self.acad = User.objects.create_user('leila', password='x', role=User.Role.ENCADRANT_ACAD)
        self.projet = ProjetPFE.objects.create(etudiant=etudiant('sami'), sujet='Plateforme', encadrant_acad=self.acad,
                                               status=ProjetPFE.Status.EN_COURS)
        ProjetPFE.objects.filter(pk=self.projet.pk).update(date_creation=timezone.now() - timedelta(days=60))
        l = Livrable(projet=self.projet, titre='Cahier', status=Livrable.Status.A_CORRIGER)
        l.fichier.save('c.pdf', ContentFile(b'%PDF'), save=True)
        Livrable.objects.filter(pk=l.pk).update(date_depot=timezone.now() - timedelta(days=35))
        self.client.force_login(self.acad)

    def test_mes_etudiants_affiche_le_risque(self):
        rep = self.client.get(reverse('pfe:mes_etudiants'))
        self.assertContains(rep, 'Dernier dépôt il y a 35 jours.')
        self.assertContains(rep, 'renvoyé(s) pour corrections')
        self.assertFalse(ResultatIA.objects.exists())  # pages only read

    def test_resultat_journalise_par_la_tache(self):
        from . import file
        from .models import TacheIA
        self.assertTrue(TacheIA.objects.filter(type='evaluer_risque').exists())
        TacheIA.objects.exclude(type='evaluer_risque').delete()
        file.executer_en_attente()
        r = ResultatIA.objects.get(type=ResultatIA.Type.RISQUE, sujet_id=self.projet.pk)
        self.assertEqual(r.score, 42)
        self.assertTrue(r.version_modele)

    def test_tableau_de_bord(self):
        rep = self.client.get(reverse('accounts:dashboard_encadrant_acad'))
        self.assertContains(rep, 'Étudiants à suivre de près')
        self.assertContains(rep, 'Modéré · 42')


class ModeleFichierTests(MediaTemporaireMixin, TestCase):
    @unittest.skipUnless(importlib.util.find_spec('sklearn'), 'scikit-learn non installé')
    def test_entrainement_partage_par_fichier(self):
        import tempfile
        from unittest import mock
        from django.test import override_settings
        from . import risque
        with tempfile.TemporaryDirectory() as dossier, override_settings(PFE_IA_DONNEES_DIR=dossier):
            self.assertIsNone(risque.modele_appris())
            lignes = [f(nb_a_corriger=3 * (i % 2), note_soutenance=8 if i % 2 else 16) for i in range(24)]
            with mock.patch.object(risque, 'jeu_projets', return_value=lignes):
                risque.entrainer()
            self.assertTrue(risque.chemin_modele().exists())
            self.assertEqual(risque.modele_appris().nb_exemples, 24)
