"""Log of critical actions (backlog item 23)."""

from django.contrib.admin.sites import site
from django.test import RequestFactory, TestCase
from django.urls import reverse

from accounts.models import Domaine, Entreprise, ProfilEncadrantPro, User
from candidatures.models import Candidature
from offres.models import Offre
from pfe.models import ProjetPFE
from pfe.workflow import appliquer

from .models import Action, EntreeJournal

MDP = 'demo1234'


class JournalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        def user(username, role, **extra):
            return User.objects.create_user(username=username, password=MDP, role=role, **extra)

        cls.admin = user('nadia', User.Role.ADMIN, first_name='Nadia')
        cls.acad = user('leila', User.Role.ENCADRANT_ACAD, domaine=Domaine.DATA_IA)
        cls.pro = user('karim', User.Role.ENCADRANT_PRO)
        cls.etudiant = user('sami', User.Role.ETUDIANT)
        entreprise = Entreprise.objects.create(nom='NovaSoft')
        ProfilEncadrantPro.objects.create(user=cls.pro, entreprise=entreprise, poste='CTO')
        cls.offre = Offre.objects.create(encadrant_pro=cls.pro, entreprise=entreprise, titre='PFE IA',
                                         description='x', domaine=Domaine.DATA_IA, type=Offre.Type.PFE,
                                         status=Offre.Status.EN_VALIDATION)

    def derniere(self, action):
        return EntreeJournal.objects.filter(action=action).first()

    # -- security ----------------------------------------------------------
    def test_login_is_logged_with_the_ip_address(self):
        self.client.post(reverse('accounts:login'), {'username': 'sami', 'password': MDP}, REMOTE_ADDR='10.0.0.7')
        entree = self.derniere(Action.CONNEXION)
        self.assertEqual((entree.acteur, entree.acteur_role, entree.adresse_ip),
                         (self.etudiant, User.Role.ETUDIANT, '10.0.0.7'))

    def test_failed_login_is_logged_without_the_password(self):
        self.client.post(reverse('accounts:login'), {'username': 'sami', 'password': 'mauvais-secret'})
        entree = self.derniere(Action.CONNEXION_ECHOUEE)
        self.assertIsNone(entree.acteur)
        self.assertIn('sami', entree.description)
        self.assertNotIn('mauvais-secret', str(entree.details) + entree.description)

    def test_role_and_admin_rights_changes_are_logged(self):
        self.etudiant.first_name = 'Sami'
        self.etudiant.save()
        self.assertFalse(EntreeJournal.objects.filter(action=Action.COMPTE_MODIFIE).exists())
        self.etudiant.is_staff = True
        self.etudiant.save()
        entree = self.derniere(Action.COMPTE_MODIFIE)
        self.assertIn('is_staff', entree.description)
        self.assertEqual(entree.details, {'is_staff': 'False → True'})

    def test_password_change_is_logged(self):
        self.client.force_login(self.etudiant)
        self.client.post(reverse('accounts:preferences'), {
            'section': 'securite', 'old_password': MDP,
            'new_password1': 'Nouveau-Mdp-2026', 'new_password2': 'Nouveau-Mdp-2026'})
        self.assertEqual(self.derniere(Action.MOT_DE_PASSE).acteur, self.etudiant)

    # -- business actions ---------------------------------------------------
    def test_offer_approval_and_application_decision_are_logged(self):
        self.client.force_login(self.acad)
        self.client.post(reverse('offres:offre_valider', args=[self.offre.pk]))
        entree = self.derniere(Action.OFFRE_VALIDEE)
        self.assertEqual((entree.acteur, entree.objet_id), (self.acad, self.offre.pk))

        candidature = Candidature.objects.create(etudiant=self.etudiant, offre=self.offre, cv='cv.pdf',
                                                 lettre_motivation='x')
        self.client.force_login(self.pro)
        self.client.post(reverse('candidatures:accepter', args=[candidature.pk]))
        self.assertEqual(self.derniere(Action.CANDIDATURE_ACCEPTEE).acteur, self.pro)

    def test_every_project_status_change_is_logged(self):
        projet = ProjetPFE.objects.create(etudiant=self.etudiant, sujet='Plateforme', domaine=Domaine.DATA_IA)
        appliquer(projet, 'affecter', auteur=self.acad, encadrant_acad=self.acad)
        entree = self.derniere(Action.STATUT_PROJET)
        self.assertEqual(entree.acteur, self.acad)
        self.assertIn('En attente', entree.description)
        self.assertIn('En cours', entree.description)

    # -- the page -----------------------------------------------------------
    def test_admin_reads_filters_and_exports_the_log(self):
        self.client.post(reverse('accounts:login'), {'username': 'sami', 'password': 'faux'})
        self.client.force_login(self.admin)
        self.etudiant.role = User.Role.ADMIN
        self.etudiant.save()
        page = self.client.get(reverse('journal:journal'))
        self.assertContains(page, 'Journal des actions')
        self.assertEqual(page.context['chiffres']['echecs_24h'], 1)

        securite = self.client.get(reverse('journal:journal'), {'categorie': 'securite'})
        actions = {e.action for e in securite.context['page'].object_list}
        self.assertTrue({Action.CONNEXION_ECHOUEE, Action.COMPTE_MODIFIE} <= actions)
        self.assertTrue(actions <= {Action.CONNEXION, Action.CONNEXION_ECHOUEE, Action.COMPTE_MODIFIE})
        cherche = self.client.get(reverse('journal:journal'), {'q': 'sami', 'action': Action.COMPTE_MODIFIE})
        self.assertEqual(len(cherche.context['page'].object_list), 1)

        export = self.client.get(reverse('journal:journal'), {'categorie': 'securite', 'format': 'csv'})
        self.assertEqual(export['Content-Type'], 'text/csv; charset=utf-8')
        contenu = export.content.decode('utf-8-sig')
        self.assertIn('Connexion échouée', contenu)
        self.assertEqual(len(contenu.strip().splitlines()), 1 + securite.context['page'].paginator.count)

    def test_log_page_is_for_the_admin_only(self):
        for user in (self.etudiant, self.acad, self.pro):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(reverse('journal:journal')).status_code, 403)

    def test_log_cannot_be_edited_or_deleted_in_the_django_admin(self):
        modele_admin = site._registry[EntreeJournal]
        requete = RequestFactory().get('/')
        requete.user = User.objects.create_superuser('root', 'root@example.com', MDP)
        self.assertFalse(modele_admin.has_add_permission(requete))
        self.assertFalse(modele_admin.has_change_permission(requete))
        self.assertFalse(modele_admin.has_delete_permission(requete))
