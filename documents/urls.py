from django.urls import path

from . import views

app_name = 'documents'

urlpatterns = [
    path('', views.liste, name='liste'),
    path('projet/<int:projet_pk>/generer/<str:type_>/', views.generer_document, name='generer'),
    path('<int:pk>/', views.voir, name='voir'),
]
