"""Company supervisor follows the internship and evaluates it (backlog item 15)."""

from django.test import TestCase
from django.urls import reverse

from accounts.models import Entreprise, ProfilEncadrantPro, User
from notifications.models import Notification
from offres.models import Offre
from soutenances import fabriques

from .models import EvaluationStage, MessageSuivi, ProjetPFE

S = ProjetPFE.Status

CRITERES = {'competences_techniques': 5, 'autonomie': 4, 'communication': 4, 'integration': 5,
            'qualite_travail': 4}


class StagePro(TestCase):
    @classmethod
    def setUpTestData(cls):
        def user(username, role, **extra):
            return User.objects.create_user(username=username, password='demo1234', role=role, **extra)

        cls.pro = user('karim', User.Role.ENCADRANT_PRO, first_name='Karim', last_name='Trabelsi')
        cls.autre_pro = user('amel', User.Role.ENCADRANT_PRO)
        cls.acad = user('leila', User.Role.ENCADRANT_ACAD)
        cls.etudiant = user('sami', User.Role.ETUDIANT, first_name='Sami')
        cls.autre_etudiant = user('ines', User.Role.ETUDIANT)
        cls.jury = user('hatem', User.Role.JURY)
        nova = Entreprise.objects.create(nom='NovaSoft')
        ProfilEncadrantPro.objects.create(user=cls.pro, entreprise=nova, poste='Lead dev')
        cls.offre = Offre.objects.create(encadrant_pro=cls.pro, entreprise=nova, titre='PFE Django', description='x',
                                         status=Offre.Status.PUBLIEE)
        autre_offre = Offre.objects.create(encadrant_pro=cls.autre_pro, titre='Autre', description='x')
        cls.projet = ProjetPFE.objects.create(etudiant=cls.etudiant, encadrant_acad=cls.acad, offre=cls.offre,
                                              sujet='Plateforme de stages')
        cls.autre_projet = ProjetPFE.objects.create(etudiant=cls.autre_etudiant, offre=autre_offre, sujet='Autre sujet')

    def statut(self, status):
        ProjetPFE.objects.filter(pk=self.projet.pk).update(status=status)

    def evaluer(self, **extra):
        self.client.force_login(self.pro)
        data = {**CRITERES, 'note': '16.5', 'points_forts': 'Rigueur', 'axes_amelioration': 'Tests',
                'recommande': 'on', **extra}
        return self.client.post(reverse('pfe:evaluer_stage', args=[self.projet.pk]), data)


class MesStagiairesTests(StagePro):
    def test_company_supervisor_sees_only_the_interns_of_their_offers(self):
        self.client.force_login(self.pro)
        page = self.client.get(reverse('pfe:mes_stagiaires'))
        self.assertEqual([p.pk for p in page.context['projets']], [self.projet.pk])
        self.assertContains(page, 'Plateforme de stages')
        self.assertNotContains(page, 'Autre sujet')

    def test_page_is_for_company_supervisors_only(self):
        for user in (self.etudiant, self.acad, self.jury):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(reverse('pfe:mes_stagiaires')).status_code, 403)

    def test_dashboard_counts_interns_and_evaluations_to_do(self):
        self.statut(S.TERMINE)
        self.client.force_login(self.pro)
        page = self.client.get(reverse('accounts:dashboard_encadrant_pro'))
        self.assertEqual((page.context['stagiaires_count'], page.context['evaluations_a_faire']), (1, 1))
        self.assertContains(page, reverse('pfe:mes_stagiaires'))


class SuiviAvecEntrepriseTests(StagePro):
    def test_company_supervisor_joins_the_follow_up_space(self):
        self.client.force_login(self.etudiant)
        self.client.post(reverse('pfe:suivi', args=[self.projet.pk]), {'contenu': 'Bonjour à tous'})
        self.assertTrue(Notification.objects.filter(user=self.pro, message__contains='Nouveau message').exists())
        self.assertTrue(Notification.objects.filter(user=self.acad, message__contains='Nouveau message').exists())

        self.client.force_login(self.pro)
        page = self.client.get(reverse('pfe:suivi', args=[self.projet.pk]))
        self.assertContains(page, 'Bonjour à tous')
        self.client.post(reverse('pfe:suivi', args=[self.projet.pk]), {'contenu': 'Réunion jeudi'})
        self.assertEqual(MessageSuivi.objects.filter(auteur=self.pro).count(), 1)

    def test_another_company_supervisor_has_no_access(self):
        self.client.force_login(self.autre_pro)
        self.assertEqual(self.client.get(reverse('pfe:suivi', args=[self.projet.pk])).status_code, 403)


class EvaluationTests(StagePro):
    def test_evaluation_opens_when_the_project_is_finished(self):
        self.client.force_login(self.pro)
        page = self.client.get(reverse('pfe:evaluer_stage', args=[self.projet.pk]))
        self.assertContains(page, 'marqué le projet comme terminé')
        self.evaluer()
        self.assertFalse(EvaluationStage.objects.exists())

    def test_company_supervisor_evaluates_and_people_are_notified(self):
        self.statut(S.TERMINE)
        self.assertRedirects(self.evaluer(), reverse('pfe:mes_stagiaires'))
        evaluation = EvaluationStage.objects.get()
        self.assertEqual((evaluation.evaluateur, str(evaluation.note), evaluation.moyenne_criteres),
                         (self.pro, '16.50', 4.4))
        for user in (self.etudiant, self.acad):
            self.assertTrue(Notification.objects.filter(user=user, message__contains='a évalué').exists())

    def test_evaluation_can_be_corrected_until_the_defense(self):
        self.statut(S.PLANIFIE)
        self.evaluer()
        self.evaluer(note='17')
        self.assertEqual(str(EvaluationStage.objects.get().note), '17.00')
        self.statut(S.SOUTENU)
        self.evaluer(note='5')
        self.assertEqual(str(EvaluationStage.objects.get().note), '17.00')
        page = self.client.get(reverse('pfe:evaluer_stage', args=[self.projet.pk]))
        self.assertContains(page, 'figée')
        self.assertContains(page, '17,00')

    def test_scores_are_checked(self):
        self.statut(S.TERMINE)
        response = self.evaluer(autonomie=6, note='21')
        self.assertIn('autonomie', response.context['form'].errors)
        self.assertIn('note', response.context['form'].errors)
        self.assertFalse(EvaluationStage.objects.exists())

    def test_only_the_offer_company_supervisor_evaluates(self):
        self.statut(S.TERMINE)
        self.client.force_login(self.autre_pro)
        self.assertEqual(self.client.get(reverse('pfe:evaluer_stage', args=[self.projet.pk])).status_code, 404)
        self.client.force_login(self.etudiant)
        self.assertEqual(self.client.get(reverse('pfe:evaluer_stage', args=[self.projet.pk])).status_code, 403)

    def test_evaluation_is_shown_to_student_supervisor_and_jury(self):
        self.statut(S.TERMINE)
        self.evaluer()
        self.client.force_login(self.etudiant)
        self.assertContains(self.client.get(reverse('pfe:mon_pfe')), "Évaluation de l'entreprise")
        self.client.force_login(self.acad)
        self.assertContains(self.client.get(reverse('pfe:mes_etudiants')), 'Entreprise : 16,50/20')
        soutenance = fabriques.soutenance(self.projet, jury=[self.jury])
        self.client.force_login(self.jury)
        page = self.client.get(reverse('soutenances:dossier', args=[soutenance.pk]))
        self.assertContains(page, "Évaluation de l'entreprise")
        self.assertContains(page, 'Recommandé(e)')
