"""Security events recorded without touching the views: logins, failed logins, logouts,
and changes of role or admin rights on an account (from any page, including the Django admin)."""

from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Action
from .services import enregistrer

User = get_user_model()
CHAMPS_SENSIBLES = ('role', 'is_staff', 'is_superuser', 'is_active')


@receiver(user_logged_in)
def connexion(sender, request, user, **kwargs):
    enregistrer(Action.CONNEXION, f'Connexion de {user.username}.', objet=user, acteur=user, request=request)


@receiver(user_logged_out)
def deconnexion(sender, request, user, **kwargs):
    if user is not None:
        enregistrer(Action.DECONNEXION, f'Déconnexion de {user.username}.', objet=user, acteur=user, request=request)


@receiver(user_login_failed)
def connexion_echouee(sender, credentials, request=None, **kwargs):
    # Never store the password: only the username that was typed.
    identifiant = str((credentials or {}).get('username', ''))[:150]
    enregistrer(Action.CONNEXION_ECHOUEE, f'Échec de connexion pour « {identifiant} ».',
                request=request, identifiant=identifiant)


@receiver(pre_save, sender=User)
def memoriser_droits(sender, instance, **kwargs):
    if instance.pk:
        instance._droits_avant = sender.objects.filter(pk=instance.pk).values(*CHAMPS_SENSIBLES).first()


@receiver(post_save, sender=User)
def droits_modifies(sender, instance, created, **kwargs):
    avant = getattr(instance, '_droits_avant', None)
    if created or not avant:
        return
    changes = {champ: f'{avant[champ]} → {getattr(instance, champ)}'
               for champ in CHAMPS_SENSIBLES if avant[champ] != getattr(instance, champ)}
    if changes:
        resume = ', '.join(f'{champ} : {valeur}' for champ, valeur in changes.items())
        enregistrer(Action.COMPTE_MODIFIE, f'Compte {instance.username} modifié ({resume}).',
                    objet=instance, **changes)
