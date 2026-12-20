"""Store AI results with their justification, confidence and model (items 27, 33)."""

import logging

from .models import ResultatIA

logger = logging.getLogger(__name__)


def enregistrer(type_resultat, sujet_type, sujet_id, score, confiance, justification,
                modele, version='', cible_type='', cible_id=None, details=None):
    """Write the result unless the latest one for the same subject is identical."""
    try:
        dernier = ResultatIA.objects.filter(
            type=type_resultat, sujet_type=sujet_type, sujet_id=sujet_id,
            cible_type=cible_type, cible_id=cible_id).first()
        score = round(score, 2) if score is not None else None
        if dernier and dernier.score == score and dernier.modele == modele \
                and dernier.version == version and dernier.confiance == confiance:
            return dernier
        return ResultatIA.objects.create(
            type=type_resultat, sujet_type=sujet_type, sujet_id=sujet_id, cible_type=cible_type,
            cible_id=cible_id, score=score, confiance=confiance, justification=list(justification),
            details=details or {}, modele=modele, version=version)
    except Exception:  # logging a result never breaks a page
        logger.exception('Résultat IA non enregistré')
        return None


def dernier(type_resultat, sujet_type, sujet_id, cible_type='', cible_id=None):
    return ResultatIA.objects.filter(type=type_resultat, sujet_type=sujet_type, sujet_id=sujet_id,
                                     cible_type=cible_type, cible_id=cible_id).first()
