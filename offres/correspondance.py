"""How well a student's skills match an offer (shown to students on offers).

A simple, explainable comparison of the skills listed on the offer with the skills of
the student's profile (case and accents ignored). The AI matching (backlog items
24 to 34) will later replace :func:`score_ia`, the empty extension point.
"""

import unicodedata


def normaliser(competence):
    texte = unicodedata.normalize('NFKD', competence.strip().lower())
    return ''.join(c for c in texte if not unicodedata.combining(c))


def correspondance(competences_offre, competences_etudiant):
    """``{'communes', 'manquantes', 'score'}`` for two lists of skills.

    ``score`` is the share (0-100) of the offer's skills the student has, or None
    when the offer lists no skill or the student has not filled any in.
    """
    etudiant = {normaliser(c) for c in competences_etudiant if c.strip()}
    communes = [c for c in competences_offre if normaliser(c) in etudiant]
    manquantes = [c for c in competences_offre if normaliser(c) not in etudiant]
    score = None
    if competences_offre and etudiant:
        score = round(len(communes) * 100 / len(competences_offre))
    ajuste = score_ia(competences_offre, competences_etudiant)
    return {'communes': communes, 'manquantes': manquantes,
            'score': ajuste if ajuste is not None else score}


def score_ia(competences_offre, competences_etudiant):
    """AI extension point (CLAUDE.md: web first, AI later): None keeps the simple score."""
    return None


def niveau(score):
    """Colour of a score: 'success' (good match), 'warning' (partial), 'secondary' (low)."""
    if score is None:
        return ''
    return 'success' if score >= 60 else 'warning' if score >= 30 else 'secondary'
