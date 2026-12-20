from django.urls import path

from . import views

app_name = 'ia'

urlpatterns = [
    path('service/', views.service, name='service'),
    path('service/diagnostic/', views.lancer_diagnostic, name='diagnostic'),
    path('service/traiter/', views.traiter_file, name='traiter'),
    path('taches/<int:pk>/', views.etat_tache, name='etat_tache'),
    path('competences/ajouter/', views.ajouter_competences, name='ajouter_competences'),
    path('resultats/', views.resultats, name='resultats'),
    path('donnees/', views.donnees, name='donnees'),
    path('donnees/<int:pk>/telecharger/', views.telecharger_jeu, name='telecharger_jeu'),
    path('versions/', views.versions, name='versions'),
    path('qualite/', views.qualite, name='qualite'),
    path('similarite/livrable/<int:pk>/', views.similarite_livrable, name='similarite_livrable'),
    path('anomalies/', views.anomalies, name='anomalies'),
]
