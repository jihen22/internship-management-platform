from django.urls import path

from . import views

app_name = 'documents'

urlpatterns = [
    path('', views.liste, name='liste'),
    path('projet/<int:projet_pk>/generer/<str:type_>/', views.generer_document, name='generer'),
    path('<int:pk>/', views.voir, name='voir'),
    path('conventions/', views.mes_conventions, name='mes_conventions'),
    path('<int:pk>/valider/', views.valider_convention, name='valider_convention'),
    path('<int:pk>/modification/', views.demander_modification_convention, name='modification_convention'),
]
