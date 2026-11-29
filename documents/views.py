from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.mixins import role_required
from accounts.models import User
from notifications.services import notify
from pfe.models import ProjetPFE

from .models import Document
from .services import GenerationImpossible, generer, peut_voir, raison_impossible

TYPES = list(Document.Type)


@role_required(User.Role.ADMIN)
def liste(request):
    """Admin: one row per PFE project, with each document to generate or open."""
    q = request.GET.get('q', '').strip()
    projets = (
        ProjetPFE.objects.select_related(
            'etudiant', 'encadrant_acad', 'offre', 'offre__encadrant_pro', 'soutenance',
        )
        .prefetch_related('documents', 'soutenance__notes')
        .order_by('etudiant__last_name', 'etudiant__username')
    )
    if q:
        projets = projets.filter(
            Q(sujet__icontains=q) | Q(etudiant__username__icontains=q)
            | Q(etudiant__first_name__icontains=q) | Q(etudiant__last_name__icontains=q)
        )
    lignes = []
    for projet in projets:
        par_type = {d.type: d for d in projet.documents.all()}
        lignes.append({
            'projet': projet,
            'cellules': [
                {'type': t, 'document': par_type.get(t), 'raison': raison_impossible(projet, t)}
                for t in TYPES
            ],
        })
    return render(request, 'documents/liste.html', {
        'lignes': lignes,
        'types': TYPES,
        'q': q,
        'nb_documents': Document.objects.count(),
    })


@role_required(User.Role.ADMIN)
@require_POST
def generer_document(request, projet_pk, type_):
    projet = get_object_or_404(
        ProjetPFE.objects.select_related('etudiant', 'encadrant_acad', 'offre', 'offre__encadrant_pro'),
        pk=projet_pk,
    )
    if type_ not in Document.Type.values:
        return redirect('documents:liste')
    try:
        document, cree = generer(projet, type_, request.user)
    except GenerationImpossible as exc:
        messages.error(request, str(exc))
        return redirect('documents:liste')

    lien = reverse('documents:voir', args=[document.pk])
    libelle = document.get_type_display().lower()
    verbe = 'est disponible' if cree else 'a été mis à jour'
    destinataires = [projet.etudiant, projet.encadrant_acad]
    if type_ == Document.Type.CONVENTION and projet.offre:
        destinataires.append(projet.offre.encadrant_pro)
    for user in destinataires:
        notify(user, f"Le document « {libelle} » ({document.reference}) du projet « {projet.sujet} » {verbe}.", lien)
    etat = 'généré' if cree else f'régénéré (version {document.version})'
    messages.success(request, f"Document {document.reference} ({libelle}) {etat}.")
    return redirect('documents:liste')


@login_required
def voir(request, pk):
    document = get_object_or_404(
        Document.objects.select_related('projet', 'projet__offre', 'genere_par'), pk=pk,
    )
    if not peut_voir(request.user, document):
        raise PermissionDenied
    return render(request, f'documents/{document.type.lower()}.html', {
        'document': document,
        'd': document.donnees,
    })
