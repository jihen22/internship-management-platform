"""Report similarity and close passages (item 30), without Django.

* overall score: share of the report's 5-word sequences ("shingles") that also
  appear in another report (containment), the strongest source winning;
* text proximity: cosine of the two texts' vectors (context only);
* close passages: windows of ~40 words whose shingles overlap a window of the
  other report by at least 50 %.

This finds copied or lightly reworded text; it does not judge: the
academic supervisor reads the passages and decides.
"""

import re

from .texte import normaliser
from .vecteurs import cosinus, encoder

PARAMETRES = {'taille_shingle': 5, 'fenetre_mots': 40, 'pas_mots': 20, 'seuil_passage': 0.5,
              'min_mots': 60}
_MOT = re.compile(r"[a-z0-9]+")


def mots(texte):
    return _MOT.findall(normaliser(texte))


def shingles(liste, n=PARAMETRES['taille_shingle']):
    return {' '.join(liste[i:i + n]) for i in range(len(liste) - n + 1)}


def fenetres(texte, taille=PARAMETRES['fenetre_mots'], pas=PARAMETRES['pas_mots']):
    """``[(start_word, original_text_of_window, normalised_words)]``."""
    bruts = texte.split()
    sortie = []
    for debut in range(0, max(1, len(bruts) - taille + pas), pas):
        morceau = ' '.join(bruts[debut:debut + taille])
        if morceau:
            sortie.append((debut, morceau, mots(morceau)))
    return sortie


def comparer(texte, autres, max_passages=8):
    """Compare ``texte`` with ``autres`` = ``[(id, text), ...]``.

    Returns ``{'score', 'sources': [{'id', 'score', 'proximite'}], 'passages': [...]}``;
    score is None when the report is too short to judge.
    """
    m = mots(texte)
    if len(m) < PARAMETRES['min_mots']:
        return {'score': None, 'sources': [], 'passages': [], 'nb_mots': len(m)}
    sh = shingles(m)
    candidats = [(i, t) for i, t in autres if len(mots(t)) >= PARAMETRES['taille_shingle']]
    _, _, vecteurs = encoder([texte] + [t for _, t in candidats]) if candidats else (None, None, [None])
    sources = []
    for k, (ident, autre) in enumerate(candidats):
        commun = sh & shingles(mots(autre))
        sources.append({'id': ident, 'score': round(100 * len(commun) / len(sh)),
                        'proximite': round(100 * cosinus(vecteurs[0], vecteurs[k + 1])), '_texte': autre})
    sources.sort(key=lambda s: -s['score'])
    passages = []
    for source in sources[:3]:
        if source['score'] == 0:
            break
        fen_autre = [(d, t, shingles(w)) for d, t, w in fenetres(source['_texte'])]
        for debut, morceau, w in fenetres(texte):
            s1 = shingles(w)
            if not s1:
                continue
            meilleur = max(((len(s1 & s2) / len(s1), t) for _, t, s2 in fen_autre if s2), default=(0, ''))
            if meilleur[0] >= PARAMETRES['seuil_passage']:
                passages.append({'source': source['id'], 'recouvrement': round(100 * meilleur[0]),
                                 'passage': morceau, 'passage_source': meilleur[1], 'position': debut})
    # Overlapping windows: keep the best non-overlapping ones.
    passages.sort(key=lambda p: -p['recouvrement'])
    gardes = []
    for p in passages:
        if all(p['source'] != g['source'] or abs(p['position'] - g['position']) >= PARAMETRES['fenetre_mots']
               for g in gardes):
            gardes.append(p)
    for s in sources:
        s.pop('_texte', None)
    return {'score': sources[0]['score'] if sources else 0, 'sources': sources[:5],
            'passages': sorted(gardes[:max_passages], key=lambda p: p['position']), 'nb_mots': len(m)}


def explication(resultat):
    """``(justification, confiance)`` of a similarity result (item 27)."""
    if resultat['score'] is None:
        return ['Rapport trop court pour être comparé.'], 0
    phrases = [f"{resultat['score']} % des suites de 5 mots se retrouvent dans un autre rapport."]
    if resultat['passages']:
        phrases.append(f"{len(resultat['passages'])} passage(s) proche(s) à relire.")
    else:
        phrases.append('Aucun passage proche détecté.')
    nb = resultat.get('nb_mots', 0)
    confiance = 85 if nb >= 1000 else 70 if nb >= 300 else 50
    if not resultat['sources']:
        phrases.append('Aucun autre rapport à comparer pour l’instant.')
        confiance = 40
    return phrases, confiance
