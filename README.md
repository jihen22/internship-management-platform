# Plateforme de Gestion des Stages et PFE

Application Django de gestion des stages et des projets de fin d'études (PFE) :
offres et candidatures, projets PFE et livrables, encadrement académique,
planification des soutenances et saisie des notes.

## Prérequis

- Python 3.10+ (testé avec 3.10.11)
- Django 5.2 (voir `requirements.txt`)
- Git

## Installation

```bash
git clone https://github.com/jihen22/stages-pfe.git
cd stages-pfe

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

Environ 480 tests ; la suite complète prend quelques minutes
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
  d'un PFE, règles métier, points d'extension pour l'IA, développement.
- [Manuel utilisateur](docs/MANUEL_UTILISATEUR.md) : utilisation de la plateforme, rôle par rôle.
- [Recette finale](docs/RECETTE.md) : liste de contrôle des 39 items et résultat.
- [Déploiement](DEPLOY.md).
- [Avancement du backlog](PROGRESS.md).

## Contribuer

Le workflow (branches, pull requests, conventions de commits) est décrit dans
[CONTRIBUTING.md](CONTRIBUTING.md).
