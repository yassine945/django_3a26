from django.urls import path, re_path

from . import views

urlpatterns = [
    path('', views.AppointmentListView.as_view(), name='appointment_list'),
    path('detail/<int:pk>/', views.AppointmentDetailView.as_view(), name='appointment_detail'),
    path('<int:patient_id>/nouveau/', views.PrendreRdv.as_view(), name='prendre_rdv'),
    re_path(
        r'^rendez-vous/(?P<status>en-attente|confirme|annule)/$',
        views.rdv_par_statut,
        name='rdv_par_statut',
    ),
]
