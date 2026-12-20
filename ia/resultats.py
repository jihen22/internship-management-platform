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


def enregistrer_lot(type_resultat, modele, version, elements):
    """Store many results of one model in a fixed number of queries.

    ``elements``: dicts with sujet_type, sujet_id, score, confiance, justification
    (+ optional cible_type, cible_id, details). Unchanged results are skipped.
    """
    if not elements:
        return 0
    try:
        vm = version_modele(type_resultat, modele, version)
        sujets = {(e['sujet_type'], e['sujet_id']) for e in elements}
        derniers = {}
        for r in ResultatIA.objects.filter(type=type_resultat, sujet_id__in={i for _, i in sujets}).order_by('date', 'id'):
            derniers[(r.sujet_type, r.sujet_id, r.cible_type, r.cible_id)] = r
        nouveaux = []
        for e in elements:
            score = round(e['score'], 2) if e['score'] is not None else None
            cle = (e['sujet_type'], e['sujet_id'], e.get('cible_type', ''), e.get('cible_id'))
            d = derniers.get(cle)
            if d and d.score == score and d.version_modele_id == vm.pk and d.confiance == e['confiance']:
                continue
            nouveaux.append(ResultatIA(
                type=type_resultat, sujet_type=e['sujet_type'], sujet_id=e['sujet_id'],
                cible_type=e.get('cible_type', ''), cible_id=e.get('cible_id'), score=score,
                confiance=e['confiance'], justification=list(e['justification']), details=e.get('details') or {},
                modele=modele, version=version, version_modele=vm))
        ResultatIA.objects.bulk_create(nouveaux)
        return len(nouveaux)
    except Exception:
        logger.exception('Résultats IA non enregistrés')
        return 0


def dernier(type_resultat, sujet_type, sujet_id, cible_type='', cible_id=None):
    return ResultatIA.objects.filter(type=type_resultat, sujet_type=sujet_type, sujet_id=sujet_id,
                                     cible_type=cible_type, cible_id=cible_id).first()
