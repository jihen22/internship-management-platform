"""Store AI results with their justification, confidence and model (items 27, 33)."""

import logging

from django.utils import timezone

from .models import ResultatIA, VersionModele
from .moteur import registre

logger = logging.getLogger(__name__)


def version_modele(type_resultat, modele, version=''):
    """The VersionModele row of this model + parameters (created on first use)."""
    params = registre.parametres(type_resultat)
    cle = registre.empreinte(modele, version, params)
    obj, cree = VersionModele.objects.get_or_create(
        type=type_resultat, empreinte=cle, defaults={'nom': modele, 'version': version, 'parametres': params})
    if not cree:
        VersionModele.objects.filter(pk=obj.pk).update(derniere_utilisation=timezone.now())
    return obj


def enregistrer(type_resultat, sujet_type, sujet_id, score, confiance, justification,
                modele, version='', cible_type='', cible_id=None, details=None):
    """Write the result unless the latest one for the same subject is identical."""
    try:
        vm = version_modele(type_resultat, modele, version)
        dernier = ResultatIA.objects.filter(
            type=type_resultat, sujet_type=sujet_type, sujet_id=sujet_id,
            cible_type=cible_type, cible_id=cible_id).first()
        score = round(score, 2) if score is not None else None
        if dernier and dernier.score == score and dernier.version_modele_id == vm.pk \
                and dernier.confiance == confiance:
            return dernier
        return ResultatIA.objects.create(
            type=type_resultat, sujet_type=sujet_type, sujet_id=sujet_id, cible_type=cible_type,
            cible_id=cible_id, score=score, confiance=confiance, justification=list(justification),
            details=details or {}, modele=modele, version=version, version_modele=vm)
    except Exception:  # logging a result never breaks a page
        logger.exception('Résultat IA non enregistré')
        return None


def dernier(type_resultat, sujet_type, sujet_id, cible_type='', cible_id=None):
    return ResultatIA.objects.filter(type=type_resultat, sujet_type=sujet_type, sujet_id=sujet_id,
                                     cible_type=cible_type, cible_id=cible_id).first()
