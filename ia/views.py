"""Pages of the AI service."""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.mixins import role_required
from accounts.models import User

from . import file
from .models import TacheIA
from .moteur import VERSION_MOTEUR, vecteurs


@role_required(User.Role.ADMIN)
def service(request):
    """Admin view of the AI service: queue, engine, recent tasks (item 24)."""
    par_statut = dict(TacheIA.objects.values_list('statut').annotate(n=Count('id')))
    backend = vecteurs.backend_actif()
    return render(request, 'ia/service.html', {
        'par_statut': [(s, libelle, par_statut.get(s, 0)) for s, libelle in TacheIA.Statut.choices],
        'taches': TacheIA.objects.select_related('demandeur')[:30],
        'mode': file.mode(),
        'moteur': {'version': VERSION_MOTEUR, 'backend': backend.nom,
                   'backend_version': backend.version, 'bibliotheques': vecteurs.bibliotheques()},
    })


@require_POST
@role_required(User.Role.ADMIN)
def lancer_diagnostic(request):
    tache = file.soumettre('diagnostic', demandeur=request.user)
    messages.success(request, f'Diagnostic envoyé au service IA (tâche n° {tache.pk}).')
    return redirect('ia:service')


@require_POST
@role_required(User.Role.ADMIN)
def traiter_file(request):
    """Run the waiting tasks now (useful when no worker process is running)."""
    faites = file.executer_en_attente()
    messages.success(request, f'{faites} tâche(s) IA exécutée(s).')
    return redirect('ia:service')


def etat_tache(request, pk):
    """JSON status of a task, for the person who asked for it or an admin."""
    if not request.user.is_authenticated:
        raise PermissionDenied
    tache = get_object_or_404(TacheIA, pk=pk)
    if request.user.role != User.Role.ADMIN and tache.demandeur_id != request.user.pk:
        raise PermissionDenied
    return JsonResponse({'id': tache.pk, 'type': tache.type, 'statut': tache.statut,
                         'resultat': tache.resultat, 'terminee': tache.terminee})


@require_POST
@role_required(User.Role.ETUDIANT)
def ajouter_competences(request):
    """Add skills detected in the student's CV to their profile (item 25)."""
    from accounts.models import ProfilEtudiant
    from .indexation import competences_cv
    profil, _ = ProfilEtudiant.objects.get_or_create(user=request.user)
    proposees = set(competences_cv(request.user))
    choisies = [c for c in request.POST.getlist('competences') if c in proposees]
    if choisies:
        profil.competences = ', '.join(profil.competences_list + choisies)
        profil.save()
        messages.success(request, f"{len(choisies)} compétence(s) ajoutée(s) à votre profil.")
    return redirect('accounts:profil_etudiant')


@role_required(User.Role.ADMIN)
def resultats(request):
    """Every AI result with its justification, confidence and model (items 27, 33)."""
    from django.core.paginator import Paginator
    from .models import ResultatIA
    qs = ResultatIA.objects.select_related('version_modele')
    version = request.GET.get('version', '')
    if version.isdigit():
        qs = qs.filter(version_modele_id=version)
    type_ = request.GET.get('type', '')
    if type_ in ResultatIA.Type.values:
        qs = qs.filter(type=type_)
    page = Paginator(qs, 25).get_page(request.GET.get('page'))
    return render(request, 'ia/resultats.html', {
        'page': page, 'types': ResultatIA.Type.choices, 'type_selected': type_,
    })


@role_required(User.Role.ADMIN)
def donnees(request):
    """Anonymised datasets: preview, export, download (item 9)."""
    from .donnees import JEUX, preparer
    from .models import JeuDeDonnees
    if request.method == 'POST':
        nom = request.POST.get('jeu')
        if nom in JEUX:
            file.soumettre('exporter_donnees', {'nom': nom, 'auteur_id': request.user.pk})
            messages.success(request, f'Export « {nom} » demandé au service IA.')
        return redirect('ia:donnees')
    apercus = {}
    for nom in JEUX:
        lignes, _ = preparer(nom)
        apercus[nom] = {'total': len(lignes), 'colonnes': list(lignes[0].keys()) if lignes else [],
                        'lignes': [list(l.values()) for l in lignes[:5]]}
    return render(request, 'ia/donnees.html', {'apercus': apercus, 'jeux': JeuDeDonnees.objects.all()[:20]})


@role_required(User.Role.ADMIN)
def telecharger_jeu(request, pk):
    from django.http import FileResponse
    from .models import JeuDeDonnees
    jeu = get_object_or_404(JeuDeDonnees, pk=pk)
    return FileResponse(jeu.fichier.open('rb'), as_attachment=True, filename=jeu.fichier.name.split('/')[-1])


@role_required(User.Role.ADMIN)
def versions(request):
    """Model versions and the results each one produced (item 33)."""
    from django.db.models import Avg
    from .models import VersionModele
    lignes = VersionModele.objects.annotate(nb=Count('resultats'), confiance=Avg('resultats__confiance'))
    return render(request, 'ia/versions.html', {'versions': lignes})


@role_required(User.Role.ADMIN)
def qualite(request):
    """Quality and privacy of the AI data (item 34)."""
    from .models import ControleQualite
    from .qualite import CONSERVATION_TACHES_JOURS, couverture_indexation
    if request.method == 'POST':
        file.soumettre('controler_donnees', demandeur=request.user, cle='controler_donnees')
        messages.success(request, 'Contrôles demandés au service IA.')
        return redirect('ia:qualite')
    derniers = {}
    for c in ControleQualite.objects.all()[:50]:
        derniers.setdefault(c.jeu, c)
    return render(request, 'ia/qualite.html', {
        'derniers': derniers.values(), 'historique': ControleQualite.objects.all()[:15],
        'couverture': couverture_indexation(), 'conservation': CONSERVATION_TACHES_JOURS,
    })


def _livrable_visible(request, pk):
    """The deliverable, if the user is its academic supervisor (or an admin)."""
    from pfe.models import Livrable
    if not request.user.is_authenticated:
        raise PermissionDenied
    livrable = get_object_or_404(Livrable.objects.select_related('projet', 'projet__etudiant'), pk=pk)
    if request.user.role == User.Role.ADMIN:
        return livrable
    if request.user.role == User.Role.ENCADRANT_ACAD and livrable.projet.encadrant_acad_id == request.user.pk:
        return livrable
    raise PermissionDenied


def similarite_livrable(request, pk):
    """Similarity of a report with the other reports, close passages side by side (item 30)."""
    from pfe.models import Livrable
    from .similarite import analyser, niveau, resultat_de
    livrable = _livrable_visible(request, pk)
    if request.method == 'POST':
        analyser(livrable)
        messages.success(request, 'Analyse de similarité mise à jour.')
        return redirect('ia:similarite_livrable', pk=pk)
    resultat = resultat_de(livrable)
    sources = []
    if resultat:
        projets = {l.pk: l for l in Livrable.objects.filter(
            pk__in=[s['id'] for s in resultat.details.get('sources', [])]).select_related('projet')}
        for s in resultat.details.get('sources', []):
            autre = projets.get(s['id'])
            sources.append({**s, 'livrable': autre})
        for p in resultat.details.get('passages', []):
            p['source_livrable'] = projets.get(p['source'])
    return render(request, 'ia/similarite.html', {
        'livrable': livrable, 'resultat': resultat, 'sources': sources,
        'niveau': niveau(resultat.score if resultat else None),
    })


@role_required(User.Role.ADMIN)
def anomalies(request):
    """Unusual applications to verify (item 32)."""
    from django.utils import timezone
    from .models import AlerteAnomalie
    if request.method == 'POST':
        if request.POST.get('action') == 'analyser':
            file.soumettre('detecter_anomalies', demandeur=request.user, cle='detecter_anomalies')
            messages.success(request, 'Analyse des candidatures demandée au service IA.')
            return redirect('ia:anomalies')
        alerte_id = request.POST.get('alerte', '')
        if not str(alerte_id).isdigit():
            messages.error(request, 'Alerte introuvable.')
            return redirect('ia:anomalies')
        alerte = get_object_or_404(AlerteAnomalie, pk=int(alerte_id))
        statut = request.POST.get('statut')
        if statut in (AlerteAnomalie.Statut.FAUSSE_ALERTE, AlerteAnomalie.Statut.CONFIRMEE,
                      AlerteAnomalie.Statut.A_VERIFIER):
            alerte.statut = statut
            alerte.commentaire = request.POST.get('commentaire', '').strip()[:1000]
            alerte.verifie_par = request.user if statut != AlerteAnomalie.Statut.A_VERIFIER else None
            alerte.date_verification = timezone.now() if alerte.verifie_par else None
            alerte.save()
            messages.success(request, f'Alerte marquée « {alerte.get_statut_display()} ».')
        return redirect('ia:anomalies')
    filtre = request.GET.get('statut', AlerteAnomalie.Statut.A_VERIFIER)
    alertes = AlerteAnomalie.objects.select_related(
        'candidature__etudiant', 'candidature__offre', 'candidature__offre__entreprise', 'verifie_par')
    if filtre in AlerteAnomalie.Statut.values:
        alertes = alertes.filter(statut=filtre)
    compte = dict(AlerteAnomalie.objects.values_list('statut').annotate(n=Count('id')))
    analyse_en_cours = TacheIA.objects.filter(
        type='detecter_anomalies',
        statut__in=[TacheIA.Statut.EN_ATTENTE, TacheIA.Statut.EN_COURS],
    ).exists()
    derniere_analyse = TacheIA.objects.filter(
        type='detecter_anomalies',
        statut=TacheIA.Statut.TERMINEE,
    ).first()
    return render(request, 'ia/anomalies.html', {
        'alertes': alertes, 'filtre': filtre,
        'statuts': [(s, l, compte.get(s, 0)) for s, l in AlerteAnomalie.Statut.choices],
        'analyse_en_cours': analyse_en_cours,
        'derniere_analyse': derniere_analyse,
    })
