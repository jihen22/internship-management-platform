"""Item 34: quality and privacy of the data used by the models."""

from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

from . import donnees
from .models import ControleQualite, JeuDeDonnees, TacheIA
from .moteur import qualite
from .outils_tests import MediaTemporaireMixin, candidature, encadrant_pro, etudiant, offre
from .qualite import couverture_indexation, purger_taches


def ligne(i, **extra):
    return {'etudiant': donnees.pseudonyme('etudiant', i), 'domaine': 'GL', 'mois': '2026-10',
            'n': 1, 'statut': 'A', **extra}


class MoteurQualiteTests(TestCase):
    def test_conforme(self):
        checks = qualite.controler([ligne(i) for i in range(5)], ['etudiant'], ['domaine', 'mois'], 'statut')
        self.assertEqual(qualite.statut(checks), qualite.OK)

    def test_donnee_personnelle_bloquante(self):
        checks = qualite.controler([ligne(1, note='écrire à sami@example.com')], ['etudiant'])
        self.assertEqual(qualite.statut(checks), qualite.BLOQUANT)

    def test_identifiant_en_clair_bloquant(self):
        checks = qualite.controler([{'etudiant': 'sami'}], ['etudiant'])
        self.assertEqual(qualite.statut(checks), qualite.BLOQUANT)

    def test_k_anonymat_et_generalisation(self):
        lignes = [ligne(i) for i in range(4)] + [ligne(9, domaine='CYBER')]
        checks = qualite.controler(lignes, ['etudiant'], ['domaine', 'mois'])
        self.assertIn('1 ligne(s) dans un groupe de moins de 3', ' '.join(c['message'] for c in checks))
        generalisees = qualite.generaliser(lignes, ['domaine', 'mois'], 'mois')
        self.assertEqual(generalisees[-1]['mois'], '2026')
        self.assertEqual(generalisees[0]['mois'], '2026-10')

    def test_manquants_doublons_plages_equilibre(self):
        lignes = [ligne(1, n=None)] * 3 + [ligne(i, n=-1) for i in range(2, 13)]
        messages = ' '.join(c['message'] for c in qualite.controler(lignes, cible='statut'))
        self.assertIn('2 ligne(s) en double', messages)
        self.assertIn('Valeurs négatives dans : n', messages)
        self.assertIn('une classe domine', messages)


class QualitePlateformeTests(MediaTemporaireMixin, TestCase):
    def setUp(self):
        pro = encadrant_pro()
        self.etu = etudiant('sami', 'Python')
        self.offre = offre(pro, 'Dev', 'Python')
        candidature(self.etu, self.offre, '')  # empty CV: unreadable for the AI

    def test_export_bloque_si_donnee_personnelle(self):
        fuite = [{'candidature': 'x', 'etudiant': 'sami@example.com', 'statut': 'A'}]
        with mock.patch.dict(donnees.JEUX, {'candidatures': lambda: fuite}), \
                self.assertRaises(donnees.DonneesNonConformes):
            donnees.exporter('candidatures')
        self.assertEqual(JeuDeDonnees.objects.count(), 0)
        self.assertEqual(ControleQualite.objects.get().statut, 'BLOQUANT')

    def test_couverture(self):
        from .indexation import indexer_tout
        indexer_tout()
        c = couverture_indexation()
        self.assertEqual(c['offres'], (1, 1))
        self.assertEqual(c['candidatures'], (1, 1))
        self.assertEqual(c['cv_illisibles'], 1)

    def test_purge_des_taches(self):
        vieille = TacheIA.objects.create(type='diagnostic', statut=TacheIA.Statut.TERMINEE)
        TacheIA.objects.filter(pk=vieille.pk).update(date_creation=timezone.now() - timedelta(days=120))
        en_attente = TacheIA.objects.create(type='diagnostic')
        TacheIA.objects.filter(pk=en_attente.pk).update(date_creation=timezone.now() - timedelta(days=120))
        avant = TacheIA.objects.count()
        self.assertEqual(purger_taches(), 1)
        self.assertEqual(TacheIA.objects.count(), avant - 1)
        self.assertTrue(TacheIA.objects.filter(pk=en_attente.pk).exists())

    def test_page_et_controles(self):
        self.client.force_login(User.objects.create_user('a', password='x', role=User.Role.ADMIN))
        self.client.post(reverse('ia:qualite'))
        from . import file
        file.executer_en_attente()
        self.assertEqual(set(ControleQualite.objects.values_list('jeu', flat=True)), {'candidatures', 'projets'})
        rep = self.client.get(reverse('ia:qualite'))
        self.assertContains(rep, 'Aucun e-mail ni téléphone')
        self.assertContains(rep, 'CV illisibles')
        self.client.force_login(self.etu)
        self.assertEqual(self.client.get(reverse('ia:qualite')).status_code, 403)
