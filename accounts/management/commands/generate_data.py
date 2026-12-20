"""Génère un grand jeu de données réalistes (étudiants, encadrants, offres, PFE...).

Usage :
    python manage.py generate_data                       # valeurs par défaut
    python manage.py generate_data --students 100 --seed 7
    python manage.py generate_data --students 30 --acad 5 --pro 6 --jury 4

Crée (dans cet ordre) :
    1. des comptes : étudiants, encadrants académiques, encadrants pro, jury ;
    2. des offres (stage / PFE) avec des statuts variés ;
    3. des candidatures ;
    4. des projets PFE (issus des candidatures acceptées sur des offres PFE),
       avec livrables, qui passent par le vrai cycle de vie (pfe.workflow) :
       statut, encadrant du même domaine, soutenance et historique cohérents ;
    5. des soutenances (jours ouvrés, un créneau libre chacune) avec jury et notes.

Les comptes générés sont préfixés (etu001, acad001, pro001, jury001...).
Chaque compte reçoit un mot de passe ALÉATOIRE UNIQUE, écrit dans un fichier CSV
(``--credentials``, défaut : generated_credentials.csv). Seuls les comptes créés
lors du lancement y figurent : les mots de passe ne sont pas récupérables ensuite
(la base ne stocke que des hash). Avec ``--password X``, tous les comptes
partageront le même mot de passe X (déconseillé).

Idempotente : relancer la commande ne crée pas de doublons. Avec le même
``--seed``, les données générées sont toujours identiques.
"""

import csv
import random
import secrets
import string
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Domaine, Entreprise, ProfilEncadrantPro, ProfilEtudiant, User
from candidatures.models import Candidature
from offres.models import Offre
from pfe import workflow
from pfe.models import Livrable, ProjetPFE
from pfe.suggestion import raison_refus
from soutenances.models import Creneau, NoteSoutenance, Salle, Soutenance

# ---------------------------------------------------------------------------
# Banques de données (noms tunisiens, filières, entreprises, sujets...)
# ---------------------------------------------------------------------------
PRENOMS_M = ['Mohamed', 'Ahmed', 'Ali', 'Sami', 'Yassine', 'Mehdi', 'Karim', 'Walid',
             'Amine', 'Oussama', 'Hamza', 'Aymen', 'Skander', 'Rami', 'Firas', 'Anis',
             'Bilel', 'Houssem', 'Marwen', 'Seifeddine', 'Ridha', 'Nizar']
PRENOMS_F = ['Ines', 'Nour', 'Leila', 'Sarra', 'Rim', 'Amel', 'Yosra', 'Mariem',
             'Emna', 'Hiba', 'Wafa', 'Syrine', 'Khaoula', 'Ghada', 'Rahma', 'Asma',
             'Salma', 'Manel', 'Cyrine', 'Dorra', 'Jihen', 'Fatma']
NOMS = ['Ben Ali', 'Trabelsi', 'Gharbi', 'Jebali', 'Mansouri', 'Bouazizi', 'Haddad',
        'Chaabane', 'Ben Salah', 'Mejri', 'Karoui', 'Ayadi', 'Sassi', 'Hamdi',
        'Zouari', 'Dridi', 'Ben Youssef', 'Khelifi', 'Jlassi', 'Bouzid', 'Triki',
        'Maaloul', 'Ferchichi', 'Belhaj', 'Nasri', 'Ouertani', 'Slimani', 'Baccouche']

FILIERES = {
    'Génie Logiciel': ['Python', 'Django', 'Java', 'Spring Boot', 'React', 'Angular',
                       'SQL', 'Git', 'Docker', 'REST'],
    'Informatique de Gestion': ['SQL', 'Power BI', 'Excel', 'ERP', 'PHP', 'Laravel',
                                'UML', 'Talend'],
    'Data Science': ['Python', 'pandas', 'scikit-learn', 'TensorFlow', 'SQL',
                     'Power BI', 'Spark', 'NLP'],
    'Réseaux et Sécurité': ['Linux', 'Cisco', 'Pentest', 'Firewall', 'VPN', 'Wireshark',
                            'Python', 'Docker'],
    'Systèmes Embarqués': ['C', 'C++', 'Arduino', 'STM32', 'IoT', 'MQTT', 'Python'],
}
# Tek-Up engineering cycle: mostly final-year students (PFE), some 2nd year (internships).
NIVEAUX = ['2e année cycle ingénieur', '3e année cycle ingénieur', '3e année cycle ingénieur']

ENTREPRISES = [
    ('Vermeg', 'Édition de logiciels', 'Tunis'),
    ('Sofrecom Tunisie', 'Télécoms', 'Tunis'),
    ('Telnet Holding', 'Ingénierie', 'Ariana'),
    ('Focus Corporation', 'Services numériques', 'Tunis'),
    ('Proxym Group', 'Développement logiciel', 'Sousse'),
    ('Ooredoo Tunisie', 'Télécoms', 'Tunis'),
    ('Delice Holding', 'Agroalimentaire', 'Ben Arous'),
    ('Poulina Group', 'Industrie', 'Ben Arous'),
    ('Sagemcom Tunisie', 'Électronique', 'Sfax'),
    ('Instadeep Tunis', 'Intelligence artificielle', 'Tunis'),
    ('Business & Decision', 'Conseil IT', 'Tunis'),
    ('Wevioo', 'Transformation digitale', 'Tunis'),
]
MISSIONS = [
    "Analyser le besoin avec les équipes métier",
    "Concevoir l'architecture et le modèle de données",
    "Développer les fonctionnalités principales",
    "Écrire les tests et documenter le code",
    "Mettre en place un tableau de bord de suivi",
    "Présenter l'avancement lors des réunions d'équipe",
]
PROFILS = [
    "Autonome, rigoureux(se) et curieux(se).",
    "À l'aise en équipe, bon relationnel, goût pour la résolution de problèmes.",
    "Esprit d'analyse, sens de l'organisation et envie d'apprendre.",
]

POSTES = ['Responsable IT', 'Lead Developer', 'Chef de projet', 'Directeur technique',
          'Architecte logiciel', 'Responsable Data', 'Manager R&D']

SALLES = ['Salle A1', 'Salle A2', 'Salle B1', 'Salle B2', 'Amphi 1', 'Amphi 2']

# (titre, compétences, durée, type, domaine)
MODELES_OFFRES = [
    ('Application web de gestion de stocks', 'Python, Django, SQL', '6 mois', Offre.Type.PFE, Domaine.GENIE_LOGICIEL),
    ('Plateforme e-learning', 'React, Node.js, MongoDB', '6 mois', Offre.Type.PFE, Domaine.GENIE_LOGICIEL),
    ('Détection de fraude par machine learning', 'Python, scikit-learn, pandas', '6 mois', Offre.Type.PFE, Domaine.DATA_IA),
    ('Application mobile de suivi de livraison', 'Flutter, Dart, REST', '6 mois', Offre.Type.PFE, Domaine.GENIE_LOGICIEL),
    ('Tableau de bord décisionnel Power BI', 'SQL, Power BI, Excel', '6 mois', Offre.Type.PFE, Domaine.DATA_IA),
    ('Supervision réseau et sécurité', 'Linux, Zabbix, Firewall', '6 mois', Offre.Type.PFE, Domaine.RESEAUX),
    ('Chatbot pour le support client', 'Python, NLP, Rasa', '6 mois', Offre.Type.PFE, Domaine.DATA_IA),
    ('Système IoT de monitoring industriel', 'C++, MQTT, Raspberry Pi', '6 mois', Offre.Type.PFE, Domaine.SYSTEMES_EMBARQUES),
    ('Migration vers une architecture microservices', 'Java, Spring Boot, Docker', '6 mois', Offre.Type.PFE, Domaine.GENIE_LOGICIEL),
    ("Audit de sécurité et tests d'intrusion", 'Pentest, Kali Linux, OWASP', '6 mois', Offre.Type.PFE,
     Domaine.CYBERSECURITE),
    ('Automatisation CI/CD', 'Docker, GitLab CI, Linux', '6 mois', Offre.Type.PFE, Domaine.GENIE_LOGICIEL),
    ('Stage développement web', 'HTML, CSS, JavaScript, PHP', '2 mois', Offre.Type.STAGE, Domaine.GENIE_LOGICIEL),
    ('Stage assistant data analyst', 'SQL, Excel, Python', '2 mois', Offre.Type.STAGE, Domaine.DATA_IA),
    ('Stage administration systèmes', 'Linux, Bash, Réseaux', '1 mois', Offre.Type.STAGE, Domaine.RESEAUX),
    ('Stage test et assurance qualité', 'Selenium, Postman, Jira', '2 mois', Offre.Type.STAGE, Domaine.GENIE_LOGICIEL),
    ('Stage développement mobile', 'Flutter, Firebase', '3 mois', Offre.Type.STAGE, Domaine.GENIE_LOGICIEL),
]

LETTRE = (
    "Bonjour,\n\nActuellement étudiant(e) en {niveau} ({filiere}), je suis très "
    "intéressé(e) par votre offre « {titre} ». Mes compétences en {competences} "
    "correspondent aux besoins décrits. Je serais ravi(e) d'échanger avec vous lors "
    "d'un entretien.\n\nCordialement,\n{nom}"
)

LIVRABLES = ['Cahier des charges', 'Rapport intermédiaire', 'Rapport final']
COMMENTAIRES_VALIDATION = ['Bien structuré, merci.', 'Bon travail, continuez.',
                           'Validé, quelques coquilles à corriger.']

HEURES_SOUTENANCE = [9, 10, 11, 14, 15]   # heure locale (Africa/Tunis)
DUREE_SOUTENANCE = timedelta(hours=1)

REMARQUES_NOTE = ['Très bonne présentation.', 'Bon travail, démonstration claire.',
                  'Quelques points techniques à approfondir.', 'Excellent projet.',
                  'Travail sérieux, bonne maîtrise du sujet.']


def cv_texte(etu, profil):
    """Fictitious CV text built from the generated profile (read by the AI)."""
    return (f'CV de {etu.get_full_name()}\n{profil.niveau}, filière {profil.filiere}\n'
            f'Compétences : {profil.competences}\n{profil.bio}\n')


class Command(BaseCommand):
    help = 'Génère un grand jeu de données réalistes (étudiants, encadrants, offres, PFE, soutenances).'

    def add_arguments(self, parser):
        parser.add_argument('--students', type=int, default=40, help='Nombre d\'étudiants (défaut 40)')
        parser.add_argument('--acad', type=int, default=6, help='Encadrants académiques (défaut 6)')
        parser.add_argument('--pro', type=int, default=8, help='Encadrants professionnels (défaut 8)')
        parser.add_argument('--jury', type=int, default=5, help='Membres du jury (défaut 5)')
        parser.add_argument('--seed', type=int, default=42, help='Graine aléatoire (défaut 42)')
        parser.add_argument('--password', default=None,
                            help='Mot de passe commun à tous les comptes (défaut : un mot de passe unique par compte)')
        parser.add_argument('--credentials', default='generated_credentials.csv',
                            help='Fichier CSV listant les identifiants créés (défaut generated_credentials.csv)')

    @transaction.atomic
    def handle(self, *args, **opts):
        # Seeding: AI work is only queued, then done once at the end (no background thread).
        settings.PFE_IA_MODE = 'worker'
        self.seed = opts['seed']
        self.rng = random.Random(self.seed)
        self.password = opts['password']
        self.credentials = []  # (username, nom, role, mot de passe) des comptes créés
        self.now = timezone.now()

        etudiants = self._users('etu', opts['students'], User.Role.ETUDIANT)
        acads = self._users('acad', opts['acad'], User.Role.ENCADRANT_ACAD)
        pros = self._users('pro', opts['pro'], User.Role.ENCADRANT_PRO)
        jurys = self._users('jury', opts['jury'], User.Role.JURY)

        for etu in etudiants:
            self._profil_etudiant(etu)
        for i, pro in enumerate(pros):
            self._profil_pro(pro, i)
        domaines = list(Domaine.values)
        for i, acad in enumerate(acads):
            if not acad.domaine:  # every field gets at least one supervisor
                acad.domaine = domaines[i % len(domaines)]
                acad.save(update_fields=['domaine'])

        offres = self._offres(pros)
        n_cand = self._candidatures(etudiants, offres)
        n_proj, n_sout = self._projets(acads, jurys)
        from accounts.management.commands.seed_demo import indexer_pour_ia
        indexer_pour_ia(self.stdout)

        self.stdout.write(self.style.SUCCESS(
            f'\nTerminé : {len(etudiants)} étudiants, {len(acads)} enc. académiques, '
            f'{len(pros)} enc. pro, {len(jurys)} jurys, {len(offres)} offres, '
            f'{n_cand} candidatures, {n_proj} projets PFE, {n_sout} soutenances.'
        ))
        if self.credentials:
            with open(opts['credentials'], 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['username', 'nom', 'role', 'mot_de_passe'])
                writer.writerows(self.credentials)
            self.stdout.write(f'{len(self.credentials)} identifiants écrits dans {opts["credentials"]} '
                              f'(ne pas versionner ce fichier !)')
        else:
            self.stdout.write('Aucun nouveau compte créé : pas de fichier d\'identifiants.')

    # -- 1. Comptes ---------------------------------------------------------
    def _users(self, prefix, count, role):
        users = []
        for i in range(1, count + 1):
            username = f'{prefix}{i:03d}'
            user = User.objects.filter(username=username).first()
            if not user:
                feminin = self.rng.random() < 0.5
                prenom = self.rng.choice(PRENOMS_F if feminin else PRENOMS_M)
                nom = self.rng.choice(NOMS)
                user = User(
                    username=username, first_name=prenom, last_name=nom,
                    email=f'{prenom}.{nom}'.lower().replace(' ', '') + f'.{i}@example.tn',
                    role=role,
                )
                password = self.password or self._random_password()
                user.set_password(password)
                user.save()
                self.credentials.append((username, user.get_full_name(), role, password))
            users.append(user)
        return users

    @staticmethod
    def _random_password(length=10):
        alphabet = string.ascii_letters.replace('l', '').replace('I', '').replace('O', '') + '23456789'
        while True:
            pwd = ''.join(secrets.choice(alphabet) for _ in range(length))
            if any(c.islower() for c in pwd) and any(c.isupper() for c in pwd) and any(c.isdigit() for c in pwd):
                return pwd

    def _profil_etudiant(self, etu):
        profil, _ = ProfilEtudiant.objects.get_or_create(user=etu)
        if profil.filiere:
            return
        filiere = self.rng.choice(list(FILIERES))
        competences = self.rng.sample(FILIERES[filiere], k=min(4, len(FILIERES[filiere])))
        profil.filiere = filiere
        profil.niveau = self.rng.choice(NIVEAUX)
        profil.competences = ', '.join(competences)
        profil.telephone = f'{self.rng.choice([2, 5, 9])}{self.rng.randint(0, 9)} ' \
                           f'{self.rng.randint(100, 999)} {self.rng.randint(100, 999)}'
        profil.bio = f'Étudiant(e) en {filiere}, passionné(e) par le développement et les nouvelles technologies.'
        profil.cv_base.save(f'cv_{etu.username}.txt', ContentFile(cv_texte(etu, profil).encode('utf-8')), save=False)
        profil.save()

    def _profil_pro(self, pro, index):
        if ProfilEncadrantPro.objects.filter(user=pro).exists():
            return
        nom, secteur, ville = ENTREPRISES[index % len(ENTREPRISES)]
        entreprise = Entreprise.trouver(nom)
        if entreprise is None:  # supervisors of the same company share one company sheet
            slug = nom.lower().replace(' ', '').replace('&', '')
            entreprise = Entreprise.objects.create(
                nom=nom, secteur=secteur, ville=ville, site_web=f'https://www.{slug}.example.tn',
                taille=Entreprise.Taille.values[index % len(Entreprise.Taille.values)],
                description=f'{nom} est une entreprise du secteur « {secteur} » basée à {ville}.',
            )
        ProfilEncadrantPro.objects.create(
            user=pro, entreprise=entreprise, poste=self.rng.choice(POSTES),
            telephone=f'7{self.rng.randint(0, 9)} {self.rng.randint(100, 999)} {self.rng.randint(100, 999)}',
        )

    # -- 2. Offres ----------------------------------------------------------
    def _offres(self, pros):
        # Dedicated RNG: later runs skip existing accounts, which would otherwise
        # shift the shared sequence and create a different set of offers.
        rng = random.Random(self.seed)
        # Separate RNG for the wizard details, so the choice of offers stays the same as before.
        details = random.Random(self.seed + 1)
        statuts = [Offre.Status.PUBLIEE] * 7 + [Offre.Status.EN_VALIDATION] * 1 \
                  + [Offre.Status.BROUILLON] * 1 + [Offre.Status.REFUSEE] * 1
        offres = []
        for pro in pros:
            for titre, competences, duree, type_, domaine in rng.sample(MODELES_OFFRES, k=min(4, len(MODELES_OFFRES))):
                status = rng.choice(statuts)
                entreprise = pro.profil_encadrant_pro.entreprise
                pfe = type_ == Offre.Type.PFE
                # The details asked by the offer wizard.
                assistant = {
                    'missions': '\n'.join(details.sample(MISSIONS, k=3)),
                    'profil_recherche': details.choice(PROFILS),
                    'niveau_requis': ProfilEtudiant.Niveau.ING3 if pfe else ProfilEtudiant.Niveau.ING2,
                    'modalite': details.choice(Offre.Modalite.values),
                    'nombre_postes': details.choice([1, 1, 1, 2]),
                    'gratification': details.choice([None, 300, 400, 500, 600, 800]) if pfe else None,
                    'date_limite': timezone.localdate() + timedelta(days=details.randint(10, 60)),
                }
                offre, created = Offre.objects.get_or_create(
                    encadrant_pro=pro, titre=titre,
                    defaults={
                        **assistant,
                        'entreprise': entreprise,
                        'description': f'{titre} au sein de {entreprise}. '
                                       f'Vous participerez à la conception, au développement et aux tests.',
                        'competences': competences, 'duree': duree, 'type': type_, 'domaine': domaine,
                        'status': status,
                        'motif_refus': 'Description trop vague, merci de préciser les missions.'
                                       if status == Offre.Status.REFUSEE else '',
                        'date_publication': self.now - timedelta(days=rng.randint(1, 60))
                                            if status == Offre.Status.PUBLIEE else None,
                    },
                )
                if not created and not offre.missions:  # created by an older version of this command
                    offre.domaine = offre.domaine or domaine
                    offre.entreprise = offre.entreprise or entreprise
                    for champ, valeur in assistant.items():
                        setattr(offre, champ, valeur)
                    offre.save()
                offres.append(offre)
        return offres

    # -- 3. Candidatures ----------------------------------------------------
    def _candidatures(self, etudiants, offres):
        publiees = [o for o in offres if o.status == Offre.Status.PUBLIEE]
        if not publiees:
            return 0
        total = 0
        for etu in etudiants:
            if Candidature.objects.filter(etudiant=etu).exists():
                continue  # étudiant déjà traité lors d'un lancement précédent
            deja_accepte = Candidature.objects.filter(etudiant=etu, status=Candidature.Status.ACCEPTEE).exists()
            for offre in self.rng.sample(publiees, k=min(self.rng.randint(1, 3), len(publiees))):
                if Candidature.objects.filter(etudiant=etu, offre=offre).exists():
                    continue
                status = self.rng.choices(
                    [Candidature.Status.EN_ATTENTE, Candidature.Status.ACCEPTEE, Candidature.Status.REFUSEE],
                    weights=[40, 35, 25])[0]
                if status == Candidature.Status.ACCEPTEE and deja_accepte:
                    status = Candidature.Status.REFUSEE  # un seul stage/PFE accepté par étudiant
                if status == Candidature.Status.ACCEPTEE:
                    deja_accepte = True
                profil = etu.profil_etudiant
                cand = Candidature(
                    etudiant=etu, offre=offre, status=status,
                    lettre_motivation=LETTRE.format(
                        niveau=profil.niveau, filiere=profil.filiere, titre=offre.titre,
                        competences=', '.join(profil.competences_list[:3]), nom=etu.get_full_name()),
                )
                cand.cv.save(f'cv_{etu.username}.txt', ContentFile(cv_texte(etu, profil).encode('utf-8')), save=False)
                cand.save()
                total += 1
        return total

    # -- 4 & 5. Projets PFE, livrables, soutenances -------------------------
    # Projects go through the real state machine (pfe.workflow), so their status,
    # supervisor, deliverables, defense and status history always agree.
    def _projets(self, acads, jurys):
        pdf_path = settings.BASE_DIR / 'fixtures' / 'demo_report.pdf'
        self.pdf_bytes = pdf_path.read_bytes() if pdf_path.exists() else b'%PDF-1.4\n%demo\n'
        S = ProjetPFE.Status

        acceptees = Candidature.objects.filter(
            status=Candidature.Status.ACCEPTEE, offre__type=Offre.Type.PFE,
        ).select_related('etudiant', 'offre')

        n_proj = n_sout = 0
        for cand in acceptees:
            etu = cand.etudiant
            if ProjetPFE.objects.filter(etudiant=etu).exists():
                continue
            projet = ProjetPFE.objects.create(
                etudiant=etu, offre=cand.offre, sujet=cand.offre.titre,
                domaine=cand.offre.domaine, description=cand.offre.description,
            )
            n_proj += 1

            # ~20 % des projets attendent encore un encadrant académique
            encadrant = self._encadrant_pour(projet, acads) if self.rng.random() > 0.2 else None
            if encadrant is None:
                self._livrable(projet, 'Cahier des charges', Livrable.Status.DEPOSE)
                continue
            workflow.appliquer(projet, 'affecter', auteur=encadrant, encadrant_acad=encadrant)

            cible = self.rng.choices([S.EN_COURS, S.TERMINE, S.PLANIFIE, S.SOUTENU],
                                     weights=[40, 15, 20, 25])[0]
            if cible == S.EN_COURS:
                self._livrable(projet, 'Cahier des charges', Livrable.Status.VALIDE)
                self._livrable(projet, 'Rapport intermédiaire', Livrable.Status.DEPOSE)
                continue

            for titre in LIVRABLES:
                self._livrable(projet, titre, Livrable.Status.VALIDE)
            workflow.appliquer(projet, 'terminer', auteur=encadrant)
            if cible == S.TERMINE or len(jurys) < 2:
                continue

            passee = cible == S.SOUTENU
            debut = self._debut_soutenance(passee)
            salle, _ = Salle.objects.get_or_create(nom=self.rng.choice(SALLES))
            creneau, _ = Creneau.objects.get_or_create(debut=debut, fin=debut + DUREE_SOUTENANCE)
            sout = Soutenance.objects.create(projet=projet, creneau=creneau, salle=salle)
            membres = self.rng.sample(jurys, k=min(3, len(jurys)))
            sout.jury.set(membres)
            workflow.appliquer(projet, 'planifier')
            n_sout += 1
            if passee:
                for membre in membres:
                    NoteSoutenance.objects.create(
                        soutenance=sout, jury_member=membre,
                        note=Decimal(str(round(self.rng.uniform(11, 19.5) * 4) / 4)),
                        remarque=self.rng.choice(REMARQUES_NOTE),
                    )
                workflow.appliquer(projet, 'soutenir')
        return n_proj, n_sout

    def _encadrant_pour(self, projet, acads):
        """A random supervisor of the project's field who still has room, or None."""
        candidats = [a for a in acads if raison_refus(projet, a) is None]
        return self.rng.choice(candidats) if candidats else None

    def _livrable(self, projet, titre, status):
        liv = Livrable(
            projet=projet, titre=titre, status=status, commentaire='Version à relire.',
            commentaire_encadrant=self.rng.choice(COMMENTAIRES_VALIDATION)
            if status == Livrable.Status.VALIDE else '',
        )
        nom = f'{projet.etudiant.username}_{titre.lower().replace(" ", "_")}.pdf'
        liv.fichier.save(nom, ContentFile(self.pdf_bytes), save=False)
        liv.save()

    def _debut_soutenance(self, passee):
        """A weekday slot (local time) that no other defense uses yet.

        One defense per slot: the generated jury pool is small, so two defenses
        at the same time would almost always share a jury member.
        """
        jour = timezone.localdate() + timedelta(
            days=self.rng.randint(-30, -1) if passee else self.rng.randint(3, 40))
        heure = time(self.rng.choice(HEURES_SOUTENANCE))
        pas = timedelta(days=-1 if passee else 1)
        while True:
            debut = timezone.make_aware(datetime.combine(jour, heure))
            occupe = Soutenance.objects.filter(
                creneau__debut__lt=debut + DUREE_SOUTENANCE, creneau__fin__gt=debut).exists()
            if jour.weekday() < 5 and not occupe:
                return debut
            jour += pas
