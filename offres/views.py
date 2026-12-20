from urllib.parse import quote, urlencode

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from accounts.mixins import RoleRequiredMixin, role_required
from accounts.models import Domaine, Entreprise, User
from candidatures.models import Candidature
from notifications.services import notify
from journal.models import Action
from journal.services import enregistrer

from accounts.models import ProfilEtudiant

from .correspondance import correspondance, niveau
from .forms import OffreForm
from .models import Offre


# ---------------------------------------------------------------------------
# Student: browse published offers
# ---------------------------------------------------------------------------

def competences_de(user):
    profil = ProfilEtudiant.objects.filter(user=user).first()
    return profil.competences_list if profil else []


def annoter_correspondance(offres, competences, etudiant=None):
    """Attach ``match`` (shared / missing skills, score) and ``match_niveau`` to each offer.

    With ``etudiant``, the AI score (profile + CV, item 26) is used when ready.
    """
    if etudiant is not None:
        try:
            from ia.score import precharger
            precharger(etudiant, offres)
        except Exception:
            pass
    for offre in offres:
        offre.match = correspondance(offre.liste_competences, competences, offre, etudiant)
        offre.match_niveau = niveau(offre.match['score'])
    return offres


class OffreListView(RoleRequiredMixin, ListView):
    """Published offers with search, filters and sort (students only)."""

    model = Offre
    template_name = 'offres/offre_list.html'
    context_object_name = 'offres'
    paginate_by = 9
    allowed_roles = (User.Role.ETUDIANT,)
    TRIS = [('recent', 'Plus récentes'), ('correspondance', 'Meilleure correspondance'),
            ('limite', 'Date limite proche')]

    def get_queryset(self):
        qs = Offre.objects.filter(status=Offre.Status.PUBLIEE).select_related('encadrant_pro', 'entreprise')
        q = self.request.GET.get('q', '').strip()
        type_ = self.request.GET.get('type', '').strip()
        domaine = self.request.GET.get('domaine', '').strip()
        if domaine in Domaine.values:
            qs = qs.filter(domaine=domaine)
        if q:
            qs = qs.filter(
                Q(titre__icontains=q)
                | Q(description__icontains=q)
                | Q(competences__icontains=q)
                | Q(entreprise__nom__icontains=q)
                | Q(entreprise__ville__icontains=q)
            )
        if type_ in Offre.Type.values:
            qs = qs.filter(type=type_)

        # A few dozen published offers at most: matching and sorting in Python stays cheap.
        offres = annoter_correspondance(list(qs.order_by('-date_publication', '-date_creation')),
                                        competences_de(self.request.user), self.request.user)
        tri = self.request.GET.get('tri')
        if tri == 'correspondance':
            offres.sort(key=lambda o: -(o.match['score'] if o.match['score'] is not None else -1))
        elif tri == 'limite':
            offres.sort(key=lambda o: (o.date_limite is None or o.candidatures_closes,
                                       o.date_limite or timezone.localdate()))
        return offres

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '')
        context['type_selected'] = self.request.GET.get('type', '')
        context['domaine_selected'] = self.request.GET.get('domaine', '')
        context['tri_selected'] = self.request.GET.get('tri', 'recent')
        context['types'] = Offre.Type.choices
        context['domaines'] = Domaine.choices
        context['tris'] = self.TRIS
        context['a_des_competences'] = bool(competences_de(self.request.user))
        filtres = {k: v for k, v in self.request.GET.items() if k != 'page' and v}
        context['filtres_url'] = urlencode(filtres, quote_via=quote)
        # Recommendations (item 29) on the first page, when nothing is filtered.
        context['recommandations'] = []
        if not filtres and context['page_obj'].number == 1:
            try:
                from ia.recommandation import recommander
                context['recommandations'] = recommander(self.request.user)
            except Exception:
                pass
        return context


class OffreDetailView(RoleRequiredMixin, DetailView):
    model = Offre
    template_name = 'offres/offre_detail.html'
    context_object_name = 'offre'
    allowed_roles = (User.Role.ETUDIANT,)

    def get_queryset(self):
        # Drafts, offers under review and refused offers stay hidden from students.
        return Offre.objects.filter(status=Offre.Status.PUBLIEE).select_related(
            'encadrant_pro', 'encadrant_pro__profil_encadrant_pro', 'entreprise')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        offre = self.object
        competences = competences_de(self.request.user)
        annoter_correspondance([offre], competences, self.request.user)
        try:
            from ia.score import journaliser
            journaliser(offre, self.request.user)
        except Exception:
            pass
        context['a_des_competences'] = bool(competences)
        context['deja_postule'] = Candidature.objects.filter(
            etudiant=self.request.user, offre=offre
        ).exists()
        similaires = (Offre.objects.filter(status=Offre.Status.PUBLIEE, domaine=offre.domaine)
                      .exclude(pk=offre.pk).select_related('entreprise').order_by('-date_publication'))
        context['similaires'] = annoter_correspondance(
            [o for o in similaires[:6] if not o.candidatures_closes][:3], competences, self.request.user)
        return context


# ---------------------------------------------------------------------------
# Company supervisor: manage own offers
# ---------------------------------------------------------------------------

class MesOffresListView(RoleRequiredMixin, ListView):
    template_name = 'offres/mes_offres.html'
    context_object_name = 'offres'
    allowed_roles = (User.Role.ENCADRANT_PRO,)

    def get_queryset(self):
        return Offre.objects.filter(encadrant_pro=self.request.user).select_related('entreprise')


class OffreWizardMixin:
    """Shared by creation and edition: the wizard needs the user and the company list."""

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context['form']
        context['mon_entreprise'] = form.mon_entreprise
        context['entreprise_form'] = form.entreprise_form
        entreprises = list(Entreprise.objects.all())
        context['entreprises'] = entreprises
        # For the live preview and the company card of the « existing company » choice.
        context['entreprises_json'] = {
            e.pk: {'nom': e.nom, 'initiales': e.initiales, 'ville': e.ville, 'secteur': e.secteur,
                   'taille': e.get_taille_display() if e.taille else ''}
            for e in entreprises
        }
        context['competences_suggerees'] = COMPETENCES_SUGGEREES
        context['etapes'] = ETAPES_WIZARD
        return context

    def form_valid(self, form):
        if form.entreprise_reutilisee is not None:
            messages.info(self.request, f"« {form.entreprise_reutilisee.nom} » existait déjà : l'offre lui est rattachée.")
        return super().form_valid(form)


ETAPES_WIZARD = [
    (1, 'Entreprise', "Le lieu d'accueil"),
    (2, 'Le poste', 'Titre, type, missions'),
    (3, 'Le profil', 'Compétences, niveau'),
    (4, 'Conditions', 'Durée, dates, modalités'),
    (5, 'Vérification', 'Relire et soumettre'),
]

# Skills offered as one-click suggestions in the wizard, by field.
COMPETENCES_SUGGEREES = {
    Domaine.GENIE_LOGICIEL: ['Python', 'Django', 'Java', 'Spring Boot', 'React', 'Angular', 'SQL', 'Git', 'Docker', 'REST'],
    Domaine.DATA_IA: ['Python', 'pandas', 'scikit-learn', 'TensorFlow', 'SQL', 'Power BI', 'Spark', 'NLP'],
    Domaine.RESEAUX: ['Linux', 'Cisco', 'TCP/IP', 'VPN', 'Zabbix', 'Ansible', 'Wireshark'],
    Domaine.CYBERSECURITE: ['Pentest', 'OWASP', 'Kali Linux', 'SIEM', 'Firewall', 'Cryptographie', 'ISO 27001'],
    Domaine.SYSTEMES_EMBARQUES: ['C', 'C++', 'STM32', 'Arduino', 'IoT', 'MQTT', 'FreeRTOS'],
}


class OffreCreateView(RoleRequiredMixin, OffreWizardMixin, CreateView):
    model = Offre
    form_class = OffreForm
    template_name = 'offres/offre_form.html'
    allowed_roles = (User.Role.ENCADRANT_PRO,)

    def form_valid(self, form):
        form.instance.encadrant_pro = self.request.user
        if self.request.POST.get('action') == 'soumettre':
            form.instance.status = Offre.Status.EN_VALIDATION
            messages.success(self.request, 'Offre créée et soumise à validation.')
        else:
            messages.success(self.request, 'Offre enregistrée en brouillon.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('offres:mes_offres')


class OffreUpdateView(RoleRequiredMixin, OffreWizardMixin, UpdateView):
    model = Offre
    form_class = OffreForm
    template_name = 'offres/offre_form.html'
    allowed_roles = (User.Role.ENCADRANT_PRO,)

    def get_queryset(self):
        return Offre.objects.filter(encadrant_pro=self.request.user)

    def form_valid(self, form):
        if self.request.POST.get('action') == 'soumettre':
            form.instance.status = Offre.Status.EN_VALIDATION
            form.instance.motif_refus = ''
            messages.success(self.request, 'Offre soumise à validation.')
        else:
            messages.success(self.request, 'Offre mise à jour.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('offres:mes_offres')


@role_required(User.Role.ENCADRANT_PRO)
@require_POST
def soumettre_offre(request, pk):
    """Move a draft/rejected own offer to the validation queue."""
    offre = get_object_or_404(Offre, pk=pk, encadrant_pro=request.user)
    if offre.status in (Offre.Status.BROUILLON, Offre.Status.REFUSEE):
        offre.status = Offre.Status.EN_VALIDATION
        offre.motif_refus = ''
        offre.save(update_fields=['status', 'motif_refus'])
        messages.success(request, f'L\'offre « {offre.titre} » est soumise à validation.')
    return redirect('offres:mes_offres')


# ---------------------------------------------------------------------------
# Academic supervisor: validate / reject offers of their field
# ---------------------------------------------------------------------------

def offres_a_valider_pour(user):
    """Offers waiting for ``user``'s decision: their field, plus offers without a field.

    Offers created before fields existed have an empty ``domaine``; every academic
    supervisor sees them so they never get stuck in the queue.
    """
    domaines = [''] + ([user.domaine] if user.domaine else [])
    return Offre.objects.filter(status=Offre.Status.EN_VALIDATION, domaine__in=domaines)


class OffresAValiderListView(RoleRequiredMixin, ListView):
    template_name = 'offres/offres_a_valider.html'
    context_object_name = 'offres'
    allowed_roles = (User.Role.ENCADRANT_ACAD,)

    def get_queryset(self):
        return offres_a_valider_pour(self.request.user).select_related('encadrant_pro', 'entreprise')


@role_required(User.Role.ENCADRANT_ACAD)
@require_POST
def valider_offre(request, pk):
    offre = get_object_or_404(offres_a_valider_pour(request.user), pk=pk)
    offre.status = Offre.Status.PUBLIEE
    offre.date_publication = timezone.now()
    offre.motif_refus = ''
    offre.save(update_fields=['status', 'date_publication', 'motif_refus'])
    enregistrer(Action.OFFRE_VALIDEE, f"Offre « {offre.titre} » validée et publiée.", objet=offre)
    notify(
        offre.encadrant_pro,
        f'Votre offre « {offre.titre} » a été validée et publiée.',
        reverse('offres:mes_offres'),
    )
    messages.success(request, f"L'offre « {offre.titre} » est publiée.")
    return redirect('offres:offres_a_valider')


@role_required(User.Role.ENCADRANT_ACAD)
@require_POST
def refuser_offre(request, pk):
    offre = get_object_or_404(offres_a_valider_pour(request.user), pk=pk)
    offre.status = Offre.Status.REFUSEE
    offre.motif_refus = request.POST.get('motif', '').strip()
    offre.save(update_fields=['status', 'motif_refus'])
    enregistrer(Action.OFFRE_REFUSEE, f"Offre « {offre.titre} » refusée.", objet=offre, motif=offre.motif_refus)
    suffix = f' Motif : {offre.motif_refus}' if offre.motif_refus else ''
    notify(
        offre.encadrant_pro,
        f'Votre offre « {offre.titre} » a été refusée.{suffix}',
        reverse('offres:mes_offres'),
    )
    messages.warning(request, f"L'offre « {offre.titre} » est refusée.")
    return redirect('offres:offres_a_valider')
