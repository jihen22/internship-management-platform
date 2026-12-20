"""Read deployment settings from environment variables (item 37).

Development needs nothing: every value has a safe local default. On the
production server the values come from the WSGI file or a ``.env`` file
(see DEPLOY.md). No secret is stored in the repository.
"""

import os
from pathlib import Path

VRAI = {'1', 'true', 'yes', 'on', 'oui'}


def charger_fichier_env(chemin):
    """Load ``KEY=value`` lines from ``chemin`` into os.environ (no override)."""
    chemin = Path(chemin)
    if not chemin.is_file():
        return
    for ligne in chemin.read_text(encoding='utf-8').splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith('#') or '=' not in ligne:
            continue
        cle, valeur = ligne.split('=', 1)
        os.environ.setdefault(cle.strip(), valeur.strip().strip('"').strip("'"))


def booleen(nom, defaut=False, environ=None):
    environ = os.environ if environ is None else environ
    valeur = environ.get(nom)
    if valeur is None or valeur == '':
        return defaut
    return valeur.strip().lower() in VRAI


def liste(nom, defaut=(), environ=None):
    environ = os.environ if environ is None else environ
    valeur = environ.get(nom, '')
    elements = [v.strip() for v in valeur.split(',') if v.strip()]
    return elements or list(defaut)


def texte(nom, defaut='', environ=None):
    environ = os.environ if environ is None else environ
    return environ.get(nom) or defaut
