"""Integration and performance tests across the whole platform (backlog item 36)."""

import shutil
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from accounts.models import Domaine, User
from candidatures.models import Candidature
from notifications.models import Notification
from offres.models import Offre
from pfe.models import Livrable, ProjetPFE
from soutenances import fabriques
from soutenances.models import Creneau, Salle, Soutenance

MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ParcoursCompletTests(TestCase):
    """One internship from the offer to the defense grade, through the real pages."""

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    @classmethod
    def setUpTestData(cls):
        def user(username, role, **extra):
            return User.objects.create_user(username=username, password='demo1234', role=role, **extra)

        cls.pro = user('karim', User.Role.ENCADRANT_PRO)
        cls.acad = user('leila', User.Role.ENCADRANT_ACAD, domaine=Domaine.DATA_IA)
        cls.autre_acad = user('ridha', User.Role.ENCADRANT_ACAD, domaine=Domaine.GENIE_LOGICIEL)
        cls.etudiant = user('sami', User.Role.ETUDIANT)
        cls.admin = user('nadia', User.Role.ADMIN)
        cls.jury1 = user('hatem', User.Role.JURY)
        cls.jury2 = user('sonia', User.Role.JURY)

    def en_tant_que(self, user):
        self.client.force_login(user)

    def notifie(self, user, extrait):
        return Notification.objects.filter(user=user, message__icontains=extrait).exists()

    def fichier(self, nom='rapport.pdf'):
        return SimpleUploadedFile(nom, b'%PDF-1.4 contenu', content_type='application/pdf')

    def test_from_offer_to_defended_project(self):
        # 1. The company supervisor publishes a PFE offer in the « Data science et IA » field.
        self.en_tant_que(self.pro)
        self.client.post(reverse('offres:offre_create'), {
            'titre': 'PFE Détection de fraude', 'description': 'Modèle de détection.',
            'domaine': Domaine.DATA_IA, 'competences': 'Python', 'duree': '6 mois',
            'type': Offre.Type.PFE, 'action': 'soumettre',
            'choix_entreprise': 'nouvelle', 'ent-nom': 'Vermeg', 'ent-ville': 'Tunis',
            'nombre_postes': 1, 'modalite': Offre.Modalite.HYBRIDE,
        })
        offre = Offre.objects.get()
        self.assertEqual(offre.status, Offre.Status.EN_VALIDATION)

        # 2. Only an academic supervisor of that field can approve it.
        self.en_tant_que(self.autre_acad)
        self.assertEqual(self.client.post(reverse('offres:offre_valider', args=[offre.pk])).status_code, 404)
        self.en_tant_que(self.acad)
        self.client.post(reverse('offres:offre_valider', args=[offre.pk]))
        offre.refresh_from_db()
        self.assertEqual(offre.status, Offre.Status.PUBLIEE)
        self.assertTrue(self.notifie(self.pro, 'validée'))

        # 3. The student finds it, applies, and the company accepts.
        self.en_tant_que(self.etudiant)
        recherche = self.client.get(reverse('offres:offre_list'), {'q': 'fraude'})
        self.assertIn(offre, recherche.context['offres'])
        self.client.post(reverse('candidatures:postuler', args=[offre.pk]),
                         {'cv': self.fichier('cv.pdf'), 'lettre_motivation': 'Motivé.'})
        candidature = Candidature.objects.get()
        self.en_tant_que(self.pro)
        self.client.post(reverse('candidatures:accepter', args=[candidature.pk]))
        self.assertTrue(self.notifie(self.etudiant, 'acceptée'))

        # 4. The PFE project is created from the accepted application, with the offer's field.
        self.en_tant_que(self.etudiant)
        self.client.get(reverse('pfe:mon_pfe'))
        projet = ProjetPFE.objects.get(etudiant=self.etudiant)
        self.assertEqual((projet.status, projet.domaine), (ProjetPFE.Status.EN_ATTENTE, Domaine.DATA_IA))

        # 5. The right supervisor is suggested and takes the project.
        self.en_tant_que(self.acad)
        page = self.client.get(reverse('pfe:affectations'))
        self.assertTrue(page.context['disponibles'][0].recommande)
        self.client.post(reverse('pfe:prendre_en_charge', args=[projet.pk]))
        projet.refresh_from_db()
        self.assertEqual((projet.status, projet.encadrant_acad), (ProjetPFE.Status.EN_COURS, self.acad))

        # 6. Deliverable: v1 sent back for corrections, v2 approved.
        self.en_tant_que(self.etudiant)
        self.client.post(reverse('pfe:deposer_livrable', args=[projet.pk]),
                         {'titre': 'Rapport final', 'fichier': self.fichier(), 'commentaire': ''})
        v1 = Livrable.objects.get()
        self.en_tant_que(self.acad)
        self.client.post(reverse('pfe:corriger_livrable', args=[v1.pk]),
                         {'commentaire_encadrant': 'Ajouter les résultats'})
        self.en_tant_que(self.etudiant)
        self.client.post(reverse('pfe:nouvelle_version', args=[v1.pk]),
                         {'fichier': self.fichier('v2.pdf'), 'commentaire': 'Résultats ajoutés'})
        v2 = Livrable.objects.get(version=2)
        self.en_tant_que(self.acad)
        self.client.post(reverse('pfe:valider_livrable', args=[v2.pk]))

        # 7. The supervisor finishes the project: uploads close.
        self.client.post(reverse('pfe:terminer_projet', args=[projet.pk]))
        projet.refresh_from_db()
        self.assertEqual(projet.status, ProjetPFE.Status.TERMINE)

        # 8. The admin prepares a room and a day of slots, then plans the defense.
        self.en_tant_que(self.admin)
        url = reverse('soutenances:ressources')
        self.client.post(url, {'action': 'salle', 'salle-nom': 'Amphi A', 'salle-capacite': 80})
        jour = fabriques.jour_ouvre(7)
        self.client.post(url, {'action': 'journee', 'journee-jour': jour.isoformat(),
                               'journee-heure_debut': '09:00', 'journee-heure_fin': '11:00',
                               'journee-duree': 60, 'journee-pause': 0})
        creneau = Creneau.objects.order_by('debut').first()
        self.client.post(reverse('soutenances:planifier'), {
            'projet': projet.pk, 'creneau': creneau.pk, 'salle': Salle.objects.get().pk,
            'jury': [self.jury1.pk, self.jury2.pk]})
        soutenance = Soutenance.objects.get()
        projet.refresh_from_db()
        self.assertEqual(projet.status, ProjetPFE.Status.PLANIFIE)
        self.assertTrue(self.notifie(self.etudiant, 'convocation est disponible'))
        self.assertTrue(self.notifie(self.jury1, 'Amphi A'))

        # 9. Student and jury open their notice; the jury reads the latest report.
        self.en_tant_que(self.etudiant)
        self.assertEqual(self.client.get(reverse('soutenances:convocation', args=[soutenance.pk])).status_code, 200)
        self.en_tant_que(self.jury1)
        dossier = self.client.get(reverse('soutenances:dossier', args=[soutenance.pk]))
        self.assertEqual([lv for lv, _ in dossier.context['livrables']], [v2])

        # 10. Both jury members grade: the project is defended and the student gets the average.
        for membre, note in ((self.jury1, '14'), (self.jury2, '16')):
            self.en_tant_que(membre)
            self.client.post(reverse('soutenances:saisir_note', args=[soutenance.pk]), {'note': note, 'remarque': ''})
        projet.refresh_from_db()
        self.assertEqual(projet.status, ProjetPFE.Status.SOUTENU)
        self.en_tant_que(self.etudiant)
        page = self.client.get(reverse('soutenances:ma_soutenance'))
        self.assertEqual(page.context['moyenne'], 15)
        self.assertTrue(self.notifie(self.etudiant, 'moyenne 15'))

        # The whole history of the project was recorded, step by step.
        etapes = list(projet.historique.values_list('nouveau', flat=True))
        self.assertEqual(etapes, ['EN_ATTENTE', 'EN_COURS', 'TERMINE', 'PLANIFIE', 'SOUTENU'])


class QueryBudgetTests(TestCase):
    """Lists must not run one query per row (item 36 audit): same count for 3 or 12 rows."""

    @classmethod
    def setUpTestData(cls):
        cls.acad = User.objects.create_user(username='acad', password='x', role=User.Role.ENCADRANT_ACAD,
                                            capacite_encadrement=30)
        cls.admin = User.objects.create_user(username='admin', password='x', role=User.Role.ADMIN)
        cls.jury = User.objects.create_user(username='jury', password='x', role=User.Role.JURY)
        cls.compteur = 0

    def ajouter_projets(self, nombre):
        for _ in range(nombre):
            QueryBudgetTests.compteur += 1
            i = QueryBudgetTests.compteur
            etudiant = User.objects.create_user(username=f'etu{i}', password='x', role=User.Role.ETUDIANT)
            projet = ProjetPFE.objects.create(etudiant=etudiant, encadrant_acad=self.acad, sujet=f'Sujet {i}')
            for statut in (Livrable.Status.VALIDE, Livrable.Status.A_CORRIGER):
                Livrable.objects.create(projet=projet, titre=f'L{i}', fichier='x.pdf', status=statut)
            ProjetPFE.objects.create(etudiant=User.objects.create_user(
                username=f'attente{i}', password='x', role=User.Role.ETUDIANT), sujet=f'En attente {i}')

    def nombre_de_requetes(self, user, url):
        self.client.force_login(user)
        with CaptureQueriesContext(connection) as ctx:
            self.assertEqual(self.client.get(url).status_code, 200)
        return len(ctx.captured_queries)

    def test_lists_run_a_fixed_number_of_queries(self):
        pages = [
            (self.acad, reverse('pfe:affectations')),
            (self.acad, reverse('pfe:mes_etudiants')),
            (self.acad, reverse('pfe:ma_charge')),
            (self.acad, reverse('pfe:livrables_a_valider')),
            (self.admin, reverse('accounts:pilotage')),
            (self.admin, reverse('accounts:dashboard_admin')),
        ]
        self.ajouter_projets(3)
        avant = {url: self.nombre_de_requetes(user, url) for user, url in pages}
        self.ajouter_projets(9)
        for user, url in pages:
            with self.subTest(page=url):
                self.assertEqual(self.nombre_de_requetes(user, url), avant[url])

    def test_planning_runs_a_fixed_number_of_queries(self):
        def planifier(nombre):
            for _ in range(nombre):
                QueryBudgetTests.compteur += 1
                i = QueryBudgetTests.compteur
                etudiant = User.objects.create_user(username=f'p{i}', password='x', role=User.Role.ETUDIANT)
                projet = ProjetPFE.objects.create(etudiant=etudiant, encadrant_acad=self.acad, sujet=f'P{i}',
                                                  status=ProjetPFE.Status.PLANIFIE)
                fabriques.soutenance(projet, nom_salle=f'Salle {i}', jury=[self.jury], jours=3 + i)

        url = reverse('soutenances:planning')
        planifier(2)
        avant = self.nombre_de_requetes(self.admin, url)
        planifier(8)
        self.assertEqual(self.nombre_de_requetes(self.admin, url), avant)
