# Recette finale (backlog item 39)

Plateforme de gestion des stages et PFE (Tek-Up), cahier des charges v2.0.
Date : 20/12/2026. Base : `main` à la fin des 39 items.

## 1. Résultat

| Contrôle | Résultat |
|---|---|
| Tests automatisés (`python manage.py test`) | **482 tests, 0 échec, 0 erreur** |
| Tests de recette (`crud/test_recette.py`) | Les pages de chaque rôle s'ouvrent pour ce rôle (38 pages), sont refusées aux 4 autres rôles et redirigent un visiteur anonyme vers la connexion ; parcours IA complet de bout en bout |
| Parcours complet web (`crud/test_parcours.py`) | De l'offre à la note de soutenance par les vraies pages ; nombre de requêtes constant sur les listes |
| Données de démonstration (`seed_demo` + `seed_showcase`, copie de la base) | 40/40 pages des 5 comptes de démo ouvertes avec les vraies données (script de recette) |
| Vérification dans le navigateur | Pages étudiant (offre avec score IA et « Pourquoi ce score ? », recommandations du tableau de bord) contrôlées à l'écran ; deux défauts d'affichage corrigés pendant la recette |
| `manage.py check --deploy` (mode production) | Aucun avertissement (test `crud/test_deploiement.py`) |

**Conclusion : les 39 items du backlog sont conformes.** Une seule action reste hors du code : créer le compte d'hébergement et mettre le site en ligne (`DEPLOY.md`, voir § 4).

## 2. Liste de contrôle par item

Comptes de démo : mot de passe `demo1234`. É = étudiant (`etudiant`), EP = encadrant professionnel (`encadrant_pro`), EA = encadrant académique (`encadrant_acad`, Data/IA ; `encadrant_acad2`, génie logiciel), A = administration (`admin`), J = jury (`jury`).

| # | Exigence | Comment vérifier (rôle → page → attendu) | Preuve automatisée | Statut |
|---|---|---|---|---|
| 1 | Inscription / connexion par rôle | Visiteur → « Créer un compte » (étudiant ou entreprise) → connexion → tableau de bord du rôle | `accounts/tests.py` (RegistrationTests, redirections) | ✅ |
| 2 | Profil | Tous → « Mon profil » → modifier identité, mot de passe, apparence | `accounts/tests.py` (ProfileEditTests) | ✅ |
| 3 | Publier une offre | EP → « Nouvelle offre » → assistant en 5 étapes, entreprise, aperçu → soumettre | `offres/tests.py`, `candidatures/tests.py` | ✅ |
| 4 | Validation par l'EA du domaine | EA (Data/IA) → « Offres à valider » → valider / refuser avec motif | `offres/tests.py` | ✅ |
| 5 | Rechercher les offres | É → « Offres » → recherche, filtres, tri, pagination | `offres/tests.py` (OffreSearchTests) | ✅ |
| 6 | Postuler (CV + lettre) | É → offre → « Postuler » | `candidatures/tests.py`, `crud/test_parcours.py` | ✅ |
| 7 | Suivi de candidature + notification | É → « Mes candidatures », cloche de notifications | `notifications/tests.py` | ✅ |
| 8 | Candidatures reçues | EP → « Candidatures reçues » → CV, lettre, accepter / refuser | `candidatures/tests.py` | ✅ |
| 9 | Données anonymisées pour l'IA | A → « Service IA » → « Données anonymisées » : pseudonymes, aucun nom → export CSV | `ia/test_donnees.py` | ✅ |
| 10 | Affectation par domaine et charge | EA → « Projets à encadrer » → encadrants suggérés → prendre le projet | `pfe/test_suggestion.py` | ✅ |
| 11 | Espace de suivi | É / EA / EP → « Suivi » → messages, pièces jointes, non-lus | `pfe/test_suivi.py` | ✅ |
| 12 | Livrables versionnés | É → « Mon PFE » → déposer, nouvelle version, historique | `pfe/test_versions.py` | ✅ |
| 13 | Valider / corriger un livrable | EA → « Livrables à valider » | `pfe/tests.py` (DeliverableReviewTests) | ✅ |
| 14 | Machine à états du PFE | En attente → En cours → Terminé → Planifié → Soutenu, transitions refusées sinon | `pfe/test_workflow.py` | ✅ |
| 15 | Suivi et évaluation par l'entreprise | EP → « Mes stagiaires » → évaluer (5 critères, note /20) | `pfe/test_stage_pro.py` | ✅ |
| 16 | Charge d'encadrement | EA → « Ma charge » → jauge, alerte au-delà de la capacité | `pfe/test_charge.py` | ✅ |
| 17 | Documents officiels | A → « Documents » → convention, attestation, PV imprimables | `documents/tests.py` | ✅ |
| 18 | Validation de la convention | EP → « Mes conventions » → valider / demander une modification | `documents/tests.py` | ✅ |
| 19 | Planification des soutenances | A → « Planifier une soutenance » → salle, créneau, jury | `soutenances/test_salles_creneaux.py` | ✅ |
| 20 | Conflits de planning | A → planifier Nour le 11/12 à 09:00 → refus (jury occupé) + créneaux libres proposés | `soutenances/test_conflits.py` | ✅ |
| 21 | Jury : convocation, dossier, notes | J → « Mes soutenances » → dossier → « Saisir ma note » | `soutenances/test_convocation.py`, `soutenances/tests.py` | ✅ |
| 22 | Planning et convocation de l'étudiant | É → « Ma soutenance » → convocation imprimable | `soutenances/test_convocation.py` | ✅ |
| 23 | Journal des actions critiques | A → « Journal des actions » → filtres, export CSV, lecture seule | `journal/tests.py` | ✅ |
| 24 | Service IA asynchrone | A → « Service IA » → « Tester le service » → tâche terminée ; worker `manage.py ia_worker` | `ia/tests.py` | ✅ |
| 25 | Compétences des CV + vecteurs | É → « Mon profil étudiant » → « Compétences détectées dans votre CV » ; EP → compétences sous chaque candidat | `ia/test_indexation.py` | ✅ |
| 26 | Score CV–offre affiché à l'étudiant | É → offre « Application web de gestion de stocks » → anneau ~83 %, détail compétences / proximité | `ia/test_score.py` | ✅ |
| 27 | Justification + confiance | É → « Pourquoi ce score ? » → raisons + badge de confiance ; A → « Résultats et justifications » | `ia/test_explication.py` | ✅ |
| 28 | Classement des candidatures | EP → « Candidatures reçues » → tri « Pertinence (IA) », trophée, « Pourquoi cette pertinence ? » | `ia/test_classement.py` | ✅ |
| 29 | Offres recommandées | É → tableau de bord → « Recommandées pour vous » (3 offres, raisons) | `ia/test_recommandation.py` | ✅ |
| 30 | Similarité des rapports | EA → « Livrables à valider » → colonne « Similarité » → passages proches côte à côte | `ia/test_similarite.py` | ✅ |
| 31 | Risque de retard / difficulté | EA → « Mes étudiants » → colonne « Risque » + facteurs ; tableau de bord « Étudiants à suivre de près » | `ia/test_risque.py` | ✅ |
| 32 | Candidatures anormales | A → « Candidatures à vérifier » → Mehdi / Sami : CV et lettre identiques → fausse alerte / confirmer | `ia/test_anomalies.py` | ✅ |
| 33 | Versions de modèles journalisées | A → « Versions des modèles » → paramètres, nombre de résultats → résultats de la version | `ia/test_versions.py` | ✅ |
| 34 | Qualité et confidentialité des données | A → « Qualité et confidentialité » → « Lancer les contrôles » → pseudonymes, k-anonymat, données personnelles | `ia/test_qualite.py` | ✅ |
| 35 | Tableau analytique + indicateurs prédictifs | A → « Tableau analytique » → barres cliquables, indicateurs prédictifs (risque, candidatures à vérifier, pertinence moyenne) | `accounts/test_pilotage.py` | ✅ |
| 36 | Rapidité et stabilité | Pages d'erreur 403/404/500, nombre de requêtes constant | `crud/test_parcours.py` (QueryBudgetTests) | ✅ |
| 37 | URL stable de production | Réglages de production, `/sante/`, `DEPLOY.md` | `crud/test_deploiement.py` | ✅ (mise en ligne : § 4) |
| 38 | Documentation technique et manuel | `docs/ARCHITECTURE.md`, `docs/MANUEL_UTILISATEUR.md`, `README.md`, `DEPLOY.md` | — (documents) | ✅ |
| 39 | Recette finale | Ce document, `crud/test_recette.py` | `crud/test_recette.py` | ✅ |

## 3. Scénario de démonstration conseillé (10 minutes)

1. `python manage.py seed_demo` puis `python manage.py seed_showcase` (indexation IA comprise), `python manage.py runserver`.
2. **É `etudiant`** : tableau de bord (recommandations) → offre « Application web de gestion de stocks » (score IA, « Pourquoi ce score ? ») → « Mon profil étudiant » (compétences du CV) → « Mon PFE ».
3. **EP `encadrant_pro`** : « Candidatures reçues » (classement par pertinence) → « Mes stagiaires » → valider la convention.
4. **EA `encadrant_acad`** : « Offres à valider » → « Mes étudiants » (risque) → « Livrables à valider » (similarité).
5. **A `admin`** : « Tableau analytique » (indicateurs prédictifs) → planifier Nour (conflit à 09:00, accepté à 10:00) → « Documents » → « Candidatures à vérifier » → « Service IA » (versions, qualité, données anonymisées) → « Journal des actions ».
6. **J `jury`** : dossier de Sami → saisir la note.

## 4. Réserves et limites connues

- **Mise en ligne** : le code de production est prêt et testé ; créer le compte PythonAnywhere et suivre `DEPLOY.md` demande une personne (voir PROGRESS.md « Needs Jane »).
- **Modèle MiniLM** : facultatif (`requirements-ai.txt`, `PFE_IA_EMBEDDINGS=1`). Par défaut, les vecteurs viennent de scikit-learn ; sans scikit-learn, des règles en Python pur prennent le relais.
- **Risque appris** : le modèle de régression logistique ne s'active qu'à partir de 20 projets notés (bons et mauvais résultats) ; avant, le risque repose sur des règles expliquées.
- **Similarité en démo** : les rapports de démonstration partagent le même PDF, ils ressortent donc à 100 % entre eux.
- **Aide à la décision seulement** : aucun score IA ne déclenche d'action automatique ; les encadrants et l'administration décident.

## 5. Validation du client

| | Nom | Date | Signature |
|---|---|---|---|
| Client (enseignant) | | | |
| Équipe projet | | | |
