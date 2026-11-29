"""Tests for official documents: agreement, certificate, defense minutes (backlog item 17)."""

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Domaine, Entreprise, ProfilEncadrantPro, User
from notifications.models import Notification
from offres.models import Offre
from pfe.models import ProjetPFE
from soutenances import fabriques
from soutenances.models import NoteSoutenance

from .models import Document
from .services import GenerationImpossible, generer, mention

S = ProjetPFE.Status
T = Document.Type


class DocumentBaseTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        def user(username, role, **extra):
            return User.objects.create_user(username=username, password='demo1234', role=role, **extra)

        cls.admin = user('admin', User.Role.ADMIN)
        cls.etudiant = user('sami', User.Role.ETUDIANT, first_name='Sami', last_name='Ben Ali')
        cls.autre_etudiant = user('ines', User.Role.ETUDIANT)
        cls.acad = user('leila', User.Role.ENCADRANT_ACAD, first_name='Leila', last_name='Mansouri')
        cls.pro = user('karim', User.Role.ENCADRANT_PRO, first_name='Karim', last_name='Trabelsi')
        cls.autre_pro = user('autre_pro', User.Role.ENCADRANT_PRO)
        cls.jury1 = user('hatem', User.Role.JURY, first_name='Hatem', last_name='Jaziri')
        cls.jury2 = user('sonia', User.Role.JURY)
        cls.autre_jury = user('autre_jury', User.Role.JURY)
        cls.vermeg = Entreprise.objects.create(nom='Vermeg', ville='Tunis')
        ProfilEncadrantPro.objects.create(user=cls.pro, entreprise=cls.vermeg, poste='CTO')

        cls.offre = Offre.objects.create(encadrant_pro=cls.pro, entreprise=cls.vermeg,
                                         titre='PFE Fraude', description='x',
                                         type=Offre.Type.PFE, duree='6 mois', domaine=Domaine.DATA_IA,
                                         status=Offre.Status.PUBLIEE)
        cls.projet = ProjetPFE.objects.create(etudiant=cls.etudiant, encadrant_acad=cls.acad, offre=cls.offre,
                                              sujet='Détection de fraude', domaine=Domaine.DATA_IA)
        cls.projet_autonome = ProjetPFE.objects.create(etudiant=cls.autre_etudiant, encadrant_acad=cls.acad,
                                                       sujet='Projet autonome')

    def soutenir(self, notes=('14', '16')):
        ProjetPFE.objects.filter(pk=self.projet.pk).update(status=S.SOUTENU)
        self.projet.refresh_from_db()
        s = fabriques.soutenance(self.projet, jours=-3, nom_salle='Amphi A', jury=[self.jury1, self.jury2])
        for membre, note in zip((self.jury1, self.jury2), notes):
            NoteSoutenance.objects.create(soutenance=s, jury_member=membre, note=note, remarque='Bon travail')
        return s

    def generer_par_page(self, projet, type_):
        self.client.force_login(self.admin)
        return self.client.post(reverse('documents:generer', args=[projet.pk, type_]), follow=True)


class RulesTests(DocumentBaseTestCase):
    def test_agreement_needs_a_company_offer(self):
        doc, cree = generer(self.projet, T.CONVENTION, self.admin)
        self.assertTrue(cree)
        with self.assertRaises(GenerationImpossible):
            generer(self.projet_autonome, T.CONVENTION, self.admin)

    def test_agreement_needs_the_host_company(self):
        Offre.objects.filter(pk=self.offre.pk).update(entreprise=None)
        projet = ProjetPFE.objects.get(pk=self.projet.pk)
        with self.assertRaises(GenerationImpossible):
            generer(projet, T.CONVENTION, self.admin)

    def test_agreement_shows_the_host_company(self):
        doc, _ = generer(self.projet, T.CONVENTION, self.admin)
        self.assertEqual((doc.donnees['entreprise'], doc.donnees['encadrant_pro']), ('Vermeg', 'Karim Trabelsi'))
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('documents:voir', args=[doc.pk])), 'Vermeg')

    def test_defense_notice_and_file_name_the_host_company(self):
        soutenance = self.soutenir()
        self.client.force_login(self.admin)
        for nom in ('soutenances:convocation', 'soutenances:dossier'):
            with self.subTest(page=nom):
                page = self.client.get(reverse(nom, args=[soutenance.pk]))
                self.assertContains(page, "Organisme d'accueil")
                self.assertContains(page, 'Vermeg')
                self.assertContains(page, 'Karim Trabelsi')

    def test_certificate_and_minutes_need_a_defended_project(self):
        for type_ in (T.ATTESTATION, T.PV):
            with self.subTest(type=type_), self.assertRaises(GenerationImpossible):
                generer(self.projet, type_, self.admin)
        self.soutenir()
        for type_ in (T.ATTESTATION, T.PV):
            self.assertTrue(generer(self.projet, type_, self.admin)[1])

    def test_references_follow_a_yearly_sequence_per_type(self):
        annee = timezone.localdate().year
        doc, _ = generer(self.projet, T.CONVENTION, self.admin)
        self.assertEqual(doc.reference, f'CONV-{annee}-0001')
        autre = ProjetPFE.objects.create(etudiant=User.objects.create_user(
            username='etu3', password='x', role=User.Role.ETUDIANT), offre=self.offre, sujet='Autre')
        self.assertEqual(generer(autre, T.CONVENTION, self.admin)[0].reference, f'CONV-{annee}-0002')

    def test_regenerating_keeps_the_reference_and_bumps_the_version(self):
        doc, _ = generer(self.projet, T.CONVENTION, self.admin)
        ProjetPFE.objects.filter(pk=self.projet.pk).update(sujet='Nouveau sujet')
        self.projet.refresh_from_db()
        doc2, cree = generer(self.projet, T.CONVENTION, self.admin)
        self.assertFalse(cree)
        self.assertEqual((doc2.pk, doc2.reference, doc2.version), (doc.pk, doc.reference, 2))
        self.assertEqual(doc2.donnees['sujet'], 'Nouveau sujet')
        self.assertEqual(Document.objects.count(), 1)

    def test_data_is_frozen_at_generation(self):
        doc, _ = generer(self.projet, T.CONVENTION, self.admin)
        ProjetPFE.objects.filter(pk=self.projet.pk).update(sujet='Changé après coup')
        doc.refresh_from_db()
        self.assertEqual(doc.donnees['sujet'], 'Détection de fraude')

    def test_minutes_content(self):
        self.soutenir(notes=('14', '16.5'))
        d = generer(self.projet, T.PV, self.admin)[0].donnees
        self.assertEqual(d['moyenne'], '15.25')
        self.assertEqual((d['mention'], d['decision']), ('Bien', 'Admis(e)'))
        self.assertEqual([(m['nom'], m['note']) for m in d['jury']], [('Hatem Jaziri', '14.00'), ('sonia', '16.50')])
        self.assertEqual(d['salle'], 'Amphi A')

    def test_grade_bands(self):
        self.assertEqual([mention(x) for x in (17, 15, 12.5, 10, 9.75)],
                         ['Très bien', 'Bien', 'Assez bien', 'Passable', 'Ajourné'])


class PagesTests(DocumentBaseTestCase):
    def test_admin_list_shows_what_can_be_generated(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('documents:liste'))
        lignes = {l['projet']: {c['type']: c['raison'] for c in l['cellules']} for l in response.context['lignes']}
        self.assertIsNone(lignes[self.projet][T.CONVENTION])
        self.assertIn("sans offre", lignes[self.projet_autonome][T.CONVENTION])
        self.assertIn('Soutenu', lignes[self.projet][T.PV])
        self.assertContains(response, reverse('documents:generer', args=[self.projet.pk, 'CONVENTION']))

    def test_generating_notifies_student_supervisor_and_company(self):
        response = self.generer_par_page(self.projet, 'CONVENTION')
        self.assertContains(response, 'généré')
        doc = Document.objects.get()
        for user in (self.etudiant, self.acad, self.pro):
            with self.subTest(user=user.username):
                self.assertTrue(Notification.objects.filter(user=user, message__contains=doc.reference).exists())

    def test_refused_generation_shows_the_reason(self):
        response = self.generer_par_page(self.projet, 'PV')
        self.assertContains(response, 'Soutenu')
        self.assertFalse(Document.objects.exists())

    def test_unknown_type_is_ignored(self):
        self.generer_par_page(self.projet, 'DIPLOME')
        self.assertFalse(Document.objects.exists())

    def test_generation_is_admin_only_and_post_only(self):
        url = reverse('documents:generer', args=[self.projet.pk, 'CONVENTION'])
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 405)
        for user in (self.acad, self.pro, self.etudiant):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.post(url).status_code, 403)
                self.assertEqual(self.client.get(reverse('documents:liste')).status_code, 403)

    def test_agreement_page_content(self):
        doc = generer(self.projet, T.CONVENTION, self.admin)[0]
        self.client.force_login(self.etudiant)
        response = self.client.get(reverse('documents:voir', args=[doc.pk]))
        for texte in ('Convention de stage', doc.reference, 'Vermeg', 'Karim Trabelsi', 'Sami Ben Ali',
                      'Leila Mansouri', 'Détection de fraude', '6 mois', 'Imprimer'):
            self.assertContains(response, texte)

    def test_minutes_page_content(self):
        self.soutenir()
        doc = generer(self.projet, T.PV, self.admin)[0]
        self.client.force_login(self.jury1)
        response = self.client.get(reverse('documents:voir', args=[doc.pk]))
        for texte in ('Procès-verbal de soutenance', '15.00/20', 'Bien', 'Admis(e)', 'Hatem Jaziri'):
            self.assertContains(response, texte)

    def test_who_can_read_each_document(self):
        self.soutenir()
        docs = {t: generer(self.projet, t, self.admin)[0] for t in T}
        attendus = {
            self.admin: {T.CONVENTION, T.ATTESTATION, T.PV},
            self.etudiant: {T.CONVENTION, T.ATTESTATION, T.PV},
            self.acad: {T.CONVENTION, T.ATTESTATION, T.PV},
            self.pro: {T.CONVENTION},
            self.jury1: {T.PV},
            self.autre_etudiant: set(), self.autre_pro: set(), self.autre_jury: set(),
        }
        for user, autorises in attendus.items():
            self.client.force_login(user)
            for type_, doc in docs.items():
                with self.subTest(user=user.username, type=type_):
                    code = self.client.get(reverse('documents:voir', args=[doc.pk])).status_code
                    self.assertEqual(code, 200 if type_ in autorises else 403)

    def test_student_finds_documents_on_mon_pfe_and_jury_in_the_file(self):
        s = self.soutenir()
        pv = generer(self.projet, T.PV, self.admin)[0]
        self.client.force_login(self.etudiant)
        self.assertContains(self.client.get(reverse('pfe:mon_pfe')), reverse('documents:voir', args=[pv.pk]))
        self.client.force_login(self.jury1)
        self.assertContains(self.client.get(reverse('soutenances:dossier', args=[s.pk])),
                            reverse('documents:voir', args=[pv.pk]))


class AgreementApprovalTests(DocumentBaseTestCase):
    """Item 18: the company supervisor approves the generated agreement."""

    def setUp(self):
        self.convention = generer(self.projet, T.CONVENTION, self.admin)[0]

    def url(self, nom):
        return reverse(f'documents:{nom}', args=[self.convention.pk])

    def test_new_agreement_waits_for_the_company(self):
        self.assertEqual(self.convention.validation, Document.Validation.A_VALIDER)
        self.client.force_login(self.pro)
        response = self.client.get(self.url('voir'))
        self.assertTrue(response.context['peut_valider'])
        self.assertContains(response, 'Valider la convention')

    def test_company_approves_and_people_are_notified(self):
        self.client.force_login(self.pro)
        response = self.client.post(self.url('valider_convention'), follow=True)
        self.assertContains(response, 'officialisé')
        self.convention.refresh_from_db()
        self.assertEqual(self.convention.validation, Document.Validation.VALIDEE)
        self.assertEqual(self.convention.valide_par, self.pro)
        self.assertIsNotNone(self.convention.valide_le)
        for user in (self.admin, self.etudiant, self.acad):
            with self.subTest(user=user.username):
                self.assertTrue(Notification.objects.filter(user=user, message__contains='a validé').exists())
        self.assertContains(response, 'Validée en ligne le')

    def test_approved_agreement_is_locked(self):
        self.client.force_login(self.pro)
        self.client.post(self.url('valider_convention'))
        with self.assertRaises(GenerationImpossible):
            generer(self.projet, T.CONVENTION, self.admin)
        self.client.force_login(self.admin)
        liste = self.client.get(reverse('documents:liste'))
        self.assertNotContains(liste, reverse('documents:generer', args=[self.projet.pk, 'CONVENTION']))
        self.assertContains(liste, "Validée par l")

    def test_approving_twice_does_nothing_more(self):
        self.client.force_login(self.pro)
        self.client.post(self.url('valider_convention'))
        response = self.client.post(self.url('valider_convention'), follow=True)
        self.assertContains(response, "plus) en attente")
        self.assertEqual(Notification.objects.filter(user=self.admin, message__contains='a validé').count(), 1)

    def test_company_requests_changes_then_admin_regenerates(self):
        self.client.force_login(self.pro)
        self.client.post(self.url('modification_convention'), {'commentaire': 'La durée est de 4 mois.'})
        self.convention.refresh_from_db()
        self.assertEqual(self.convention.validation, Document.Validation.A_MODIFIER)
        self.assertEqual(self.convention.commentaire_entreprise, 'La durée est de 4 mois.')
        self.assertTrue(Notification.objects.filter(user=self.admin, message__contains='4 mois').exists())

        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('documents:liste')), 'La durée est de 4 mois.')
        doc, _ = generer(self.projet, T.CONVENTION, self.admin)
        self.assertEqual((doc.version, doc.validation), (2, Document.Validation.A_VALIDER))

    def test_change_request_needs_a_comment(self):
        self.client.force_login(self.pro)
        response = self.client.post(self.url('modification_convention'), {'commentaire': '  '}, follow=True)
        self.assertContains(response, 'Indiquez les modifications')
        self.convention.refresh_from_db()
        self.assertEqual(self.convention.validation, Document.Validation.A_VALIDER)

    def test_only_the_offers_company_supervisor_can_decide(self):
        self.client.force_login(self.autre_pro)
        self.assertEqual(self.client.post(self.url('valider_convention')).status_code, 404)
        for user in (self.admin, self.acad, self.etudiant):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.post(self.url('valider_convention')).status_code, 403)
                self.assertFalse(self.client.get(self.url('voir')).context['peut_valider'])
        self.convention.refresh_from_db()
        self.assertEqual(self.convention.validation, Document.Validation.A_VALIDER)

    def test_decisions_require_post(self):
        self.client.force_login(self.pro)
        self.assertEqual(self.client.get(self.url('valider_convention')).status_code, 405)

    def test_company_lists_its_agreements_waiting_first(self):
        autre_projet = ProjetPFE.objects.create(
            etudiant=User.objects.create_user(username='etu9', password='x', role=User.Role.ETUDIANT),
            offre=self.offre, sujet='Deuxième stage')
        deuxieme = generer(autre_projet, T.CONVENTION, self.admin)[0]
        Document.objects.filter(pk=self.convention.pk).update(validation=Document.Validation.VALIDEE)
        self.client.force_login(self.pro)
        response = self.client.get(reverse('documents:mes_conventions'))
        self.assertEqual(list(response.context['conventions']), [deuxieme, self.convention])
        self.assertContains(response, 'Vérifier et valider')
        dashboard = self.client.get(reverse('accounts:dashboard_encadrant_pro'))
        self.assertContains(dashboard, '1</strong> convention')

    def test_other_documents_have_no_approval(self):
        self.soutenir()
        self.assertEqual(generer(self.projet, T.PV, self.admin)[0].validation, '')
