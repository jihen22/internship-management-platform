"""Create idempotent demo data for the student experience.

Usage:
    python manage.py seed_demo

Creates/updates:
    * 6 offers (various statuses) owned by the ``encadrant_pro`` demo account;
    * a filled student profile for the ``etudiant`` demo account;
    * 3 applications in different statuses;
    * 3 notifications for the student.

Safe to run multiple times: existing rows are reused/updated.
"""

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.urls import reverse
from django.utils import timezone

from datetime import timedelta

from accounts.models import Domaine, Entreprise, ProfilEncadrantPro, ProfilEtudiant, User
from candidatures.models import Candidature
from notifications.models import Notification
from offres.models import Offre

# (titre, type, status, competences, duree, domaine)
OFFRES = [
    ('Stage Développement Web Django', Offre.Type.STAGE, Offre.Status.PUBLIEE,
     'Python, Django, HTML/CSS', '3 mois', Domaine.GENIE_LOGICIEL),
    ('PFE Machine Learning appliqué', Offre.Type.PFE, Offre.Status.PUBLIEE,
     'Python, scikit-learn, pandas', '6 mois', Domaine.DATA_IA),
    ('PFE Application mobile Flutter', Offre.Type.PFE, Offre.Status.PUBLIEE,
     'Dart, Flutter, REST', '6 mois', Domaine.GENIE_LOGICIEL),
    ('Stage Data Analyst', Offre.Type.STAGE, Offre.Status.EN_VALIDATION,
     'SQL, Power BI, Excel', '4 mois', Domaine.DATA_IA),
    ('PFE Sécurité des systèmes', Offre.Type.PFE, Offre.Status.BROUILLON,
     'Linux, Réseaux, Pentest', '6 mois', Domaine.CYBERSECURITE),
    ('Stage DevOps / Cloud', Offre.Type.STAGE, Offre.Status.REFUSEE,
     'Docker, CI/CD, AWS', '3 mois', Domaine.RESEAUX),
]

# The demo company of the ``encadrant_pro`` account (fictional).
DEMO_COMPANY = {
    'nom': 'NovaSoft Solutions',
    'secteur': 'Édition de logiciels',
    'taille': Entreprise.Taille.PME,
    'ville': 'Tunis',
    'adresse': 'Les Berges du Lac',
    'description': "Éditeur de solutions web et mobiles pour les entreprises et les établissements "
                   "d'enseignement (entreprise fictive des données de démonstration).",
}

# Details shown by the offer wizard, per offer type.
DETAILS_OFFRE = {
    Offre.Type.PFE: {
        'missions': "Analyser le besoin avec l'équipe produit\nConcevoir l'architecture et le modèle de données\n"
                    "Développer et tester les fonctionnalités\nRédiger le rapport et préparer la soutenance",
        'profil_recherche': 'Autonome, rigoureux(se) et curieux(se), à l\'aise pour présenter son travail.',
        'niveau_requis': '3e année cycle ingénieur',
        'gratification': 500,
        'modalite': Offre.Modalite.HYBRIDE,
    },
    Offre.Type.STAGE: {
        'missions': "Découvrir le projet et l'équipe\nRéaliser une fonctionnalité encadrée\nPrésenter le travail en fin de stage",
        'profil_recherche': 'Motivé(e) et à l\'aise en équipe.',
        'niveau_requis': '2e année cycle ingénieur',
        'gratification': None,
        'modalite': Offre.Modalite.PRESENTIEL,
    },
}


def entreprise_demo(encadrant):
    """The demo company, created once, and the demo supervisor's link to it."""
    entreprise = Entreprise.trouver(DEMO_COMPANY['nom'])
    if entreprise is None:
        entreprise = Entreprise.objects.create(cree_par=encadrant, **DEMO_COMPANY)
    profil, _ = ProfilEncadrantPro.objects.get_or_create(user=encadrant, defaults={'poste': 'Lead Developer'})
    if profil.entreprise_id is None or not profil.poste:
        profil.entreprise = profil.entreprise or entreprise
        profil.poste = profil.poste or 'Lead Developer'
        profil.save()
    return entreprise


CANDIDATURE_MOTIF = (
    'Bonjour,\n\nJe suis vivement intéressé(e) par cette offre et je pense que mes '
    'compétences correspondent à vos attentes. Je reste à votre disposition pour un entretien.\n\nCordialement.'
)


# Fictitious CV of the demo student (no real person): read by the AI (items 25-26).
CV_DEMO = """Sami — Élève ingénieur, 3e année cycle ingénieur, génie logiciel (Tek-Up)

Compétences
- Langages : Python, JavaScript, SQL (PostgreSQL, SQLite)
- Web : Django, Django REST framework, React, HTML/CSS, Bootstrap
- Outils : Git, GitHub, Docker, Linux, Jira (Scrum)
- Data : pandas, notions de machine learning avec scikit-learn

Projets
- Application web de gestion de stocks (Django, PostgreSQL, Docker) : API REST, tableau de bord.
- Tableau de bord de ventes avec pandas et visualisation des données.
- Application mobile de covoiturage (React Native), méthode agile Scrum.

Langues : français, anglais (TOEIC 850), arabe.
"""


def indexer_pour_ia(sortie):
    """Compute skills and vectors of the demo data now, so AI scores show at once."""
    try:
        from ia.indexation import indexer_tout
        from ia.risque import entrainer
        from ia.anomalies import detecter
        n = indexer_tout()
        entrainer()
        alertes = detecter()['nouvelles_alertes']
        sortie.write(f"  [ia] indexé : {n['offres']} offres, {n['candidatures']} candidatures, "
                     f"{n['etudiants']} étudiants, {alertes} candidature(s) à vérifier")
    except Exception as exc:  # the demo data never depends on the AI
        sortie.write(f'  [ia] indexation ignorée : {exc}')


class Command(BaseCommand):
    help = 'Crée des données de démonstration (offres, candidatures, profil, notifications).'

    def handle(self, *args, **options):
        # Seeding: AI work is only queued, then done once at the end (no background thread).
        settings.PFE_IA_MODE = 'worker'
        # Reuse the existing demo accounts without modifying that command.
        call_command('create_demo_users')

        encadrant = User.objects.get(username='encadrant_pro')
        etudiant = User.objects.get(username='etudiant')

        offres = self._seed_offres(encadrant)
        self._seed_profil(etudiant)
        self._seed_candidatures(etudiant, offres)
        self._seed_notifications(etudiant)
        indexer_pour_ia(self.stdout)

        self.stdout.write(self.style.SUCCESS('\nDonnées de démonstration prêtes.'))

    # -- Offers -------------------------------------------------------------
    def _seed_offres(self, encadrant):
        entreprise = entreprise_demo(encadrant)
        offres = []
        for titre, type_, status, competences, duree, domaine in OFFRES:
            offre, _ = Offre.objects.update_or_create(
                encadrant_pro=encadrant,
                titre=titre,
                defaults={
                    'description': f'Offre de démonstration : {titre}.',
                    'competences': competences,
                    'duree': duree,
                    'type': type_,
                    'domaine': domaine,
                    'entreprise': entreprise,
                    'lieu': 'Tunis, Les Berges du Lac',
                    'date_limite': timezone.localdate() + timedelta(days=30),
                    **DETAILS_OFFRE[type_],
                    'status': status,
                    'date_publication': timezone.now() if status == Offre.Status.PUBLIEE else None,
                },
            )
            offres.append(offre)
            self.stdout.write(f'  [offre] {titre} ({offre.get_status_display()})')
        return offres

    # -- Student profile ----------------------------------------------------
    def _seed_profil(self, etudiant):
        profil, _ = ProfilEtudiant.objects.get_or_create(user=etudiant)
        profil.filiere = 'Génie logiciel'
        profil.niveau = '3e année cycle ingénieur'
        profil.competences = 'Python, Django, SQL, Git, Docker'
        profil.telephone = '+216 20 123 456'
        profil.bio = (
            'Étudiant en génie logiciel passionné par le développement web et les '
            'applications mobiles. À la recherche d\'un PFE stimulant.'
        )
        if not profil.cv_base or profil.cv_base.name.endswith('cv_demo.txt'):
            profil.cv_base.save('cv_demo_sami.txt', ContentFile(CV_DEMO.encode('utf-8')), save=False)
        profil.save()
        self.stdout.write(f'  [profil] complétude : {profil.completion}%')

    # -- Applications -------------------------------------------------------
    def _seed_candidatures(self, etudiant, offres):
        publiees = [o for o in offres if o.status == Offre.Status.PUBLIEE]
        statuts = [
            Candidature.Status.EN_ATTENTE,
            Candidature.Status.ACCEPTEE,
            Candidature.Status.REFUSEE,
        ]
        # The demo CV file the applications point to (fictitious content, read by the AI).
        if not default_storage.exists('cvs/demo_cv.txt'):
            default_storage.save('cvs/demo_cv.txt', ContentFile(CV_DEMO.encode('utf-8')))
        for offre, status in zip(publiees, statuts):
            candidature, _ = Candidature.objects.get_or_create(
                etudiant=etudiant,
                offre=offre,
                defaults={'cv': 'cvs/demo_cv.txt', 'lettre_motivation': CANDIDATURE_MOTIF},
            )
            if candidature.status != status:
                candidature.status = status
                candidature.save(update_fields=['status'])
            self.stdout.write(f'  [candidature] {offre.titre} ({candidature.get_status_display()})')

    # -- Notifications ------------------------------------------------------
    def _seed_notifications(self, etudiant):
        messages = [
            (
                'Votre candidature à « PFE Machine Learning appliqué » a été acceptée.',
                reverse('candidatures:mes_candidatures'),
            ),
            (
                'Votre candidature à « Stage DevOps / Cloud » a été refusée.',
                reverse('candidatures:mes_candidatures'),
            ),
            (
                'Bienvenue ! Complétez votre profil étudiant pour augmenter vos chances.',
                reverse('accounts:profil_etudiant'),
            ),
        ]
        for message, link in messages:
            Notification.objects.get_or_create(user=etudiant, message=message, defaults={'link': link})
            self.stdout.write(f'  [notification] {message[:50]}…')
