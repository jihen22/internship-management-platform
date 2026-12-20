"""Rank the applications an offer received by relevance (item 28).

Relevance = the CV–offer compatibility of item 26, computed with *this*
application's CV and cover letter (plus the student's profile skills), with
the same justification and confidence (item 27).
"""

from .models import ResultatIA, Vecteur
from .moteur import explication
from .moteur.score import compatibilite
from .resultats import enregistrer
from .score import _demander


def _vecteurs(cible_type, ids):
    return {v.cible_id: v for v in Vecteur.objects.filter(cible_type=cible_type, cible_id__in=ids)}


def evaluer(candidature, v_cand, v_off, competences_profil=()):
    """Relevance dict of one application, or None while its vectors are missing."""
    if v_cand is None or v_off is None:
        return None
    competences = list(competences_profil) + v_cand.noms_competences
    meme = v_cand.backend == v_off.backend
    r = compatibilite(candidature.offre.liste_competences, competences,
                      v_off.vecteur if meme else None, v_cand.vecteur if meme else None, v_off.backend)
    if r['score'] is None:
        return None
    r['justification'], r['confiance'] = explication.compatibilite(
        r, v_cand.nb_caracteres, v_cand.noms_competences, v_off.backend)
    r['niveau_confiance'] = explication.niveau(r['confiance'])
    r['backend'], r['version'] = v_off.backend, v_off.backend_version
    return r


def classer(candidatures, journaliser=True):
    """Attach ``pertinence`` (dict or None) and ``rang`` to each application, best first."""
    candidatures = list(candidatures)
    v_cands = _vecteurs(Vecteur.Cible.CANDIDATURE, [c.pk for c in candidatures])
    v_offs = _vecteurs(Vecteur.Cible.OFFRE, {c.offre_id for c in candidatures})
    for c in candidatures:
        profil = getattr(c.etudiant, 'profil_etudiant', None)
        c.pertinence = evaluer(c, v_cands.get(c.pk), v_offs.get(c.offre_id),
                               profil.competences_list if profil else ())
        if c.pertinence is None:
            if c.pk not in v_cands:
                _demander('indexer_candidature', candidature_id=c.pk)
            if c.offre_id not in v_offs:
                _demander('indexer_offre', offre_id=c.offre_id)
        elif journaliser:
            p = c.pertinence
            enregistrer(ResultatIA.Type.CLASSEMENT, 'CANDIDATURE', c.pk, p['score'], p['confiance'],
                        p['justification'], p['backend'], p['version'], 'OFFRE', c.offre_id,
                        {'couverture': p['couverture'], 'semantique': p['semantique']})
    candidatures.sort(key=lambda c: (c.pertinence is None, -(c.pertinence or {}).get('score', 0) if c.pertinence else 0))
    for rang, c in enumerate(candidatures, 1):
        c.rang = rang if c.pertinence is not None else None
    return candidatures
