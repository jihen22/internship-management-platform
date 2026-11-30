from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Case, Q, Value, When
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from accounts.mixins import role_required
from accounts.models import User
from notifications.services import notify
from journal.models import Action
from journal.services import enregistrer
from pfe.models import ProjetPFE

from .models import Document
from .services import (
    GenerationImpossible, demander_modification, generer, peut_valider, peut_voir,
    raison_impossible, valider,
)

TYPES = list(Document.Type)


@role_required(User.Role.ADMIN)
def liste(request):
    """Admin: one row per PFE project, with each document to generate or open."""
    q = request.GET.get('q', '').strip()
    projets = (
        ProjetPFE.objects.select_related(
            'etudiant', 'encadrant_acad', 'offre', 'offre__encadrant_pro', 'offre__entreprise', 'soutenance',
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
        ProjetPFE.objects.select_related('etudiant', 'encadrant_acad', 'offre', 'offre__encadrant_pro',
                                         'offre__entreprise', 'offre__encadrant_pro__profil_encadrant_pro'),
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
    enregistrer(Action.DOCUMENT_GENERE, f"Document {document.reference} ({libelle}) {etat} — projet « {projet.sujet} ».",
                objet=document, version=document.version)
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
        'peut_valider': peut_valider(request.user, document),
    })


# ---------------------------------------------------------------------------
# Company supervisor: approve the agreement (item 18)
# ---------------------------------------------------------------------------

@role_required(User.Role.ENCADRANT_PRO)
def mes_conventions(request):
    conventions = (
        Document.objects.filter(type=Document.Type.CONVENTION, projet__offre__encadrant_pro=request.user)
        .select_related('projet', 'projet__etudiant', 'projet__offre', 'valide_par')
        # Waiting for a decision first, then changes requested, then approved.
        .annotate(ordre=Case(
            When(validation=Document.Validation.A_VALIDER, then=Value(0)),
            When(validation=Document.Validation.A_MODIFIER, then=Value(1)),
            default=Value(2),
        ))
        .order_by('ordre', '-date_generation')
    )
    return render(request, 'documents/mes_conventions.html', {'conventions': conventions})


def _convention_a_decider(request, pk):
    document = get_object_or_404(
        Document.objects.select_related('projet', 'projet__etudiant', 'projet__encadrant_acad', 'projet__offre'),
        pk=pk, type=Document.Type.CONVENTION, projet__offre__encadrant_pro=request.user,
    )
    return document


def _prevenir(document, message):
    projet = document.projet
    lien = reverse('documents:voir', args=[document.pk])
    admins = User.objects.filter(role=User.Role.ADMIN, is_active=True)
    for user in [*admins, projet.etudiant, projet.encadrant_acad]:
        notify(user, message, lien)


@role_required(User.Role.ENCADRANT_PRO)
@require_POST
def valider_convention(request, pk):
    document = _convention_a_decider(request, pk)
    if not peut_valider(request.user, document) or not valider(document, request.user):
        messages.error(request, "Cette convention n'est pas (ou plus) en attente de validation.")
        return redirect('documents:voir', pk=document.pk)
    entreprise = document.donnees.get('entreprise') or "L'entreprise"
    enregistrer(Action.CONVENTION_VALIDEE, f"Convention {document.reference} validée par l'entreprise.", objet=document)
    _prevenir(document, f"{entreprise} a validé la convention {document.reference} du projet « {document.projet.sujet} ».")
    messages.success(request, f"Convention {document.reference} validée : le stage est officialisé.")
    return redirect('documents:voir', pk=document.pk)


@role_required(User.Role.ENCADRANT_PRO)
@require_POST
def demander_modification_convention(request, pk):
    document = _convention_a_decider(request, pk)
    commentaire = request.POST.get('commentaire', '').strip()
    if not commentaire:
        messages.error(request, "Indiquez les modifications souhaitées.")
        return redirect('documents:voir', pk=document.pk)
    if not peut_valider(request.user, document) or not demander_modification(document, request.user, commentaire):
        messages.error(request, "Cette convention n'est pas (ou plus) en attente de validation.")
        return redirect('documents:voir', pk=document.pk)
    enregistrer(Action.CONVENTION_A_MODIFIER, f"Modification demandée sur la convention {document.reference}.",
                objet=document, commentaire=commentaire)
    _prevenir(document, f"Modification demandée sur la convention {document.reference} : {commentaire}")
    messages.info(request, "Votre demande de modification a été transmise à l'administration.")
    return redirect('documents:voir', pk=document.pk)
