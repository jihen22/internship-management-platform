# Documentation technique — Plateforme de gestion des stages et PFE

Ce document décrit l'architecture du code pour les personnes qui le maintiennent.
Pour l'installation rapide et les comptes de démonstration, voir le [README](../README.md) ;
pour l'utilisation de l'application, voir le [manuel utilisateur](MANUEL_UTILISATEUR.md).

## 1. Pile technique

| Élément | Choix |
|---|---|
| Langage / framework | Python 3.10+, Django 5.2 (`requirements.txt`) |
| Base de données | SQLite (`db.sqlite3`, non versionné) — choix fixé, pas de changement prévu |
| Interface | Templates Django + Bootstrap 5.3 et Bootstrap Icons (CDN), CSS maison `accounts/static/css/theme.css` |
| Fuseau horaire | `Africa/Tunis`, `USE_TZ = True` : les dates sont stockées en UTC et affichées en heure locale |
| Fichiers déposés | `media/` (CV, livrables), servis par Django en développement (`DEBUG = True`) |

Pas de Docker ni d'intégration continue : le projet se lance avec `python manage.py runserver`.

## 2. Applications Django

| App | Rôle | Modèles principaux |
|---|---|---|
| `accounts` | Utilisateurs, rôles, inscription/connexion, profils, entreprises, tableaux de bord, tableau analytique | `User`, `Domaine`, `ProfilEtudiant`, `Entreprise`, `ProfilEncadrantPro` |
| `offres` | Offres de stage/PFE et leur validation | `Offre` |
| `candidatures` | Candidatures des étudiants | `Candidature` |
| `pfe` | Projets PFE, cycle de vie, livrables et versions, affectation, charge, espace de suivi | `ProjetPFE`, `HistoriqueStatut`, `Livrable`, `MessageSuivi`, `LectureSuivi` |
| `soutenances` | Salles, créneaux, planning, conflits, convocations, notes | `Salle`, `Creneau`, `Soutenance`, `NoteSoutenance` |
| `notifications` | Notifications internes | `Notification` |
| `documents` | Convention de stage, attestation, procès-verbal de soutenance | `Document` |
| `journal` | Journal des actions critiques (traçabilité) : `enregistrer()` appelé après chaque action sensible, signaux pour les connexions et les changements de droits, middleware qui mémorise la requête (adresse IP) | `EntreeJournal` |

Le projet Django s'appelle `crud` (`crud/settings.py`, `crud/urls.py`).
L'app `ia` prévue par le cahier des charges n'existe pas encore (voir §8).

## 3. Rôles et contrôle d'accès

`User.role` vaut `ETUDIANT`, `ENCADRANT_PRO`, `ENCADRANT_ACAD`, `ADMIN` ou `JURY`.
Chaque vue est protégée par `accounts/mixins.py` :

- `RoleRequiredMixin` (vues classes) et `role_required(*roles)` (vues fonctions) : utilisateur
  connecté **et** rôle autorisé, sinon redirection vers la connexion ou page `403.html`.
- Les accès « à un objet » sont vérifiés en plus dans la requête : par exemple un étudiant
  n'obtient que `ProjetPFE.objects.filter(etudiant=request.user)`, un encadrant que ses projets.
  Un objet qui n'appartient pas à l'utilisateur renvoie 404 (on ne révèle pas son existence).
- Convocation et dossier de soutenance : `_role_dans_soutenance()` (`soutenances/views.py`)
  n'autorise que l'étudiant concerné, les membres de son jury et l'administration.

Inscription libre : étudiants et encadrants professionnels seulement. Les encadrants
académiques, jurys et administrateurs sont créés par l'administration (admin Django ou
`create_demo_users`).

## 4. Modèle de données

```mermaid
erDiagram
    User ||--o| ProfilEtudiant : "profil étudiant"
    User ||--o| ProfilEncadrantPro : "profil entreprise"
    Entreprise ||--o{ ProfilEncadrantPro : "emploie"
    Entreprise ||--o{ Offre : "accueille"
    User ||--o{ Offre : "publie (encadrant pro)"
    Offre ||--o{ Candidature : reçoit
    User ||--o{ Candidature : "postule (étudiant)"
    User ||--o{ ProjetPFE : "réalise (étudiant)"
    User ||--o{ ProjetPFE : "encadre (encadrant académique)"
    Offre ||--o{ ProjetPFE : "à l'origine de"
    ProjetPFE ||--o{ HistoriqueStatut : "changements de statut"
    ProjetPFE ||--o{ Livrable : "versions de livrables"
    Livrable ||--o| Livrable : "version précédente"
    ProjetPFE ||--o| Soutenance : "a une"
    Creneau ||--o{ Soutenance : "à l'heure de"
    Salle ||--o{ Soutenance : "dans la salle"
    Soutenance }o--o{ User : "jury"
    Soutenance ||--o{ NoteSoutenance : "notes du jury"
    User ||--o{ Notification : reçoit
```

Points à connaître :

- **Domaine** (`accounts.models.Domaine`) : liste partagée par `User.domaine` (encadrant
  académique), `Offre.domaine` et `ProjetPFE.domaine`. Un domaine vide signifie « ouvert à tous ».
- **Capacité** : `User.capacite_encadrement` (1 à 30, défaut 8), fixée par l'administration.
- **Versions de livrables** : chaque dépôt est un `Livrable` ; une nouvelle version pointe vers
  la précédente (`version_precedente`, relation un-à-un : une version n'a qu'une suivante).
  `Livrable.objects.dernieres_versions()` et `regrouper_versions()` donnent la vue « dernière
  version + historique ».
- **Soutenance** : `soutenance.date` et `soutenance.fin` sont des propriétés lues dans le créneau.

## 5. Cycle de vie d'un projet PFE

Toutes les transitions passent par `pfe/workflow.py` (`appliquer`, `peut`), qui vérifie l'état
de départ, applique la règle métier (« garde »), fait une mise à jour conditionnelle atomique
(`UPDATE … WHERE status = <état de départ>`) et enregistre la ligne d'`HistoriqueStatut`.
Le statut est en lecture seule dans l'admin Django.

```mermaid
stateDiagram-v2
    [*] --> EN_ATTENTE : créé sans encadrant
    [*] --> EN_COURS : créé avec encadrant
    EN_ATTENTE --> EN_COURS : affecter (même domaine, capacité non atteinte)
    EN_COURS --> EN_ATTENTE : libérer
    EN_COURS --> TERMINE : terminer (≥ 1 livrable validé, aucun en attente)
    TERMINE --> EN_COURS : rouvrir
    TERMINE --> PLANIFIE : planifier (soutenance enregistrée)
    PLANIFIE --> SOUTENU : soutenir (tous les membres du jury ont noté)
    SOUTENU --> [*]
```

Effets sur l'application : dépôt de livrables possible seulement en `EN_ATTENTE`/`EN_COURS` ;
seuls les projets `TERMINE` sont proposés à la planification ; la notation est ouverte en
`PLANIFIE`/`SOUTENU` ; le passage à `SOUTENU` est automatique après la dernière note.

## 6. Règles métier par module

| Règle | Où |
|---|---|
| Une offre est validée par un encadrant académique **de son domaine** (offres sans domaine : tous) ; l'encadrant pro est notifié | `offres/views.py` (`offres_a_valider_pour`, `valider_offre`, `refuser_offre`) |
| Un étudiant ne voit et n'ouvre que les offres publiées ; une seule candidature par offre | `offres/views.py`, contrainte `unique_candidature_etudiant_offre` |
| Suggestion d'encadrant : même domaine et places libres ; score /100 = 60 (domaine) ou 30 (sans domaine) + 40 × places libres / capacité | `pfe/suggestion.py` |
| Prise en charge ou création d'un projet : domaine compatible et capacité non atteinte | garde `affecter` (`pfe/workflow.py`), `ProjetEncadrantForm.clean` |
| Charge : projets actifs = en cours + terminés + soutenance planifiée | `pfe/charge.py` |
| Seule la dernière version d'un livrable en attente peut être validée ou corrigée | `pfe/views.py` (`_livrable_a_relire`) |
| Conflit de planning : créneaux qui se chevauchent **et** même salle ou même membre du jury | `soutenances/conflits.py` (`conflits_pour`, `detecter_conflits`, `alternatives`) |
| Une soutenance ne peut être déplacée que tant que le projet est « soutenance planifiée » | `soutenances/views.py` (`_soutenance_modifiable`) |
| Documents : convention si le projet vient d'une offre ; attestation et PV quand le projet est « Soutenu ». Les données sont figées dans `Document.donnees` à la génération ; régénérer garde la référence (`CONV-AAAA-NNNN`, `ATT-…`, `PV-…`) et incrémente la version | `documents/services.py` |
| Espace de suivi : conversation réservée à l'étudiant et à son encadrant académique ; non-lus calculés depuis la dernière lecture (`LectureSuivi`) | `pfe/suivi.py`, `pfe/views.py` (`espace_suivi`) |
| Convention : « À valider » à chaque génération ; seul l'encadrant pro de l'offre peut la valider ou demander une modification (mise à jour conditionnelle) ; validée = verrouillée | `documents/services.py` (`peut_valider`, `valider`, `demander_modification`) |

## 7. Notifications

`notifications.services.notify(user, message, lien)` crée une notification interne (pas d'e-mail).
Elle est appelée à chaque événement : candidature reçue/acceptée/refusée, offre validée/refusée,
encadrant affecté, livrable déposé/validé/à corriger, projet terminé/rouvert, soutenance
planifiée/déplacée/notée. Le compteur de la cloche vient de `notifications/context_processors.py`.

## 8. Points d'extension pour l'IA

Les fonctionnalités d'IA (backlog 9, 24 à 34) viendront dans une app `ia`. Les parties web
des items mixtes sont déjà prêtes, avec un point d'extension vide :

| Point d'extension | Rôle prévu |
|---|---|
| `pfe.suggestion.ajuster_par_ia(projet, suggestions)` | Reclasser / expliquer les encadrants suggérés (renvoie aujourd'hui la liste inchangée) |
| `accounts.analytique.indicateurs_predictifs()` | Indicateurs prédictifs du tableau analytique (renvoie aujourd'hui `[]`) |

## 9. Développement

```bash
python manage.py migrate          # appliquer les migrations
python manage.py seed_demo        # comptes + offres + candidatures de démonstration
python manage.py seed_showcase    # projets, livrables, salles, créneaux, soutenances
python manage.py runserver
python manage.py test             # toute la suite de tests
```

- **Migrations** : ne jamais modifier une migration déjà appliquée ; en créer une nouvelle
  (`python manage.py makemigrations`). Les migrations de données (`pfe/0003`, `pfe/0005`,
  `soutenances/0002`) convertissent les données existantes : les vérifier sur une copie de la
  base avant de les livrer.
- **Tests** : un fichier `tests.py` par app, plus des fichiers thématiques
  (`pfe/test_workflow.py`, `test_charge.py`, `test_suggestion.py`, `test_versions.py`,
  `soutenances/test_salles_creneaux.py`, `test_conflits.py`, `test_convocation.py`).
  `soutenances/fabriques.py` fournit des aides pour créer salles, créneaux et soutenances.
- **Performances** : les listes chargent leurs relations avec `select_related` /
  `prefetch_related` / sous-requêtes ; aucune page ne fait une requête par ligne
  (audit du 28/11/2026, voir PROGRESS.md, item 36).
- **Avancement** : `BACKLOG.md` (items), `PROGRESS.md` (statut de chaque item, preuves dans
  le code, journal des changements), `CLAUDE.md` (règles de travail et définition de « done »).
