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
