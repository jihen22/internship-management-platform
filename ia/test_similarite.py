"""Item 30: similarity score of a report and close passages, for the academic supervisor."""

from django.core.files.base import ContentFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from pfe.models import Livrable, ProjetPFE

from . import file
from .models import ResultatIA, TacheIA
from .moteur import similarite as moteur
from .outils_tests import MediaTemporaireMixin, etudiant, pdf_texte

ORIGINAL = ("La plateforme de gestion des stages repose sur une architecture en trois couches. "
            "La couche de présentation utilise des gabarits Django et Bootstrap pour offrir une interface "
            "adaptée aux téléphones. La couche métier regroupe les règles de validation des offres par "
            "l'encadrant académique du domaine concerné, puis la machine à états du projet de fin d'études. "
            "Enfin la couche de données s'appuie sur SQLite, suffisante pour le volume de l'établissement. ")
DIFFERENT = ("Ce rapport étudie la supervision d'un réseau industriel avec Zabbix et des sondes SNMP. "
             "Nous avons déployé des agents sur quarante automates et mesuré la latence des alertes. "
             "Les résultats montrent une détection des pannes en moins de deux minutes en moyenne, "
             "ce qui répond au cahier des charges de l'usine partenaire située à Sousse. ") * 2


class MoteurTests(TestCase):
    def test_copie_detectee_avec_passages(self):
        copie = "Introduction de mon travail personnel sur un autre sujet. " + ORIGINAL
        r = moteur.comparer(copie, [(1, ORIGINAL), (2, DIFFERENT)])
        self.assertGreater(r['score'], 60)
        self.assertEqual(r['sources'][0]['id'], 1)
        self.assertTrue(r['passages'])
        self.assertEqual(r['passages'][0]['source'], 1)

    def test_textes_differents(self):
        r = moteur.comparer(DIFFERENT, [(1, ORIGINAL)])
        self.assertLess(r['score'], 5)
        self.assertEqual(r['passages'], [])

    def test_texte_trop_court(self):
        r = moteur.comparer('Trop court.', [(1, ORIGINAL)])
        self.assertIsNone(r['score'])
        self.assertEqual(moteur.explication(r)[1], 0)


class SimilaritePlateformeTests(MediaTemporaireMixin, TestCase):
    def setUp(self):
        self.acad = User.objects.create_user('leila', password='x', role=User.Role.ENCADRANT_ACAD)
        self.autre_acad = User.objects.create_user('ridha', password='x', role=User.Role.ENCADRANT_ACAD)
        p1 = ProjetPFE.objects.create(etudiant=etudiant('a'), sujet='Plateforme stages', encadrant_acad=self.autre_acad)
        self.p2 = ProjetPFE.objects.create(etudiant=etudiant('b'), sujet='Autre plateforme', encadrant_acad=self.acad)
        self.source = self._deposer(p1, 'Rapport A', ORIGINAL)
        self.copie = self._deposer(self.p2, 'Rapport B', 'Mon introduction. ' + ORIGINAL)

    def _deposer(self, projet, titre, texte):
        l = Livrable(projet=projet, titre=titre)
        l.fichier.save(f'{titre}.pdf', ContentFile(pdf_texte([texte[i:i + 90] for i in range(0, len(texte), 90)])),
                       save=False)
        l.save()
        return l

    def test_depot_met_en_file_et_worker_analyse(self):
        self.assertTrue(TacheIA.objects.filter(type='analyser_similarite').exists())
        file.executer_en_attente()
        r = ResultatIA.objects.filter(type=ResultatIA.Type.SIMILARITE, sujet_id=self.copie.pk).first()
        self.assertGreater(r.score, 50)
        self.assertTrue(r.details['passages'])
        self.assertTrue(r.version_modele)

    def test_encadrant_voit_badge_et_passages(self):
        file.executer_en_attente()
        self.client.force_login(self.acad)
        rep = self.client.get(reverse('pfe:livrables_a_valider'))
        self.assertContains(rep, reverse('ia:similarite_livrable', args=[self.copie.pk]))
        self.assertContains(rep, 'text-bg-danger')
        rep = self.client.get(reverse('ia:similarite_livrable', args=[self.copie.pk]))
        self.assertContains(rep, 'Passages proches')
        self.assertContains(rep, 'Rapport A')
        self.assertContains(rep, 'Recouvrement')

    def test_acces_reserve_a_son_encadrant(self):
        self.client.force_login(self.autre_acad)
        self.assertEqual(self.client.get(reverse('ia:similarite_livrable', args=[self.copie.pk])).status_code, 403)
        self.client.force_login(self.p2.etudiant)
        self.assertEqual(self.client.get(reverse('ia:similarite_livrable', args=[self.copie.pk])).status_code, 403)

    def test_relancer_analyse(self):
        self.client.force_login(self.acad)
        self.client.post(reverse('ia:similarite_livrable', args=[self.copie.pk]))
        self.assertTrue(ResultatIA.objects.filter(type=ResultatIA.Type.SIMILARITE, sujet_id=self.copie.pk).exists())
