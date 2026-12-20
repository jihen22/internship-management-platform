# Plateforme de Gestion des Stages et PFE

Application Django de gestion des stages et des projets de fin d'études (PFE) :
offres et candidatures, projets PFE et livrables, encadrement académique,
planification des soutenances et saisie des notes, avec une aide à la décision par
l'intelligence artificielle.

## État du projet

**Les 39 items du backlog sont terminés** et les 482 tests automatisés passent
(détail dans [PROGRESS.md](PROGRESS.md), recette dans [docs/RECETTE.md](docs/RECETTE.md)).

Dernières fonctionnalités ajoutées (décembre 2026) :

| Items | Ajout |
|---|---|
| 24 | Service d'IA qui travaille en arrière-plan (file de tâches), sans jamais ralentir une page |
| 9, 25 | Données anonymisées pour l'IA ; compétences repérées automatiquement dans les CV |
| 26, 27 | Score de compatibilité CV–offre pour l'étudiant, avec « Pourquoi ce score ? » et un niveau de confiance |
| 28, 29 | Candidatures reçues classées par pertinence ; offres recommandées à l'étudiant |
| 30 | Similarité des rapports déposés et passages proches, pour l'encadrant académique |
| 31 | Indicateur de risque de retard d'un projet, avec ses raisons |
| 32 | Candidatures inhabituelles (CV ou lettre copiés, rafales…) signalées à l'administration |
| 33, 34 | Version du modèle enregistrée pour chaque résultat ; contrôles de qualité et de confidentialité des données |
| 35 | Indicateurs prédictifs de l'IA dans le tableau analytique de l'administration |
| 36 | Pages optimisées (nombre de requêtes constant, même avec beaucoup de données) |
| 37 | Réglages de production, page `/sante/` et guide de mise en ligne ([DEPLOY.md](DEPLOY.md)) |
| 38, 39 | Documentation technique, manuel utilisateur et recette finale |

L'IA ne décide jamais : elle propose et explique, la décision revient à un utilisateur.
Elle tourne sur le serveur, avec des bibliothèques gratuites (scikit-learn, pandas, pypdf) :
aucune donnée n'est envoyée à un service extérieur.

## Fonctionnalités par rôle

| Rôle | Ce qu'il peut faire |
|---|---|
| Étudiant | S'inscrire, compléter son profil et son CV, chercher des offres, voir son score et des recommandations, postuler, suivre ses candidatures, déposer ses livrables et leurs versions, échanger avec son encadrant, consulter sa soutenance et sa convocation |
| Encadrant professionnel | Publier une offre (assistant en 5 étapes), recevoir les candidatures classées, accepter ou refuser, valider la convention, suivre et évaluer ses stagiaires |
| Encadrant académique | Valider les offres de son domaine, prendre en charge les projets PFE, valider ou faire corriger les livrables, voir la similarité des rapports et le risque de chaque projet, suivre sa charge |
| Administration | Planifier les soutenances (conflits détectés, créneaux libres proposés), générer convention, attestation et procès-verbal, tableau analytique, candidatures à vérifier, service d'IA, journal des actions |
| Jury | Consulter ses soutenances et le dossier de l'étudiant, saisir sa note |

## Prérequis

- Python 3.10+ (testé avec 3.10.11)
- Django 5.2 (voir `requirements.txt`)
- Git

## Installation

```bash
git clone https://github.com/jihen22/internship-management-platform.git
cd internship-management-platform

# Environnement virtuel (recommandé)
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## Base de données et données de démonstration

```bash
python manage.py migrate
python manage.py create_demo_users   # un compte par rôle
python manage.py seed_demo          # offres, candidatures, profil, notifications
python manage.py seed_showcase      # projets PFE, livrables, soutenances, notes
```

`seed_showcase` est **idempotente** : vous pouvez la relancer sans créer de
doublons. Elle ajoute notamment :

- des projets PFE à chaque étape : un en attente d'encadrant (Ines), un « Terminé » prêt à être
  planifié en soutenance (Nour), un avec soutenance planifiée (Sami), un soutenu (Yassine)
- des livrables avec un fichier PDF téléchargeable
- 4 salles et une session de 6 créneaux dans deux semaines, où sont planifiées les soutenances à venir
- une soutenance déjà notée (16,75/20)
- 1 étudiant sans projet, disponible dans le formulaire « Créer un projet »
- le compte `admin` est superutilisateur, pour l'administration Django (`/admin/`)

Les fichiers des livrables proviennent de `rapportpfe.pdf` à la racine du projet
s'il existe (fichier personnel, non versionné), sinon du PDF neutre
`fixtures/demo_report.pdf` fourni avec le dépôt. Pour utiliser un autre fichier :

```bash
python manage.py seed_showcase --report chemin/vers/mon-rapport.pdf
```

### Grand jeu de données (optionnel)

Pour tester avec beaucoup de données (listes longues, filtres, pilotage, planning) :

```bash
python manage.py generate_data --password demo1234
```

Par défaut : 40 étudiants, 6 encadrants académiques, 8 encadrants professionnels,
5 membres du jury, environ 30 offres, des candidatures, des projets PFE et des soutenances.
Les effectifs se règlent avec `--students`, `--acad`, `--pro`, `--jury`, et `--seed`
change le tirage aléatoire (même graine = mêmes données).

- Les comptes créés sont `etu001…`, `acad001…`, `pro001…`, `jury001…`, avec le mot
  de passe `demo1234` grâce à `--password`.
- Sans `--password`, chaque compte reçoit un mot de passe aléatoire, écrit dans
  `generated_credentials.csv`. Ce fichier est ignoré par Git : ne le partagez pas.
- Les données respectent les règles de la plateforme :
  - chaque offre a un domaine ;
  - un projet n'est encadré que par un encadrant académique de son domaine ;
  - les projets suivent le cycle de vie (en attente, en cours, terminé, planifié, soutenu) et l'historique des statuts est rempli ;
  - les soutenances ont lieu en semaine, entre 9 h et 15 h (heure de Tunis), sans conflit de salle ni de jury.
- La commande est **idempotente** : la relancer ne crée pas de doublons.

## Comptes de démonstration

Mot de passe : `demo1234`

| Rôle | Identifiants |
|---|---|
| Étudiants | `etudiant` (Sami), `etudiant2` (Ines), `etudiant3` (Yassine), `etudiant4` (Nour), `etudiant5` (Mehdi) |
| Encadrants académiques | `encadrant_acad` (Leila), `encadrant_acad2` (Ridha) |
| Encadrant professionnel | `encadrant_pro` (Karim, entreprise fictive « NovaSoft Solutions ») |
| Administration | `admin` |
| Jury | `jury`, `jury2` |

Le compte personnel `jihenmess22`, s'il existe dans la base, conserve son propre
mot de passe ; la commande lui ajoute simplement un projet encadré.

## Lancer le serveur

```bash
python manage.py runserver
```

Puis ouvrir http://127.0.0.1:8000/ — ou double-cliquer `start.bat` sous Windows.

## Scénario de démonstration

Avec les données de démonstration, la plateforme se présente en quatre parties
de deux à trois minutes chacune, à suivre dans l'ordre :

1. **Accueil et étudiant** : page d'accueil, inscription, profil et CV (compétences repérées par
   l'IA), recherche d'offres, recommandations et score de compatibilité.
2. **Offres et candidatures** : `encadrant_pro` publie une offre, `encadrant_acad` la valide,
   `etudiant` postule, `encadrant_pro` accepte la candidature (classement par l'IA), valide la
   convention et évalue un stage.
3. **Suivi du PFE** : `encadrant_acad` prend un projet en charge, l'étudiant dépose un livrable et
   écrit dans l'espace de suivi, l'encadrante consulte la similarité, demande une correction puis
   valide la nouvelle version ; indicateur de risque ; projet « Terminé ».
4. **Soutenances, administration et IA** : `admin` planifie une soutenance (conflit détecté et
   créneau libre proposé), génère un document ; convocation de l'étudiant ; `jury` saisit sa
   note ; tableau analytique, candidatures à vérifier, pages du service d'IA, journal des actions.

## Mettre à jour votre copie

Après chaque récupération du code, appliquez les nouvelles migrations, puis
relancez les données de démo (sans risque, les commandes sont idempotentes) :

```bash
git pull origin main
python manage.py migrate
python manage.py seed_demo
python manage.py seed_showcase
```

Si le serveur tournait déjà, arrêtez-le (Ctrl+C) puis relancez-le, et rechargez
la page avec Ctrl+F5 pour récupérer les nouveaux styles.

Des branches sont parfois supprimées sur GitHub une fois leur travail intégré à
`main`. Pour retirer aussi leurs copies de votre dépôt local :

```bash
git fetch --prune
```

Ne poussez pas à nouveau une branche supprimée : son contenu est déjà dans `main`.

> Lancez toujours les commandes depuis le dossier du projet, avec l'environnement
> virtuel activé. L'erreur `no such table` signifie que la base n'est pas migrée :
> lancez `python manage.py migrate`.

## Tests

```bash
python manage.py test
```

482 tests ; la suite complète prend quelques minutes
(`python manage.py test --parallel 4` pour aller plus vite).

## Données locales

`db.sqlite3` et `media/` sont ignorés par Git : ne les poussez jamais. Le fichier
`rapportpfe.pdf` est également destiné à rester local (rapport personnel). Pour
partager un jeu de données, utilisez `python manage.py seed_showcase` plutôt
que la base de données elle-même.

## Intelligence artificielle

Les fonctions d'IA (score CV–offre, recommandations, classement des candidatures, similarité
des rapports, risque de retard, candidatures inhabituelles) marchent sans réglage :
`pip install -r requirements.txt` installe scikit-learn, pandas et pypdf. Les calculs tournent
en arrière-plan pendant que `runserver` est lancé. Commandes utiles :

```bash
python manage.py ia_indexer      # analyser tout de suite les offres, CV et profils
python manage.py ia_worker       # en production : processus qui exécute la file IA
```

Facultatif : le modèle `all-MiniLM-L6-v2` (`pip install -r requirements-ai.txt`, puis la
variable d'environnement `PFE_IA_EMBEDDINGS=1`). Détails dans la
[documentation technique](docs/ARCHITECTURE.md#8-service-dia-app-ia).

## Mise en production

Voir [DEPLOY.md](DEPLOY.md) (PythonAnywhere, SQLite, sans Docker).

## Documentation

- [Documentation technique](docs/ARCHITECTURE.md) : applications, modèle de données, cycle de vie
  d'un PFE, règles métier, fonctionnement de l'IA, développement.
- [Manuel utilisateur](docs/MANUEL_UTILISATEUR.md) : utilisation de la plateforme, rôle par rôle.
- [Recette finale](docs/RECETTE.md) : liste de contrôle des 39 items et résultat.
- [Déploiement](DEPLOY.md).
- [Avancement du backlog](PROGRESS.md).

## Contribuer

Le workflow (branches, pull requests, conventions de commits) est décrit dans
[CONTRIBUTING.md](CONTRIBUTING.md).
