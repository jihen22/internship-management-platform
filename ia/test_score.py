"""Item 26: CV–offer compatibility score shown to the student."""

from unittest import mock

from django.test import TestCase
from django.urls import reverse

from offres.correspondance import correspondance, score_ia

from . import indexation
from .models import TacheIA
from .moteur.score import compatibilite
from .outils_tests import MediaTemporaireMixin, candidature, encadrant_pro, etudiant, offre

CV_WEB = 'Développeur web : Python, Django, PostgreSQL, Docker, API REST, React.'


class MoteurScoreTests(TestCase):
    def test_synonymes_et_poids(self):
        r = compatibilite(['Python', 'SQL', 'Docker', 'Java'], ['python', 'postgres', 'docker'])
        self.assertEqual(r['couverture'], 75)
        self.assertEqual(r['communes'], ['Python', 'SQL', 'Docker'])
        self.assertEqual(r['manquantes'], ['Java'])
        self.assertEqual(r['score'], 75)  # no vectors: coverage only

    def test_melange_competences_et_texte(self):
        r = compatibilite(['Python'], ['Python'], {'1': 1.0}, {'1': 1.0}, 'tfidf-hash')
        self.assertEqual((r['couverture'], r['semantique'], r['score']), (100, 100, 100))
        r = compatibilite(['Python'], ['Java'], {'1': 1.0}, {'2': 1.0}, 'tfidf-hash')
        self.assertEqual(r['score'], 0)

    def test_sans_donnees(self):
        self.assertIsNone(compatibilite(['Python'], [])['score'])


class ScoreAffichageTests(MediaTemporaireMixin, TestCase):
    def setUp(self):
        self.pro = encadrant_pro()
        self.web = offre(self.pro, 'Développeur Django', 'Python, Django, Docker',
                         'Développer une API REST Django avec PostgreSQL et Docker.')
        self.compta = offre(self.pro, 'Assistant comptable', 'Comptabilité, Excel',
                            'Saisie comptable et rapprochements bancaires.')
        self.etu = etudiant('sami', 'Python')  # Django and Docker only appear in the CV
        candidature(self.etu, self.compta, CV_WEB)

    def test_avant_indexation_score_simple_et_calcul_demande(self):
        TacheIA.objects.all().delete()
        self.client.force_login(self.etu)
        rep = self.client.get(reverse('offres:offre_detail', args=[self.web.pk]))
        self.assertEqual(rep.context['offre'].match['source'], 'regles')
        self.assertEqual(rep.context['offre'].match['score'], 33)
        self.assertTrue(TacheIA.objects.filter(type='indexer_etudiant').exists())

    def test_score_ia_utilise_le_cv(self):
        indexation.indexer_tout()
        self.client.force_login(self.etu)
        rep = self.client.get(reverse('offres:offre_detail', args=[self.web.pk]))
        match = rep.context['offre'].match
        self.assertEqual(match['source'], 'ia')
        self.assertEqual(match['couverture'], 100)  # Django + Docker found in the CV
        self.assertGreater(match['score'], 33)
        self.assertContains(rep, "Score calculé par l'IA")

    def test_tri_par_correspondance_ia(self):
        indexation.indexer_tout()
        self.client.force_login(self.etu)
        rep = self.client.get(reverse('offres:offre_list') + '?tri=correspondance')
        offres = list(rep.context['offres'])
        self.assertEqual(offres[0], self.web)
        self.assertGreater(offres[0].match['score'], offres[1].match['score'] or 0)
        self.assertContains(rep, 'bi-stars')

    def test_panne_ia_retombe_sur_les_regles(self):
        with mock.patch('ia.score.score_offre', side_effect=RuntimeError('panne')):
            self.assertIsNone(score_ia(['Python'], ['Python'], self.web, self.etu))
            r = correspondance(['Python'], ['Python'], self.web, self.etu)
        self.assertEqual((r['score'], r['source']), (100, 'regles'))
