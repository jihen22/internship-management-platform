"""Detect unusual applications and alert the administration (item 32)."""

import hashlib
from collections import Counter
from datetime import timedelta

from .indexation import lire_fichier
from .models import AlerteAnomalie, ResultatIA, Vecteur
from .moteur import anomalies as moteur
from .resultats import enregistrer_lot


def _empreinte(texte):
    texte = ' '.join((texte or '').split()).lower()
    return hashlib.sha256(texte.encode('utf-8')).hexdigest() if texte else ''


def caracteristiques():
    """One feature row per application (ids are kept here: this never leaves the server)."""
    from candidatures.models import Candidature
    candidatures = list(Candidature.objects.select_related('etudiant').order_by('date_candidature'))
    cv_textes = {c.pk: lire_fichier(c.cv) for c in candidatures}
    cv_hash = {pk: _empreinte(t) for pk, t in cv_textes.items()}
    lettre_hash = {c.pk: _empreinte(c.lettre_motivation) for c in candidatures}
    etudiants_par_cv, etudiants_par_lettre = {}, {}
    for c in candidatures:
        if cv_hash[c.pk]:
            etudiants_par_cv.setdefault(cv_hash[c.pk], set()).add(c.etudiant_id)
        if lettre_hash[c.pk]:
            etudiants_par_lettre.setdefault(lettre_hash[c.pk], set()).add(c.etudiant_id)
    nb_cv = {v.cible_id: len(v.competences) for v in Vecteur.objects.filter(cible_type=Vecteur.Cible.CANDIDATURE)}
    totaux = Counter(c.etudiant_id for c in candidatures)
    lignes = []
    for c in candidatures:
        dans_24h = sum(1 for o in candidatures if o.etudiant_id == c.etudiant_id
                       and abs(o.date_candidature - c.date_candidature) <= timedelta(hours=24))
        lignes.append({
            'id': c.pk,
            'nb_24h': dans_24h,
            'nb_total': totaux[c.etudiant_id],
            'cv_caracteres': len(cv_textes[c.pk].strip()),
            'lettre_caracteres': len((c.lettre_motivation or '').strip()),
            'nb_competences_cv': nb_cv.get(c.pk, 0),
            'cv_partage_avec': len(etudiants_par_cv.get(cv_hash[c.pk], {c.etudiant_id})) - 1,
            'lettre_partagee_avec': len(etudiants_par_lettre.get(lettre_hash[c.pk], {c.etudiant_id})) - 1,
        })
    return lignes


def detecter():
    """Score every application, open an alert for the new suspicious ones, notify the admins."""
    from accounts.models import User
    from notifications.services import notify
    from django.urls import reverse
    resultats = moteur.detecter(caracteristiques())
    deja = set(AlerteAnomalie.objects.values_list('candidature_id', flat=True))
    nouvelles = [AlerteAnomalie(candidature_id=r['id'], score=r['score'], raisons=r['raisons'])
                 for r in resultats if r['alerte'] and r['id'] not in deja]
    AlerteAnomalie.objects.bulk_create(nouvelles)
    source = resultats[0]['source'] if resultats else 'regles'
    version = 'regles-1.0'
    if source == 'regles+isolation-forest':
        import sklearn
        version = f'regles+sklearn-{sklearn.__version__}'
    enregistrer_lot(ResultatIA.Type.ANOMALIE, source, version, [
        {'sujet_type': 'CANDIDATURE', 'sujet_id': r['id'], 'score': r['score'], 'confiance': r['confiance'],
         'justification': r['raisons'] or ['Aucun signal inhabituel.']} for r in resultats])
    if nouvelles:
        for admin in User.objects.filter(role=User.Role.ADMIN, is_active=True):
            notify(admin, f'{len(nouvelles)} candidature(s) inhabituelle(s) à vérifier.', reverse('ia:anomalies'))
    return {'analysees': len(resultats), 'nouvelles_alertes': len(nouvelles)}
