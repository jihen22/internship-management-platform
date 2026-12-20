# Progress: backlog status

Audit date: 2026-11-28. Last update: item 39 done (2026-12-20).
Rules: CLAUDE.md and BACKLOG.md as of this date (items 1–39, 168 jours-homme, SQLite, no Docker).
Method: I read the code only and changed nothing.

## Tests

`python manage.py test` → **Ran 482 tests, OK** (0 failures, 0 errors), full run on 2026-12-20.

| App | Tests |
|---|---|
| accounts | 74 (51 in `tests.py` + 17 in `test_pilotage.py` + 6 in `test_generate_data.py`) |
| pfe | 124 (30 in `tests.py` + 27 in `test_workflow.py` + 11 in `test_charge.py` + 19 in `test_suggestion.py` + 16 in `test_versions.py` + 10 in `test_suivi.py` + 11 in `test_stage_pro.py`) |
| soutenances | 79 (17 in `tests.py` + 25 in `test_salles_creneaux.py` + 21 in `test_conflits.py` + 16 in `test_convocation.py`) |
| notifications | 10 |
| candidatures | 3 |
| offres | 41 |
| documents | 29 |
| journal | 9 |
| ia | 98 (13 in `tests.py` + 12 `test_indexation` + 7 `test_score` + 8 `test_explication` + 5 `test_classement` + 7 `test_recommandation` + 8 `test_donnees` + 5 `test_versions` + 9 `test_qualite` + 7 `test_similarite` + 10 `test_risque` + 7 `test_anomalies`) |
| crud (whole platform) | 15 (3 in `test_parcours.py` + 7 in `test_deploiement.py` + 5 in `test_recette.py`) |

## Definition of done (CLAUDE.md)

1. Models + migrations · 2. Views, URLs, templates · 3. Access limited to the right role(s) · 4. Responsive (Bootstrap) · 5. At least one automated test covers the main case.

Shared proof for criteria 3 and 4, which every item below relies on:
- Roles: `accounts/mixins.py` (`RoleRequiredMixin`, `role_required`)
- Bootstrap 5.3.3: `templates/base.html:13`

For criterion 5, a test only counts when it checks the item's main behaviour. A test that only checks the page loads does not count.

## Jours-homme

| | Done | Total | % |
|---|---|---|---|
| All items | **168 j** | 168 j | **100.0 %** |
| Non-AI items | **115 j** | 115 j | **100.0 %** |

DONE items: 1 (5 j) + 2 (2 j) + 3 (3 j) + 4 (2 j) + 5 (3 j) + 6 (4 j) + 7 (4 j) + 8 (2 j) + 9 (3 j) + 10 (6 j) + 11 (4 j) + 12 (4 j) + 13 (3 j) + 14 (6 j) + 15 (3 j) + 16 (2 j) + 17 (5 j) + 18 (2 j) + 19 (6 j) + 20 (5 j) + 21 (5 j) + 22 (2 j) + 23 (3 j) + 24 (5 j) + 25 (5 j) + 26 (8 j) + 27 (4 j) + 28 (3 j) + 29 (4 j) + 30 (8 j) + 31 (8 j) + 32 (6 j) + 33 (3 j) + 34 (4 j) + 35 (6 j) + 36 (6 j) + 37 (5 j) + 38 (4 j) + 39 (5 j) = 168 j.
PARTIAL items count for 0 j.

## Summary

| Status | Count | Items |
|---|---|---|
| DONE | 39 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39 |
| PARTIAL | 0 | — |
| NOT STARTED | 0 | — |
| **Total** | **39** | |

## Detail per item

| ID | Item (short) | j | Type | Status | Proof (files) | What's missing |
|---|---|---|---|---|---|---|
| 1 | Sign up / log in by role | 5 | Web | **DONE** | `accounts/models.py` (`User.role`, `get_dashboard_url`), `accounts/forms.py` (`StudentRegistrationForm`, `EncadrantProRegistrationForm`), `accounts/views.py:29-64` (login → role dashboard, student sign-up, company-supervisor sign-up), `accounts/urls.py`, `templates/accounts/login.html`, `register.html`. Tests: `accounts/tests.py:375-454` (`RegistrationTests`, 8 tests: sign-up then login for both roles, no role escalation, password mismatch, unique username, required company fields, wrong password) and `accounts/tests.py:121-138` (login redirect by role) | — Academic supervisors, admin and jury have no self sign-up by design: the admin creates them (Django admin or `create_demo_users`). |
| 2 | View / edit my profile | 2 | Web | **DONE** | One « Mon profil » page for every role: identity (first name, last name, email), password, appearance (`accounts/views.py:161-230`: shared `_gerer_sections`, `preferences`, `profil_encadrant_pro`; `templates/accounts/preferences.html`). Company supervisors keep their richer page with company details; students also edit their student profile (`profil_etudiant`); academic supervisors see their field and capacity read-only. Tests: `accounts/tests.py:457` (`ProfileEditTests`, 9 tests: identity and password for each of the 5 roles, wrong current password, invalid email, no role change, login required) | — |
| 3 | Company supervisor publishes an offer | 3 | Web | **DONE** | `offres/models.py`, `offres/migrations/0001_initial.py`, `offres/views.py:73-133`, `offres/urls.py`, `templates/offres/offre_form.html`, `mes_offres.html`, test `candidatures/tests.py:34-50` | Publication goes through approval, see item 4. |
| 4 | Academic supervisor approves offers in their field | 2 | Web | **DONE** | Field: `Domaine` choices + `User.domaine` (`accounts/models.py:9-16, 58-64`, migration `accounts/migrations/0007_user_domaine.py`), `Offre.domaine` (`offres/models.py:31-37`, migration `offres/migrations/0002_offre_domaine.py`), required in `offres/forms.py`. Approval: `offres/views.py:141-192` (`offres_a_valider_pour`, queue + approve + refuse limited to `ENCADRANT_ACAD`, own field only, owner notified). Screens: `templates/offres/offres_a_valider.html`, `_sidebar.html`, `dashboards/encadrant_acad.html`. Tests: `offres/tests.py` (9 tests), `accounts/tests.py:25-66`, `candidatures/tests.py:34-60` | Offers created before this change have no field: every academic supervisor sees them. A supervisor's field is set in the Django admin (their own profile page can't edit it yet, see item 2). |
| 5 | Student searches / views offers | 3 | Web | **DONE** | `offres/views.py:22-72` (`OffreListView`: published offers only, search `q` on title/description/skills, `type` filter, pagination by 9; `OffreDetailView`: published offers only, « déjà postulé » flag), `templates/offres/offre_list.html`, `offre_detail.html`. Tests: `offres/tests.py:125-209` (`OffreSearchTests`, 10 tests: search by each field, type filter + search, pagination keeps the search, URL-encoded search, detail page, unpublished offers return 404, student only) | — |
| 6 | Apply with CV + cover letter | 4 | Web | **DONE** | `candidatures/models.py` (CV, letter, unique student+offer), `candidatures/migrations/0001_initial.py`, `candidatures/views.py:32-69`, `templates/candidatures/candidature_form.html`, tests `candidatures/tests.py:58-100` | — |
| 7 | Track my application + notifications | 4 | Web | **DONE** | `candidatures/views.py:20-29, 98-125`, `templates/candidatures/mes_candidatures.html`, `notifications/models.py`, `notifications/services.py`, `notifications/views.py`, `notifications/context_processors.py`, tests `notifications/tests.py:38-130` | In-app notifications only, no email (not required). |
| 8 | Company supervisor sees applications received | 2 | Web | **DONE** | `candidatures/views.py:76-125` (list, filter by offer, accept/refuse), `templates/candidatures/candidatures_recues.html`, tests `candidatures/tests.py:76-81`, `notifications/tests.py:71-90` | — |
| 9 | Anonymised data collection for AI | 3 | AI | **DONE** | `ia/donnees.py` (datasets `candidatures` and `projets`; HMAC-SHA256 pseudonyms keyed by the secret key; no name, e-mail, phone, free text or file; dates as months or durations; grades rounded to the half point; `caracteristiques_projet` shared with the risk model; CSV and pandas DataFrame), model `JeuDeDonnees` (migration `ia/migrations/0004_jeudedonnees.py`, files stored outside MEDIA_ROOT in `ia_donnees/`, SHA-256 fingerprint), task `exporter_donnees`, command `manage.py ia_exporter_donnees`, admin page « Données anonymisées » (`ia:donnees`: preview of both datasets, export through the queue, download by the admin only; `templates/ia/donnees.html`). Tests: `ia/test_donnees.py` (8 tests) | — |
| 10 | Academic supervisor assigns a PFE (+ suggestion by field/workload) | 6 | Mixed | **DONE** | Project field: `ProjetPFE.domaine` (`pfe/models.py:45-51`, migrations `pfe/migrations/0004_projetpfe_domaine.py` + `0005_domaine_depuis_offre.py`), required when a student declares a project (`pfe/forms.py`), copied from the offer for an accepted application (`pfe/views.py:96`). Suggestion: `pfe/suggestion.py` (`suggerer_encadrants`: same field + free places, score /100 with reasons; `raison_refus`; **empty AI hook `ajuster_par_ia`**). Rules: field + capacity enforced in the `affecter` guard (`pfe/workflow.py:37`) and in the creation form (`ProjetEncadrantForm.clean`, offers limited to the supervisor's field). Screen: `pfe/views.py:220-254`, `templates/pfe/affectations.html` (field, suggested supervisors with scores and reasons, « Suggéré pour vous » first, locked button with reason, capacity / missing-field alerts). Tests: `pfe/test_suggestion.py` (19 tests) | AI part (re-ranking, explanations) waits for the `ia` app: items 24–27 plug into `ajuster_par_ia`. |
| 11 | Discussion space between student and supervisor | 4 | Web | **DONE** | Models: `MessageSuivi` (project, author, text, optional attachment ≤ 10 MB, date) and `LectureSuivi` (last read per person) in `pfe/models.py`, migration `pfe/migrations/0007_espace_de_suivi.py`. Rules: `pfe/suivi.py` (participants = the student and their academic supervisor; unread counts in one query). Page: `pfe/views.py` (`espace_suivi`: conversation + send, the other participant notified, opening marks as read), URL `pfe:suivi`, `templates/pfe/suivi.html`; buttons with unread counts on « Mon PFE » and per student in « Mes étudiants ». Tests: `pfe/test_suivi.py` (10 tests) | — (since item 15 the company supervisor of the offer takes part too). |
| 12 | Upload deliverables with version history | 4 | Web | **DONE** | Model: `Livrable.version` + `version_precedente` (one-to-one chain), status « Remplacé avant relecture », `dernieres_versions()`, `regrouper_versions()` (`pfe/models.py:124-210`, migration `pfe/migrations/0006_versions_livrables.py`). New version: `pfe/views.py:162` (`nouvelle_version`, student only, latest version only, uploads open, supervisor notified), URL `pfe:nouvelle_version`, `NouvelleVersionForm`. Review limited to the latest version waiting for review (`pfe/views.py:23`). Screens: versions + history on `templates/pfe/mon_pfe.html`, `deposer_livrable.html` (current version + feedback), previous version shown in `livrables_a_valider.html`. Tests: `pfe/test_versions.py` (16 tests) | — |
| 13 | Approve a deliverable / ask for a correction | 3 | Web | **DONE** | `pfe/views.py:19-53, 153-190`, `pfe/urls.py`, `templates/pfe/livrables_a_valider.html`, tests `pfe/tests.py:187-233` | — |
| 14 | PFE lifecycle state machine | 6 | Web | **DONE** | States `EN_ATTENTE → EN_COURS → TERMINE → PLANIFIE → SOUTENU` (`pfe/models.py:10-17`), initial state + history on creation (`pfe/models.py:61-72`), `HistoriqueStatut` (`pfe/models.py:86-113`), migrations `pfe/migrations/0002_cycle_de_vie.py` and `0003_statuts_existants.py` (converts existing projects). Transitions, guards and atomic conditional update: `pfe/workflow.py` (`TRANSITIONS`, `appliquer`, `peut`). Wired into: claim/release (`pfe/views.py:240, 265`), finish/reopen (`pfe/views.py:311-349`, academic supervisor only), upload closed after « terminé » (`pfe/views.py:116`), scheduling only of finished projects (`soutenances/forms.py:38-42`, `soutenances/views.py:208`), grading only once planned and auto « soutenu » after the last grade (`soutenances/views.py:35-50, 136`). Screens: stepper + history in `templates/pfe/mon_pfe.html`, buttons in `templates/pfe/mes_etudiants.html`. Tests: `pfe/test_workflow.py` (27 tests) | — (status is read-only in the Django admin on purpose: it only changes through `pfe/workflow.py`). |
| 15 | Company supervisor follows progress + evaluates the internship | 3 | Web | **DONE** | Follow-up: `pfe/stage.py` (`projets_du_pro`: projects from the supervisor's offers; `raison_pas_d_evaluation`), `pfe/views.py` (`mes_stagiaires`: each intern's stage of the lifecycle, latest deliverables with download, academic supervisor, defense, agreement, unread messages), URL `pfe:mes_stagiaires`, `templates/pfe/mes_stagiaires.html`, sidebar and dashboard (interns, evaluations to do). The company supervisor joins the project's follow-up space (`pfe/suivi.py`: participants = student, academic supervisor, company supervisor of the offer). Evaluation: `EvaluationStage` (5 criteria /5, proposed grade /20, strengths, improvements, recommendation; one per project) in `pfe/models.py`, migration `pfe/migrations/0008_evaluation_stage.py`; `evaluer_stage` (only the offer's company supervisor, from « Terminé » until the defense, then frozen; student and academic supervisor notified), `templates/pfe/evaluer_stage.html`; shown read-only on Mon PFE, in the jury's defense file and as a badge in « Mes étudiants » (`templates/pfe/_evaluation_stage.html`). Tests: `pfe/test_stage_pro.py` (11 tests) | — The proposed grade is advisory: the jury still sets the defense grade. |
| 16 | Academic supervisor sees their workload | 2 | Web | **DONE** | Capacity: `User.capacite_encadrement` (`accounts/models.py:66-71`, migration `accounts/migrations/0008_user_capacite_encadrement.py`, editable in the Django admin). Workload service: `pfe/charge.py` (`charge_encadrant`, `annoter_charge` for item 10, `niveau`). Page: `pfe/views.py:168` (`ma_charge`, academic supervisor only), URL `pfe:ma_charge`, `templates/pfe/ma_charge.html` (gauge vs capacity, overload alert, breakdown by status, deliverables to review / in correction, per-student follow-up, upcoming defenses). Also on `templates/accounts/dashboards/encadrant_acad.html` and in the sidebar. Tests: `pfe/test_charge.py` (11 tests) | — (capacity is set by the admin; the supervisor only reads it). |
| 17 | Admin generates documents (agreement, certificate, minutes) | 5 | Web | **DONE** | App `documents`: `Document` model (type, project, unique reference `CONV/ATT/PV-<year>-<n>`, version, frozen data `donnees`, who and when; one per project and type) + migration `documents/migrations/0001_initial.py`. Rules and data: `documents/services.py` (agreement only for a project from a company offer; certificate and minutes only once « Soutenu » and graded; grade band and decision; regenerating keeps the reference, next version). Pages: `documents/views.py` (`liste` + `generer_document`: admin only, people concerned notified; `voir`: admin, student and academic supervisor see all, company sees the agreement, the defense's jury sees the minutes), templates `templates/documents/` (printable, « Imprimer / Enregistrer en PDF »). Links: admin menu and dashboard, « Mes documents » on Mon PFE, minutes in the jury's defense file. Tests: `documents/tests.py` (16 tests) | No server-side PDF file: the browser's print-to-PDF is used, as for the defense notice (no new dependency). Company approval of the agreement is item 18. |
| 18 | Company supervisor approves the generated agreement | 2 | Web | **DONE** | Model: `Document.validation` (À valider / Validée / Modification demandée), `commentaire_entreprise`, `valide_par`, `valide_le` + migration `documents/migrations/0002_validation_entreprise.py` (existing agreements → « À valider »). Rules: `documents/services.py` (`peut_valider`: only the offer's company supervisor, while « À valider »; `valider` / `demander_modification`: conditional updates; approved = locked, can't be regenerated; regenerating after a change request → « À valider » again). Pages: `documents/views.py` (`mes_conventions`, `valider_convention`, `demander_modification_convention`, company only, POST), `templates/documents/mes_conventions.html`, decision box and approval stamp in `convention.html`, status and comment in the admin list, reminder on the company dashboard, sidebar link. Admins, student and academic supervisor notified. Tests: `documents/tests.py` (`AgreementApprovalTests`, 10 tests) | — |
| 19 | Plan defenses (juries, rooms, time slots) | 6 | Web | **DONE** | Models: `Salle` and `Creneau` (end after start, unique), `Soutenance.creneau` / `Soutenance.salle` foreign keys (`soutenances/models.py:8-110`), migration `soutenances/migrations/0002_salles_creneaux.py` (converts existing defenses: room names → rooms, dates → 1-hour slots). Rooms and slots page (admin only): `soutenances/views.py:277-347` (`ressources`, `basculer_salle`, `supprimer_creneau`), `templates/soutenances/ressources.html` (add / deactivate rooms, add one slot, generate a day of slots with duration and break). Planning: `SoutenanceForm` (finished project + upcoming slot + active room + jury), `soutenances/views.py:183-232` (grid per day: slots × rooms), `templates/soutenances/planning.html`, `planifier.html`. Tests: `soutenances/test_salles_creneaux.py` (21 tests) | Double bookings (same room / jury / student in one slot) are item 20. |
| 20 | Detect / fix scheduling conflicts | 5 | Web | **DONE** | Detection: `soutenances/conflits.py` (`conflits_pour`: same room or same jury member in overlapping slots; `detecter_conflits`: whole upcoming planning; `alternatives`: free slot + room for the whole jury, closest first). Prevention: `SoutenanceForm.clean` refuses a conflicting plan or change and the page proposes alternatives (`soutenances/forms.py:54`, `soutenances/views.py:281`). Resolution: `modifier_soutenance` (move / change jury, participants notified, only « soutenance planifiée »), `deplacer_soutenance` (one-click move to a suggestion, re-checked), `conflits` page (`soutenances/views.py:300-370`, `templates/soutenances/conflits.html`). Visibility: conflict cells and badges in `templates/soutenances/planning.html`, alert with count on the planning page and the admin dashboard. Tests: `soutenances/test_conflits.py` (21 tests) | — |
| 21 | Jury: notice, schedule, reports, grades | 5 | Web | **DONE** | Notice: `soutenances/views.py:95` (`convocation`: printable notice with reference, date and time range, room, project, supervisor, jury, instructions; open to that defense's jury, student and the admin), `templates/soutenances/convocation.html`, print styles in `accounts/static/css/theme.css`. Reports: `soutenances/views.py:111` (`dossier`: project + latest version of each deliverable with status and download, jury of that defense and admin only), `templates/soutenances/dossier.html`. Schedule: `mes_soutenances` (links to notice and file). Grades: `saisir_notes` (items 14, 19). Tests: `soutenances/test_convocation.py` (12 tests) | — |
| 22 | Student: defense schedule + notice | 2 | Web | **DONE** | Schedule: `soutenances/views.py` (`ma_soutenance`), `templates/soutenances/ma_soutenance.html` (date and time range, room, jury, average) with a « Ma convocation » button. Notice: same printable `convocation` as item 21 with student instructions; a student can only open their own. The planning notification says the notice is available. Tests: `soutenances/test_convocation.py` (`StudentDefenseTests` + student notice test) | — |
| 23 | Log of critical actions | 3 | Web | **DONE** | App `journal`: `EntreeJournal` (date, person and their role at that time, action, object, description, IP address, details) + migration `journal/migrations/0001_initial.py`; `journal/services.py` (`enregistrer`, never blocks the action), `journal/middleware.py` (current request for the IP), `journal/signaux.py` (logins, failed logins without the password, logouts, changes of role / staff / superuser / active from any page including the Django admin). Recorded actions: password changes, offer approval and refusal, application decisions, every project status change (`pfe/workflow.py:appliquer`), deliverable reviews, internship evaluations, defense planning / changes / moves, grades, document generation, agreement approval and change requests. Page: `journal/views.py` (admin only, filters by category, action, role, dates and text, 50 per page, CSV export, figures for 24 h), URL `journal:journal`, `templates/journal/journal.html`, sidebar link; read-only in the Django admin (no add, change or delete). Tests: `journal/tests.py` (9 tests) | — |
| 24 | Standalone async AI service | 5 | AI | **DONE** | New app `ia`: engine without Django (`ia/moteur/`: `texte.py`, `vecteurs.py` with minilm → scikit-learn → plain-Python fallback), task queue `TacheIA` (`ia/models.py`, migration `ia/migrations/0001_initial.py`), asynchronous call `ia/file.py` (`soumettre`: thread after commit / separate worker / sync; claim, retries, failures never break a page), task registry `ia/taches.py`, worker `manage.py ia_worker`, admin page « Service IA » (`ia/views.py`, `ia/urls.py`, `templates/ia/service.html`), settings `PFE_IA_MODE`. Tests: `ia/tests.py` (13 tests: queue doesn't block, worker runs it, thread after commit, sync, dedup, unknown type, failure + retries, single claim, fallback without library, fallback when model crashes, admin only, diagnostic, private task status) | — |
| 25 | Extract skills from CVs + embeddings | 5 | AI | **DONE** | Engine: `ia/moteur/competences.py` (skill dictionary with ~90 skills and their spellings, whole-word search, offers' skills added as vocabulary), `ia/moteur/documents.py` (text of PDF/DOCX/TXT files), `ia/moteur/vecteurs.py`. Django side: model `Vecteur` (migration `ia/migrations/0002_vecteur.py`), `ia/indexation.py` (texts of offers, CVs and student profiles; skip when the text hasn't changed), tasks `indexer_offre/candidature/etudiant/tout`, signals `ia/signaux.py` (re-index on save, through the queue), command `manage.py ia_indexer`. Screens: detected skills on « Mon profil étudiant » with « Ajouter à mon profil » (`ia:ajouter_competences`), skill chips per CV on « Candidatures reçues ». Tests: `ia/test_indexation.py` (12 tests) | — |
| 26 | CV–offer match score shown to the student | 8 | Mixed | **DONE** | Engine `ia/moteur/score.py` (65 % skill coverage with synonyms + 35 % CV/offer text proximity, calibrated per vector model). `ia/score.py` (reads stored vectors, 2 queries per page, queues missing ones). `offres/correspondance.py`: `score_ia()` now returns the AI score, falls back to the simple score when vectors are missing or the AI fails; `offres/views.py` passes the student. Screens: `offre_detail.html` (AI breakdown: skills profile + CV, text proximity), `_carte_offre.html` (AI badge), sort « Meilleure correspondance » uses the AI score. Demo data: fictitious CV texts in `seed_demo`, `generate_data`, indexing at the end of `seed_demo`/`seed_showcase`/`generate_data`. Tests: `ia/test_score.py` (7 tests) | — |
| 27 | Explanation + confidence score | 4 | AI | **DONE** | Engine `ia/moteur/explication.py` (sentences a person can check + confidence 0-100 from data and model quality, levels élevée/moyenne/faible). Model `ResultatIA` (migration `ia/migrations/0003_resultatia.py`: type, subject, target, score, confidence, justification, details, model, version), `ia/resultats.py` (`enregistrer`: new row only when the score or model changes = history). Offer page « Pourquoi ce score ? » (`templates/ia/_justification.html`, reused by items 28-32), results stored when shown (`ia/score.py: journaliser`), simple score explained too. Admin page « Résultats et justifications » (`ia:resultats`, `templates/ia/resultats.html`). Tests: `ia/test_explication.py` (8 tests) | — |
| 28 | Rank applications by relevance | 3 | AI | **DONE** | `ia/classement.py` (relevance of each application = compatibility of *its* CV + cover letter + profile skills with the offer, justification and confidence, results stored as `CLASSEMENT`, missing vectors queued). `candidatures/views.py` (`CandidaturesRecuesListView`: sort « Pertinence (IA) » by default, « Date de réception » kept), `templates/candidatures/candidatures_recues.html` (score badge, trophy on rank 1, « Pourquoi cette pertinence ? » row). `ia/moteur/score.py`: a CV without any matching skill now counts as 0 % instead of « no score ». Tests: `ia/test_classement.py` (5 tests) | — |
| 29 | Recommend offers to the student | 4 | AI | **DONE** | Engine `ia/moteur/recommandation.py` (compatibility + explained bonuses: same field +8, new +4, deadline within 7 days +3; minimum relevance 20). `ia/recommandation.py` (open offers not applied to yet, student's field from their « filière », results stored as `RECOMMANDATION`). Screens: « Recommandées pour vous » on the student dashboard (`accounts/views.py`, `dashboards/etudiant.html`) and on top of the offers list when nothing is filtered (`offres/views.py`, `offre_list.html`), with « Pourquoi cette offre ? » (`templates/ia/_recommandations.html`). Tests: `ia/test_recommandation.py` (6 tests) | — |
| 30 | Report similarity | 8 | AI | **DONE** | Engine `ia/moteur/similarite.py` (5-word shingles: share of the report found in another report; vocabulary proximity; close passages = 40-word windows overlapping ≥ 50 %, best non-overlapping ones kept; justification and confidence). Model `TexteLivrable` (migration `ia/migrations/0007_textelivrable.py`: text extracted once per deliverable). `ia/similarite.py` (corpus = latest version of the other projects' deliverables, result stored as `SIMILARITE` with sources and passages), task `analyser_similarite` queued at each upload (`ia/signaux.py`). Screens: « Similarité » column on « Livrables à valider » (`pfe/views.py`, `livrables_a_valider.html`), page `ia:similarite_livrable` (score, closest reports, passages side by side, « Relancer l'analyse »), restricted to the project's academic supervisor and the admin. Tests: `ia/test_similarite.py` (7 tests) | — |
| 31 | Risk indicator (delay/difficulty) | 8 | AI | **DONE** | Engine `ia/moteur/risque.py` (explainable rules: days without upload, no upload since the start, deliverables sent back, long time « en cours », low company evaluation; scikit-learn logistic regression learned from finished projects when ≥ 20 graded projects with both outcomes, blended 60/40 with the rules, its strongest factors explained; levels faible/modéré/élevé; confidence). `ia/risque.py` (model saved as a file shared by the worker and the web, pages only read, results stored in bulk by the task), `ia/resultats.py: enregistrer_lot`, `ia/donnees.py` (features from prefetched history), tasks `evaluer_risque` (on project, deliverable and evaluation changes) and `entrainer_risque` (on each new defense grade and at the end of the seeds), `ia/signaux.py`. Screens: « Risque » column with its factors on « Mes étudiants » (`pfe/views.py`, `mes_etudiants.html`), « Étudiants à suivre de près » on the academic supervisor's dashboard. Tests: `ia/test_risque.py` (10 tests) | — |
| 32 | Detect unusual applications | 6 | AI | **DONE** | Engine `ia/moteur/anomalies.py` (explainable rules: same CV as another student, same cover letter, 5+ applications in 24 h, empty/unreadable CV, very short letter; scikit-learn Isolation Forest on the application numbers from 30 applications; alert from 50/100). Model `AlerteAnomalie` (migration `ia/migrations/0008_alerteanomalie.py`: score, reasons, status à vérifier / fausse alerte / confirmée, comment, who verified and when). `ia/anomalies.py` (features from CV text and letter fingerprints, new alerts only, every score stored as `ANOMALIE`, admins notified), task `detecter_anomalies` (after each CV analysis), admin page « Candidatures à vérifier » (`ia:anomalies`, `templates/ia/anomalies.html`, sidebar link). Seeds: detection at the end of `seed_demo`/`seed_showcase`/`generate_data`; `seed_showcase` now also indexes for the AI and adds one fictitious suspicious application (Mehdi reuses Sami's demo CV and letter). Tests: `ia/test_anomalies.py` (7 tests) | — |
| 33 | Log model versions | 3 | AI | **DONE** | `ia/moteur/registre.py` (parameters of each model: engine version, weights, calibration, thresholds, bonuses; fingerprint of name + version + parameters). Model `VersionModele` + `ResultatIA.version_modele` (migration `ia/migrations/0005_versionmodele_resultatia_version_modele.py`, older results linked to a rebuilt version). `ia/resultats.py`: every stored result gets its exact version, a model change keeps the old results as history. Admin page « Versions des modèles » (`ia:versions`, `templates/ia/versions.html`: parameters, number of results, average confidence, first/last use), results filterable by version. Tests: `ia/test_versions.py` (5 tests) | — |
| 34 | Data quality / privacy for models | 4 | AI | **DONE** | Engine `ia/moteur/qualite.py` (checks: personal data in values and clear identifiers = blocking; k-anonymity k=3 on quasi-identifiers, missing values > 30 %, duplicates, negative values, class balance = warnings; `generaliser` turns the month of rare groups into the year). `ia/donnees.py` (`REGLES` per dataset, `preparer`, export refused on a blocking check). Model `ControleQualite` (migration `ia/migrations/0006_controlequalite.py`). `ia/qualite.py` (checks of every dataset, indexing coverage: offers/CVs analysed, unreadable CVs, vectors of an old model; purge of finished tasks after 90 days), task `controler_donnees`, command `manage.py ia_purger`. Admin page « Qualité et confidentialité » (`ia:qualite`, `templates/ia/qualite.html`). Tests: `ia/test_qualite.py` (9 tests) | — |
| 35 | Admin analytics dashboards (+ predictive indicators) | 6 | Mixed | **DONE** | Statistics: `accounts/analytique.py` (key figures, applications per month over 3/6/12 months, PFE projects by stage, projects and published offers by field, spread of defense averages, supervisor workload; AI hook `indicateurs_predictifs()`, filled since item 39 by `ia/pilotage.py`). Page: `accounts/views.py:139` (`pilotage`, admin only), URL `accounts:pilotage`, `templates/accounts/pilotage.html` + `templates/partials/_bar_list.html`, links in the sidebar and the admin dashboard. Tests: `accounts/test_pilotage.py` (14 tests: each figure on known data, empty platform, empty months, period filter, AI predictions shown when provided, admin only) | AI predictions come with the `ia` app (items 31, 35). |
| 36 | Fast, stable app (integration tests, optimisation, bug fixes) | 6 | Web | **DONE** | Integration test of the whole chain through the real pages and the 5 roles: `crud/test_parcours.py` (`ParcoursCompletTests`: offer → approval in the right field → search and application → acceptance → PFE created with the offer's field → suggested supervisor takes it → v1 corrected, v2 approved → « Terminer » → room and day of slots → planning → notices and defense file → both grades → « Soutenu », notifications and full status history checked). Query budgets: `QueryBudgetTests` (6 lists and the planning run the same number of queries for 3 or 12 projects / 2 or 10 defenses). Fixes from the audit: « Projets à encadrer » 39 → 7 queries (`pfe/views.py:293`), « Mes étudiants » 27 → 7 (`pfe/workflow.py:46`); error pages `templates/404.html`, `500.html`. 274 tests pass | — |
| 37 | Stable production URL | 5 | Web | **DONE** | Production settings from environment variables (`crud/env.py`, `crud/settings.py`: `DJANGO_DEBUG`, `DJANGO_SECRET_KEY` required in production, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_DB_PATH`, HTTPS/HSTS/secure cookies when not in debug, logging). `crud/urls.py`: health check `/sante/`, uploaded files behind sign-in. `DEPLOY.md`, `deploy/env.example`, `deploy/pythonanywhere_wsgi.py`. Tests: `crud/test_deploiement.py` (7 tests: env parsing, `check --deploy` passes in production mode, refusal without secret key, health check, media needs sign-in) | Creating the hosting account and putting it online needs a person: see « Needs Jane ». |
| 38 | Technical docs + user manual | 4 | Web | **DONE** | `docs/ARCHITECTURE.md` (stack, apps, roles and access control, data model diagram, PFE lifecycle diagram, business rules with their code location, notifications, AI extension points, development and migration rules), `docs/MANUEL_UTILISATEUR.md` (step-by-step use for each of the 5 roles + FAQ), both linked from `README.md` (install, demo data, accounts) and `CONTRIBUTING.md` | — (documentation task: the user-story criteria on models and tests don't apply; the content was checked against the code and URLs). |
| 39 | Final acceptance testing | 5 | Web | **DONE** | Acceptance checklist and report `docs/RECETTE.md` (each of the 39 items → how to check it by role and page → its automated proof → status; demo scenario; known limits; client sign-off table). Acceptance tests `crud/test_recette.py` (5 tests: each role opens its 38 pages, the 4 other roles and anonymous visitors are refused, public pages open, and the whole AI path through the real pages: CV upload → skills → AI score with justification → recommendations → ranking → anomaly alert to the admin → every result with a model version → anonymised data checked). Walkthrough of the 5 demo accounts on the demo data: 40/40 pages OK; browser check of the student AI screens. Item 35 predictive indicators now filled by the AI (`ia/pilotage.py`). Docs updated: `README.md`, `docs/ARCHITECTURE.md` §8, `docs/MANUEL_UTILISATEUR.md` | — (putting the site online needs a person: see « Needs Jane ») |

## What is left

All 39 items are DONE. The only open action is outside the code: putting the site online (see « Needs Jane » at the end).

## Change log

### Item 4: academic supervisor approves offers (done 2026-11-28)

Files changed:
- Models and migrations: `accounts/models.py`, `accounts/migrations/0007_user_domaine.py`, `offres/models.py`, `offres/migrations/0002_offre_domaine.py`
- Logic: `offres/forms.py`, `offres/views.py`, `offres/urls.py`, `accounts/views.py`, `accounts/admin.py`
- Templates: `templates/offres/offres_a_valider.html`, `offre_form.html`, `offre_detail.html`, `offre_list.html`, `templates/partials/_sidebar.html`, `templates/accounts/dashboards/admin.html`, `encadrant_acad.html`
- Demo data: `accounts/management/commands/create_demo_users.py`, `seed_demo.py`, `seed_showcase.py` (`encadrant_acad` = Data science et IA, `encadrant_acad2` = Génie logiciel)
- Tests: `offres/tests.py` (new), `accounts/tests.py`, `candidatures/tests.py`

What's left (outside item 4): academic supervisors can't edit their own field yet (item 2).

### Item 14: PFE state machine (done 2026-11-28)

Lifecycle: `EN_ATTENTE --affecter--> EN_COURS --terminer--> TERMINE --planifier--> PLANIFIE --soutenir--> SOUTENU`,
plus `liberer` (EN_COURS → EN_ATTENTE) and `rouvrir` (TERMINE → EN_COURS).

| Transition | Who triggers it | Guard |
|---|---|---|
| affecter | academic supervisor (« Prendre en charge ») | project has no supervisor yet |
| liberer | its academic supervisor (« Retirer ») | project is EN_COURS |
| terminer | its academic supervisor (« Terminer ») | ≥ 1 approved deliverable, none waiting for review |
| rouvrir | its academic supervisor (« Rouvrir ») | project is TERMINE (not yet scheduled) |
| planifier | admin, when scheduling the defense | project is TERMINE and has a defense |
| soutenir | automatic, after the last jury grade | every jury member has graded |

Files changed:
- Models and migrations: `pfe/models.py`, `pfe/migrations/0002_cycle_de_vie.py`, `pfe/migrations/0003_statuts_existants.py`
- State machine: `pfe/workflow.py` (new)
- Views and URLs: `pfe/views.py`, `pfe/urls.py`, `soutenances/views.py`, `soutenances/forms.py`, `pfe/admin.py`
- Templates: `templates/pfe/mon_pfe.html`, `mes_etudiants.html`, `affectations.html`, `templates/soutenances/planifier.html`, `templates/partials/_status_badge.html`
- Demo data: `accounts/management/commands/seed_showcase.py`
- Tests: `pfe/test_workflow.py` (new), `soutenances/tests.py` (fixtures follow the new rules)

Checked: migration run on a copy of the real database (5 projects converted as expected); student page checked in the browser on desktop and phone.

What's left (outside item 14): nothing blocks. Items 15, 17 and 22 can now rely on the project status.

### Item 16: academic supervisor's workload (done 2026-11-28)

- A project counts as **active** while it is « en cours », « terminé » or « soutenance planifiée ». Defended projects are shown apart.
- Load = active projects / `capacite_encadrement` (default 8, between 1 and 30, set by the admin in the Django admin).
- Gauge colour: green under 80 %, orange from 80 %, red at 100 %; an alert appears above capacity.

Files changed:
- Model and migration: `accounts/models.py`, `accounts/migrations/0008_user_capacite_encadrement.py`, `accounts/admin.py`
- Service: `pfe/charge.py` (new)
- View, URL, templates: `pfe/views.py`, `pfe/urls.py`, `templates/pfe/ma_charge.html` (new), `templates/partials/_sidebar.html`, `accounts/views.py`, `templates/accounts/dashboards/encadrant_acad.html`
- Tests: `pfe/test_charge.py` (new)

Checked: page and dashboard read in the browser with demo data (`encadrant_acad`: 1 / 8 active projects). The browser pane was hidden, so the layout was not checked visually; it uses the standard Bootstrap grid.

What's left (outside item 16): supervisors can't change their own capacity (admin only, by choice).

### Item 1: sign up / log in by role (done 2026-11-28)

The feature already existed; it lacked a test of the sign-up itself.

Files changed:
- Tests: `accounts/tests.py` (new `RegistrationTests`, 8 tests)

What's left (outside item 1): nothing.

### Item 5: students search and view offers (done 2026-11-28)

Writing the tests found two bugs, both fixed:
- **A student could open an unpublished offer by its URL** (draft, under review or refused): the detail page now only serves published offers (404 otherwise).
- **The search term was not URL-encoded in the pagination links**, so a search like « C++ & Qt » broke on page 2.

Files changed:
- `offres/views.py` (`OffreDetailView` limited to published offers)
- `templates/offres/offre_list.html` (`q|urlencode` in the pagination links)
- Tests: `offres/tests.py` (new `OffreSearchTests`, 10 tests)

What's left (outside item 5): nothing.

### Item 10: assign a PFE by field and workload (done 2026-11-28)

- Every project has a field: chosen by the student who declares it, taken from the offer for an accepted application, or the supervisor's field when they create it. Existing projects got their offer's field (migration 0005); the others stay without a field and remain open to every supervisor.
- **Suggestion** (web part, rule based): eligible supervisors have the project's field and free places. Score /100 = 60 for the field (30 if the project has no field) + up to 40 for free places / capacity. The top 3 are shown with their reasons.
- **Rules**: a supervisor can only take or create a project of their field, and only under their capacity (defended projects don't count). Enforced in the state machine guard, so every path applies it.
- **AI extension point**: `pfe.suggestion.ajuster_par_ia(projet, suggestions)` returns the ranking unchanged; the `ia` app will replace it (a test checks the hook is called with the ranking).

Files changed:
- Model and migrations: `pfe/models.py`, `pfe/migrations/0004_projetpfe_domaine.py`, `pfe/migrations/0005_domaine_depuis_offre.py`
- Suggestion and rules: `pfe/suggestion.py` (new), `pfe/workflow.py`, `pfe/forms.py`, `pfe/views.py`
- Templates: `templates/pfe/affectations.html`, `templates/pfe/projet_form.html`
- Demo data: `accounts/management/commands/seed_showcase.py` (fields of the demo projects)
- Tests: `pfe/test_suggestion.py` (new), `pfe/tests.py` (declaration now sends a field)

Checked: migrations on a copy of the real database; assignment page rendered for both demo supervisors (each sees their field's project suggested, the other one locked with its reason).

What's left (outside item 10): the AI re-ranking itself (items 24–27).

### Item 12: deliverables with version history (done 2026-11-28)

- Each upload is a version. « Nouvelle version » on a deliverable keeps its title, adds 1 to the version number and links to the previous version; every version keeps its file, status and supervisor comment.
- A version that was still waiting for review becomes « Remplacé avant relecture », so the supervisor only reviews the newest file. Reviewed versions keep their status as history.
- Only the latest version can get a new one (one-to-one link, so two uploads can't both create v2), and only while uploads are open (item 14).
- The supervisor can only approve / ask corrections on a latest version waiting for review. « Terminer » (item 14) and « Ma charge » (item 16) now count latest versions only.

Files changed:
- Model and migration: `pfe/models.py`, `pfe/migrations/0006_versions_livrables.py`, `pfe/admin.py`
- Views, forms, URLs: `pfe/views.py`, `pfe/forms.py`, `pfe/urls.py`, `pfe/workflow.py`, `pfe/charge.py`
- Templates: `templates/pfe/mon_pfe.html`, `deposer_livrable.html`, `livrables_a_valider.html`, `mes_etudiants.html`, `templates/partials/_status_badge.html`
- Tests: `pfe/test_versions.py` (new), `pfe/tests.py` (grouped deliverables)

Checked: migration on a copy of the real database (9 deliverables → v1, nothing lost); new version uploaded with demo data (`etudiant2`: v1 replaced, page shows v2 + history).

What's left (outside item 12): nothing.

### Item 19: defenses planned by room and time slot (done 2026-11-28)

- Rooms (`Salle`: name, building, capacity, available or not) and time slots (`Creneau`: start, end) are now data managed by the admin on « Salles et créneaux ».
- A whole day of slots can be generated at once (from / to, duration, break); existing slots are skipped. Unused slots can be deleted; used slots and rooms are protected.
- Planning a defense = a finished project + an upcoming slot + an available room + the jury. Participants are notified with the date and time range.
- The planning page shows one grid per upcoming day (slots × rooms, « Libre » where nothing is planned) above the full list.
- `soutenance.date` still gives the start (from the slot), so the student, jury and workload pages kept working; they now show the time range.

Files changed:
- Models and migration: `soutenances/models.py`, `soutenances/migrations/0002_salles_creneaux.py`, `soutenances/admin.py`
- Forms, views, URLs: `soutenances/forms.py`, `soutenances/views.py`, `soutenances/urls.py`, `pfe/charge.py`
- Templates: `templates/soutenances/ressources.html` (new), `planning.html`, `planifier.html`, `ma_soutenance.html`, `mes_soutenances.html`, `saisir_notes_list.html`, `templates/partials/_sidebar.html`, `templates/accounts/dashboards/admin.html`
- Demo data: `accounts/management/commands/seed_showcase.py` (4 rooms, slots of the existing defenses, a session of 6 slots two weeks ahead)
- Tests: `soutenances/test_salles_creneaux.py` (new), `soutenances/fabriques.py` (new test helpers), `soutenances/tests.py`, `pfe/test_charge.py`, `pfe/test_workflow.py`

Checked: migration on a copy of the real database (3 defenses → 3 rooms + 3 slots, same times); « Salles et créneaux », planning grid and planning form read with demo data.

What's left (outside item 19): conflict detection (item 20).

### Item 20: scheduling conflicts detected and resolved (done 2026-11-28)

- **What is a conflict**: two defenses whose slots overlap (also partly, e.g. 09:00–10:00 and 09:30–10:30; back-to-back slots are fine) and that use the same room or share a jury member. A student has only one defense, so students can't be double-booked.
- **Prevented**: planning or changing a defense into a conflict is refused; the error names the other defense, and the page offers free alternatives (a click fills the slot and room).
- **Detected**: conflicts that already exist (older data, overlapping slots added by hand) are counted on the planning page and the admin dashboard, flagged in the planning grid, and listed on « Conflits de planning ».
- **Resolved**: « Modifier » moves a defense or changes its jury; « Déplacer » moves it in one click to a free slot (re-checked at that moment). Student and jury are notified, including removed jury members. Defenses already held can't be moved.

Files changed:
- Detection and suggestions: `soutenances/conflits.py` (new)
- Forms, views, URLs: `soutenances/forms.py`, `soutenances/views.py`, `soutenances/urls.py`, `accounts/views.py`
- Templates: `templates/soutenances/conflits.html` (new), `planifier.html`, `planning.html`, `templates/accounts/dashboards/admin.html`
- Tests: `soutenances/test_conflits.py` (new)

Checked: with demo data, a defense put into another's slot and room shows 2 conflicts (room + shared jury member) with 3 free alternatives, flagged on the planning page and the admin dashboard.

What's left (outside item 20): two admins saving at the very same moment could still create a conflict (SQLite has no row locks); it would then show up on the conflicts page.

### Item 2: profile for every role (done 2026-11-28)

- Every role can now change their first name, last name, email and password on « Mon profil ». Before, only the company supervisor could; the others could only pick a theme.
- The company supervisor's page and the new one share the same code (`_gerer_sections`), so both behave the same (messages, errors, staying logged in after a password change).
- The username, role, field and capacity can't be changed by the user.

Files changed: `accounts/views.py`, `templates/accounts/preferences.html`, `templates/partials/_topbar.html`, `accounts/tests.py`.

What's left (outside item 2): nothing.

### Item 21: jury notice and defense file (done 2026-11-28)

- **Convocation**: a printable notice (« Imprimer / Enregistrer en PDF » uses the browser's print; the sidebar and top bar are hidden when printing). It shows a reference (`CONV-<year>-<number>`), the date and time range, room and building, the project, student, supervisors, full jury and instructions adapted to the reader (jury or student).
- **Dossier de soutenance**: the jury opens the project details and the student's reports, latest version of each with its status and a download link, plus a shortcut to their grade.
- Only that defense's jury members, its student (notice only) and the admin can open them.
- No PDF library was added: printing to PDF from the browser is enough here; item 17 (documents) will decide on a library.

Files changed: `soutenances/views.py`, `soutenances/urls.py`, `templates/soutenances/convocation.html` (new), `templates/soutenances/dossier.html` (new), `templates/soutenances/mes_soutenances.html`, `templates/soutenances/planning.html`, `accounts/static/css/theme.css`, `soutenances/test_convocation.py` (new).

What's left (outside item 21): the student's link to their notice is item 22.

### Item 22: student schedule and notice (done 2026-11-28)

- « Ma soutenance » now has a « Ma convocation » button that opens the student's printable notice (item 21), with instructions for students (arrive 15 minutes early, ID, presentation on USB).
- The notification sent when a defense is planned or moved says the notice is available.
- A student can't open another student's notice (403).

Files changed: `templates/soutenances/ma_soutenance.html`, `soutenances/views.py`, `soutenances/test_convocation.py`.

What's left (outside item 22): nothing.

### Item 35: admin analytics page (web part built 2026-11-28, test pending)

- New « Tableau analytique » page for the admin: key figures (published offers, applications and last 30 days, acceptance rate, active projects and projects without a supervisor, upcoming defenses, average grade, longest wait of an offer to approve).
- Charts: applications per month (3, 6 or 12 months, filter above the chart), PFE projects by stage, projects and published offers by field, spread of defense averages. One series per chart in a single blue (light and dark steps), value at the end of each bar, hover title, and a « Voir les données » table for each chart.
- Supervisor workload table (reuses `annoter_charge` from item 16).
- « Indicateurs prédictifs » card: empty AI extension point (`accounts.analytique.indicateurs_predictifs()` returns nothing until the `ia` app exists), as CLAUDE.md requires for mixed items.
- Layout checked in the browser with demo data at 1024 px and 375 px: bars proportional, no cut-off labels, no horizontal overflow. (A first version squeezed the bars in narrow cards; fixed by putting the bar under its label.)

Files changed: `accounts/analytique.py` (new), `accounts/views.py`, `accounts/urls.py`, `templates/accounts/pilotage.html` (new), `templates/partials/_bar_list.html` (new), `templates/partials/_sidebar.html`, `templates/accounts/dashboards/admin.html`.

What's left: one automated test of the page (skipped on request), then item 35 is DONE.

### Item 36: performance audit and error pages (2026-11-28, tests pending)

- **Query audit**: the number of database queries was measured on 28 pages (every role) with the demo data, then again after adding about 40 projects, 120 deliverables, 40 applications and 10 defenses. Two pages grew with the data (one query per row) and were fixed:
  - « Projets à encadrer »: 9 → 39 queries before the fix, **7** after (the last deliverable of each project is fetched with one subquery);
  - « Mes étudiants »: 7 → 27 before, **7** after (the « Terminer » rule now reads the deliverables already loaded; checked to give the same answer as before on all 44 projects).
  All other pages stayed flat (4–20 queries whatever the data size).
- **Error pages**: a 404 page (« Page introuvable ») and a standalone 500 page, matching the existing 403 page, instead of Django's defaults when `DEBUG` is off.

Files changed: `pfe/views.py`, `pfe/workflow.py`, `templates/pfe/affectations.html`, `templates/404.html` (new), `templates/500.html` (new).

What's left: the whole-chain integration test and query-count tests (skipped on request), then item 36 is DONE.

### Item 38: technical documentation and user manual (done 2026-11-28)

- `docs/ARCHITECTURE.md`, for maintainers: stack, the 6 Django apps and their models, roles and access control, data model (Mermaid diagram), PFE lifecycle (state diagram), each business rule with the file that implements it, notifications, AI extension points, development commands, migration and test rules.
- `docs/MANUEL_UTILISATEUR.md`, for users: what each role does, step by step (student, company supervisor, academic supervisor, admin, jury), plus a short FAQ.
- Both are written in French like the application, and linked from the README.

Files changed: `docs/ARCHITECTURE.md` (new), `docs/MANUEL_UTILISATEUR.md` (new), `README.md`.

What's left (outside item 38): update the docs when the AI items and documents (items 17–18) arrive.

### Item 35: analytics page tested (done 2026-11-29)

- Added `accounts/test_pilotage.py` (14 tests): every key figure on a known data set (acceptance rate on decided applications only, defended projects not counted as active, longest wait of an offer), an empty platform (no division by zero), months without applications, applications placed in the right month, stages in lifecycle order, « Non précisé » row for projects without a field, grade bins, supervisor workload, the period filter (invalid values fall back to 6 months), the AI hook (empty by default, its predictions displayed when it returns some), admin-only access.

Files changed: `accounts/test_pilotage.py` (new).

What's left (outside item 35): the AI predictions themselves.

### Item 36: integration and performance tests (done 2026-11-29)

- `crud/test_parcours.py` › `ParcoursCompletTests`: one internship from the offer to the defense grade, played through the real pages with the 5 roles (14 steps), checking states, notifications and the project's full status history (`EN_ATTENTE → EN_COURS → TERMINE → PLANIFIE → SOUTENU`).
- `QueryBudgetTests`: « Projets à encadrer », « Mes étudiants », « Ma charge », « Livrables à valider », the analytics page, the admin dashboard and the defense planning must run the same number of queries whatever the number of rows. They lock in the fixes of the 28/11 audit.
- Full suite: 274 tests, all passing.

Files changed: `crud/test_parcours.py` (new).

What's left (outside item 36): nothing.

### Item 17: official documents (done 2026-11-29)

- New `documents` app. The admin's « Documents » page lists every project with three columns: **convention de stage**, **attestation de stage**, **procès-verbal de soutenance** — a « Générer » button, the reason it isn't possible yet, or the generated document with « Régénérer ».
- **Rules**: agreement for a project that comes from a company offer; certificate and minutes once the project is « Soutenu » and graded. The minutes list each jury member's grade and remarks, the average, the grade band (Très bien ≥ 16, Bien ≥ 14, Assez bien ≥ 12, Passable ≥ 10, else Ajourné) and the decision.
- **Frozen**: the data is copied into the document when it is generated, so it never changes afterwards; « Régénérer » keeps the reference and creates version 2, 3… References: `CONV-2026-0001`, `ATT-2026-0001`, `PV-2026-0001`.
- **Who reads what**: admin, the student and the academic supervisor see the project's documents; the company supervisor sees the agreement; the jury of that defense sees the minutes. The student, the supervisor (and the company for the agreement) are notified.
- **PDF**: each document is a printable page (« Imprimer / Enregistrer en PDF »), like the defense notice; no PDF library was added, so `requirements.txt` is unchanged.
- Docs updated: `docs/ARCHITECTURE.md`, `docs/MANUEL_UTILISATEUR.md`.

Files changed: `documents/` (new app: models, migration, services, views, urls, admin, tests), `crud/settings.py`, `crud/urls.py`, `templates/documents/` (new), `pfe/views.py`, `templates/pfe/mon_pfe.html`, `soutenances/views.py`, `templates/soutenances/dossier.html`, `templates/partials/_sidebar.html`, `templates/accounts/dashboards/admin.html`, `docs/ARCHITECTURE.md`, `docs/MANUEL_UTILISATEUR.md`.

What's left (outside item 17): the company's approval of the agreement (item 18).

### Item 18: company approval of the agreement (done 2026-11-29)

- Every generated agreement starts « À valider ». The company supervisor of the offer sees it in « Mes conventions » (and a reminder on their dashboard), opens it and either **validates** it or **asks for a change** with a comment.
- **Validated**: the stage is official; the agreement shows « Validée par l'entreprise le … par … » (also printed in the company's signature box) and is **locked**: the admin can no longer regenerate it.
- **Change requested**: the admin sees the comment in the Documents list, regenerates the agreement (version 2) and it goes back to « À valider ».
- Admins, the student and the academic supervisor are notified of each decision. A second click can't validate twice (conditional update).
- Docs updated (`docs/MANUEL_UTILISATEUR.md`, `docs/ARCHITECTURE.md`). Migration checked on a copy of the real database.

Files changed: `documents/models.py`, `documents/migrations/0002_validation_entreprise.py`, `documents/services.py`, `documents/views.py`, `documents/urls.py`, `documents/tests.py`, `templates/documents/convention.html`, `templates/documents/liste.html`, `templates/documents/mes_conventions.html` (new), `templates/partials/_sidebar.html`, `accounts/views.py`, `templates/accounts/dashboards/encadrant_pro.html`, `docs/`.

What's left (outside item 18): nothing.

### Fixes after review (2026-11-29)

- **Profile**: removed the « Aperçu en direct » preview block from « Mon profil » (`templates/accounts/preferences.html`).
- **Django admin**: the demo `admin` account (Nadia) was staff without permissions (« Vous n'avez pas la permission… »); it is now a superuser in `create_demo_users` and `seed_showcase`.
- **Dark mode**: table header rows (`.table-light`) and light panels (`.bg-light`) stayed white with light text; they now follow the dark theme everywhere (`accounts/static/css/theme.css`), checked in the browser (header contrast 10:1 in dark, light mode unchanged).
- **Demo data** (`seed_showcase`): Nour's project is now « Terminé » (supervised by Leila, approved final report) so the admin can plan a defense; the planned defenses moved into the upcoming session (they were dated in the past, so « Soutenances à venir » showed 0); deliverables of planned projects are approved, as the lifecycle rules require. README updated.

Run `python manage.py seed_demo` then `python manage.py seed_showcase` again to apply the demo data fixes.

### Item 11: follow-up space (done 2026-11-29)

- Each PFE project has an « Espace de suivi »: a conversation between the student and their academic supervisor, in date order, with an optional attachment (10 MB max.). Each message notifies the other person.
- Unread counts on the « Espace de suivi » button (Mon PFE) and on each student's « Suivi » button (Mes étudiants); opening the conversation marks it as read.
- Private: other students, other supervisors, company supervisors and the admin get a 403. Before a supervisor is assigned, the page explains that the space opens once the project is taken.
- Docs updated. Migration checked on a copy of the real database. 310 tests pass.

Files changed: `pfe/models.py`, `pfe/migrations/0007_espace_de_suivi.py`, `pfe/suivi.py` (new), `pfe/forms.py`, `pfe/views.py`, `pfe/urls.py`, `templates/pfe/suivi.html` (new), `templates/pfe/mon_pfe.html`, `templates/pfe/mes_etudiants.html`, `pfe/test_suivi.py` (new), `docs/`.

What's left (outside item 11): include the company supervisor (item 15).

### Bulk data generator `generate_data` (fixed 2026-11-29)

Cyrine's `generate_data` command (merged from `feat/generate-fake-data`) created data that did not follow the platform's rules. Fixed:

- **Fields**: every generated offer has a field (a security offer was added so all 5 fields exist), and every generated academic supervisor gets one. Projects take their offer's field and only get a supervisor of that field who still has room. Offers left without a field by an older run are repaired on the next run.
- **Lifecycle**: projects go through the real state machine (`pfe.workflow`), so they can no longer be « Soutenu » without a supervisor. A project with a future defense is « Planifié », a defended one has every jury grade, finished projects have all deliverables approved, and the status history is filled in.
- **Defenses**: on weekdays at 09:00, 10:00, 11:00, 14:00 or 15:00 Tunis time (they were one hour late because of UTC), one per slot, so there are no room or jury conflicts.
- Checked by running it twice on a copy of the real database: no duplicates and no conflicts. 320 tests pass.

Files changed: `accounts/management/commands/generate_data.py`, `accounts/test_generate_data.py`.

### Fixes after review: Sunday, levels, host company, charts (2026-11-29)

- **No defense on Sunday**: a Sunday slot or day is refused (model, « Salles et créneaux » forms), Sunday slots are never offered when planning, and migration `soutenances/0003_sans_dimanche` deletes the empty Sunday slots (slots that already hold a defense are kept). The demo seed and the test helpers skip Sundays.
- **Student level = year of the engineering cycle**: « 1re / 2e / 3e année cycle ingénieur », chosen from a list (no more Licence / Master). Migration `accounts/0009_niveau_cycle_ingenieur` converts existing levels (Licence → 1re, Master 1 → 2e, others → 3e; a student with a PFE project → 3e). Seeds and `generate_data` use the new levels.
- **Host company**: the demo company supervisor (Karim) now has a company profile (« NovaSoft Solutions », fictional), so agreements show the host organisation; an agreement can no longer be issued while the company is unknown. The defense notice and the jury's defense file show « Organisme d'accueil / encadrant pro » with the company name. Agreements issued before keep their frozen content: click « Régénérer » to refresh them.
- **Interactive analytics** (item 35): every bar shows a tooltip (value, share of the total, a month's split by status); clicking a bar fades the others and lists what it counts (projects of a stage or field, published offers of a field, defenses of a grade band, a month's accepted / pending / refused); Escape or a second click closes it. Keyboard accessible, bars grow in on load (not with reduced motion). Checked in the browser on desktop and mobile.

Files changed: `soutenances/models.py`, `soutenances/forms.py`, `soutenances/views.py`, `soutenances/fabriques.py`, `soutenances/migrations/0003_sans_dimanche.py` (new), `accounts/models.py`, `accounts/migrations/0009_niveau_cycle_ingenieur.py` (new), `accounts/analytique.py`, `accounts/views.py`, `accounts/static/js/pilotage.js` (new), `documents/services.py`, `templates/accounts/pilotage.html`, `templates/partials/_bar_list.html`, `templates/partials/_viz_detail.html` (new), `templates/soutenances/convocation.html`, `templates/soutenances/dossier.html`, seed commands, tests, `docs/MANUEL_UTILISATEUR.md`.

### Companies and the offer wizard (2026-11-29)

- **Companies are a real table** (`accounts.Entreprise`): name (unique, case ignored), sector, size, city, address, website, presentation. Each company supervisor belongs to one company; supervisors of the same company share its sheet. Migration `accounts/0010_entreprise` turns the old free-text company of each profile into a company row (same name = same company).
- **Each offer names its host company** (`Offre.entreprise`), which can differ from the supervisor's own company. Migration `offres/0003` links existing offers to their supervisor's company.
- **Offer wizard in 5 steps**: company (mine / existing / create a new one on the spot; an existing name is reused, never duplicated), the position (title, type cards, field, description, missions), the profile (skills as chips with suggestions per field, level, profile), conditions (duration shortcuts, start date, on site / hybrid / remote, place, number of interns, monthly allowance, application deadline, checked against the start date), review with « Modifier » links. A live student preview and an offer-quality checklist sit beside the form; required fields are checked before each next step; leaving with unsaved changes asks for confirmation.
- **Students** see a richer offer page (company card, missions, skills, key facts, deadline) and cannot apply after the deadline. The company appears next to the company supervisor everywhere (offers, applications, supervisors' lists, student's PFE, defense notices, documents, Django admin).
- Demo data: the demo supervisor's company is « NovaSoft Solutions » (fictional); `generate_data` creates one company per company name and fills the new offer details (also for offers made by older runs).
- Fixed a regression from the home page redesign: its `.role-badge` style also enlarged the role label in the top bar (horizontal scroll on every page); the home page now uses `.home-role-icon`.

Files changed: `accounts/models.py`, `accounts/forms.py`, `accounts/views.py`, `accounts/admin.py`, `accounts/migrations/0010_entreprise.py` (new), `offres/models.py`, `offres/forms.py`, `offres/views.py`, `offres/admin.py`, `offres/migrations/0003_offre_entreprise_details.py` (new), `offres/static/js/offre_wizard.js` (new), `candidatures/views.py`, `documents/services.py`, `documents/views.py`, `pfe/views.py`, `accounts/analytique.py`, templates (offer wizard, offer page and list, profile, lists showing supervisors), `accounts/static/css/theme.css`, seed commands, tests, docs.

### Offer pages for students (2026-11-29)

- **Photos**: each field has a cover photo (6 free photos from Unsplash, Unsplash License, 1600×600, ~710 KB in all, downloaded with the user's approval; credits in `offres/static/img/offres/CREDITS.md`). Each company keeps its own colour (`Entreprise.teinte`) for its logo tile and the photo tint.
- **Offer list**: banner, cards with cover photo, company logo, « Nouveau » (published this week), pay, duration, countdown (J-n, red in the last week), skills with the ones the student has ticked; filters by type and field; sort by date, best match or nearest deadline.
- **Skill match** (`offres/correspondance.py`): share of the offer's skills found in the student's profile, case and accents ignored; `score_ia()` is the empty AI extension point. Shown as a badge on cards (hidden at 0 %) and as a ring on the offer page with the missing skills; students without skills are invited to fill their profile.
- **Offer page**: cover hero, big company logo, apply button with « Plus que n jours », key-fact tiles (pay highlighted), numbered missions, company card, supervisor, up to 3 similar open offers of the same field.
- **CSS/JS updates now reach browsers without Ctrl+F5**: `{% static_v %}` (`accounts/templatetags/assets.py`) adds the file's last change time to the URL.
- Checked in the browser on a copy of the database: desktop, phone, light and dark.

Files changed: `offres/views.py`, `offres/models.py`, `offres/correspondance.py` (new), `offres/static/img/offres/` (new: 6 photos + CREDITS.md), `accounts/models.py`, `accounts/templatetags/assets.py` (new), `templates/offres/offre_list.html`, `templates/offres/offre_detail.html`, `templates/offres/_carte_offre.html` (new), `templates/offres/_postuler.html` (new), `templates/base.html`, `accounts/static/css/theme.css`, `offres/tests.py`, docs.

### Item 15: company supervisor follows and evaluates the internship (done 2026-11-30)

- « Mes stagiaires » (company supervisor): every student recruited on their offers, with the project's stage, the latest deliverables (downloadable), the academic supervisor, the defense date and room, the agreement and unread messages.
- The company supervisor of the offer joins the project's follow-up space; messages notify all the other participants.
- Internship evaluation: 5 criteria scored 1 to 5, a proposed grade out of 20, strengths, areas to improve and a recommendation. Open once the project is « Terminé », editable until the defense, then frozen. The student and the academic supervisor are notified; the evaluation shows on Mon PFE, in the jury's defense file and as a badge in « Mes étudiants ». Dashboard reminder for evaluations to do.
- Demo data: Sami's internship is evaluated by Karim (16,5/20).
- Checked in the browser on a copy of the database. 362 tests pass.

Files changed: `pfe/models.py`, `pfe/migrations/0008_evaluation_stage.py` (new), `pfe/stage.py` (new), `pfe/suivi.py`, `pfe/forms.py`, `pfe/views.py`, `pfe/urls.py`, `soutenances/views.py`, `accounts/views.py`, templates (`pfe/mes_stagiaires.html`, `pfe/evaluer_stage.html`, `pfe/_evaluation_stage.html` new; `mon_pfe.html`, `mes_etudiants.html`, `suivi.html`, `soutenances/dossier.html`, `_sidebar.html`, pro dashboard), `accounts/static/css/theme.css`, `seed_showcase`, `pfe/test_stage_pro.py` (new), docs.

### Item 23: log of critical actions (done 2026-11-30)

- New app `journal`: one read-only line per critical action, with the person, their role at that time, the object, the date and the IP address.
- Recorded: logins, failed logins (the typed username only, never the password), logouts, password changes, changes of role or admin rights (also from the Django admin), offer approval and refusal, application decisions, every project status change, deliverable reviews, internship evaluations, defense planning and changes, grades, documents generated, agreement approval and change requests.
- « Journal des actions » (admin): figures for the last 24 hours (actions, failed logins), filters by category, action, role, dates and text, CSV export (opens in Excel). Failed logins and rights changes are flagged in red. Nobody can edit or delete the log, not even in the Django admin.
- Writing the log can never block the action itself (errors are only reported in the server log).
- Checked in the browser on a copy of the database. 371 tests pass.

Files changed: `journal/` (new app: models, services, middleware, signals, views, urls, admin, tests, migration), `crud/settings.py`, `crud/urls.py`, `pfe/workflow.py`, `pfe/views.py`, `offres/views.py`, `candidatures/views.py`, `soutenances/views.py`, `documents/views.py`, `accounts/views.py`, `templates/journal/journal.html` (new), `templates/partials/_sidebar.html`, `accounts/static/css/theme.css`, docs.

### Item 37: stable production URL (done 2026-12-20)

- Settings are read from environment variables (or a `.env` file on the server), with local defaults: nothing changes for development.
- Production mode (`DJANGO_DEBUG=0`): the app refuses to start without its own secret key, redirects to HTTPS, uses secure cookies, HSTS and strict headers. `manage.py check --deploy` passes (automated test).
- `/sante/` tells the host the app and the database are up.
- Uploaded CVs and reports are now always served by Django behind sign-in, never as public files.
- `DEPLOY.md`: step-by-step PythonAnywhere deployment (SQLite, no Docker), updates and backups.
- 378 tests pass.

Files changed: `crud/env.py` (new), `crud/settings.py`, `crud/urls.py`, `crud/test_deploiement.py` (new), `DEPLOY.md`, `deploy/` (new), `.gitignore`.

### Item 24: standalone asynchronous AI service (done 2026-12-20)

- New app `ia`. The engine (`ia/moteur/`) imports nothing from Django: it takes texts and returns numbers, so it could run in another process or machine.
- The web app never waits for a model: `ia.file.soumettre()` writes a task in the database and returns. The task runs in a background thread after the request (development), in the separate process `python manage.py ia_worker` (production) or at once (`PFE_IA_MODE=sync`, scripts).
- A failing task is retried up to 3 times, then marked « Échec » with its error; it never breaks a page. A task is claimed by one worker only.
- Fallback chain for every model: sentence-transformers `all-MiniLM-L6-v2` (optional, `requirements-ai.txt` + `PFE_IA_EMBEDDINGS=1`) → scikit-learn → plain Python rules.
- « Service IA » page (admin): queue counters, engine and libraries in use, last tasks with duration and errors, « Tester le service » and « Traiter la file » buttons.
- 391 tests pass.

Files changed: `ia/` (new app), `crud/settings.py`, `crud/urls.py`, `templates/ia/` (new), `templates/partials/_sidebar.html`, `requirements.txt`, `requirements-ai.txt` (new).

### Item 25: skills extracted from CVs, vectors of CVs and offers (done 2026-12-20)

- Each CV (PDF, DOCX or text), each offer and each student profile is turned into a list of skills and a vector, in the background, whenever it is created or changed. Nothing is recalculated when the text is the same.
- Skills come from a dictionary of about 90 skills with their usual spellings (« postgres » → SQL, « sklearn » → scikit-learn…), whole words only, plus every skill already written on an offer.
- Vectors: scikit-learn hashing TF (word + bigram), or MiniLM when installed, or plain Python. E-mails, phone numbers and links are removed before any text reaches a model.
- Students see « Compétences détectées dans votre CV » on their profile and can add them in one click. Company supervisors see the skills found in each CV on « Candidatures reçues ».
- `python manage.py ia_indexer` indexes everything at once.
- 403 tests pass.

Files changed: `ia/moteur/competences.py`, `ia/moteur/documents.py` (new), `ia/models.py`, `ia/migrations/0002_vecteur.py`, `ia/indexation.py`, `ia/signaux.py`, `ia/taches.py`, `ia/apps.py`, `ia/views.py`, `ia/urls.py`, `ia/management/commands/ia_indexer.py`, `ia/outils_tests.py`, `ia/test_indexation.py` (new), `candidatures/views.py`, `accounts/views.py`, templates (`candidatures_recues.html`, `profil_etudiant.html`).

### Item 26: CV–offer compatibility score shown to the student (done 2026-12-20)

- The « % pour vous » badge, the match ring of the offer page and the « Meilleure correspondance » sort now use the AI score when it is ready: 65 % skills (profile **and** CV, synonyms included) + 35 % how close the CV text is to the offer text.
- The offer page shows the two parts of the score and says it was calculated by the AI from the profile and the CV.
- A page never computes a model: it reads the stored vectors. If one is missing, its computation is queued and the simple skill score is shown meanwhile. Any AI error also falls back to the simple score.
- Demo data: the demo CVs now contain fictitious skills and projects, and `seed_demo`, `seed_showcase` and `generate_data` index everything at the end (Sami gets 83–86 % on « Application web de gestion de stocks »).
- 410 tests pass.

Files changed: `ia/moteur/score.py`, `ia/score.py`, `ia/test_score.py` (new), `offres/correspondance.py`, `offres/views.py`, `templates/offres/offre_detail.html`, `_carte_offre.html`, `accounts/management/commands/seed_demo.py`, `seed_showcase.py`, `generate_data.py`.

### Item 27: justification and confidence for every AI result (done 2026-12-20)

- Every AI result now comes with short sentences a person can check (which skills match, which were found in the CV, which are missing, how close the texts are) and a confidence score from 0 to 100, labelled élevée / moyenne / faible.
- Confidence depends on the input and the model, not on the score: a missing or very short CV, an offer without listed skills, a weaker model or a disagreement between the skills part and the text part lower it.
- The offer page has a « Pourquoi ce score ? » panel with the confidence badge. The simple score shown before the AI has run is explained too (low confidence).
- Every result is stored (`ResultatIA`) with its justification, confidence, model and model version; a new row is written only when something changes, so the table is also the history. Admin page « Résultats et justifications » with a filter by type.
- 418 tests pass.

Files changed: `ia/moteur/explication.py`, `ia/resultats.py`, `ia/test_explication.py` (new), `ia/models.py`, `ia/migrations/0003_resultatia.py`, `ia/score.py`, `ia/views.py`, `ia/urls.py`, `offres/correspondance.py`, `offres/views.py`, templates (`ia/_justification.html`, `ia/resultats.html` new; `ia/_navigation.html`, `offres/offre_detail.html`), `accounts/static/css/theme.css`.

### Item 28: applications ranked by relevance (done 2026-12-20)

- « Candidatures reçues » is now sorted by relevance by default: the score compares each application's own CV and cover letter (plus the student's profile skills) with the offer, like the student's score of item 26.
- Each row shows the relevance badge (trophy for the best one) and a « Pourquoi cette pertinence ? » line with the justification and confidence. The page reminds that it is only a sorting aid: the decision stays with the company supervisor.
- Sorting by date is still available. An application whose CV has not been analysed yet goes to the end with « … » and its analysis is queued.
- Each relevance is stored with its model and version (`ResultatIA`, type « Pertinence d'une candidature »).
- 423 tests pass.

Files changed: `ia/classement.py`, `ia/test_classement.py` (new), `ia/moteur/score.py`, `candidatures/views.py`, `templates/candidatures/candidatures_recues.html`.

### Item 29: personalised offer recommendations (done 2026-12-20)

- The student dashboard and the first page of the offers list show 3 « Recommandées pour vous » offers.
- Only open offers the student has not applied to yet are considered. They are ranked by the AI compatibility score (profile + CV), with small bonuses that are always explained: offer in the student's field (from their « filière »), recently published, deadline within 7 days. Offers under 20 % are never recommended.
- Each recommendation has a « Pourquoi cette offre ? » panel (matching skills, skills found in the CV, bonuses) and its confidence. Every recommendation is stored with its model and version.
- The list hides the recommendations as soon as the student searches or filters; the dashboard never breaks if the AI is unavailable.
- 429 tests pass.

Files changed: `ia/moteur/recommandation.py`, `ia/recommandation.py`, `ia/test_recommandation.py` (new), `ia/outils_tests.py`, `accounts/views.py`, `offres/views.py`, templates (`ia/_recommandations.html` new; `accounts/dashboards/etudiant.html`, `offres/offre_list.html`).

### Item 9: anonymised data of the process for the AI (done 2026-12-20)

- Two structured datasets feed the models: one row per application (field, type, level, number of skills in the profile/CV/offer, relevance score, month, days after publication, status) and one row per PFE project (status, deliverables, corrections, days since the last upload, days in the current status, internship and defense grades).
- Anonymised by design: people, offers and projects become pseudonyms (keyed hash, stable but not reversible without the server key), no name, e-mail, phone, title, free text or file, dates reduced to the month, grades rounded to the half point. A test checks that none of these leaks into the CSV.
- « Données anonymisées » page (admin): preview of the first rows, CSV export through the AI queue, history of exports with their SHA-256 fingerprint, download for the admin only. The files are kept outside the uploaded-files folder.
- `python manage.py ia_exporter_donnees` exports from the command line.
- 437 tests pass.

Files changed: `ia/donnees.py`, `ia/test_donnees.py` (new), `ia/models.py`, `ia/migrations/0004_jeudedonnees.py`, `ia/taches.py`, `ia/views.py`, `ia/urls.py`, `ia/management/commands/ia_exporter_donnees.py` (new), templates (`ia/donnees.html` new, `ia/_navigation.html`), `.gitignore`.

### Item 33: model versions recorded for each result (done 2026-12-20)

- Each stored AI result points to the exact model version that produced it: model name, library version (e.g. `sklearn-1.7.2` or `all-MiniLM-L6-v2`) and all parameters (engine version, weights, calibration, thresholds, bonuses), identified by a fingerprint.
- Changing a weight, a threshold or a library creates a new version; results computed before keep their old version, and the same score computed by a new version is kept as a new history line.
- « Versions des modèles » page (admin): every version with its parameters, how many results it produced, average confidence and dates of first and last use. A click shows its results.
- 442 tests pass.

Files changed: `ia/moteur/registre.py`, `ia/test_versions.py` (new), `ia/models.py`, `ia/migrations/0005_versionmodele_resultatia_version_modele.py`, `ia/resultats.py`, `ia/views.py`, `ia/urls.py`, templates (`ia/versions.html` new, `ia/resultats.html`, `ia/_navigation.html`).

### Item 34: quality and privacy of the AI data (done 2026-12-20)

- Every dataset is checked before export, and the result is stored: no e-mail or phone in any value and only pseudonyms as identifiers (blocking: the export is refused), k-anonymity (each combination of field + level + month covers at least 3 people), missing values, duplicates, impossible values, balance of the target column.
- Rare groups are generalised automatically (month → year) so that nobody can be singled out.
- « Qualité et confidentialité » page (admin): latest result per dataset with each check, how much of the platform the AI has read (offers and CVs analysed, unreadable CVs, vectors of an old model), and the privacy rules applied.
- Finished AI tasks are deleted after 90 days (`python manage.py ia_purger`).
- 451 tests pass.

Files changed: `ia/moteur/qualite.py`, `ia/qualite.py`, `ia/test_qualite.py` (new), `ia/donnees.py`, `ia/models.py`, `ia/migrations/0006_controlequalite.py`, `ia/taches.py`, `ia/views.py`, `ia/urls.py`, `ia/management/commands/ia_purger.py` (new), templates (`ia/qualite.html` new, `ia/_navigation.html`).

### Item 30: report similarity and close passages (done 2026-12-20)

- Each uploaded deliverable is compared, in the background, with the latest deliverables of all the other projects. The score is the share of the report's 5-word sequences found in another report.
- « Livrables à valider » shows a coloured badge (green < 15 %, orange < 40 %, red above). Its page lists the closest reports and shows the close passages side by side with their overlap, with a justification, a confidence and the model version. The analysis can be run again at any time.
- Only the project's academic supervisor (and the admin) can see it. The page reminds that quotes, bibliography and imposed parts can be shared: the supervisor judges.
- Note on demo data: `seed_showcase` attaches the same PDF to every demo report, so they show 100 % between them (it shows the detection; real reports differ).
- 458 tests pass.

Files changed: `ia/moteur/similarite.py`, `ia/similarite.py`, `ia/test_similarite.py` (new), `ia/models.py`, `ia/migrations/0007_textelivrable.py`, `ia/signaux.py`, `ia/taches.py`, `ia/views.py`, `ia/urls.py`, `pfe/views.py`, templates (`ia/similarite.html` new, `pfe/livrables_a_valider.html`).

### Item 31: risk of delay or difficulty, with its factors (done 2026-12-20)

- Each active project (« En cours » or « Terminé ») gets a risk score from 0 to 100, labelled faible / modéré / élevé, with the factors that explain it: days since the last upload, no upload since the start, deliverables sent back for corrections, a long time « en cours », a low company evaluation.
- Once at least 20 finished projects have a defense grade (both good and low grades), a logistic regression learns from them which activity patterns led to a low grade. It is blended with the rules and its strongest factors are written in plain words. The model is retrained after each new grade.
- « Mes étudiants » has a « Risque » column; a click shows the factors and the confidence. The academic supervisor's dashboard lists the students to follow closely, with a link to write to them.
- Pages only read: the results are stored (with the model version) by a background task each time a project, a deliverable or an evaluation changes, so the page query budget of item 36 still holds.
- 468 tests pass.

Files changed: `ia/moteur/risque.py`, `ia/risque.py`, `ia/test_risque.py` (new), `ia/resultats.py`, `ia/donnees.py`, `ia/taches.py`, `ia/signaux.py`, `pfe/views.py`, `accounts/views.py`, `accounts/management/commands/seed_demo.py`, templates (`pfe/mes_etudiants.html`, `accounts/dashboards/encadrant_acad.html`).

### Item 32: unusual applications detected, admin alerted (done 2026-12-20)

- After each CV is analysed, every application is scored for unusual signs, each with a sentence: same CV as another student, same cover letter as another student, a burst of 5+ applications in 24 hours, an empty or unreadable CV, a very short letter. From 30 applications, an Isolation Forest also flags applications whose numbers are very unusual compared with all the others.
- An application scoring 50 or more opens an alert (only once) and every admin gets a notification.
- « Candidatures à vérifier » (admin): tabs à vérifier / fausse alerte / confirmée with counts, the reasons, a link to the CV, a comment field, and who decided and when. Nothing is blocked automatically: the admin decides.
- Demo data: Mehdi (etudiant5) applies with Sami's demo CV and letter, so the page shows real alerts (both sides of the copy).
- 475 tests pass.

Files changed: `ia/moteur/anomalies.py`, `ia/anomalies.py`, `ia/test_anomalies.py` (new), `ia/models.py`, `ia/migrations/0008_alerteanomalie.py`, `ia/taches.py`, `ia/views.py`, `ia/urls.py`, templates (`ia/anomalies.html` new, `ia/_navigation.html`, `partials/_sidebar.html`), `accounts/management/commands/seed_demo.py`, `seed_showcase.py`.

### Item 39: final acceptance testing (done 2026-12-20) (done 2026-12-20)

- `docs/RECETTE.md`: the acceptance checklist. For each of the 39 items: how to check it (role → page → what you should see), the automated test that proves it, and its status. Also a 10-minute demo scenario, the known limits, and a sign-off table for the client.
- `crud/test_recette.py` (5 tests): every page of every role opens for that role and is refused to the 4 other roles and to anonymous visitors; public pages open; and the full AI path through the real pages, from a CV upload to the admin's anomaly alert, the model version of every result and the anonymised data checks.
- Walkthrough of the 5 demo accounts on a copy of the demo data: 40/40 pages OK. The student AI screens were also checked in the browser.
- Fixed during acceptance:
  - recommendations no longer show the same offer title three times (one per title, from different companies);
  - the AI justification no longer repeats skills already in the profile as « found in the CV »;
  - the « Pourquoi ce score ? » badge and the percentages no longer wrap badly on narrow cards;
  - an application with the same cover letter as another student now opens an alert by itself (50 points, like a shared CV).
- Item 35: the empty AI hook `indicateurs_predictifs()` now shows real indicators (projects at risk of delay, applications to check, average relevance of applications), and still returns nothing if the AI fails.
- Home page: the « Bientôt » AI section now says « Disponible ».
- Docs: `README.md` (AI and deployment sections), `docs/ARCHITECTURE.md` §8 (the `ia` app), `docs/MANUEL_UTILISATEUR.md` (AI features for each role).
- 482 tests pass.

Files changed: `crud/test_recette.py` (new), `docs/RECETTE.md` (new), `ia/pilotage.py` (new), `accounts/analytique.py`, `accounts/test_pilotage.py`, `ia/moteur/anomalies.py`, `ia/moteur/explication.py`, `ia/moteur/recommandation.py`, `ia/recommandation.py`, `ia/score.py`, `ia/test_recommandation.py`, templates (`home.html`, `partials/_public_navbar.html`, `ia/_justification.html`, `ia/_recommandations.html`, `offres/offre_detail.html`), `README.md`, `docs/ARCHITECTURE.md`, `docs/MANUEL_UTILISATEUR.md`.

## Needs Jane

Things the code cannot do alone. Everything else is done in the repository.

- **Item 37, PythonAnywhere account**: create the free account, then follow `DEPLOY.md` steps 2 to 6 (clone, `.env` with a new secret key, `migrate`, `collectstatic`, WSGI file, static mapping, Force HTTPS). The production settings, the health check `/sante/` and the `check --deploy` test are ready.
- **Optional, MiniLM model**: `pip install -r requirements-ai.txt` (downloads about 90 MB), then set `PFE_IA_EMBEDDINGS=1` and run `python manage.py ia_indexer`. Without it, scikit-learn vectors are used and everything works.
- **In production**: on PythonAnywhere, add an « Always-on task » running `python manage.py ia_worker` and set `PFE_IA_MODE=worker` (the free plan has no always-on task: keep the default `thread` mode, or run `ia_worker --once` as a scheduled task). See `DEPLOY.md`.
- **Client sign-off**: the professor signs the table at the end of `docs/RECETTE.md` after the demo.
