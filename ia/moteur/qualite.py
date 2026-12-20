"""Quality and privacy checks of the data given to the models (item 34), without Django.

``controler`` returns a list of checks ``{'code', 'niveau', 'message'}`` where
niveau is OK, AVERTISSEMENT or BLOQUANT. A BLOQUANT check (personal data
found) stops the export of the dataset.
"""

import re
from collections import Counter

from .texte import contient_donnees_personnelles

OK, AVERTISSEMENT, BLOQUANT = 'OK', 'AVERTISSEMENT', 'BLOQUANT'
K_ANONYMAT = 3
SEUIL_MANQUANTS = 0.3
_PSEUDONYME = re.compile(r'^[A-Z]-[0-9a-f]{12}$')


def _check(code, niveau, message):
    return {'code': code, 'niveau': niveau, 'message': message}


def controler(lignes, identifiants=(), quasi_identifiants=(), cible=None, k=K_ANONYMAT):
    """Run every check on a dataset (list of dicts)."""
    checks = []
    if not lignes:
        return [_check('vide', AVERTISSEMENT, 'Jeu de données vide : rien à apprendre.')]
    colonnes = list(lignes[0].keys())
    n = len(lignes)

    # 1. Privacy: no personal data in any value, identifiers are pseudonyms.
    fuites = [(i, c) for i, l in enumerate(lignes) for c, v in l.items()
              if isinstance(v, str) and contient_donnees_personnelles(v)]
    checks.append(_check('donnees_personnelles', BLOQUANT if fuites else OK,
                         f'{len(fuites)} valeur(s) ressemblent à un e-mail ou un téléphone.' if fuites
                         else 'Aucun e-mail ni téléphone dans les valeurs.'))
    mauvais = [c for c in identifiants if any(not _PSEUDONYME.match(str(l.get(c, ''))) for l in lignes)]
    checks.append(_check('pseudonymes', BLOQUANT if mauvais else OK,
                         f'Identifiants non pseudonymisés : {", ".join(mauvais)}.' if mauvais
                         else 'Tous les identifiants sont des pseudonymes.'))

    # 2. k-anonymity on the quasi-identifiers.
    if quasi_identifiants:
        groupes = Counter(tuple(l.get(c) for c in quasi_identifiants) for l in lignes)
        rares = sum(t for t in groupes.values() if t < k)
        checks.append(_check('k_anonymat', AVERTISSEMENT if rares else OK,
                             f'{rares} ligne(s) dans un groupe de moins de {k} personnes '
                             f'({", ".join(quasi_identifiants)}) : à généraliser.' if rares
                             else f'Chaque combinaison ({", ".join(quasi_identifiants)}) concerne au moins {k} lignes.'))

    # 3. Completeness.
    for c in colonnes:
        manquants = sum(1 for l in lignes if l.get(c) in (None, ''))
        if manquants / n > SEUIL_MANQUANTS:
            checks.append(_check(f'manquants_{c}', AVERTISSEMENT,
                                 f'Colonne « {c} » vide pour {round(100 * manquants / n)} % des lignes.'))

    # 4. Duplicates.
    signatures = Counter(tuple(sorted((k2, str(v)) for k2, v in l.items())) for l in lignes)
    doublons = sum(t - 1 for t in signatures.values() if t > 1)
    checks.append(_check('doublons', AVERTISSEMENT if doublons else OK,
                         f'{doublons} ligne(s) en double.' if doublons else 'Aucune ligne en double.'))

    # 5. Ranges: counts and durations are never negative.
    negatifs = [c for c in colonnes if any(isinstance(l.get(c), (int, float)) and not isinstance(l.get(c), bool)
                                           and l.get(c) < 0 for l in lignes)]
    checks.append(_check('plages', AVERTISSEMENT if negatifs else OK,
                         f'Valeurs négatives dans : {", ".join(negatifs)}.' if negatifs
                         else 'Toutes les valeurs numériques sont dans leur plage.'))

    # 6. Balance of the target column.
    if cible:
        classes = Counter(l.get(cible) for l in lignes)
        part = max(classes.values()) / n
        checks.append(_check('equilibre', AVERTISSEMENT if part > 0.9 and n >= 10 else OK,
                             f'« {cible} » : {dict(classes)}' + (' — une classe domine à plus de 90 %.'
                                                                  if part > 0.9 and n >= 10 else '.')))
    return checks


def statut(checks):
    niveaux = {c['niveau'] for c in checks}
    return BLOQUANT if BLOQUANT in niveaux else AVERTISSEMENT if AVERTISSEMENT in niveaux else OK


def generaliser(lignes, quasi_identifiants, colonne_date, k=K_ANONYMAT):
    """Make rare groups less precise: their month (YYYY-MM) becomes the year (YYYY)."""
    groupes = Counter(tuple(l.get(c) for c in quasi_identifiants) for l in lignes)
    sortie = []
    for l in lignes:
        if groupes[tuple(l.get(c) for c in quasi_identifiants)] < k and l.get(colonne_date):
            l = {**l, colonne_date: str(l[colonne_date])[:4]}
        sortie.append(l)
    return sortie
