"""Registry of the AI task types the worker can run (item 24 and following).

Each task receives JSON parameters and returns a JSON-serialisable dict.
"""

REGISTRE = {}


def tache(nom):
    def enregistrer(fonction):
        REGISTRE[nom] = fonction
        return fonction
    return enregistrer


@tache('diagnostic')
def diagnostic():
    """Health check of the AI engine: which libraries and models are usable."""
    from .moteur import diagnostic as diag
    return diag()
