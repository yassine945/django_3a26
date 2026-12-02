from django.urls import path
from .views import add_speciality, detail_speciality, home, list_medecins, listespecialities

urlpatterns = [
    path('', listespecialities, name='home'),
    path('home/<str:name>/', home, name='homepage'),
    path('listespecialities/', listespecialities, name='listespecialities'),
    path('account/specialite/', add_speciality, name='add_speciality'),
    path('specialities/<int:speciality_id>/', detail_speciality, name='detail_speciality'),
    path('medecins/', list_medecins, name='list_medecins'),
]