"""Item 29: personalised offer recommendations for the student."""

from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Domaine

from . import indexation
from .models import ResultatIA
from .moteur import recommandation as moteur
from .outils_tests import MediaTemporaireMixin, candidature, encadrant_pro, etudiant, offre
from .recommandation import _domaine_etudiant, recommander

CV = ('Python, Django, PostgreSQL, Docker, API REST. Projet de gestion de stocks en Django. '
      'Analyse de données avec pandas. ') * 3


class MoteurTests(TestCase):
    def test_bonus_et_seuil(self):
        res = moteur.classer([
            {'id': 'a', 'score': 60, 'justification': ['x']},
            {'id': 'b', 'score': 55, 'meme_domaine': True, 'nouvelle': True},
            {'id': 'c', 'score': 10, 'meme_domaine': True},
            {'id': 'd', 'score': None},
        ])
        self.assertEqual([r['id'] for r in res], ['b', 'a'])
        self.assertEqual(res[0]['score_final'], 67)
        self.assertIn('Dans votre filière.', res[0]['raisons'])

    def test_titres_varies(self):
        res = moteur.classer([{'titre': 'Dev web', 'score': 90}, {'titre': 'dev web ', 'score': 85},
                              {'titre': 'Data', 'score': 50}])
        self.assertEqual([r['titre'] for r in res], ['Dev web', 'Data'])

    def test_limite_n(self):
        self.assertEqual(len(moteur.classer([{'score': 50 + i} for i in range(10)], n=3)), 3)


class RecommandationTests(MediaTemporaireMixin, TestCase):
    def setUp(self):
        self.pro = encadrant_pro()
        self.web = offre(self.pro, 'Développeur Django', 'Python, Django, Docker',
                         'API REST Django et PostgreSQL avec Docker.')
        self.data = offre(self.pro, 'Data analyst', 'Python, pandas, SQL', 'Analyse de données avec pandas.',
                          domaine=Domaine.DATA_IA)
        self.reseau = offre(self.pro, 'Technicien réseau', 'Cisco, VPN', 'Configuration Cisco et VPN.',
                            domaine=Domaine.RESEAUX)
        self.close = offre(self.pro, 'Django ancien', 'Python, Django',
                           date_limite=timezone.localdate() - timedelta(days=1))
        self.deja = offre(self.pro, 'Django déjà postulé', 'Python, Django')
        self.etu = etudiant('sami', 'Python', filiere='Génie logiciel')
        candidature(self.etu, self.deja, CV)
        indexation.indexer_tout()

    def test_domaine_de_la_filiere(self):
        self.assertEqual(_domaine_etudiant(self.etu.profil_etudiant), Domaine.GENIE_LOGICIEL)

    def test_meilleure_offre_en_premier_sans_deja_postule_ni_close(self):
        recos = recommander(self.etu)
        self.assertEqual(recos[0], self.web)
        self.assertNotIn(self.deja, recos)
        self.assertNotIn(self.close, recos)
        self.assertNotIn(self.reseau, recos)  # below the minimum relevance
        self.assertIn('Dans votre filière.', recos[0].recommandation['raisons'])

    def test_journalise(self):
        recommander(self.etu)
        r = ResultatIA.objects.filter(type=ResultatIA.Type.RECOMMANDATION, cible_id=self.web.pk).get()
        self.assertEqual(r.sujet_id, self.etu.pk)
        self.assertTrue(r.justification)

    def test_tableau_de_bord_et_liste(self):
        self.client.force_login(self.etu)
        rep = self.client.get(reverse('accounts:dashboard_etudiant'))
        self.assertContains(rep, 'Recommandées pour vous')
        self.assertContains(rep, 'Pourquoi cette offre ?')
        rep = self.client.get(reverse('offres:offre_list'))
        self.assertContains(rep, 'Recommandées pour vous')
        rep = self.client.get(reverse('offres:offre_list') + '?q=Django')
        self.assertNotContains(rep, 'Recommandées pour vous')
