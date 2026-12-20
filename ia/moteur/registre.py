"""Parameters of each model, recorded with every result (item 33), without Django.

When a weight, threshold or calibration changes, the fingerprint of the
parameters changes too: results computed before and after the change are
linked to two different model versions.
"""

import hashlib
import json

from . import VERSION_MOTEUR


def parametres(type_resultat):
    from . import recommandation, score
    commun = {'moteur': VERSION_MOTEUR}
    if type_resultat in ('COMPATIBILITE', 'CLASSEMENT'):
        return {**commun, 'poids_competences': score.POIDS_COMPETENCES, 'calibration': score.CALIBRATION}
    if type_resultat == 'RECOMMANDATION':
        return {**commun, 'poids_competences': score.POIDS_COMPETENCES, 'seuil': recommandation.SEUIL,
                'bonus': [recommandation.BONUS_DOMAINE, recommandation.BONUS_NOUVELLE, recommandation.BONUS_URGENTE]}
    extra = {}
    try:
        if type_resultat == 'SIMILARITE':
            from . import similarite
            extra = similarite.PARAMETRES
        elif type_resultat == 'RISQUE':
            from . import risque
            extra = risque.PARAMETRES
        elif type_resultat == 'ANOMALIE':
            from . import anomalies
            extra = anomalies.PARAMETRES
    except ImportError:
        pass
    return {**commun, **extra}


def empreinte(nom, version, params):
    brut = json.dumps({'nom': nom, 'version': version, 'parametres': params}, sort_keys=True, default=str)
    return hashlib.sha256(brut.encode('utf-8')).hexdigest()[:16]
