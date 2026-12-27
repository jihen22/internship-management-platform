from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse , reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView

from candidatures.models import Candidature
from documents.models import Document
from offres.models import Offre
from offres.views import offres_a_valider_pour
from pfe.charge import charge_encadrant
from journal.models import Action
from journal.services import enregistrer
from pfe import stage as pfe_stage
from pfe.models import ProjetPFE
from soutenances.conflits import detecter_conflits

from . import analytique
from .forms import BootstrapAuthenticationForm, BootstrapPasswordChangeForm, ProfilEtudiantForm, StudentRegistrationForm , EncadrantProRegistrationForm , ProfilEncadrantProForm, UserInfoForm
from .mixins import role_required
from .models import Entreprise, ProfilEncadrantPro, ProfilEtudiant, User


def home(request):
    """Public landing page.

    Rendered for everyone (including authenticated users): the hero buttons
    simply switch to "Aller à mon tableau de bord" when logged in.
    """
    return render(request, 'home.html')


class LoginView(auth_views.LoginView):
    template_name = 'accounts/login.html'
    authentication_form = BootstrapAuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):
        """Send the user straight to the dashboard of their role."""
        return self.get_redirect_url() or self.request.user.get_dashboard_url()


class LogoutView(auth_views.LogoutView):
    next_page = reverse_lazy('accounts:login')


class RegisterView(CreateView):
    """Student self-registration."""

    form_class = StudentRegistrationForm
    template_name = 'accounts/register.html'
    success_url = reverse_lazy('accounts:login')
    extra_context = {'type_compte': 'etudiant'}

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('accounts:dashboard')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, 'Compte créé avec succès, vous pouvez vous connecter.')
        return super().form_valid(form)

class EncadrantProRegisterView(RegisterView):
    """Inscription d'un encadrant professionnel (réutilise toute la logique de RegisterView)."""

    form_class = EncadrantProRegistrationForm
    extra_context = {'type_compte': 'encadrant_pro'}


@login_required
def dashboard(request):
    """Single entry point redirecting to the dashboard of the user's role."""
    return redirect(request.user.get_dashboard_url())


# ---------------------------------------------------------------------------
# One dashboard per role
# ---------------------------------------------------------------------------

@role_required(User.Role.ETUDIANT)
def dashboard_etudiant(request):
    candidatures = request.user.candidatures.select_related('offre', 'offre__encadrant_pro', 'offre__entreprise')
    profil, _ = ProfilEtudiant.objects.get_or_create(user=request.user)
    offres_recentes = (
        Offre.objects.filter(status=Offre.Status.PUBLIEE).select_related('encadrant_pro', 'entreprise')[:3]
    )
    context = {
        'candidatures_total': candidatures.count(),
        'candidatures_en_attente': candidatures.filter(status=Candidature.Status.EN_ATTENTE).count(),
        'candidatures_acceptees': candidatures.filter(status=Candidature.Status.ACCEPTEE).count(),
        'candidatures_refusees': candidatures.filter(status=Candidature.Status.REFUSEE).count(),
        'dernieres_candidatures': candidatures[:5],
        'offres_recentes': offres_recentes,
        'offres_postulees': set(candidatures.values_list('offre_id', flat=True)),
        'profil': profil,
        'profil_completion': profil.completion,
    }
    try:  # personalised recommendations (item 29); the dashboard never depends on the AI
        from ia.recommandation import recommander
        context['recommandations'] = recommander(request.user)
    except Exception:
        context['recommandations'] = []
    return render(request, 'accounts/dashboards/etudiant.html', context)


@role_required(User.Role.ENCADRANT_PRO)
def dashboard_encadrant_pro(request):
    offres = Offre.objects.filter(encadrant_pro=request.user)
    context = {
        'offres_count': offres.count(),
        'offres_publiees_count': offres.filter(status=Offre.Status.PUBLIEE).count(),
        'candidatures_count': Candidature.objects.filter(offre__encadrant_pro=request.user).count(),
        'candidatures_attente_count': Candidature.objects.filter(
            offre__encadrant_pro=request.user, status=Candidature.Status.EN_ATTENTE
        ).count(),
        'conventions_a_valider': Document.objects.filter(
            type=Document.Type.CONVENTION, validation=Document.Validation.A_VALIDER,
            projet__offre__encadrant_pro=request.user,
        ).count(),
        'stagiaires_count': ProjetPFE.objects.filter(offre__encadrant_pro=request.user).count(),
        'evaluations_a_faire': ProjetPFE.objects.filter(
            offre__encadrant_pro=request.user, status__in=pfe_stage.ETATS_EVALUATION, evaluation_stage__isnull=True,
        ).count(),
    }
    return render(request, 'accounts/dashboards/encadrant_pro.html', context)


@role_required(User.Role.ENCADRANT_ACAD)
def dashboard_encadrant_acad(request):
    context = {
        'projets_disponibles': ProjetPFE.objects.filter(encadrant_acad__isnull=True).count(),
        'offres_a_valider': offres_a_valider_pour(request.user).count(),
        'charge': charge_encadrant(request.user),
        'projets_a_risque': [],
    }
    try:  # students who may need help soon (item 31)
        from ia.risque import annoter, couleur
        actifs = list(ProjetPFE.objects.filter(encadrant_acad=request.user, status__in=['EN_COURS', 'TERMINE'])
                      .select_related('etudiant', 'evaluation_stage').prefetch_related('livrables', 'historique'))
        a_risque = [p for p in annoter(actifs) if p.risque and p.risque['niveau'] != 'faible']
        for p in a_risque:
            p.risque_couleur = couleur(p.risque['niveau'])
        context['projets_a_risque'] = sorted(a_risque, key=lambda p: -p.risque['score'])[:5]
    except Exception:
        pass
    return render(request, 'accounts/dashboards/encadrant_acad.html', context)


@role_required(User.Role.ADMIN)
def dashboard_admin(request):
    from ia.models import AlerteAnomalie
    context = {
        'offres_en_validation': Offre.objects.filter(status=Offre.Status.EN_VALIDATION).count(),
        'offres_publiees': Offre.objects.filter(status=Offre.Status.PUBLIEE).count(),
        'candidatures_total': Candidature.objects.count(),
        'utilisateurs_total': User.objects.count(),
        'nb_conflits': len(detecter_conflits()),
        'nb_anomalies': AlerteAnomalie.objects.filter(statut=AlerteAnomalie.Statut.A_VERIFIER).count(),
    }
    return render(request, 'accounts/dashboards/admin.html', context)


@role_required(User.Role.ADMIN)
def pilotage(request):
    """Analytics page for the administration (item 35)."""
    try:
        periode = int(request.GET.get('mois', 6))
    except ValueError:
        periode = 6
    if periode not in analytique.PERIODES:
        periode = 6
    distribution, _ = analytique.distribution_moyennes()
    return render(request, 'accounts/pilotage.html', {
        'kpi': analytique.indicateurs_cles(),
        'periode': periode,
        'periodes': analytique.PERIODES,
        'candidatures_mois': analytique.candidatures_par_mois(periode),
        'pipeline': analytique.pipeline_pfe(),
        'projets_domaine': analytique.projets_par_domaine(),
        'offres_domaine': analytique.offres_par_domaine(),
        'distribution': distribution,
        'charges': analytique.charge_encadrants(),
        'predictifs': analytique.indicateurs_predictifs(),
        'details': analytique.details_interactifs(),
    })


@role_required(User.Role.JURY)
def dashboard_jury(request):
    return render(request, 'accounts/dashboards/jury.html')


# ---------------------------------------------------------------------------
# Profile & appearance (theme / accent)
# ---------------------------------------------------------------------------

SECTION_MESSAGES = {
    'infos': 'Vos informations ont été mises à jour.',
    'entreprise': "Les informations de l'entreprise ont été enregistrées.",
    'securite': 'Votre mot de passe a été modifié.',
}


def _formulaire(section, user, data=None, profil=None):
    if section == 'infos':
        return UserInfoForm(data, instance=user)
    if section == 'entreprise':
        return ProfilEncadrantProForm(data, instance=profil)
    return BootstrapPasswordChangeForm(user, data)


def _gerer_sections(request, sections, profil=None):
    """Shared POST handling of the profile pages (item 2).

    Returns ``(forms, active_section, response)``; ``response`` is a redirect
    once a section was saved (or the section is unknown), else ``None``.
    """
    user = request.user
    forms_ = {section: _formulaire(section, user, profil=profil) for section in sections}
    active = sections[0]
    if request.method == 'POST':
        section = request.POST.get('section')
        if section not in sections:
            return forms_, active, redirect('accounts:preferences')
        form = _formulaire(section, user, request.POST, profil)
        if form.is_valid():
            saved = form.save()
            if section == 'securite':
                # Without this, changing the password would log the user out.
                update_session_auth_hash(request, saved)
                enregistrer(Action.MOT_DE_PASSE, f'Mot de passe modifié par {saved.username}.', objet=saved)
            messages.success(request, SECTION_MESSAGES[section])
            return forms_, section, redirect(f"{reverse('accounts:preferences')}#{section}")
        forms_[section] = form  # show the form again with its errors
        active = section
    return forms_, active, None


@login_required
def preferences(request):
    """Profile page: identity, password and appearance for every role.

    The company supervisor gets a richer version with their company details.
    """
    if request.user.is_encadrant_pro:
        return profil_encadrant_pro(request)
    forms_, active, response = _gerer_sections(request, ('infos', 'securite'))
    if response:
        return response
    return render(request, 'accounts/preferences.html', {
        'form_infos': forms_['infos'],
        'form_securite': forms_['securite'],
        'active': active,
        'themes': User.Theme.choices,
        'accents': User.Accent.choices,
    })


def profil_encadrant_pro(request):
    """Profil de l'encadrant pro : infos, entreprise, sécurité, apparence."""
    user = request.user
    profil, _ = ProfilEncadrantPro.objects.get_or_create(user=user)
    forms_, active, response = _gerer_sections(request, ('infos', 'entreprise', 'securite'), profil)
    if response:
        return response

    offres = Offre.objects.filter(encadrant_pro=user)
    return render(request, 'accounts/profil_encadrant_pro.html', {
        'profil': profil,
        'entreprises': Entreprise.objects.only('nom'),
        'form_infos': forms_['infos'],
        'form_entreprise': forms_['entreprise'],
        'form_securite': forms_['securite'],
        'active': active,
        'stats': {
            'offres': offres.count(),
            'publiees': offres.filter(status=Offre.Status.PUBLIEE).count(),
            'candidatures': Candidature.objects.filter(offre__encadrant_pro=user).count(),
        },
        'themes': User.Theme.choices,
        'accents': User.Accent.choices,
    })


@role_required(User.Role.ETUDIANT)
def profil_etudiant(request):
    """Edit page for the student profile."""
    profil, _ = ProfilEtudiant.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = ProfilEtudiantForm(request.POST, request.FILES, instance=profil)
        if form.is_valid():
            form.save()
            messages.success(request, 'Votre profil étudiant a été mis à jour.')
            return redirect('accounts:profil_etudiant')
    else:
        form = ProfilEtudiantForm(instance=profil)
    from ia.indexation import competences_cv
    return render(request, 'accounts/profil_etudiant.html', {
        'form': form, 'profil': profil, 'competences_cv': competences_cv(request.user)})


@login_required
@require_POST
def set_theme(request):
    """Persist the visitor's theme/accent on the User model (AJAX endpoint).

    Visitors (anonymous) never reach this view: they keep their choice in
    ``localStorage`` only, handled client-side.
    """
    theme = request.POST.get('theme')
    accent = request.POST.get('accent')
    updated = []
    if theme in User.Theme.values and theme != request.user.theme:
        request.user.theme = theme
        updated.append('theme')
    if accent in User.Accent.values and accent != request.user.accent:
        request.user.accent = accent
        updated.append('accent')
    if updated:
        request.user.save(update_fields=updated)
    return JsonResponse({
        'theme': request.user.theme,
        'accent': request.user.accent,
    })

