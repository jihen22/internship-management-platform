"""Item 33: the model version used for each result is recorded."""

from unittest import mock

from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import ResultatIA, VersionModele
from .moteur import score
from .resultats import enregistrer


class VersionsTests(TestCase):
    def test_chaque_resultat_a_sa_version(self):
        r = enregistrer('COMPATIBILITE', 'ETUDIANT', 1, 70, 80, ['x'], 'tfidf-hash', 'sklearn-1.7', 'OFFRE', 2)
        vm = r.version_modele
        self.assertEqual((vm.nom, vm.version), ('tfidf-hash', 'sklearn-1.7'))
        self.assertEqual(vm.parametres['poids_competences'], score.POIDS_COMPETENCES)
        self.assertIn('moteur', vm.parametres)

    def test_meme_version_reutilisee(self):
        enregistrer('COMPATIBILITE', 'ETUDIANT', 1, 70, 80, [], 'tfidf-hash', '1')
        enregistrer('COMPATIBILITE', 'ETUDIANT', 2, 50, 80, [], 'tfidf-hash', '1')
        self.assertEqual(VersionModele.objects.count(), 1)

    def test_changement_de_parametre_nouvelle_version_et_historique(self):
        a = enregistrer('COMPATIBILITE', 'ETUDIANT', 1, 70, 80, [], 'tfidf-hash', '1', 'OFFRE', 2)
        with mock.patch.object(score, 'POIDS_COMPETENCES', 0.5):
            b = enregistrer('COMPATIBILITE', 'ETUDIANT', 1, 70, 80, [], 'tfidf-hash', '1', 'OFFRE', 2)
        self.assertNotEqual(a.version_modele_id, b.version_modele_id)
        self.assertEqual(ResultatIA.objects.count(), 2)  # same score, new model: kept as history
        a.refresh_from_db()
        self.assertEqual(a.version_modele.parametres['poids_competences'], score.POIDS_COMPETENCES)

    def test_changement_de_bibliotheque(self):
        a = enregistrer('CLASSEMENT', 'CANDIDATURE', 1, 70, 80, [], 'tfidf-hash', 'sklearn-1.7')
        b = enregistrer('CLASSEMENT', 'CANDIDATURE', 1, 70, 80, [], 'minilm', 'all-MiniLM-L6-v2')
        self.assertNotEqual(a.version_modele_id, b.version_modele_id)

    def test_page_versions(self):
        r = enregistrer('RECOMMANDATION', 'ETUDIANT', 1, 70, 80, [], 'regles', '1.0', 'OFFRE', 3)
        self.client.force_login(User.objects.create_user('a', password='x', role=User.Role.ADMIN))
        rep = self.client.get(reverse('ia:versions'))
        self.assertContains(rep, r.version_modele.empreinte)
        self.assertContains(rep, 'seuil')
        rep = self.client.get(reverse('ia:resultats') + f'?version={r.version_modele_id}')
        self.assertEqual(len(rep.context['page'].object_list), 1)
        self.client.force_login(User.objects.create_user('e', password='x', role=User.Role.ETUDIANT))
        self.assertEqual(self.client.get(reverse('ia:versions')).status_code, 403)
