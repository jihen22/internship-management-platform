from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Domaine, Entreprise, ProfilEncadrantPro, User
from notifications.models import Notification

from .models import Offre


class OffreValidationTests(TestCase):
    """Item 4: an academic supervisor validates the offers of their own field."""

    @classmethod
    def setUpTestData(cls):
        cls.pro = User.objects.create_user(
            username='pro', password='demo1234', role=User.Role.ENCADRANT_PRO)
        cls.acad_gl = User.objects.create_user(
            username='acad_gl', password='demo1234', role=User.Role.ENCADRANT_ACAD,
            domaine=Domaine.GENIE_LOGICIEL)
        cls.acad_data = User.objects.create_user(
            username='acad_data', password='demo1234', role=User.Role.ENCADRANT_ACAD,
            domaine=Domaine.DATA_IA)
        cls.acad_sans_domaine = User.objects.create_user(
            username='acad_vide', password='demo1234', role=User.Role.ENCADRANT_ACAD)
        cls.admin = User.objects.create_user(
            username='admin', password='demo1234', role=User.Role.ADMIN)

    def _offre(self, titre, domaine, status=Offre.Status.EN_VALIDATION):
        return Offre.objects.create(
            encadrant_pro=self.pro, titre=titre, description='x',
            domaine=domaine, status=status,
        )

    def test_queue_lists_only_own_field_and_offers_without_field(self):
        gl = self._offre('Offre GL', Domaine.GENIE_LOGICIEL)
        data = self._offre('Offre Data', Domaine.DATA_IA)
        sans = self._offre('Offre ancienne', '')
        self._offre('Brouillon GL', Domaine.GENIE_LOGICIEL, Offre.Status.BROUILLON)

        self.client.force_login(self.acad_gl)
        offres = list(self.client.get(reverse('offres:offres_a_valider')).context['offres'])
        self.assertCountEqual(offres, [gl, sans])

        self.client.force_login(self.acad_data)
        offres = list(self.client.get(reverse('offres:offres_a_valider')).context['offres'])
        self.assertCountEqual(offres, [data, sans])

    def test_supervisor_without_field_only_sees_offers_without_field(self):
        self._offre('Offre GL', Domaine.GENIE_LOGICIEL)
        sans = self._offre('Offre ancienne', '')
        self.client.force_login(self.acad_sans_domaine)
        response = self.client.get(reverse('offres:offres_a_valider'))
        self.assertEqual(list(response.context['offres']), [sans])
        self.assertContains(response, "domaine d'expertise n'est pas renseigné")

    def test_supervisor_validates_an_offer_of_their_field(self):
        offre = self._offre('Offre GL', Domaine.GENIE_LOGICIEL)
        self.client.force_login(self.acad_gl)
        response = self.client.post(reverse('offres:offre_valider', args=[offre.pk]))
        self.assertRedirects(response, reverse('offres:offres_a_valider'))
        offre.refresh_from_db()
        self.assertEqual(offre.status, Offre.Status.PUBLIEE)
        self.assertIsNotNone(offre.date_publication)
        self.assertTrue(Notification.objects.filter(user=self.pro, message__contains='validée').exists())

    def test_supervisor_refuses_with_a_reason(self):
        offre = self._offre('Offre GL', Domaine.GENIE_LOGICIEL)
        self.client.force_login(self.acad_gl)
        self.client.post(reverse('offres:offre_refuser', args=[offre.pk]), {'motif': 'Trop vague'})
        offre.refresh_from_db()
        self.assertEqual(offre.status, Offre.Status.REFUSEE)
        self.assertEqual(offre.motif_refus, 'Trop vague')
        notification = Notification.objects.get(user=self.pro)
        self.assertIn('Trop vague', notification.message)

    def test_supervisor_cannot_decide_on_another_field(self):
        offre = self._offre('Offre Data', Domaine.DATA_IA)
        self.client.force_login(self.acad_gl)
        self.assertEqual(
            self.client.post(reverse('offres:offre_valider', args=[offre.pk])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse('offres:offre_refuser', args=[offre.pk])).status_code, 404)
        offre.refresh_from_db()
        self.assertEqual(offre.status, Offre.Status.EN_VALIDATION)

    def test_offer_not_waiting_for_validation_cannot_be_validated(self):
        offre = self._offre('Brouillon', Domaine.GENIE_LOGICIEL, Offre.Status.BROUILLON)
        self.client.force_login(self.acad_gl)
        response = self.client.post(reverse('offres:offre_valider', args=[offre.pk]))
        self.assertEqual(response.status_code, 404)

    def test_admin_and_other_roles_cannot_validate(self):
        offre = self._offre('Offre GL', Domaine.GENIE_LOGICIEL)
        for user in (self.admin, self.pro):
            with self.subTest(role=user.role):
                self.client.force_login(user)
                response = self.client.post(reverse('offres:offre_valider', args=[offre.pk]))
                self.assertEqual(response.status_code, 403)
        offre.refresh_from_db()
        self.assertEqual(offre.status, Offre.Status.EN_VALIDATION)

    def test_validation_requires_post(self):
        offre = self._offre('Offre GL', Domaine.GENIE_LOGICIEL)
        self.client.force_login(self.acad_gl)
        response = self.client.get(reverse('offres:offre_valider', args=[offre.pk]))
        self.assertEqual(response.status_code, 405)


class OffreFormDomaineTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.pro = User.objects.create_user(
            username='pro', password='demo1234', role=User.Role.ENCADRANT_PRO)

    def test_field_is_required_when_creating_an_offer(self):
        self.client.force_login(self.pro)
        response = self.client.post(reverse('offres:offre_create'), {
            'titre': 'Stage', 'description': 'x', 'type': Offre.Type.STAGE, 'action': 'soumettre',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('domaine', response.context['form'].errors)
        self.assertFalse(Offre.objects.exists())


class OffreSearchTests(TestCase):
    """Item 5: students search, filter and open published offers only."""

    @classmethod
    def setUpTestData(cls):
        cls.etudiant = User.objects.create_user(
            username='etudiant', password='demo1234', role=User.Role.ETUDIANT)
        cls.pro = User.objects.create_user(
            username='pro', password='demo1234', role=User.Role.ENCADRANT_PRO)

        def offre(titre, type_=Offre.Type.STAGE, status=Offre.Status.PUBLIEE, **extra):
            return Offre.objects.create(
                encadrant_pro=cls.pro, titre=titre, description=extra.pop('description', 'x'),
                type=type_, status=status, **extra)

        cls.django = offre('Stage Django', competences='Python, Django')
        cls.ml = offre('PFE Machine Learning', Offre.Type.PFE, description='Modèles de prédiction en Python')
        cls.flutter = offre('PFE Flutter', Offre.Type.PFE, competences='Dart')
        cls.brouillon = offre('Brouillon Django', status=Offre.Status.BROUILLON)
        cls.en_validation = offre('Django en validation', status=Offre.Status.EN_VALIDATION)
        cls.refusee = offre('Django refusé', status=Offre.Status.REFUSEE)

    def setUp(self):
        self.client.force_login(self.etudiant)

    def _liste(self, **params):
        response = self.client.get(reverse('offres:offre_list'), params)
        self.assertEqual(response.status_code, 200)
        return set(response.context['offres'])

    def test_list_shows_only_published_offers(self):
        self.assertEqual(self._liste(), {self.django, self.ml, self.flutter})

    def test_search_matches_title_description_and_skills(self):
        self.assertEqual(self._liste(q='django'), {self.django})          # title + skills
        self.assertEqual(self._liste(q='prédiction'), {self.ml})         # description
        self.assertEqual(self._liste(q='dart'), {self.flutter})          # skills
        self.assertEqual(self._liste(q='python'), {self.django, self.ml})

    def test_type_filter_and_combination_with_search(self):
        self.assertEqual(self._liste(type=Offre.Type.PFE), {self.ml, self.flutter})
        self.assertEqual(self._liste(type=Offre.Type.PFE, q='python'), {self.ml})

    def test_unknown_type_is_ignored(self):
        self.assertEqual(self._liste(type='INCONNU'), {self.django, self.ml, self.flutter})

    def test_no_result_shows_the_empty_state(self):
        self.assertEqual(self._liste(q='cobol'), set())

    def test_results_are_paginated_and_keep_the_search(self):
        for i in range(10):
            Offre.objects.create(encadrant_pro=self.pro, titre=f'Stage Java {i}', description='x',
                                 status=Offre.Status.PUBLIEE)
        response = self.client.get(reverse('offres:offre_list'), {'q': 'java & spring'})
        self.assertEqual(len(response.context['offres']), 0)
        response = self.client.get(reverse('offres:offre_list'), {'q': 'java'})
        self.assertEqual(len(response.context['offres']), 9)
        self.assertTrue(response.context['is_paginated'])
        self.assertContains(response, '?page=2&q=java')
        page2 = self.client.get(reverse('offres:offre_list'), {'q': 'java', 'page': 2})
        self.assertEqual(len(page2.context['offres']), 1)

    def test_search_term_is_url_encoded_in_pagination_links(self):
        for i in range(10):
            Offre.objects.create(encadrant_pro=self.pro, titre=f'C++ & Qt {i}', description='x',
                                 status=Offre.Status.PUBLIEE)
        response = self.client.get(reverse('offres:offre_list'), {'q': 'C++ & Qt'})
        self.assertContains(response, 'q=C%2B%2B%20%26%20Qt')

    def test_student_opens_a_published_offer(self):
        response = self.client.get(reverse('offres:offre_detail', args=[self.django.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Stage Django')
        self.assertFalse(response.context['deja_postule'])
        self.assertContains(response, reverse('candidatures:postuler', args=[self.django.pk]))

    def test_unpublished_offers_cannot_be_opened_by_url(self):
        for offre in (self.brouillon, self.en_validation, self.refusee):
            with self.subTest(status=offre.status):
                response = self.client.get(reverse('offres:offre_detail', args=[offre.pk]))
                self.assertEqual(response.status_code, 404)

    def test_search_is_student_only(self):
        self.client.force_login(self.pro)
        self.assertEqual(self.client.get(reverse('offres:offre_list')).status_code, 403)


class OffreEntrepriseTests(TestCase):
    """Every offer details the company its supervisor works for."""

    @classmethod
    def setUpTestData(cls):
        cls.etudiant = User.objects.create_user(
            username='etudiant', password='demo1234', role=User.Role.ETUDIANT)
        cls.pro = User.objects.create_user(
            username='pro', password='demo1234', role=User.Role.ENCADRANT_PRO)
        cls.vermeg = Entreprise.objects.create(nom='Vermeg', ville='Tunis', secteur='Logiciel')
        ProfilEncadrantPro.objects.create(user=cls.pro, entreprise=cls.vermeg, poste='Lead dev')
        cls.offre = Offre.objects.create(
            encadrant_pro=cls.pro, entreprise=cls.vermeg, titre='Stage Django', description='x',
            status=Offre.Status.PUBLIEE)

    def setUp(self):
        self.client.force_login(self.etudiant)

    def test_offer_names_its_host_company(self):
        self.assertEqual(self.offre.entreprise.nom, 'Vermeg')
        self.assertEqual(self.offre.lieu_affiche, 'Tunis')

    def test_company_is_visible_on_detail_and_list(self):
        detail = self.client.get(reverse('offres:offre_detail', args=[self.offre.pk]))
        self.assertContains(detail, 'Vermeg')
        liste = self.client.get(reverse('offres:offre_list'))
        self.assertContains(liste, 'Vermeg')

    def test_search_matches_the_company_name(self):
        response = self.client.get(reverse('offres:offre_list'), {'q': 'vermeg'})
        self.assertEqual(set(response.context['offres']), {self.offre})

    def test_supervisor_without_profile_does_not_break_the_offer(self):
        sans_profil = User.objects.create_user(
            username='pro_sans_profil', password='demo1234', role=User.Role.ENCADRANT_PRO)
        offre = Offre.objects.create(
            encadrant_pro=sans_profil, titre='Offre sans entreprise', description='x',
            status=Offre.Status.PUBLIEE)
        self.assertIsNone(offre.entreprise)
        response = self.client.get(reverse('offres:offre_detail', args=[offre.pk]))
        self.assertContains(response, 'Entreprise non renseignée')


class OffreWizardTests(TestCase):
    """The 5-step offer wizard: host company (mine / existing / new) and the offer details."""

    @classmethod
    def setUpTestData(cls):
        cls.pro = User.objects.create_user(username='karim', password='demo1234', role=User.Role.ENCADRANT_PRO)
        cls.nova = Entreprise.objects.create(nom='NovaSoft', ville='Tunis')
        cls.vermeg = Entreprise.objects.create(nom='Vermeg', ville='Ariana')
        ProfilEncadrantPro.objects.create(user=cls.pro, entreprise=cls.nova, poste='Lead dev')
        cls.etudiant = User.objects.create_user(username='sami', password='demo1234', role=User.Role.ETUDIANT)

    def setUp(self):
        self.client.force_login(self.pro)

    def donnees(self, **extra):
        data = {
            'choix_entreprise': 'mienne', 'titre': 'Plateforme de suivi des livraisons', 'type': Offre.Type.PFE,
            'domaine': Domaine.GENIE_LOGICIEL, 'description': 'Contexte et objectifs.',
            'missions': "Analyser le besoin\n- Développer l'API\n\n• Tester",
            'competences': 'Python, Django', 'niveau_requis': '3e année cycle ingénieur',
            'duree': '6 mois', 'nombre_postes': 2, 'modalite': Offre.Modalite.HYBRIDE,
            'gratification': 600, 'action': 'soumettre',
        }
        data.update(extra)
        return data

    def creer(self, **extra):
        return self.client.post(reverse('offres:offre_create'), self.donnees(**extra))

    def test_wizard_page_shows_the_steps_and_the_companies(self):
        page = self.client.get(reverse('offres:offre_create'))
        for texte in ('Entreprise', 'Le poste', 'Le profil', 'Conditions', 'Vérification',
                      'NovaSoft', 'Aperçu étudiant', "Qualité de l'offre", 'js/offre_wizard.js'):
            self.assertContains(page, texte)
        self.assertEqual(page.context['form']['choix_entreprise'].value(), 'mienne')

    def test_offer_for_my_company(self):
        self.assertRedirects(self.creer(), reverse('offres:mes_offres'))
        offre = Offre.objects.get()
        self.assertEqual((offre.entreprise, offre.status, offre.nombre_postes, offre.gratification),
                         (self.nova, Offre.Status.EN_VALIDATION, 2, 600))
        self.assertEqual(offre.liste_missions, ['Analyser le besoin', "Développer l'API", 'Tester'])

    def test_offer_for_an_existing_company(self):
        self.creer(choix_entreprise='existante', entreprise_existante=self.vermeg.pk)
        self.assertEqual(Offre.objects.get().entreprise, self.vermeg)

    def test_existing_company_must_be_chosen(self):
        response = self.creer(choix_entreprise='existante')
        self.assertIn('entreprise_existante', response.context['form'].errors)
        self.assertFalse(Offre.objects.exists())

    def test_offer_for_a_new_company_creates_it(self):
        self.creer(choix_entreprise='nouvelle', **{'ent-nom': 'Instadeep', 'ent-ville': 'Tunis',
                                                   'ent-taille': 'GE', 'ent-secteur': 'IA'})
        entreprise = Entreprise.objects.get(nom='Instadeep')
        self.assertEqual((entreprise.cree_par, entreprise.taille, entreprise.secteur), (self.pro, 'GE', 'IA'))
        self.assertEqual(Offre.objects.get().entreprise, entreprise)

    def test_a_new_company_that_already_exists_is_reused(self):
        response = self.creer(choix_entreprise='nouvelle', **{'ent-nom': '  vermeg '})
        self.assertRedirects(response, reverse('offres:mes_offres'))
        self.assertEqual(Offre.objects.get().entreprise, self.vermeg)
        self.assertEqual(Entreprise.objects.count(), 2)

    def test_new_company_needs_a_name(self):
        response = self.creer(choix_entreprise='nouvelle')
        self.assertIn('choix_entreprise', response.context['form'].errors)
        self.assertFalse(Offre.objects.exists())

    def test_supervisor_without_company_joins_the_one_they_create(self):
        nouveau = User.objects.create_user(username='amel', password='demo1234', role=User.Role.ENCADRANT_PRO)
        ProfilEncadrantPro.objects.create(user=nouveau, poste='RH')
        self.client.force_login(nouveau)
        response = self.creer(choix_entreprise='mienne')
        self.assertIn('choix_entreprise', response.context['form'].errors)
        self.creer(choix_entreprise='nouvelle', **{'ent-nom': 'Sofrecom'})
        self.assertEqual(ProfilEncadrantPro.objects.get(user=nouveau).entreprise.nom, 'Sofrecom')

    def test_dates_are_checked(self):
        aujourd_hui = timezone.localdate()
        response = self.creer(date_debut=(aujourd_hui + timedelta(days=10)).isoformat(),
                              date_limite=(aujourd_hui + timedelta(days=20)).isoformat())
        self.assertIn('date_limite', response.context['form'].errors)
        response = self.creer(date_limite=(aujourd_hui - timedelta(days=1)).isoformat())
        self.assertIn('date_limite', response.context['form'].errors)
        self.assertFalse(Offre.objects.exists())

    def test_editing_an_offer_of_another_company_preselects_it(self):
        offre = Offre.objects.create(encadrant_pro=self.pro, entreprise=self.vermeg, titre='T', description='x',
                                     domaine=Domaine.DATA_IA)
        page = self.client.get(reverse('offres:offre_update', args=[offre.pk]))
        self.assertEqual(page.context['form']['choix_entreprise'].value(), 'existante')
        self.assertEqual(page.context['form']['entreprise_existante'].value(), self.vermeg.pk)

    def test_student_sees_the_details_and_cannot_apply_after_the_deadline(self):
        offre = Offre.objects.create(
            encadrant_pro=self.pro, entreprise=self.nova, titre='Stage data', description='x',
            missions='Nettoyer les données\nConstruire le tableau de bord', gratification=450,
            status=Offre.Status.PUBLIEE, date_limite=timezone.localdate() - timedelta(days=1))
        self.client.force_login(self.etudiant)
        page = self.client.get(reverse('offres:offre_detail', args=[offre.pk]))
        for texte in ('NovaSoft', 'Construire le tableau de bord', '450 DT / mois', 'Candidatures closes'):
            self.assertContains(page, texte)
        self.assertNotContains(page, reverse('candidatures:postuler', args=[offre.pk]))
        response = self.client.get(reverse('candidatures:postuler', args=[offre.pk]))
        self.assertRedirects(response, offre.get_absolute_url())


class OffreEtudiantTests(TestCase):
    """What students see: cover photo, skill match, filters, sort and similar offers."""

    @classmethod
    def setUpTestData(cls):
        from accounts.models import ProfilEtudiant
        cls.etudiant = User.objects.create_user(username='sami', password='demo1234', role=User.Role.ETUDIANT)
        ProfilEtudiant.objects.filter(user=cls.etudiant).update(competences='python, Django, Réseaux')
        cls.pro = User.objects.create_user(username='karim', password='demo1234', role=User.Role.ENCADRANT_PRO)
        cls.nova = Entreprise.objects.create(nom='NovaSoft', ville='Tunis')

        def offre(titre, domaine, competences, **extra):
            return Offre.objects.create(
                encadrant_pro=cls.pro, entreprise=cls.nova, titre=titre, description='x', domaine=domaine,
                competences=competences, status=Offre.Status.PUBLIEE,
                date_publication=extra.pop('publiee', timezone.now() - timedelta(days=30)), **extra)

        cls.django = offre('Plateforme Django', Domaine.GENIE_LOGICIEL, 'Python, Django, SQL')
        cls.java = offre('Microservices Java', Domaine.GENIE_LOGICIEL, 'Java, Spring',
                         publiee=timezone.now() - timedelta(days=2))
        cls.reseau = offre('Supervision', Domaine.RESEAUX, 'Linux, Zabbix')
        cls.close = offre('Ancienne offre GL', Domaine.GENIE_LOGICIEL, 'Python',
                          date_limite=timezone.localdate() - timedelta(days=1))

    def setUp(self):
        self.client.force_login(self.etudiant)

    def test_matching_ignores_case_and_accents(self):
        from .correspondance import correspondance
        resultat = correspondance(['Python', 'Django', 'SQL'], ['python', 'DJANGO', 'reseaux'])
        self.assertEqual((resultat['communes'], resultat['manquantes'], resultat['score']),
                         (['Python', 'Django'], ['SQL'], 67))
        self.assertEqual(correspondance(['Réseaux'], ['reseaux'])['score'], 100)
        self.assertIsNone(correspondance([], ['python'])['score'])
        self.assertIsNone(correspondance(['Python'], [])['score'])

    def test_each_field_has_its_cover_photo(self):
        from django.contrib.staticfiles import finders
        for domaine in list(Domaine.values) + ['']:
            with self.subTest(domaine=domaine):
                chemin = Offre(domaine=domaine).image_couverture
                self.assertIsNotNone(finders.find(chemin), chemin)

    def test_list_shows_the_match_and_the_new_badge(self):
        page = self.client.get(reverse('offres:offre_list'))
        offres = {o.titre: o for o in page.context['offres']}
        self.assertEqual(offres['Plateforme Django'].match['score'], 67)
        self.assertEqual(offres['Microservices Java'].match['score'], 0)
        self.assertContains(page, '67 %')
        self.assertContains(page, 'Nouveau')
        self.assertContains(page, 'img/offres/genie_logiciel.jpg')

    def test_sort_by_best_match_and_filter_by_field(self):
        page = self.client.get(reverse('offres:offre_list'), {'tri': 'correspondance'})
        self.assertEqual(page.context['offres'][0].titre, 'Ancienne offre GL')     # 100 %
        page = self.client.get(reverse('offres:offre_list'), {'domaine': Domaine.RESEAUX})
        self.assertEqual([o.titre for o in page.context['offres']], ['Supervision'])

    def test_student_without_skills_is_invited_to_add_them(self):
        autre = User.objects.create_user(username='ines', password='demo1234', role=User.Role.ETUDIANT)
        self.client.force_login(autre)
        page = self.client.get(reverse('offres:offre_detail', args=[self.django.pk]))
        self.assertIsNone(page.context['offre'].match['score'])
        self.assertContains(page, 'Compléter mon profil')

    def test_offer_page_shows_the_match_and_similar_offers(self):
        page = self.client.get(reverse('offres:offre_detail', args=[self.django.pk]))
        self.assertContains(page, 'Votre correspondance')
        self.assertContains(page, '67 % de correspondance')
        self.assertContains(page, 'img/offres/genie_logiciel.jpg')
        # Same field, still open, not the offer itself.
        self.assertEqual([o.titre for o in page.context['similaires']], ['Microservices Java'])

    def test_deadline_countdown(self):
        Offre.objects.filter(pk=self.django.pk).update(date_limite=timezone.localdate() + timedelta(days=5))
        page = self.client.get(reverse('offres:offre_detail', args=[self.django.pk]))
        self.assertContains(page, 'Plus que 5 jours')
        self.assertEqual(page.context['offre'].urgence, 'danger')
