"""Tests for the admin analytics page (backlog item 35)."""

from datetime import datetime, time, timedelta
from unittest import mock

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from candidatures.models import Candidature
from offres.models import Offre
from pfe.models import ProjetPFE
from soutenances import fabriques
from soutenances.models import NoteSoutenance

from . import analytique
from .models import Domaine, User

S = ProjetPFE.Status


class PilotageTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        def user(username, role, **extra):
            return User.objects.create_user(username=username, password='demo1234', role=role, **extra)

        cls.admin = user('admin', User.Role.ADMIN)
        cls.pro = user('pro', User.Role.ENCADRANT_PRO)
        cls.acad = user('acad', User.Role.ENCADRANT_ACAD, domaine=Domaine.DATA_IA, capacite_encadrement=2)
        cls.jury = user('jury', User.Role.JURY)
        cls.etudiants = [user(f'etu{i}', User.Role.ETUDIANT) for i in range(4)]

        cls.offre = Offre.objects.create(encadrant_pro=cls.pro, titre='PFE IA', description='x',
                                         domaine=Domaine.DATA_IA, status=Offre.Status.PUBLIEE)
        Offre.objects.create(encadrant_pro=cls.pro, titre='Brouillon', description='x',
                             domaine=Domaine.GENIE_LOGICIEL, status=Offre.Status.BROUILLON)
        en_attente = Offre.objects.create(encadrant_pro=cls.pro, titre='À valider', description='x',
                                          status=Offre.Status.EN_VALIDATION)
        Offre.objects.filter(pk=en_attente.pk).update(date_creation=timezone.now() - timedelta(days=5))

        for etudiant, statut in zip(cls.etudiants[:3], (Candidature.Status.ACCEPTEE,
                                                         Candidature.Status.REFUSEE,
                                                         Candidature.Status.EN_ATTENTE)):
            Candidature.objects.create(etudiant=etudiant, offre=cls.offre, cv='cv.pdf',
                                       lettre_motivation='x', status=statut)

        def projet(i, statut, encadrant=None, domaine=Domaine.DATA_IA):
            p = ProjetPFE.objects.create(etudiant=cls.etudiants[i], encadrant_acad=encadrant,
                                         sujet=f'Sujet {i}', domaine=domaine)
            ProjetPFE.objects.filter(pk=p.pk).update(status=statut)
            return p

        projet(0, S.EN_COURS, cls.acad)
        soutenu = projet(1, S.SOUTENU, cls.acad)
        projet(2, S.EN_ATTENTE, domaine='')
        s = fabriques.soutenance(soutenu, jours=-10, jury=[cls.jury])
        NoteSoutenance.objects.create(soutenance=s, jury_member=cls.jury, note=15)


class FiguresTests(PilotageTestCase):
    def test_key_figures(self):
        kpi = analytique.indicateurs_cles()
        self.assertEqual(kpi['offres_publiees'], 1)
        self.assertEqual(kpi['candidatures'], 3)
        self.assertEqual(kpi['candidatures_30j'], 3)
        self.assertEqual(kpi['taux_acceptation'], 50)       # 1 accepted out of 2 decided
        self.assertEqual(kpi['projets_actifs'], 1)          # the defended one is not active
        self.assertEqual(kpi['projets_en_attente'], 1)
        self.assertEqual(kpi['soutenances_a_venir'], 0)
        self.assertEqual(kpi['moyenne_generale'], 15.0)
        self.assertEqual(kpi['attente_validation_jours'], 5)

    def test_figures_on_an_empty_platform(self):
        Candidature.objects.all().delete()
        Offre.objects.filter(status=Offre.Status.EN_VALIDATION).delete()
        NoteSoutenance.objects.all().delete()
        kpi = analytique.indicateurs_cles()
        self.assertIsNone(kpi['taux_acceptation'])
        self.assertIsNone(kpi['moyenne_generale'])
        self.assertIsNone(kpi['attente_validation_jours'])

    def test_applications_per_month_include_empty_months(self):
        lignes = analytique.candidatures_par_mois(6)
        self.assertEqual(len(lignes), 6)
        self.assertEqual([l['valeur'] for l in lignes], [0, 0, 0, 0, 0, 3])
        self.assertEqual(lignes[-1]['pourcentage'], 100)

    def test_each_month_is_split_by_status(self):
        dernier = analytique.candidatures_par_mois(3)[-1]
        self.assertEqual({d['code']: d['valeur'] for d in dernier['details']},
                         {'EN_ATTENTE': 1, 'ACCEPTEE': 1, 'REFUSEE': 1})
        self.assertEqual(dernier['code'], f"{timezone.localdate():%Y-%m}")

    def test_details_behind_the_charts_match_their_bars(self):
        details = analytique.details_interactifs()
        pipeline = {l['code']: l['valeur'] for l in analytique.pipeline_pfe()}
        for code, valeur in pipeline.items():
            with self.subTest(statut=code):
                self.assertEqual(sum(1 for p in details['projets'] if p['statut'] == code), valeur)
        par_domaine = {l['code']: l['valeur'] for l in analytique.projets_par_domaine()}
        self.assertEqual(sum(1 for p in details['projets'] if p['domaine'] == ''), par_domaine[''])
        self.assertEqual([(s['valeur'], s['tranche']) for s in details['soutenances']], [('15,00/20', '14')])
        self.assertIn('sans encadrant', {p['sous_titre'].split(' · ')[-1] for p in details['projets']})

    def test_old_applications_fall_in_their_month(self):
        ancienne = Candidature.objects.first()
        il_y_a_deux_mois = (timezone.localdate().replace(day=15) - timedelta(days=60))
        Candidature.objects.filter(pk=ancienne.pk).update(
            date_candidature=timezone.make_aware(datetime.combine(il_y_a_deux_mois, time(12))))
        valeurs = [l['valeur'] for l in analytique.candidatures_par_mois(3)]
        self.assertEqual(valeurs, [1, 0, 2])

    def test_pipeline_lists_every_stage_in_order(self):
        lignes = analytique.pipeline_pfe()
        self.assertEqual([l['code'] for l in lignes], [s.value for s in S])
        self.assertEqual({l['code']: l['valeur'] for l in lignes},
                         {'EN_ATTENTE': 1, 'EN_COURS': 1, 'TERMINE': 0, 'PLANIFIE': 0, 'SOUTENU': 1})

    def test_projects_by_field_add_a_row_for_projects_without_field(self):
        lignes = {l['libelle']: l['valeur'] for l in analytique.projets_par_domaine()}
        self.assertEqual(lignes['Data science et IA'], 2)
        self.assertEqual(lignes['Non précisé'], 1)
        self.assertNotIn('Non précisé', {l['libelle'] for l in analytique.offres_par_domaine()})

    def test_grade_distribution(self):
        lignes, moyennes = analytique.distribution_moyennes()
        self.assertEqual(moyennes, [15.0])
        self.assertEqual({l['libelle']: l['valeur'] for l in lignes}['14–16'], 1)
        self.assertEqual(sum(l['valeur'] for l in lignes), 1)

    def test_supervisor_workload(self):
        [ligne] = analytique.charge_encadrants()
        self.assertEqual((ligne['actifs'], ligne['capacite'], ligne['taux'], ligne['niveau']),
                         (1, 2, 50, 'success'))

    def test_predictive_indicators_come_from_the_ai(self):
        libelles = [i['libelle'] for i in analytique.indicateurs_predictifs()]
        self.assertIn('Risque de retard', libelles)
        self.assertIn('Candidatures à vérifier', libelles)

    def test_predictive_indicators_empty_if_the_ai_fails(self):
        with mock.patch('ia.pilotage.indicateurs', side_effect=RuntimeError('panne')):
            self.assertEqual(analytique.indicateurs_predictifs(), [])


class PageTests(PilotageTestCase):
    def setUp(self):
        self.client.force_login(self.admin)

    def test_admin_sees_the_page(self):
        response = self.client.get(reverse('accounts:pilotage'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['periode'], 6)
        for texte in ('Tableau analytique', 'Candidatures par mois', 'Projets PFE par étape',
                      'Charge des encadrants académiques', 'Voir les données', 'Indicateurs prédictifs',
                      'Risque de retard', 'Candidatures à vérifier'):
            self.assertContains(response, texte)
        # Interactive charts: clickable bars, their data and the script.
        self.assertContains(response, 'class="viz-barlist-row viz-cible"')
        self.assertContains(response, 'id="viz-details"')
        self.assertContains(response, 'id="viz-mois"')
        self.assertContains(response, 'js/pilotage.js')

    def test_period_filter(self):
        response = self.client.get(reverse('accounts:pilotage'), {'mois': 12})
        self.assertEqual(len(response.context['candidatures_mois']), 12)
        for invalide in ('7', 'abc'):
            with self.subTest(mois=invalide):
                response = self.client.get(reverse('accounts:pilotage'), {'mois': invalide})
                self.assertEqual(response.context['periode'], 6)

    def test_predictions_are_shown_when_the_ai_provides_them(self):
        faux = [{'libelle': 'Risque de retard', 'valeur': '2 projets', 'explication': 'Livrables en retard'}]
        with mock.patch.object(analytique, 'indicateurs_predictifs', return_value=faux):
            response = self.client.get(reverse('accounts:pilotage'))
        self.assertContains(response, 'Risque de retard : 2 projets')
        self.assertNotContains(response, 'Bientôt disponibles')

    def test_page_is_admin_only(self):
        for user in (self.pro, self.acad, self.jury, self.etudiants[0]):
            with self.subTest(role=user.role):
                self.client.force_login(user)
                self.assertEqual(self.client.get(reverse('accounts:pilotage')).status_code, 403)

    def test_admin_dashboard_and_menu_link_to_the_page(self):
        response = self.client.get(reverse('accounts:dashboard_admin'))
        self.assertContains(response, reverse('accounts:pilotage'))
