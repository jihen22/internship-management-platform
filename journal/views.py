import csv
from datetime import timedelta
from urllib.parse import quote, urlencode

from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_date

from accounts.mixins import role_required
from accounts.models import User

from .models import CATEGORIES, Action, EntreeJournal


def filtrer(request):
    """The log filtered by the page's form: category, action, person, text, dates."""
    entrees = EntreeJournal.objects.all()
    g = request.GET
    if g.get('categorie') in CATEGORIES:
        entrees = entrees.filter(action__in=CATEGORIES[g['categorie']][1])
    if g.get('action') in Action.values:
        entrees = entrees.filter(action=g['action'])
    if g.get('role') in User.Role.values:
        entrees = entrees.filter(acteur_role=g['role'])
    if g.get('q', '').strip():
        q = g['q'].strip()
        entrees = entrees.filter(Q(acteur_nom__icontains=q) | Q(acteur__username__icontains=q)
                                 | Q(description__icontains=q) | Q(adresse_ip__icontains=q))
    du, au = parse_date(g.get('du') or ''), parse_date(g.get('au') or '')
    if du:
        entrees = entrees.filter(date__date__gte=du)
    if au:
        entrees = entrees.filter(date__date__lte=au)
    return entrees


def export_csv(entrees):
    reponse = HttpResponse(content_type='text/csv; charset=utf-8')
    reponse['Content-Disposition'] = f'attachment; filename="journal-{timezone.localdate():%Y-%m-%d}.csv"'
    reponse.write('﻿')  # lets Excel read the accents
    ecriture = csv.writer(reponse, delimiter=';')
    ecriture.writerow(['Date', 'Utilisateur', 'Rôle', 'Action', 'Objet', 'Identifiant', 'Description', 'Adresse IP'])
    for e in entrees.iterator():
        ecriture.writerow([f'{timezone.localtime(e.date):%d/%m/%Y %H:%M:%S}', e.acteur_nom, e.acteur_role,
                           e.get_action_display(), e.objet_type, e.objet_id or '', e.description, e.adresse_ip or ''])
    return reponse


@role_required(User.Role.ADMIN)
def journal(request):
    """Admin: the log of critical actions, filterable and exportable (item 23)."""
    entrees = filtrer(request)
    if request.GET.get('format') == 'csv':
        return export_csv(entrees)

    maintenant = timezone.now()
    page = Paginator(entrees, 50).get_page(request.GET.get('page'))
    filtres = {k: v for k, v in request.GET.items() if k not in ('page', 'format') and v}
    return render(request, 'journal/journal.html', {
        'page': page,
        'filtres': filtres,
        'filtres_url': urlencode(filtres, quote_via=quote),
        'categories': [(cle, libelle) for cle, (libelle, _) in CATEGORIES.items()],
        'actions': Action.choices,
        'roles': User.Role.choices,
        'chiffres': {
            'actions_24h': EntreeJournal.objects.filter(date__gte=maintenant - timedelta(hours=24)).count(),
            'echecs_24h': EntreeJournal.objects.filter(
                action=Action.CONNEXION_ECHOUEE, date__gte=maintenant - timedelta(hours=24)).count(),
            'droits_30j': EntreeJournal.objects.filter(
                action=Action.COMPTE_MODIFIE, date__gte=maintenant - timedelta(days=30)).count(),
            'total': EntreeJournal.objects.count(),
        },
    })
