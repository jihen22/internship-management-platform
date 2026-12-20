"""CV–offer score for the web pages (item 26).

Reads the stored vectors (never computes a model inside a request). When a
vector is missing, its computation is queued and the page falls back to the
simple skill comparison until it is ready.
"""

from . import file
from .models import Vecteur
from .moteur import explication
from .moteur.score import compatibilite


def _demander(type_tache, **parametres):
    try:
        cle = type_tache + ':' + ':'.join(str(v) for v in parametres.values())
        file.soumettre(type_tache, parametres, cle=cle)
    except Exception:  # pragma: no cover
        pass


def precharger(etudiant, offres):
    """Fetch, in two queries, the vectors needed to score ``offres`` for ``etudiant``."""
    etudiant._ia_vecteur = Vecteur.objects.filter(
        cible_type=Vecteur.Cible.ETUDIANT, cible_id=etudiant.pk).first()
    par_offre = {v.cible_id: v for v in Vecteur.objects.filter(
        cible_type=Vecteur.Cible.OFFRE, cible_id__in=[o.pk for o in offres])}
    for offre in offres:
        offre._ia_vecteur = par_offre.get(offre.pk)


def _vecteur(objet, cible_type):
    if not hasattr(objet, '_ia_vecteur'):
        objet._ia_vecteur = Vecteur.objects.filter(cible_type=cible_type, cible_id=objet.pk).first()
    return objet._ia_vecteur


def score_offre(offre, etudiant, competences_declarees=()):
    """AI compatibility of ``etudiant`` with ``offre``, or None while vectors are missing."""
    if offre is None or etudiant is None or not getattr(etudiant, 'pk', None):
        return None
    v_etu = _vecteur(etudiant, Vecteur.Cible.ETUDIANT)
    v_off = _vecteur(offre, Vecteur.Cible.OFFRE)
    if v_etu is None:
        _demander('indexer_etudiant', user_id=etudiant.pk)
    if v_off is None:
        _demander('indexer_offre', offre_id=offre.pk)
    if v_etu is None or v_off is None:
        return None
    competences = list(competences_declarees) + v_etu.noms_competences
    meme_modele = v_etu.backend == v_off.backend
    resultat = compatibilite(
        offre.liste_competences, competences,
        v_off.vecteur if meme_modele else None, v_etu.vecteur if meme_modele else None, v_off.backend)
    resultat['source'] = 'ia'
    resultat['backend'] = v_off.backend
    resultat['version'] = v_off.backend_version
    resultat['justification'], resultat['confiance'] = explication.compatibilite(
        resultat, v_etu.nb_caracteres, v_etu.noms_competences, v_off.backend, competences_declarees)
    resultat['niveau_confiance'] = explication.niveau(resultat['confiance'])
    return resultat


def journaliser(offre, etudiant):
    """Store the score shown on the offer page, with its model (items 27 and 33)."""
    from .models import ResultatIA
    from .resultats import enregistrer
    match = getattr(offre, 'match', None) or {}
    if match.get('source') != 'ia':
        return None
    return enregistrer(
        ResultatIA.Type.COMPATIBILITE, 'ETUDIANT', etudiant.pk, match['score'], match['confiance'],
        match['justification'], match['backend'], match.get('version', ''), 'OFFRE', offre.pk,
        {'couverture': match['couverture'], 'semantique': match['semantique']})
