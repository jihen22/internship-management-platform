# Internship & Final-Year Project Management Platform

**A full-stack web platform that digitises the whole internship and final-year project (PFE) lifecycle of an engineering school — from the job offer to the final defense — with explainable, privacy-first AI built in.**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?logo=bootstrap&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/tests-482%20passing-success)

![Offer catalogue with AI recommendations](docs/screenshots/offers.png)

## Overview

In many schools, internships and final-year projects are still managed with emails, spreadsheets and paper forms: offers get lost, supervisors juggle dozens of reports, and defense schedules are built by hand.

This platform brings everyone into one place — **students, company supervisors, academic supervisors, the administration and jury members** — each with a dedicated space and only the permissions they need. On top of the workflow, an AI layer helps every role make better decisions: matching students with offers, ranking applications, spotting similar reports, flagging projects at risk and detecting suspicious applications.

The AI is designed to **assist, never decide**: every result comes with a plain-language explanation and a confidence level, and a human always has the final word. All models run locally with open-source libraries — no data ever leaves the platform.

> The user interface is in French, the language of the school.

## Key features

### End-to-end workflow

- **Offers** — companies publish internship and PFE offers through a 5-step wizard; an academic supervisor from the matching field approves them before publication.
- **Applications** — students apply online with a CV and cover letter, and follow each application's status in real time.
- **PFE projects** — academic supervisors take charge of projects, review deliverables, request corrections and approve new versions; every project follows a clear lifecycle (waiting → in progress → finished → defense scheduled → defended).
- **Follow-up space** — a dedicated thread between student and supervisors, with attachments.
- **Defenses** — the administration schedules defenses by room, time slot and jury; room and jury conflicts are detected automatically and free alternatives are suggested.
- **Official documents** — internship agreements, certificates and defense reports are generated, numbered, versioned and printable as PDF; companies approve agreements online.
- **Grading** — jury members access the student's file and enter their grade; the defense average is computed automatically.
- **Notifications** and a tamper-proof **action log** of every critical operation.

### AI-assisted decisions

| Feature | For | What it does |
|---|---|---|
| CV–offer compatibility score | Students | Scores how well a CV fits an offer, explains the matching and missing skills |
| Skill extraction | Students | Detects skills in an uploaded CV and suggests adding them to the profile |
| Personalised recommendations | Students | Suggests the open offers that best fit the student's profile |
| Application ranking | Companies | Ranks received applications by relevance, with the reasons behind each score |
| Report similarity | Academic supervisors | Compares each uploaded report with the others and highlights close passages side by side |
| Delay-risk indicator | Academic supervisors | Flags projects likely to fall behind, with the factors that explain it |
| Anomaly detection | Administration | Flags unusual applications (copied CV or cover letter, bursts of applications, empty CV) for human review |
| Predictive indicators | Administration | Adds projects at risk and applications to check to the analytics dashboard |

**Responsible AI by design**

- Every result carries a justification, a confidence level and the exact model version that produced it.
- Training data is anonymised; exports are blocked if they contain personal data or allow re-identification (k-anonymity check).
- AI runs in a background task queue, so pages never wait for a model — and stay fully usable if the AI is unavailable.
- Each model has a fallback chain (sentence embeddings → scikit-learn → explainable rules), so results stay reliable even with little data.

### Analytics

An interactive dashboard for the administration: key figures, applications per month, projects by stage and by field, grade distribution, supervisor workload and AI predictive indicators — every chart can also be viewed as a data table.

## Screenshots

| Compatibility score with explanation | Applications ranked by relevance |
|---|---|
| ![Compatibility score](docs/screenshots/compatibility-score.png) | ![Ranked applications](docs/screenshots/ranked-applications.png) |
| **Analytics dashboard** | **Student project tracking** |
| ![Analytics dashboard](docs/screenshots/analytics-dashboard.png) | ![Student project](docs/screenshots/student-project.png) |
| **Flagged applications for human review** | **Offer catalogue** |
| ![Flagged applications](docs/screenshots/flagged-applications.png) | ![Offers](docs/screenshots/offers.png) |

## Roles

| Role | Main capabilities |
|---|---|
| Student | Profile and CV, offer search with scores and recommendations, applications, deliverables and versions, follow-up with supervisors, defense details |
| Company supervisor | Publish offers, review ranked applications, accept or refuse, approve internship agreements, follow and evaluate interns |
| Academic supervisor | Approve offers in their field, take charge of projects, review deliverables, report similarity, project risk, workload overview |
| Administration | Defense scheduling, official documents, analytics dashboard, flagged applications, AI service monitoring, action log |
| Jury member | Assigned defenses, student file and reports, grading |

## Tech stack

| Layer | Technologies |
|---|---|
| Backend | Python 3.10+, Django 5.2 |
| Frontend | Django templates, Bootstrap 5.3, vanilla JavaScript, responsive design with light/dark themes |
| Database | SQLite |
| AI / ML | scikit-learn (text vectorisation, logistic regression, Isolation Forest), pandas, NumPy, pypdf; optional sentence-transformers (`all-MiniLM-L6-v2`) |
| Quality | 482 automated tests (unit, integration, end-to-end user journeys, role-based access) |
| Deployment | Production settings from environment variables, HTTPS, health check endpoint, PythonAnywhere guide |

## Architecture

The project is split into focused Django apps:

| App | Responsibility |
|---|---|
| `accounts` | Users, the five roles, profiles, companies, dashboards and analytics |
| `offres` | Offers, offer wizard and approval |
| `candidatures` | Applications and decisions |
| `pfe` | Projects, lifecycle (state machine), deliverables and versions, follow-up, internship evaluation |
| `soutenances` | Rooms, time slots, defense scheduling, conflict detection, grading |
| `documents` | Official documents generation and agreement approval |
| `notifications` | In-app notifications |
| `journal` | Audit log of critical actions |
| `ia` | AI service: task queue and worker, models, results, model versions, data quality |

The AI engine (`ia/moteur/`) is independent from Django: it takes text in and returns numbers, so it could run in a separate process or on another machine. The web app only enqueues tasks and reads stored results.

## Technical details

### Request flow and AI pipeline

```mermaid
flowchart LR
    U[Browser] -->|HTTPS| V[Django views]
    V -->|read / write| DB[(SQLite)]
    V -. model saved .-> S[Django signals]
    S -->|enqueue task| Q[(AI task queue<br/>TacheIA)]
    W[AI worker<br/>ia_worker] -->|pick task| Q
    W --> E[AI engine<br/>ia/moteur]
    E -->|score + justification<br/>+ confidence| R[(ResultatIA<br/>+ VersionModele)]
    V -->|read stored results| R
```

- **Event-driven**: Django signals (`ia/signaux.py`) enqueue an AI task whenever a CV, offer, application, deliverable or evaluation changes. Pages never call a model directly; they only read stored results.
- **Task queue in the database** (`TacheIA`): each task has a deduplication key (an identical waiting task is reused), a status, a result and an attempt counter. A failed task is retried up to 3 times, then marked as failed with its error, without ever breaking a page.
- **Three execution modes** (`PFE_IA_MODE`): `worker` (a separate `manage.py ia_worker` process, for production), `thread` (a background thread, for development) and `sync` (inline, for tests).
- **Traceability**: every result (`ResultatIA`) stores its score, a human-readable justification, a confidence level and a link to the model version (`VersionModele`: model name, library version, parameters and a fingerprint). Changing a parameter creates a new version; old results are kept.

### AI models

| Feature | Approach |
|---|---|
| Skill extraction | Dictionary of ~90 skills with their variants (e.g. « postgres » → SQL), whole-word matching, text extracted from PDF CVs with pypdf |
| Text vectors | Sentence embeddings (`all-MiniLM-L6-v2`) when installed, otherwise scikit-learn hashed word and bigram vectors; e-mails, phone numbers and links stripped first |
| Compatibility score | 65 % share of required skills the student has + 35 % cosine similarity between CV and offer texts |
| Recommendations / ranking | Compatibility score with explained bonuses (student's field, recent offer, close deadline); offers below 20 % are never recommended |
| Report similarity | Share of 5-word sequences (shingles) found in another report; close passages located with sliding 40-word windows |
| Delay risk | Explainable rules (days since last upload, corrections requested, time in progress, low internship evaluation), combined with a logistic regression once at least 20 graded projects exist |
| Anomaly detection | Explainable rules (identical CV or cover letter, 5+ applications in 24 h, empty CV, very short letter), combined with an Isolation Forest once at least 30 applications exist |
| Data quality & privacy | Before every export: no personal data (export refused otherwise), k-anonymity (k = 3), missing values, duplicates, impossible values, class balance |

### Project lifecycle (state machine)

Project statuses can only change through the transitions declared in `pfe/workflow.py`; each transition has a guard, and every change is recorded in the status history.

```mermaid
stateDiagram-v2
    [*] --> EN_ATTENTE
    EN_ATTENTE --> EN_COURS: affecter (a supervisor takes charge)
    EN_COURS --> EN_ATTENTE: liberer
    EN_COURS --> TERMINE: terminer (at least one approved deliverable)
    TERMINE --> EN_COURS: rouvrir
    TERMINE --> PLANIFIE: planifier (defense scheduled)
    PLANIFIE --> SOUTENU: soutenir (defense held)
    SOUTENU --> [*]
```

Students can upload deliverables only while the project is waiting or in progress; the jury can grade only once the defense is scheduled.

### Security and access control

- **Role-based access**: every view is protected by a `role_required(...)` decorator or a `RoleRequiredMixin`; object-level checks then return **403** when a user reaches data that is not theirs (e.g. another supervisor's report analysis).
- **Uploaded files** (CVs, reports, attachments) are served only to signed-in users; state-changing actions are POST-only and CSRF-protected.
- **Production hardening**: the app refuses to start without its own secret key; HTTPS redirect, secure session and CSRF cookies, HSTS, restricted allowed hosts. `manage.py check --deploy` passes with no warning (enforced by an automated test).
- **Audit log**: logins, permission changes, decisions, defenses and documents are written to a read-only action log (never edited or deleted by the app), exportable as CSV.

### HTTP endpoints

The application is server-rendered; its main routes are grouped by module:

| Prefix | Module | Examples |
|---|---|---|
| `/accounts/` | Authentication, profiles, dashboards | `login/`, `register/`, `profil-etudiant/`, `dashboard/`, `pilotage/` |
| `/offres/` | Offers | `nouvelle/` (wizard), `<id>/`, `a-valider/`, `<id>/valider/` |
| `/candidatures/` | Applications | `offre/<id>/postuler/`, `recues/`, `<id>/accepter/`, `<id>/refuser/` |
| `/pfe/` | Projects and deliverables | `mon-pfe/`, `<id>/deposer/`, `livrables/<id>/valider/`, `affectations/<id>/prendre/`, `<id>/suivi/` |
| `/soutenances/` | Defenses | `planning/`, `planifier/`, `conflits/`, `notes/<id>/`, `<id>/convocation/` |
| `/documents/` | Official documents | `projet/<id>/generer/<type>/`, `<id>/valider/` |
| `/ia/` | AI service | `service/`, `resultats/`, `versions/`, `qualite/`, `anomalies/`, `similarite/livrable/<id>/` |
| `/journal/` | Action log | search and filters (`q`, `categorie`, `action`, `role`, `du`, `au`), CSV export with `?format=csv` |

JSON endpoints:

| Method | Endpoint | Access | Response |
|---|---|---|---|
| `GET` | `/sante/` | Public | Health check: `{"application": "ok", "base": "ok"}` (HTTP 503 if the database is down) |
| `GET` | `/ia/taches/<id>/` | Task owner or admin | AI task status: `id`, `type`, `statut`, `resultat`, `terminee` |
| `POST` | `/accounts/theme/` | Signed-in user | Saves the light/dark theme and accent colour |

### Performance

List pages load related data with `select_related` / `prefetch_related` and aggregate in SQL, so the number of database queries stays constant whatever the volume (e.g. 39 → 7 queries on the supervisor's project list). Automated tests assert these query counts to prevent regressions.

### Configuration

All production settings come from environment variables (or a `.env` file on the server); without them, development defaults apply.

| Variable | Purpose |
|---|---|
| `DJANGO_DEBUG` | `0` in production |
| `DJANGO_SECRET_KEY` | Required in production |
| `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` | Allowed domains |
| `DJANGO_DB_PATH` | Location of the SQLite database |
| `DJANGO_SSL_REDIRECT`, `DJANGO_HSTS_SECONDS` | HTTPS settings |
| `PFE_IA_MODE` | `worker`, `thread` or `sync` |
| `PFE_IA_EMBEDDINGS` | `1` to use sentence embeddings |

### Management commands

| Command | Purpose |
|---|---|
| `ia_worker` | Runs the AI task queue (production process) |
| `ia_indexer` | Analyses all offers, CVs and profiles right away |
| `ia_exporter_donnees` | Exports the anonymised datasets after quality and privacy checks |
| `ia_purger` | Deletes finished AI tasks older than 90 days |
| `generate_data` | Generates a large, realistic dataset for load testing |

### Testing

482 automated tests built with Django's test framework: unit tests (models, AI engine, state machine), view and permission tests for every role, end-to-end user journeys through the real pages (from an offer to a defense grade), an access matrix that opens every page with every role, and query-count tests.

## Getting started

```bash
git clone https://github.com/jihen22/internship-management-platform.git
cd internship-management-platform

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Then open http://127.0.0.1:8000/.

Optional, for meaning-aware embeddings:

```bash
pip install -r requirements-ai.txt
# then start the server with the environment variable PFE_IA_EMBEDDINGS=1
```

Run the test suite:

```bash
python manage.py test --parallel 4
```

Deployment instructions are in [DEPLOY.md](DEPLOY.md).

## Documentation

- [Technical documentation](docs/ARCHITECTURE.md) — data model, project lifecycle, business rules, AI service
- [User manual](docs/MANUEL_UTILISATEUR.md) — step-by-step guide for each role
- [Deployment guide](DEPLOY.md)
- [Contributing](CONTRIBUTING.md)

*(Documentation is written in French.)*

## Team

Built in an agile (Scrum) team of three as part of the engineering cycle at **Tek-Up** (Development Project module):

- **Jihen Messaoud** — full-stack development and AI
- **Ilyas Aljane** — analysis and design
- **Cyrine Bahri** — analysis and design
