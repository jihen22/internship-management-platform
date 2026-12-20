"""AI engine of the platform (items 24 to 34).

This package is the independent model service: it imports nothing from Django
and works on plain Python data (texts, lists, dicts). The Django side
(``ia.file``, ``ia.taches``) prepares the data, queues the work and stores the
results; the engine could run in another process or on another machine
without change.

Every model has a fallback, so a missing library never breaks the platform:
sentence-transformers (optional) → scikit-learn → plain Python rules.
"""

VERSION_MOTEUR = '1.0.0'


def diagnostic():
    """What the engine can use on this machine."""
    from . import vecteurs
    return {
        'version_moteur': VERSION_MOTEUR,
        'backend_vecteurs': vecteurs.backend_actif().nom,
        'bibliotheques': vecteurs.bibliotheques(),
    }
