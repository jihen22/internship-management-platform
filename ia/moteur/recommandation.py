"""Rank offers for a student (item 29), without Django.

Starts from the CV–offer compatibility (item 26) and adds small, explained
bonuses: the offer is in the student's field, it is new, its deadline is
close (apply soon). Offers below a minimum relevance are not recommended.
"""

SEUIL = 20
BONUS_DOMAINE, BONUS_NOUVELLE, BONUS_URGENTE = 8, 4, 3


def classer(candidats, n=3):
    """``candidats``: dicts with ``score`` (0-100), ``meme_domaine``, ``nouvelle``,
    ``jours_restants``, ``justification``, ``confiance`` (+ any key kept as is).
    Returns the ``n`` best, each with ``score_final`` and ``raisons``."""
    retenus = []
    for c in candidats:
        if c.get('score') is None:
            continue
        final, raisons = float(c['score']), []
        if c.get('meme_domaine'):
            final += BONUS_DOMAINE
            raisons.append('Dans votre filière.')
        if c.get('nouvelle'):
            final += BONUS_NOUVELLE
            raisons.append('Publiée récemment.')
        jours = c.get('jours_restants')
        if jours is not None and 0 <= jours <= 7:
            final += BONUS_URGENTE
            raisons.append(f'Candidatures ouvertes encore {jours} jour(s).')
        if c['score'] < SEUIL:
            continue
        retenus.append({**c, 'score_final': min(100, round(final)),
                        'raisons': list(c.get('justification', []))[:2] + raisons})
    retenus.sort(key=lambda c: (-c['score_final'], -c['score']))
    # Variety: one offer per title (the same internship posted by several companies).
    vus, varies = set(), []
    for c in retenus:
        titre = (c.get('titre') or '').strip().lower()
        if titre and titre in vus:
            continue
        vus.add(titre)
        varies.append(c)
    return varies[:n]
