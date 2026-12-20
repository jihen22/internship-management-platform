"""Justification and confidence of every AI result (item 27), without Django.

Each model returns a score; this module adds:

* ``justification``: short sentences a person can check (which skills, which
  factors, which passages);
* ``confiance`` (0-100): how much the score can be trusted, from the quality
  of the input data and of the model used — not from the score itself.
"""

QUALITE_MODELE = {'minilm': 0.92, 'tfidf-hash': 0.8, 'regles': 0.65, 'isolation-forest': 0.75,
                  'logistique': 0.8, 'shingles': 0.85}


def niveau(confiance):
    if confiance is None:
        return ''
    return 'élevée' if confiance >= 70 else 'moyenne' if confiance >= 45 else 'faible'


def borner(x):
    return max(0, min(100, round(x)))


def _liste(noms, maximum=5):
    noms = list(noms)
    texte = ', '.join(noms[:maximum])
    return texte + (f' et {len(noms) - maximum} autre(s)' if len(noms) > maximum else '')


def compatibilite(resultat, nb_caracteres=0, competences_cv=(), backend='regles', declarees=()):
    """``(justification, confiance)`` of a CV–offer score (items 26-27).

    ``declarees``: skills already in the profile, not repeated as « found in the CV ».
    """
    from .competences import canonique
    deja = {canonique(c).lower() for c in declarees}
    communes, manquantes = resultat.get('communes', []), resultat.get('manquantes', [])
    total = len(communes) + len(manquantes)
    phrases = []
    if total:
        phrases.append(f'{len(communes)} compétence(s) demandée(s) sur {total} correspondent'
                       + (f' : {_liste(communes)}.' if communes else '.'))
    cv_set = {canonique(c).lower() for c in competences_cv}
    cv = [c for c in communes if canonique(c).lower() in cv_set and canonique(c).lower() not in deja]
    if cv:
        phrases.append(f'Trouvée(s) dans le CV : {_liste(cv)}.')
    if manquantes:
        phrases.append(f'Non trouvée(s) dans le profil ni le CV : {_liste(manquantes)}.')
    sem = resultat.get('semantique')
    if sem is not None:
        qualif = 'très proche' if sem >= 60 else 'assez proche' if sem >= 30 else 'éloigné'
        phrases.append(f'Le texte du CV est {qualif} de celui de l’offre ({sem} %).')

    confiance = QUALITE_MODELE.get(backend, 0.6) * 100
    if nb_caracteres < 200:
        confiance *= 0.6
        phrases.append('Confiance réduite : CV absent ou très court.')
    elif nb_caracteres < 800:
        confiance *= 0.85
    if total == 0:
        confiance *= 0.8
    elif total < 3:
        confiance *= 0.9
    cov = resultat.get('couverture')
    if cov is not None and sem is not None:
        confiance *= 1 - 0.4 * abs(cov - sem) / 100
    return phrases, borner(confiance)


def regles_simples(resultat):
    """Explanation of the simple skill comparison used before the AI is ready."""
    communes, manquantes = resultat.get('communes', []), resultat.get('manquantes', [])
    phrases = [f'{len(communes)} compétence(s) déclarée(s) sur {len(communes) + len(manquantes)} demandées.',
               'Comparaison simple du profil uniquement (le CV n’a pas encore été analysé).']
    return phrases, 40
