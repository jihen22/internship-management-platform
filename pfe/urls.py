from django.urls import path

from . import views

app_name = 'pfe'

urlpatterns = [
    path('mon-pfe/', views.mon_pfe, name='mon_pfe'),
    path('<int:projet_pk>/deposer/', views.deposer_livrable, name='deposer_livrable'),
    path('livrables/<int:pk>/nouvelle-version/', views.nouvelle_version, name='nouvelle_version'),
    path('mes-etudiants/', views.mes_etudiants, name='mes_etudiants'),
    path('charge/', views.ma_charge, name='ma_charge'),
    path('livrables/', views.livrables_a_valider, name='livrables_a_valider'),
    path('livrables/<int:pk>/valider/', views.valider_livrable, name='valider_livrable'),
    path('livrables/<int:pk>/corriger/', views.corriger_livrable, name='corriger_livrable'),
    path('affectations/', views.affectations, name='affectations'),
    path('affectations/creer/', views.creer_projet_encadrant, name='creer_projet_encadrant'),
    path('affectations/<int:pk>/prendre/', views.prendre_en_charge, name='prendre_en_charge'),
    path('affectations/<int:pk>/liberer/', views.liberer_projet, name='liberer_projet'),
    path('<int:pk>/terminer/', views.terminer_projet, name='terminer_projet'),
    path('<int:projet_pk>/suivi/', views.espace_suivi, name='suivi'),
    path('stagiaires/', views.mes_stagiaires, name='mes_stagiaires'),
    path('<int:pk>/evaluation/', views.evaluer_stage, name='evaluer_stage'),
    path('<int:pk>/rouvrir/', views.rouvrir_projet, name='rouvrir_projet'),
]
