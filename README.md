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

## Comptes de démonstration

Mot de passe : `demo1234`

| Rôle | Identifiants |
|---|---|
| Étudiants | `etudiant` (Sami), `etudiant2` (Ines), `etudiant3` (Yassine), `etudiant4` (Nour), `etudiant5` (Mehdi) |
| Encadrants académiques | `encadrant_acad` (Leila), `encadrant_acad2` (Ridha) |
| Encadrant professionnel | `encadrant_pro` (Karim) |
| Administration | `admin` |
| Jury | `jury`, `jury2` |

Le compte personnel `jihenmess22`, s'il existe dans la base, conserve son propre
mot de passe ; la commande lui ajoute simplement un projet encadré.

## Lancer le serveur

```bash
python manage.py runserver
```

Puis ouvrir http://127.0.0.1:8000/ — ou double-cliquer `start.bat` sous Windows.

## Tests

```bash
python manage.py test
```

## Données locales

`db.sqlite3` et `media/` sont ignorés par Git : ne les poussez jamais. Le fichier
`rapportpfe.pdf` est également destiné à rester local (rapport personnel). Pour
partager un jeu de données, utilisez `python manage.py seed_showcase` plutôt
que la base de données elle-même.

## Documentation

- [Documentation technique](docs/ARCHITECTURE.md) : applications, modèle de données, cycle de vie
  d'un PFE, règles métier, points d'extension pour l'IA, développement.
- [Manuel utilisateur](docs/MANUEL_UTILISATEUR.md) : utilisation de la plateforme, rôle par rôle.
- [Avancement du backlog](PROGRESS.md).

## Contribuer

Le workflow (branches, pull requests, conventions de commits) est décrit dans
[CONTRIBUTING.md](CONTRIBUTING.md).
