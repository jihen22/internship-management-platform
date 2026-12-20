"""How well a student's skills match an offer (shown to students on offers).

A simple, explainable comparison of the skills listed on the offer with the skills of
the student's profile (case and accents ignored). When the AI service has
indexed the offer and the student (item 26), :func:`score_ia` returns the AI
score instead: skills from the profile *and* the CV, synonyms, and how close
the CV text is to the offer.
"""

import unicodedata


def normaliser(competence):
    texte = unicodedata.normalize('NFKD', competence.strip().lower())
    return ''.join(c for c in texte if not unicodedata.combining(c))


def correspondance(competences_offre, competences_etudiant, offre=None, etudiant=None):
    """``{'communes', 'manquantes', 'score'}`` for two lists of skills.

    ``score`` is the share (0-100) of the offer's skills the student has, or None
    when the offer lists no skill or the student has not filled any in.
    """
    declarees = {normaliser(c) for c in competences_etudiant if c.strip()}
    communes = [c for c in competences_offre if normaliser(c) in declarees]
    manquantes = [c for c in competences_offre if normaliser(c) not in declarees]
    score = None
    if competences_offre and declarees:
        score = round(len(communes) * 100 / len(competences_offre))
    ia = score_ia(competences_offre, competences_etudiant, offre, etudiant)
    if ia is not None and ia['score'] is not None:
        return ia
    resultat = {'communes': communes, 'manquantes': manquantes, 'score': score, 'source': 'regles'}
    if score is not None:
        from ia.moteur.explication import niveau, regles_simples
        resultat['justification'], resultat['confiance'] = regles_simples(resultat)
        resultat['niveau_confiance'] = niveau(resultat['confiance'])
    return resultat


def score_ia(competences_offre, competences_etudiant, offre=None, etudiant=None):
    """AI score (dict) for ``etudiant`` and ``offre``, or None to keep the simple score.

    None when no offer/student is given, when the AI vectors are not computed
    yet, or if anything goes wrong in the AI layer: the page never breaks.
    """
    if offre is None or etudiant is None:
        return None
    try:
        from ia.score import score_offre
        return score_offre(offre, etudiant, competences_etudiant)
    except Exception:
        return None


def niveau(score):
    """Colour of a score: 'success' (good match), 'warning' (partial), 'secondary' (low)."""
    if score is None:
        return ''
    return 'success' if score >= 60 else 'warning' if score >= 30 else 'secondary'
