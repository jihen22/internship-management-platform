"""Item 27: justification and confidence for every AI result."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from . import indexation
from .models import ResultatIA
from .moteur import explication
from .outils_tests import MediaTemporaireMixin, candidature, encadrant_pro, etudiant, offre
from .resultats import enregistrer

CV = ('Développeur web : Python, Django, PostgreSQL, Docker, API REST, React. '
      'Projet de gestion de stocks avec Django et Docker, tableau de bord, tests unitaires. ') * 3


class ExplicationMoteurTests(TestCase):
    def test_phrases_et_confiance(self):
        r = {'communes': ['Python', 'Docker'], 'manquantes': ['Java'], 'couverture': 67, 'semantique': 60}
        phrases, conf = explication.compatibilite(r, 1500, ['Docker'], 'tfidf-hash')
        texte = ' '.join(phrases)
        self.assertIn('2 compétence(s) demandée(s) sur 3', texte)
        self.assertIn('Trouvée(s) dans le CV : Docker', texte)
        self.assertIn('Java', texte)
        self.assertTrue(0 < conf <= 100)

    def test_cv_court_baisse_la_confiance(self):
        r = {'communes': ['Python'], 'manquantes': [], 'couverture': 100, 'semantique': 100}
        _, long_ = explication.compatibilite(r, 2000, [], 'tfidf-hash')
        phrases, court = explication.compatibilite(r, 50, [], 'tfidf-hash')
        self.assertLess(court, long_)
        self.assertIn('CV absent ou très court', ' '.join(phrases))

    def test_meilleur_modele_plus_confiant(self):
        r = {'communes': ['Python'], 'manquantes': [], 'couverture': 100, 'semantique': 100}
        self.assertGreater(explication.compatibilite(r, 2000, [], 'minilm')[1],
                           explication.compatibilite(r, 2000, [], 'regles')[1])

    def test_niveaux(self):
        self.assertEqual([explication.niveau(x) for x in (80, 50, 10)], ['élevée', 'moyenne', 'faible'])


class ResultatsTests(MediaTemporaireMixin, TestCase):
    def test_historique_sans_doublon(self):
        a = enregistrer('RISQUE', 'PROJET', 1, 40, 60, ['x'], 'regles', '1.0')
        b = enregistrer('RISQUE', 'PROJET', 1, 40, 60, ['x'], 'regles', '1.0')
        c = enregistrer('RISQUE', 'PROJET', 1, 55, 60, ['y'], 'regles', '1.0')
        self.assertEqual(a.pk, b.pk)
        self.assertNotEqual(a.pk, c.pk)
        self.assertEqual(ResultatIA.objects.count(), 2)

    def test_page_offre_explique_et_journalise(self):
        pro = encadrant_pro()
        o = offre(pro, 'Développeur Django', 'Python, Django, Java')
        etu = etudiant('sami', 'Python')
        candidature(etu, offre(pro, 'Autre'), CV)
        indexation.indexer_tout()
        self.client.force_login(etu)
        rep = self.client.get(reverse('offres:offre_detail', args=[o.pk]))
        self.assertContains(rep, 'Pourquoi ce score ?')
        self.assertContains(rep, 'confiance')
        r = ResultatIA.objects.get(type=ResultatIA.Type.COMPATIBILITE, cible_id=o.pk)
        self.assertEqual(r.sujet_id, etu.pk)
        self.assertTrue(r.justification)
        self.assertGreater(r.confiance, 0)
        self.assertTrue(r.modele)
        # Same score again: no new row.
        self.client.get(reverse('offres:offre_detail', args=[o.pk]))
        self.assertEqual(ResultatIA.objects.count(), 1)

    def test_score_simple_aussi_explique(self):
        pro = encadrant_pro()
        o = offre(pro, 'Développeur Django', 'Python, Django')
        etu = etudiant('ines', 'Python')
        from ia.models import TacheIA
        TacheIA.objects.all().delete()
        self.client.force_login(etu)
        rep = self.client.get(reverse('offres:offre_detail', args=[o.pk]))
        self.assertContains(rep, 'Comparaison simple du profil')

    def test_page_resultats_admin(self):
        enregistrer('RISQUE', 'PROJET', 1, 40, 75, ['Aucun livrable depuis 30 jours.'], 'regles', '1.0')
        self.client.force_login(User.objects.create_user('a', password='x', role=User.Role.ADMIN))
        rep = self.client.get(reverse('ia:resultats') + '?type=RISQUE')
        self.assertContains(rep, 'Aucun livrable depuis 30 jours.')
        self.assertContains(rep, 'élevée · 75 %')
