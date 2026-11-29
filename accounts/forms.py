from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from .models import Entreprise, ProfilEtudiant, ProfilEncadrantPro, User


class BootstrapFormMixin:
    """Add Bootstrap 5 CSS classes to every widget of a form.

    Imported by the other apps so all forms look consistent without having to
    repeat widget classes everywhere.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'form-select')
            else:
                widget.attrs.setdefault('class', 'form-control')


class BootstrapAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    """Login form with Bootstrap styling (labels come from i18n)."""


class StudentRegistrationForm(BootstrapFormMixin, UserCreationForm):
    """Self-registration restricted to the ETUDIANT role."""

    first_name = forms.CharField(label='Prénom', max_length=150)
    last_name = forms.CharField(label='Nom', max_length=150)
    email = forms.EmailField(label='Adresse e-mail', required=False)

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.ETUDIANT
        if commit:
            user.save()
        return user


class ProfilEtudiantForm(BootstrapFormMixin, forms.ModelForm):
    """Edit form for the student profile (``ProfilEtudiant``)."""

    class Meta:
        model = ProfilEtudiant
        fields = ('filiere', 'niveau', 'competences', 'cv_base', 'telephone', 'bio')
        widgets = {
            'competences': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Python, Django, SQL'}),
            'bio': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Présentez-vous en quelques lignes…'}),
            'telephone': forms.TextInput(attrs={'placeholder': '+216 …'}),
        }

class EncadrantProRegistrationForm(StudentRegistrationForm):

    """Inscription d'un encadrant professionnel.

    On hérite de StudentRegistrationForm pour réutiliser le prénom, le nom,
    le mot de passe et la validation. On change le rôle, on rend l'e-mail
    obligatoire et on ajoute l'entreprise et le poste.
    """
    email=forms.EmailField(label="Adresse e-mail professionnelle")
    entreprise=forms.CharField(
        label="Entreprise", max_length=150,
        help_text="Si votre entreprise est déjà inscrite, vous la rejoignez ; sinon elle est créée.")
    poste=forms.CharField(label="Poste occupé", max_length=150)
    telephone=forms.CharField(label="Téléphone", max_length=150, required=False)

    # Ordre d'affichage des champs dans le formulaire
    field_order=[
        "username","first_name" , "last_name", "email",
        'entreprise','poste','telephone',
        'password1','password2',
    ]

    def save(self, commit=True):
        user = super().save(commit=False)       # le parent met le rôle ETUDIANT...
        user.role = User.Role.ENCADRANT_PRO     # ...on le remplace avant d'enregistrer
        if commit:
            user.save()
            nom = self.cleaned_data['entreprise'].strip()
            entreprise = Entreprise.trouver(nom) or Entreprise.objects.create(nom=nom, cree_par=user)
            ProfilEncadrantPro.objects.create(
                user=user,
                entreprise=entreprise,
                poste=self.cleaned_data['poste'],
                telephone=self.cleaned_data['telephone'],
            )
        return user


class UserInfoForm(BootstrapFormMixin, forms.ModelForm):
    """Identité de l'utilisateur (prénom, nom, e-mail)."""

    email = forms.EmailField(label='Adresse e-mail')

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
        labels = {'first_name': 'Prénom', 'last_name': 'Nom'}


ENTREPRISE_WIDGETS = {
    'nom': forms.TextInput(attrs={'placeholder': 'Ex. : NovaSoft Solutions', 'list': 'entreprises-connues'}),
    'secteur': forms.TextInput(attrs={'placeholder': 'Ex. : Édition de logiciels'}),
    'ville': forms.TextInput(attrs={'placeholder': 'Ex. : Tunis'}),
    'adresse': forms.TextInput(attrs={'placeholder': 'Ex. : Les Berges du Lac, rue du Lac Léman'}),
    'site_web': forms.URLInput(attrs={'placeholder': 'https://…'}),
    'description': forms.Textarea(attrs={
        'rows': 4, 'placeholder': "Activité, clients, équipes… ce qu'un étudiant doit savoir de l'entreprise.",
    }),
}


class EntrepriseForm(BootstrapFormMixin, forms.ModelForm):
    """The company sheet: shown on offers, agreements and defense notices."""

    class Meta:
        model = Entreprise
        fields = ('nom', 'secteur', 'taille', 'ville', 'adresse', 'site_web', 'description')
        widgets = ENTREPRISE_WIDGETS

    def clean_nom(self):
        nom = ' '.join(self.cleaned_data['nom'].split())
        existante = Entreprise.objects.filter(nom__iexact=nom).exclude(pk=self.instance.pk).first()
        if existante:
            raise forms.ValidationError(
                f"« {existante.nom} » existe déjà : choisissez-la dans la liste des entreprises.")
        return nom


class ProfilEncadrantProForm(BootstrapFormMixin, forms.ModelForm):
    """The supervisor's job and the sheet of the company they work for.

    Typing the name of a company that already exists joins it; a new name creates it.
    The company details are shared by every supervisor of that company.
    """

    entreprise_nom = forms.CharField(
        label='Entreprise', max_length=150,
        widget=forms.TextInput(attrs={'list': 'entreprises-connues', 'autocomplete': 'off'}),
        help_text="Tapez le nom : une entreprise déjà inscrite est proposée, sinon elle est créée.")
    secteur = forms.CharField(label="Secteur d'activité", max_length=120, required=False,
                              widget=ENTREPRISE_WIDGETS['secteur'])
    taille = forms.ChoiceField(label='Taille', choices=[('', '---------')] + Entreprise.Taille.choices,
                               required=False)
    ville = forms.CharField(label='Ville', max_length=80, required=False, widget=ENTREPRISE_WIDGETS['ville'])
    adresse = forms.CharField(label='Adresse', max_length=255, required=False, widget=ENTREPRISE_WIDGETS['adresse'])
    site_web = forms.URLField(label='Site web', required=False, widget=ENTREPRISE_WIDGETS['site_web'])
    description = forms.CharField(label="Présentation de l'entreprise", required=False,
                                  widget=ENTREPRISE_WIDGETS['description'])

    CHAMPS_ENTREPRISE = ('secteur', 'taille', 'ville', 'adresse', 'site_web', 'description')

    class Meta:
        model = ProfilEncadrantPro
        fields = ('poste', 'telephone')
        widgets = {'telephone': forms.TextInput(attrs={'placeholder': '+216 …'})}

    field_order = ('entreprise_nom', 'poste', 'telephone') + CHAMPS_ENTREPRISE

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        entreprise = self.instance.entreprise if self.instance.pk else None
        if entreprise:
            self.initial.setdefault('entreprise_nom', entreprise.nom)
            for champ in self.CHAMPS_ENTREPRISE:
                self.initial.setdefault(champ, getattr(entreprise, champ))

    def save(self, commit=True):
        profil = super().save(commit=False)
        nom = ' '.join(self.cleaned_data['entreprise_nom'].split())
        entreprise = Entreprise.trouver(nom) or Entreprise(nom=nom, cree_par=profil.user)
        for champ in self.CHAMPS_ENTREPRISE:
            # Only what the supervisor edited is written: joining an existing company
            # keeps the details its colleagues already filled in.
            if entreprise.pk is None or champ in self.changed_data:
                setattr(entreprise, champ, self.cleaned_data.get(champ) or '')
        if commit:
            entreprise.save()
            profil.entreprise = entreprise
            profil.save()
        return profil


class BootstrapPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    """Changement de mot de passe avec le style Bootstrap."""
