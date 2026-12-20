"""Risk of delay or difficulty of a PFE project (item 31), without Django.

1. Explainable rules on the project's activity (always available): each rule
   adds points and a sentence. The total, capped at 100, is the risk.
2. When enough finished projects exist (≥ 20 with a grade, both outcomes
   present), a scikit-learn logistic regression learns from them which
   activity patterns led to a low grade, and is blended with the rules
   (60 % rules, 40 % model). Its strongest factors are explained too.
"""

PARAMETRES = {
    'jours_sans_depot': [(30, 30), (14, 15)],
    'sans_depot_depuis_debut_jours': 21, 'points_sans_depot': 35,
    'points_par_correction': 12, 'max_corrections': 3,
    'jours_en_cours_long': 150, 'points_en_cours_long': 15,
    'note_stage_basse': 10, 'points_note_stage': 20,
    'poids_regles': 0.6, 'min_entrainement': 20, 'note_difficulte': 12,
}
COLONNES_MODELE = ['nb_livrables', 'nb_valides', 'nb_a_corriger', 'jours_depuis_dernier_depot',
                   'jours_dans_statut']
LIBELLES = {'nb_livrables': 'peu de livrables', 'nb_valides': 'peu de livrables validés',
            'nb_a_corriger': 'livrables à corriger', 'jours_depuis_dernier_depot': 'dernier dépôt ancien',
            'jours_dans_statut': 'longtemps dans le même statut'}
ACTIFS = ('EN_COURS', 'TERMINE')


def regles(f):
    """``(points, [(points, sentence), ...])`` for the features ``f`` of one project."""
    P = PARAMETRES
    facteurs = []
    if f.get('statut') not in ACTIFS:
        return 0, []
    jours = f.get('jours_depuis_dernier_depot')
    if jours is None:
        if (f.get('jours_depuis_creation') or 0) >= P['sans_depot_depuis_debut_jours']:
            facteurs.append((P['points_sans_depot'],
                             f"Aucun livrable déposé depuis le début du projet ({f['jours_depuis_creation']} jours)."))
    else:
        for seuil, points in P['jours_sans_depot']:
            if jours >= seuil and f.get('statut') == 'EN_COURS':
                facteurs.append((points, f'Dernier dépôt il y a {jours} jours.'))
                break
    corr = min(f.get('nb_a_corriger') or 0, P['max_corrections'])
    if corr:
        facteurs.append((corr * P['points_par_correction'], f'{f["nb_a_corriger"]} livrable(s) renvoyé(s) pour corrections.'))
    if f.get('statut') == 'EN_COURS' and (f.get('jours_dans_statut') or 0) >= P['jours_en_cours_long']:
        facteurs.append((P['points_en_cours_long'], f'En cours depuis {f["jours_dans_statut"]} jours.'))
    if f.get('note_stage') is not None and f['note_stage'] < P['note_stage_basse']:
        facteurs.append((P['points_note_stage'], f"Évaluation de l'entreprise basse ({f['note_stage']}/20)."))
    facteurs.sort(key=lambda x: -x[0])
    return min(100, sum(p for p, _ in facteurs)), facteurs


def _vecteur(f):
    return [float(f.get(c) or 0) for c in COLONNES_MODELE]


def entrainer(lignes):
    """Logistic regression on finished projects, or None (not enough data / no sklearn)."""
    exemples = [l for l in lignes if l.get('note_soutenance') is not None]
    if len(exemples) < PARAMETRES['min_entrainement']:
        return None
    y = [1 if l['note_soutenance'] < PARAMETRES['note_difficulte'] else 0 for l in exemples]
    if len(set(y)) < 2:
        return None
    try:
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
    except ImportError:
        return None
    modele = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500, class_weight='balanced'))
    modele.fit([_vecteur(l) for l in exemples], y)
    modele.nb_exemples = len(exemples)
    return modele


def evaluer(f, modele=None):
    """``{'score', 'niveau', 'facteurs', 'source', 'justification', 'confiance'}``."""
    points, facteurs = regles(f)
    score, source = points, 'regles'
    phrases = [texte for _, texte in facteurs]
    if modele is not None and f.get('statut') in ACTIFS:
        x = _vecteur(f)
        proba = float(modele.predict_proba([x])[0][1]) * 100
        score = PARAMETRES['poids_regles'] * points + (1 - PARAMETRES['poids_regles']) * proba
        source = 'regles+logistique'
        echelle, lr = modele[0], modele[-1]
        contributions = [(coef * (v - m) / (s or 1), c) for coef, v, m, s, c in
                         zip(lr.coef_[0], x, echelle.mean_, echelle.scale_, COLONNES_MODELE)]
        fortes = [LIBELLES[c] for contrib, c in sorted(contributions, reverse=True) if contrib > 0.3][:2]
        if fortes:
            phrases.append(f"Le modèle appris sur {modele.nb_exemples} projets passés relève : {', '.join(fortes)}.")
    score = round(min(100, score))
    if not phrases:
        phrases.append('Activité régulière : aucun signal de retard.' if f.get('statut') in ACTIFS
                       else 'Projet non actif : pas de risque calculé.')
    confiance = 55 if source == 'regles' else 75
    if (f.get('jours_depuis_creation') or 0) < 14:
        confiance -= 20
        phrases.append('Projet récent : peu de recul.')
    return {'score': score, 'niveau': niveau(score), 'facteurs': [t for _, t in facteurs], 'source': source,
            'justification': phrases, 'confiance': max(0, confiance)}


def niveau(score):
    return 'élevé' if score >= 50 else 'modéré' if score >= 25 else 'faible'
