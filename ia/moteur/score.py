"""CV–offer compatibility score (item 26), without Django.

score = 65 % skill coverage + 35 % text proximity, when the offer lists skills;
text proximity only otherwise.

* skill coverage: share of the offer's skills the student has, in their profile
  or found in their CV (synonyms count: « postgres » covers « SQL »);
* text proximity: cosine of the CV/profile vector and the offer vector,
  rescaled per vector model so that 0 means unrelated and 100 very close.
"""

from .competences import canonique
from .texte import normaliser
from .vecteurs import cosinus

POIDS_COMPETENCES = 0.65
# Typical cosine of unrelated / very close texts for each vector model.
CALIBRATION = {'minilm': (0.15, 0.65), 'tfidf-hash': (0.02, 0.40), 'regles': (0.02, 0.40)}


def proximite(vec_a, vec_b, backend):
    bas, haut = CALIBRATION.get(backend, (0.0, 1.0))
    brut = cosinus(vec_a, vec_b)
    return max(0.0, min(1.0, (brut - bas) / (haut - bas)))


def _cle(competence):
    return normaliser(canonique(competence))


def compatibilite(competences_offre, competences_etudiant, vec_offre=None, vec_etudiant=None, backend=''):
    """``{'score', 'couverture', 'semantique', 'communes', 'manquantes'}``; score is None without data."""
    etudiant = {_cle(c) for c in competences_etudiant if c and c.strip()}
    communes = [c for c in competences_offre if _cle(c) in etudiant]
    manquantes = [c for c in competences_offre if _cle(c) not in etudiant]
    semantique = proximite(vec_offre, vec_etudiant, backend) if vec_offre and vec_etudiant else None
    # With a CV analysed, "no skill found" is a real 0 %, not a missing value.
    couverture = (len(communes) / len(competences_offre)
                  if competences_offre and (etudiant or semantique is not None) else None)
    if couverture is not None and semantique is not None:
        score = POIDS_COMPETENCES * couverture + (1 - POIDS_COMPETENCES) * semantique
    elif semantique is not None and not competences_offre:
        score = semantique
    elif couverture is not None:
        score = couverture
    else:
        score = None
    return {
        'score': round(score * 100) if score is not None else None,
        'couverture': round(couverture * 100) if couverture is not None else None,
        'semantique': round(semantique * 100) if semantique is not None else None,
        'communes': communes,
        'manquantes': manquantes,
    }
