# Internship and Final-Year Project Management Platform

A Django application for managing internships and final-year projects (PFE): offers and
applications, PFE projects and deliverables, academic supervision, defense scheduling and
grading, with AI-assisted decision support.

The user interface is in French.

## AI features

- Compatibility score between a student's CV and each offer, with « Pourquoi ce score ? » (why this score) and a confidence level
- Skills detected automatically in CVs
- Offers recommended to students; received applications ranked by relevance for the company
- Report similarity and close passages, for the academic supervisor
- Delay-risk indicator for each project, with its reasons
- Unusual applications (copied CV or cover letter, bursts…) flagged to the administration
- Predictive indicators in the administration's analytics dashboard
- Anonymised data, quality and privacy checks, and the model version recorded with every result

The AI never decides: it suggests and explains, and a user always makes the decision.
It runs on the server with free libraries (scikit-learn, pandas, pypdf): no data is sent
to an outside service.

## Features by role

| Role | What they can do |
|---|---|
| Student | Sign up, complete their profile and CV, search offers, see their score and recommendations, apply, follow their applications, upload deliverables and new versions, message their supervisor, see their defense and notice |
| Company supervisor | Publish an offer (5-step wizard), receive ranked applications, accept or refuse, approve the internship agreement, follow and evaluate their interns |
| Academic supervisor | Approve offers in their field, take charge of PFE projects, approve deliverables or ask for corrections, see report similarity and each project's risk, follow their workload |
| Administration | Schedule defenses (conflicts detected, free slots suggested), generate agreements, certificates and defense reports, analytics dashboard, applications to check, AI service, action log |
| Jury | See their defenses and the student's file, enter their grade |

## Requirements

- Python 3.10+ (tested with 3.10.11)
- Django 5.2 (see `requirements.txt`)
- Git

## Installation

```bash
git clone https://github.com/jihen22/internship-management-platform.git
cd internship-management-platform

# Virtual environment (recommended)
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## Database and demo data

```bash
python manage.py migrate
python manage.py create_demo_users   # one account per role
python manage.py seed_demo          # offers, applications, profile, notifications
python manage.py seed_showcase      # PFE projects, deliverables, defenses, grades
```

`seed_showcase` is **idempotent**: you can run it again without creating duplicates.
It adds, among other things:

- PFE projects at every stage: one waiting for a supervisor (Ines), one « Terminé » (finished)
  ready to be scheduled for a defense (Nour), one with a scheduled defense (Sami), one defended (Yassine)
- deliverables with a downloadable PDF file
- 4 rooms and a session of 6 time slots two weeks from now, where the upcoming defenses are scheduled
- a defense that is already graded (16.75/20)
- 1 student without a project, available in the « Créer un projet » (create a project) form
- the `admin` account is a superuser, for the Django admin (`/admin/`)

Deliverable files come from `rapportpfe.pdf` at the project root if it exists (a personal,
unversioned file), otherwise from the neutral PDF `fixtures/demo_report.pdf` shipped with the
repository. To use another file:

```bash
python manage.py seed_showcase --report path/to/my-report.pdf
```

### Large dataset (optional)

To test with a lot of data (long lists, filters, analytics, schedule):

```bash
python manage.py generate_data --password demo1234
```

By default: 40 students, 6 academic supervisors, 8 company supervisors, 5 jury members,
about 30 offers, applications, PFE projects and defenses. Change the numbers with
`--students`, `--acad`, `--pro`, `--jury`; `--seed` changes the random draw
(same seed = same data).

- The accounts created are `etu001…`, `acad001…`, `pro001…`, `jury001…`, with the password
  `demo1234` thanks to `--password`.
- Without `--password`, each account gets a random password, written to
  `generated_credentials.csv`. Git ignores this file: do not share it.
- The data follows the platform's rules:
  - every offer has a field;
  - a project is supervised only by an academic supervisor from its field;
  - projects follow the lifecycle (waiting, in progress, finished, scheduled, defended) and the status history is filled in;
  - defenses take place on weekdays, between 9 am and 3 pm (Tunis time), with no room or jury conflict.
- The command is **idempotent**: running it again creates no duplicates.

## Demo accounts

Password: `demo1234`

| Role | Usernames |
|---|---|
| Students | `etudiant` (Sami), `etudiant2` (Ines), `etudiant3` (Yassine), `etudiant4` (Nour), `etudiant5` (Mehdi) |
| Academic supervisors | `encadrant_acad` (Leila), `encadrant_acad2` (Ridha) |
| Company supervisor | `encadrant_pro` (Karim, fictitious company « NovaSoft Solutions ») |
| Administration | `admin` |
| Jury | `jury`, `jury2` |

The personal account `jihenmess22`, if it exists in the database, keeps its own password;
the command just adds a supervised project to it.

## Run the server

```bash
python manage.py runserver
```

Then open http://127.0.0.1:8000/ — or double-click `start.bat` on Windows.

## Demo walkthrough

With the demo data, the platform can be presented in four parts of two to three minutes
each, in this order:

1. **Home page and student**: home page, sign-up, profile and CV (skills detected by the AI),
   offer search, recommendations and compatibility score.
2. **Offers and applications**: `encadrant_pro` publishes an offer, `encadrant_acad` approves it,
   `etudiant` applies, `encadrant_pro` accepts the application (ranked by the AI), approves the
   internship agreement and evaluates an internship.
3. **PFE follow-up**: `encadrant_acad` takes charge of a project, the student uploads a deliverable
   and writes in the follow-up space, the supervisor checks the similarity, asks for a correction
   and then approves the new version; risk indicator; project marked « Terminé ».
4. **Defenses, administration and AI**: `admin` schedules a defense (conflict detected and free
   slot suggested) and generates a document; the student's defense notice; `jury` enters a grade;
   analytics dashboard, applications to check, AI service pages, action log.

## Update your copy

After each pull, apply the new migrations, then reload the demo data (safe: the commands
are idempotent):

```bash
git pull origin main
python manage.py migrate
python manage.py seed_demo
python manage.py seed_showcase
```

If the server was already running, stop it (Ctrl+C) and start it again, then reload the page
with Ctrl+F5 to get the new styles.

Branches are sometimes deleted on GitHub once their work is merged into `main`. To remove
their copies from your local repository too:

```bash
git fetch --prune
```

Do not push a deleted branch again: its content is already in `main`.

> Always run the commands from the project folder, with the virtual environment activated.
> The error `no such table` means the database is not migrated: run `python manage.py migrate`.

## Tests

```bash
python manage.py test
```

482 tests; the full suite takes a few minutes (`python manage.py test --parallel 4` to go faster).

## Local data

Git ignores `db.sqlite3` and `media/`: never push them. The file `rapportpfe.pdf` is also meant
to stay local (personal report). To share a dataset, use `python manage.py seed_showcase`
rather than the database itself.

## Artificial intelligence

The AI features (CV–offer score, recommendations, application ranking, report similarity,
delay risk, unusual applications) work with no setup: `pip install -r requirements.txt`
installs scikit-learn, pandas and pypdf. The computations run in the background while
`runserver` is running. Useful commands:

```bash
python manage.py ia_indexer      # analyse offers, CVs and profiles right away
python manage.py ia_worker       # in production: process that runs the AI queue
```

Optional: the `all-MiniLM-L6-v2` model (`pip install -r requirements-ai.txt`, then the
environment variable `PFE_IA_EMBEDDINGS=1`). Details in the
[technical documentation](docs/ARCHITECTURE.md#8-service-dia-app-ia).

## Deployment

See [DEPLOY.md](DEPLOY.md) (PythonAnywhere, SQLite, no Docker).

## Documentation

These documents are written in French:

- [Technical documentation](docs/ARCHITECTURE.md): apps, data model, PFE lifecycle,
  business rules, how the AI works, development.
- [User manual](docs/MANUEL_UTILISATEUR.md): how to use the platform, role by role.
- [Final acceptance testing](docs/RECETTE.md): checks carried out and result.
- [Deployment](DEPLOY.md).

## Contributing

The workflow (branches, pull requests, commit conventions) is described in
[CONTRIBUTING.md](CONTRIBUTING.md).
