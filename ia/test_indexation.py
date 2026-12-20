"""Item 25: skills extracted from CVs, vectors of CVs and offers."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import ProfilEtudiant

from . import file, indexation
from .models import TacheIA, Vecteur
from .moteur import competences, documents, vecteurs
from .outils_tests import (MediaTemporaireMixin, candidature, docx_texte, encadrant_pro, etudiant,
                           offre, pdf_texte)

CV = """Sami Ben Ali — sami@example.com — +216 22 333 444
Compétences : Python, Django REST framework, PostgreSQL, Docker, Git.
Projet : application web de gestion de stocks avec React.
"""


class ExtractionTests(TestCase):
    def test_competences_et_synonymes(self):
        noms = [n for n, _ in competences.extraire(CV)]
        for attendu in ('Python', 'Django', 'SQL', 'Docker', 'Git', 'React'):
            self.assertIn(attendu, noms)
        self.assertNotIn('Java', noms)  # "JavaScript" or "java" absent; no false match

    def test_mot_entier_seulement(self):
        self.assertEqual(competences.extraire('JavaScript et TypeScript'),
                         [('JavaScript', 1), ('TypeScript', 1)])

    def test_vocabulaire_des_offres(self):
        noms = [n for n, _ in competences.extraire('Maîtrise de Odoo', supplementaires=['Odoo'])]
        self.assertEqual(noms, ['Odoo'])

    def test_texte_pdf_et_docx(self):
        pdf = pdf_texte(['Competences : Python et Docker'])
        self.assertIn('Python', documents.extraire_texte(pdf, 'cv.pdf'))
        self.assertIn('Kotlin', documents.extraire_texte(docx_texte('Kotlin Flutter'), 'cv.docx'))
        self.assertEqual(documents.extraire_texte(b'\x00\x01', 'x.bin').strip('\x00\x01'), '')

    def test_vecteurs_proches_pour_textes_proches(self):
        _, _, (a, b, c) = vecteurs.encoder(['développeur Python Django API', 'API REST en Django et Python',
                                            'comptabilité analytique et fiscalité'])
        self.assertGreater(vecteurs.cosinus(a, b), vecteurs.cosinus(a, c))

    def test_donnees_personnelles_masquees(self):
        from .moteur.texte import masquer_donnees_personnelles
        propre = masquer_donnees_personnelles(CV)
        self.assertNotIn('sami@example.com', propre)
        self.assertNotIn('333', propre)


class IndexationTests(MediaTemporaireMixin, TestCase):
    def setUp(self):
        self.pro = encadrant_pro()
        self.offre = offre(self.pro, 'Développeur Django', 'Python, Django, SQL')
        self.etu = etudiant('sami', 'Python')

    def test_sauvegarde_met_en_file_puis_worker_indexe(self):
        c = candidature(self.etu, self.offre, CV)
        types = set(TacheIA.objects.values_list('type', flat=True))
        self.assertTrue({'indexer_offre', 'indexer_candidature', 'indexer_etudiant'} <= types)
        file.executer_en_attente()
        v = Vecteur.objects.get(cible_type=Vecteur.Cible.CANDIDATURE, cible_id=c.pk)
        self.assertIn('Docker', v.noms_competences)
        self.assertEqual(v.backend, vecteurs.backend_actif().nom)
        self.assertTrue(v.vecteur)
        vo = Vecteur.objects.get(cible_type=Vecteur.Cible.OFFRE, cible_id=self.offre.pk)
        self.assertIn('Django', vo.noms_competences)

    def test_pas_de_recalcul_si_texte_identique(self):
        v1 = indexation.indexer_offre(self.offre)
        v2 = indexation.indexer_offre(self.offre)
        self.assertEqual(v1.date_maj, v2.date_maj)

    def test_cv_pdf(self):
        from django.core.files.base import ContentFile
        from candidatures.models import Candidature
        c = Candidature(etudiant=self.etu, offre=self.offre, lettre_motivation='.')
        c.cv.save('cv.pdf', ContentFile(pdf_texte(['Kubernetes et Ansible'])), save=True)
        v = indexation.indexer_candidature(c)
        self.assertIn('Kubernetes', v.noms_competences)

    def test_etudiant_voit_et_ajoute_les_competences_du_cv(self):
        candidature(self.etu, self.offre, CV)
        indexation.indexer_tout()
        self.client.force_login(self.etu)
        rep = self.client.get(reverse('accounts:profil_etudiant'))
        self.assertContains(rep, 'Compétences détectées dans votre CV')
        self.assertContains(rep, 'value="Docker"')
        self.client.post(reverse('ia:ajouter_competences'), {'competences': ['Docker', 'Inventée']})
        profil = ProfilEtudiant.objects.get(user=self.etu)
        self.assertIn('Docker', profil.competences_list)
        self.assertNotIn('Inventée', profil.competences_list)

    def test_encadrant_pro_voit_les_competences_du_cv(self):
        candidature(self.etu, self.offre, CV)
        indexation.indexer_tout()
        self.client.force_login(self.pro)
        rep = self.client.get(reverse('candidatures:candidatures_recues'))
        self.assertContains(rep, 'Compétences détectées dans le CV')

    def test_commande_ia_indexer(self):
        from io import StringIO
        from django.core.management import call_command
        sortie = StringIO()
        call_command('ia_indexer', stdout=sortie)
        self.assertIn('1 offres', sortie.getvalue())
