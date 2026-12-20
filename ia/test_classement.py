"""Item 28: applications ranked by relevance for the company supervisor."""

from django.test import TestCase
from django.urls import reverse

from . import indexation
from .models import ResultatIA, TacheIA
from .outils_tests import MediaTemporaireMixin, candidature, encadrant_pro, etudiant, offre

CV_FORT = ('Python, Django, Django REST framework, PostgreSQL, Docker. Projet : API REST Django '
           'pour la gestion de stocks avec Docker et PostgreSQL. ') * 4
CV_MOYEN = 'Python et un peu de SQL. Projet scolaire en Python. ' * 4
CV_FAIBLE = 'Comptabilité, Excel, gestion administrative, accueil client. ' * 4


class ClassementTests(MediaTemporaireMixin, TestCase):
    def setUp(self):
        self.pro = encadrant_pro()
        self.offre = offre(self.pro, 'Développeur Django', 'Python, Django, SQL, Docker',
                           'API REST Django, PostgreSQL et Docker pour la gestion de stocks.')
        # Received in this order: weakest first, so the date order differs from relevance.
        self.faible = candidature(etudiant('c'), self.offre, CV_FAIBLE)
        self.moyen = candidature(etudiant('b'), self.offre, CV_MOYEN)
        self.fort = candidature(etudiant('a'), self.offre, CV_FORT)
        indexation.indexer_tout()
        self.client.force_login(self.pro)

    def test_tri_par_pertinence_par_defaut(self):
        rep = self.client.get(reverse('candidatures:candidatures_recues'))
        ordre = [c.pk for c in rep.context['candidatures']]
        self.assertEqual(ordre, [self.fort.pk, self.moyen.pk, self.faible.pk])
        premiers = rep.context['candidatures'][0]
        self.assertEqual(premiers.rang, 1)
        self.assertContains(rep, 'Pourquoi cette pertinence ?')
        self.assertContains(rep, 'bi-trophy-fill')

    def test_tri_par_date_reste_possible(self):
        rep = self.client.get(reverse('candidatures:candidatures_recues') + '?tri=date')
        self.assertEqual(rep.context['candidatures'][0].pk, self.fort.pk)  # newest first
        self.assertEqual(rep.context['candidatures'][2].pk, self.faible.pk)

    def test_resultats_journalises_avec_justification(self):
        self.client.get(reverse('candidatures:candidatures_recues'))
        r = ResultatIA.objects.get(type=ResultatIA.Type.CLASSEMENT, sujet_id=self.fort.pk)
        self.assertEqual(r.cible_id, self.offre.pk)
        self.assertTrue(r.justification)
        self.assertTrue(r.modele)

    def test_sans_vecteur_en_fin_de_liste_et_calcul_demande(self):
        nouveau = candidature(etudiant('d'), self.offre, CV_FORT)
        from .models import Vecteur
        Vecteur.objects.filter(cible_type='CANDIDATURE', cible_id=nouveau.pk).delete()
        TacheIA.objects.all().delete()
        rep = self.client.get(reverse('candidatures:candidatures_recues'))
        dernier = rep.context['candidatures'][-1]
        self.assertEqual(dernier.pk, nouveau.pk)
        self.assertIsNone(dernier.rang)
        self.assertTrue(TacheIA.objects.filter(type='indexer_candidature').exists())

    def test_autre_encadrant_ne_voit_rien(self):
        self.client.force_login(encadrant_pro('autre'))
        rep = self.client.get(reverse('candidatures:candidatures_recues'))
        self.assertEqual(list(rep.context['candidatures']), [])
