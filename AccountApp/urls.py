from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),

    # IV. Function-Based Views
    path('bonjour/<str:classe>/', views.bonjour, name='bonjour'),
    path('medecins/fbv/', views.list_medecin_fbv, name='liste_medecins_fbv'),
    path('medecins/<int:pk>/', views.detail_medecin, name='detail_medecin'),
    path('<int:patient_id>/<int:rdv_id>/', views.detail_rdv, name='detail_rdv'),

    # V. Vues génériques -- CRUD AccountApp
    path('medecins/', views.ListMedecin.as_view(), name='liste_medecins'),
    path('patients/', views.ListPatient.as_view(), name='liste_patients'),
    path('accountapp/listpatient/', views.ListPatient.as_view(), name='listpatient'),
    path('accountapp/listpatient/login/', LoginView.as_view(template_name='AccountApp/login.html'), name='login'),
    path('accountapp/listpatient/logout/', LogoutView.as_view(), name='logout'),
    path('accountapp/login/', LoginView.as_view(template_name='AccountApp/login.html'), name='login_court'),
    path('patients/<int:patient_id>/rdv/', views.MesRdv.as_view(), name='mes_rdv'),
    path('<int:patient_id>/<int:pk>/modifier/', views.UpdateRdv.as_view(), name='update_rdv'),
    path('<int:patient_id>/<int:pk>/annuler/', views.annuler_rdv, name='annuler_rdv'),
    path('<int:patient_id>/<int:pk>/supprimer/', views.DeleteRdv.as_view(), name='delete_rdv'),

    # Spécialités
    path('specialites/', views.ListSpecialties.as_view(), name='liste_specialites'),
    path('specialites/ajouter/', views.AddSpecialty.as_view(), name='ajouter_specialite'),
    path('specialites/<int:id>/', views.detail_specialty, name='detail_specialite'),
]
