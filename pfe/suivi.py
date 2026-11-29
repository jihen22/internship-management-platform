"""Follow-up space between a student and their academic supervisor (backlog item 11)."""

from django.db.models import Count, F, OuterRef, Q, Subquery
from django.utils import timezone

from .models import LectureSuivi, MessageSuivi


def participants(projet):
    """The people in the conversation: the student and the academic supervisor."""
    return [u for u in (projet.etudiant, projet.encadrant_acad) if u is not None]


def peut_acceder(user, projet):
    return user.pk in (projet.etudiant_id, projet.encadrant_acad_id)


def marquer_lu(user, projet):
    LectureSuivi.objects.update_or_create(
        projet=projet, utilisateur=user, defaults={'derniere_lecture': timezone.now()},
    )


def annoter_non_lus(projets, user):
    """Add ``non_lus``: messages from the other participant since ``user`` last read the space."""
    derniere = LectureSuivi.objects.filter(projet=OuterRef('pk'), utilisateur=user).values('derniere_lecture')[:1]
    return projets.annotate(derniere_lecture=Subquery(derniere)).annotate(
        non_lus=Count(
            'messages_suivi',
            filter=~Q(messages_suivi__auteur=user) & (
                Q(derniere_lecture__isnull=True) | Q(messages_suivi__date__gt=F('derniere_lecture'))
            ),
            distinct=True,
        )
    )


def non_lus(user, projet):
    lecture = LectureSuivi.objects.filter(projet=projet, utilisateur=user).first()
    messages = MessageSuivi.objects.filter(projet=projet).exclude(auteur=user)
    if lecture is not None:
        messages = messages.filter(date__gt=lecture.derniere_lecture)
    return messages.count()
