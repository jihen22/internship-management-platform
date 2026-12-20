"""Risk indicator of the PFE projects for the academic supervisor (item 31)."""

import pickle
from pathlib import Path

from .donnees import caracteristiques_projet, jeu_projets
from .models import ResultatIA
from .moteur import risque as moteur
from .resultats import enregistrer_lot

_MEMOIRE = {'mtime': None, 'modele': None}


def chemin_modele():
    """The learned model is a file, so the worker and the web processes share it."""
    from django.conf import settings
    dossier = Path(getattr(settings, 'PFE_IA_DONNEES_DIR', settings.BASE_DIR / 'ia_donnees')) / 'modeles'
    return dossier / 'risque.pkl'


def modele_appris():
    """The model learned by the task ``entrainer_risque``, or None (no query in a page)."""
    chemin = chemin_modele()
    try:
        mtime = chemin.stat().st_mtime
    except OSError:
        return None
    if _MEMOIRE['mtime'] != mtime:
        try:
            with open(chemin, 'rb') as fichier:
                _MEMOIRE['modele'] = pickle.load(fichier)  # our own file, written by entrainer()
        except Exception:
            _MEMOIRE['modele'] = None
        _MEMOIRE['mtime'] = mtime
    return _MEMOIRE['modele']


def entrainer():
    """Learn the model from the finished projects and save it (task ``entrainer_risque``)."""
    modele = moteur.entrainer(jeu_projets())
    chemin = chemin_modele()
    if modele is None:
        chemin.unlink(missing_ok=True)
        return None
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with open(chemin, 'wb') as fichier:
        pickle.dump(modele, fichier)
    return modele


def evaluer(projet, modele=None):
    return moteur.evaluer(caracteristiques_projet(projet), modele)


def _version(modele):
    return f'{modele.nb_exemples} projets' if modele is not None else 'regles-1.0'


def annoter(projets, journaliser=False):
    """Attach ``risque`` to each project (None if the AI layer fails).

    Pages only read: results are stored by the task ``evaluer_risque``, run
    whenever a project, a deliverable or an evaluation changes.
    """
    modele = modele_appris()
    a_journaliser = []
    for p in projets:
        try:
            p.risque = evaluer(p, modele)
        except Exception:
            p.risque = None
            continue
        if p.status in moteur.ACTIFS:
            a_journaliser.append({'sujet_type': 'PROJET', 'sujet_id': p.pk, 'score': p.risque['score'],
                                  'confiance': p.risque['confiance'], 'justification': p.risque['justification'],
                                  'details': {'niveau': p.risque['niveau']}})
    if journaliser and a_journaliser:
        source = 'regles+logistique' if modele is not None else 'regles'
        enregistrer_lot(ResultatIA.Type.RISQUE, source, _version(modele), a_journaliser)
    return projets


def couleur(niveau):
    return {'élevé': 'danger', 'modéré': 'warning', 'faible': 'success'}.get(niveau, 'secondary')
