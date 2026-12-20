"""Text embeddings (vectors) and similarity, with automatic fallback.

Backends, best first:

1. ``minilm``: sentence-transformers ``all-MiniLM-L6-v2`` (384 dimensions,
   meaning-aware). Optional: only when the library is installed and the
   environment variable ``PFE_IA_EMBEDDINGS=1`` is set (it downloads ~90 MB).
2. ``tfidf-hash``: scikit-learn ``HashingVectorizer`` with sub-linear TF
   and word bigrams; fixed size, no training needed.
3. ``regles``: the same idea in plain Python, when scikit-learn is missing.

A vector is stored with the name of its backend: two vectors are only
compared when they come from the same backend.
"""

import importlib.util
import math
import os
import zlib
from functools import lru_cache

from .texte import jetons, masquer_donnees_personnelles

DIMENSIONS_HASH = 2 ** 14


def bibliotheques():
    return {nom: importlib.util.find_spec(nom) is not None
            for nom in ('sklearn', 'numpy', 'pandas', 'sentence_transformers', 'pypdf')}


def _preparer(texte):
    return ' '.join(jetons(masquer_donnees_personnelles(texte)))


def _normer_creux(compte):
    norme = math.sqrt(sum(v * v for v in compte.values())) or 1.0
    return {k: round(v / norme, 6) for k, v in compte.items()}


class BackendRegles:
    nom = 'regles'
    version = '1.0'

    def encoder(self, textes):
        vecteurs = []
        for texte in textes:
            mots = _preparer(texte).split()
            termes = mots + [f'{a} {b}' for a, b in zip(mots, mots[1:])]
            compte = {}
            for terme in termes:
                cle = str(zlib.crc32(terme.encode()) % DIMENSIONS_HASH)
                compte[cle] = compte.get(cle, 0) + 1
            vecteurs.append(_normer_creux({k: 1 + math.log(v) for k, v in compte.items()}))
        return vecteurs


class BackendHash:
    nom = 'tfidf-hash'

    def __init__(self):
        import sklearn
        from sklearn.feature_extraction.text import HashingVectorizer
        self.version = f'sklearn-{sklearn.__version__}'
        self._vect = HashingVectorizer(n_features=DIMENSIONS_HASH, ngram_range=(1, 2),
                                       alternate_sign=False, norm=None, token_pattern=r'\S+')

    def encoder(self, textes):
        matrice = self._vect.transform([_preparer(t) for t in textes]).tocsr()
        vecteurs = []
        for i in range(matrice.shape[0]):
            ligne = matrice.getrow(i)
            compte = {str(j): 1 + math.log(v) for j, v in zip(ligne.indices, ligne.data) if v > 0}
            vecteurs.append(_normer_creux(compte))
        return vecteurs


class BackendMiniLM:
    nom = 'minilm'
    version = 'all-MiniLM-L6-v2'

    def __init__(self):
        from sentence_transformers import SentenceTransformer
        self._modele = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

    def encoder(self, textes):
        textes = [masquer_donnees_personnelles(t) for t in textes]
        sortie = self._modele.encode(textes, normalize_embeddings=True)
        return [[round(float(x), 6) for x in ligne] for ligne in sortie]


@lru_cache(maxsize=1)
def backend_actif():
    """The best backend usable here (computed once per process)."""
    if os.environ.get('PFE_IA_EMBEDDINGS', '0').lower() in ('1', 'true', 'oui', 'yes'):
        try:
            return BackendMiniLM()
        except Exception:  # library or model missing: fall back
            pass
    try:
        return BackendHash()
    except Exception:
        return BackendRegles()


def encoder(textes):
    """``(backend_name, backend_version, vectors)`` for a list of texts."""
    backend = backend_actif()
    try:
        return backend.nom, backend.version, backend.encoder(list(textes))
    except Exception:
        secours = BackendRegles()
        return secours.nom, secours.version, secours.encoder(list(textes))


def cosinus(a, b):
    """Cosine similarity (0..1) of two normalised vectors, sparse dicts or dense lists."""
    if not a or not b:
        return 0.0
    if isinstance(a, dict):
        if len(a) > len(b):
            a, b = b, a
        produit = sum(v * b.get(k, 0.0) for k, v in a.items())
    else:
        produit = sum(x * y for x, y in zip(a, b))
    return max(0.0, min(1.0, produit))
