"""Abnormal applications (item 32), without Django.

Explainable rules flag what a human should check (same CV or same cover
letter as another student, burst of applications, empty CV, very short
letter). When there are enough applications, an Isolation Forest
(scikit-learn) adds how unusual the application's numbers are compared with
all the others. Nothing is decided automatically: the admin verifies.
"""

PARAMETRES = {
    'points': {'cv_partage': 60, 'lettre_partagee': 50, 'rafale': 30, 'cv_vide': 25, 'lettre_courte': 10},
    'rafale_24h': 5, 'lettre_min_caracteres': 80, 'cv_min_caracteres': 50,
    'seuil_alerte': 50, 'min_isolation': 30, 'poids_isolation': 30, 'contamination': 0.05,
}
COLONNES = ['nb_24h', 'nb_total', 'cv_caracteres', 'lettre_caracteres', 'nb_competences_cv']


def regles(c):
    """``(points, reasons)`` for one application's features ``c``."""
    P, pts = PARAMETRES, PARAMETRES['points']
    raisons = []
    if c.get('cv_partage_avec'):
        raisons.append((pts['cv_partage'], f"CV identique à celui de {c['cv_partage_avec']} autre(s) étudiant(s)."))
    if c.get('lettre_partagee_avec'):
        raisons.append((pts['lettre_partagee'],
                        f"Lettre de motivation identique à celle de {c['lettre_partagee_avec']} autre(s) étudiant(s)."))
    if (c.get('nb_24h') or 0) >= P['rafale_24h']:
        raisons.append((pts['rafale'], f"{c['nb_24h']} candidatures envoyées en 24 heures."))
    if (c.get('cv_caracteres') or 0) < P['cv_min_caracteres']:
        raisons.append((pts['cv_vide'], 'CV vide ou illisible.'))
    if (c.get('lettre_caracteres') or 0) < P['lettre_min_caracteres']:
        raisons.append((pts['lettre_courte'], 'Lettre de motivation très courte.'))
    raisons.sort(key=lambda r: -r[0])
    return min(100, sum(p for p, _ in raisons)), [t for _, t in raisons]


def isolation(lignes):
    """Unusualness 0..1 of each row (Isolation Forest), or None without enough data / sklearn."""
    if len(lignes) < PARAMETRES['min_isolation']:
        return None
    try:
        from sklearn.ensemble import IsolationForest
    except ImportError:
        return None
    x = [[float(l.get(col) or 0) for col in COLONNES] for l in lignes]
    modele = IsolationForest(n_estimators=100, contamination=PARAMETRES['contamination'], random_state=0).fit(x)
    brut = -modele.score_samples(x)  # higher = more unusual
    bas, haut = float(min(brut)), float(max(brut))
    return [(float(v) - bas) / ((haut - bas) or 1) for v in brut]


def detecter(lignes):
    """Score every application; returns a list of ``{'id', 'score', 'raisons', 'alerte', 'confiance', 'source'}``."""
    iso = isolation(lignes)
    sortie = []
    for i, l in enumerate(lignes):
        points, raisons = regles(l)
        source = 'regles'
        score = points
        if iso is not None:
            source = 'regles+isolation-forest'
            score = min(100, points + PARAMETRES['poids_isolation'] * iso[i])
            if iso[i] > 0.8:
                raisons.append('Profil de candidature très inhabituel par rapport aux autres (Isolation Forest).')
        confiance = 80 if any('identique' in r for r in raisons) else 60 if raisons else 50
        sortie.append({'id': l['id'], 'score': round(score), 'raisons': raisons, 'source': source,
                       'alerte': score >= PARAMETRES['seuil_alerte'], 'confiance': confiance})
    return sortie
