"""Final acceptance tests (backlog item 39).

1. Every page of every role opens for that role and is refused to the others.
2. The AI path end to end, through the real pages: a CV is uploaded, analysed
   in the background, scored, explained, ranked, recommended, checked for
   anomalies, and every result is traceable to its model version.

The checklist that maps each backlog item to its proof is docs/RECETTE.md.
"""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import Domaine, User
from candidatures.models import Candidature
from ia import file
from ia.models import AlerteAnomalie, ResultatIA, TacheIA
from ia.outils_tests import MediaTemporaireMixin, encadrant_pro, etudiant, offre, pdf_texte
from notifications.models import Notification

PAGES = {
    User.Role.ETUDIANT: ['accounts:dashboard_etudiant', 'accounts:profil_etudiant', 'accounts:preferences',
                         'offres:offre_list', 'candidatures:mes_candidatures', 'pfe:mon_pfe',
                         'soutenances:ma_soutenance', 'notifications:list'],
    User.Role.ENCADRANT_PRO: ['accounts:dashboard_encadrant_pro', 'offres:mes_offres', 'offres:offre_create',
                              'candidatures:candidatures_recues', 'pfe:mes_stagiaires', 'documents:mes_conventions'],
    User.Role.ENCADRANT_ACAD: ['accounts:dashboard_encadrant_acad', 'offres:offres_a_valider', 'pfe:mes_etudiants',
                               'pfe:ma_charge', 'pfe:livrables_a_valider', 'pfe:affectations',
                               'pfe:creer_projet_encadrant'],
    User.Role.ADMIN: ['accounts:dashboard_admin', 'accounts:pilotage', 'soutenances:planning',
                      'soutenances:planifier', 'soutenances:ressources', 'soutenances:conflits', 'documents:liste',
                      'journal:journal', 'ia:service', 'ia:resultats', 'ia:donnees', 'ia:versions', 'ia:qualite',
                      'ia:anomalies'],
    User.Role.JURY: ['accounts:dashboard_jury', 'soutenances:mes_soutenances', 'soutenances:saisir_notes'],
}
# Pages shared by several roles: not checked for refusal.
PARTAGEES = {'accounts:preferences', 'notifications:list'}

CV_SAMI = ['Sami - eleve ingenieur genie logiciel', 'Competences : Python, Django, PostgreSQL, Docker, Git',
           'Projet : application web de gestion de stocks en Django avec API REST et Docker',
           'Tableau de bord, tests unitaires, methode Scrum'] * 3


class PagesParRoleTests(MediaTemporaireMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.utilisateurs = {role: User.objects.create_user(f'u_{role.lower()}', password='demo1234', role=role,
                                                           domaine=Domaine.GENIE_LOGICIEL)
                            for role in PAGES}

    def test_chaque_role_ouvre_ses_pages(self):
        for role, noms in PAGES.items():
            self.client.force_login(self.utilisateurs[role])
            for nom in noms:
                with self.subTest(role=role, page=nom):
                    self.assertEqual(self.client.get(reverse(nom)).status_code, 200)

    def test_les_autres_roles_sont_refuses(self):
        for role, noms in PAGES.items():
            for autre, user in self.utilisateurs.items():
                if autre == role:
                    continue
                self.client.force_login(user)
                for nom in set(noms) - PARTAGEES:
                    with self.subTest(page=nom, visiteur=autre):
                        self.assertIn(self.client.get(reverse(nom)).status_code, (302, 403))

    def test_visiteur_anonyme_redirige_vers_la_connexion(self):
        for noms in PAGES.values():
            for nom in noms:
                with self.subTest(page=nom):
                    rep = self.client.get(reverse(nom))
                    self.assertEqual(rep.status_code, 302)
                    self.assertIn(reverse('accounts:login'), rep['Location'])

    def test_pages_publiques(self):
        for nom in ('home', 'accounts:login', 'accounts:register', 'accounts:register_encadrant_pro', 'sante'):
            with self.subTest(page=nom):
                self.assertEqual(self.client.get(reverse(nom)).status_code, 200)


class ParcoursIATests(MediaTemporaireMixin, TestCase):
    """From a CV upload to every AI screen, through the real pages."""

    def setUp(self):
        self.pro = encadrant_pro('karim')
        self.admin = User.objects.create_user('nadia', password='x', role=User.Role.ADMIN)
        self.web = offre(self.pro, 'Application web de gestion de stocks', 'Python, Django, Docker, SQL',
                         'API REST Django, PostgreSQL et Docker.')
        self.data = offre(self.pro, 'Data analyst', 'Python, pandas, Power BI', 'Analyse de données.',
                          domaine=Domaine.DATA_IA)
        self.reseau = offre(self.pro, 'Technicien réseau', 'Cisco, VPN', 'Réseaux Cisco.', domaine=Domaine.RESEAUX)
        self.sami = etudiant('sami', 'Python', filiere='Génie logiciel')
        self.mehdi = etudiant('mehdi', 'Python')

    def postuler(self, user, o, pdf, lettre):
        self.client.force_login(user)
        rep = self.client.post(reverse('candidatures:postuler', args=[o.pk]), {
            'cv': SimpleUploadedFile('cv.pdf', pdf, content_type='application/pdf'),
            'lettre_motivation': lettre})
        self.assertEqual(rep.status_code, 302)
        return Candidature.objects.get(etudiant=user, offre=o)

    def traiter_file(self):
        for _ in range(5):
            if not file.executer_en_attente():
                break

    def test_parcours_ia_complet(self):
        lettre = 'Je souhaite rejoindre votre équipe pour développer cette application web en Django. ' * 2
        self.postuler(self.sami, self.data, pdf_texte(CV_SAMI), lettre)
        self.traiter_file()
        self.assertFalse(TacheIA.objects.filter(statut=TacheIA.Statut.ECHEC).exists())

        # Item 25: skills found in the CV, offered on the profile.
        self.client.force_login(self.sami)
        self.assertContains(self.client.get(reverse('accounts:profil_etudiant')), 'Compétences détectées dans votre CV')
        # Items 26-27: AI score with its justification and confidence.
        rep = self.client.get(reverse('offres:offre_detail', args=[self.web.pk]))
        self.assertEqual(rep.context['offre'].match['source'], 'ia')
        self.assertGreaterEqual(rep.context['offre'].match['couverture'], 75)
        self.assertContains(rep, 'Pourquoi ce score ?')
        # Item 29: the matching offer is recommended, not the network one.
        recos = self.client.get(reverse('accounts:dashboard_etudiant')).context['recommandations']
        self.assertEqual(recos[0], self.web)
        self.assertNotIn(self.reseau, recos)

        # Item 28: the company supervisor sees the applications ranked.
        self.postuler(self.sami, self.web, pdf_texte(CV_SAMI), lettre)
        self.postuler(self.mehdi, self.web, pdf_texte(['Comptabilite et gestion'] * 30), lettre + ' ')
        self.traiter_file()
        self.client.force_login(self.pro)
        classees = self.client.get(reverse('candidatures:candidatures_recues') + f'?offre={self.web.pk}')
        self.assertEqual(classees.context['candidatures'][0].etudiant, self.sami)

        # Item 32: same letter → alert for the admin, who is notified and decides.
        self.assertTrue(AlerteAnomalie.objects.exists())
        self.assertTrue(Notification.objects.filter(user=self.admin).exists())
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('ia:anomalies')), 'Lettre de motivation identique')

        # Items 27 and 33: every stored result has a justification, a confidence and a model version.
        resultats = ResultatIA.objects.all()
        self.assertTrue(resultats.exists())
        for r in resultats:
            self.assertTrue(r.justification and r.version_modele_id, r)

        # Items 9 and 34: anonymised data, checked before export.
        self.client.post(reverse('ia:qualite'))
        self.traiter_file()
        rep = self.client.get(reverse('ia:qualite'))
        self.assertContains(rep, 'Aucun e-mail ni téléphone')
        self.assertNotContains(self.client.get(reverse('ia:donnees')), 'sami')
