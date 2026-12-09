"""Remplit la base avec des données de démonstration (partie III.5 et III.6).

    python manage.py peupler

La commande peut être relancée sans créer de doublons.
"""
from datetime import date, datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from AccountApp.models import Doctor, Patient, Specialty
from AppointmentApp.models import Appointment, Status

SPECIALITES = ['Cardiologie', 'Dermatologie', 'Pédiatrie', 'Neurologie', 'Ophtalmologie']

MEDECINS = [
    # username, prénom, nom, n° inscription, téléphone, spécialités
    ('ahmed', 'Ahmed', 'Ben Salah', '100001', '71000001', ['Cardiologie']),
    ('rim12', 'Rim', 'Trabelsi', '100002', '71000002', ['Dermatologie']),
    ('sami', 'Sami', 'Gharbi', '100003', '71000003', ['Pédiatrie', 'Neurologie']),
    ('leila', 'Leila', 'Mansour', '100004', '71000004', ['Neurologie']),
    ('karim', 'Karim', 'Jaziri', '100005', '71000005', ['Ophtalmologie', 'Cardiologie']),
]

PATIENTS = [
    # username, prénom, nom, CIN, téléphone, date de naissance
    ('emna', 'Emna', 'Ayari', '12345601', '22000001', date(1998, 4, 12)),
    ('AhmedBS', 'Ahmed', 'Ben Saad', '12345602', '22000002', date(1985, 9, 3)),
    ('youssef', 'Youssef', 'Chaabane', '12345603', '22000003', date(2010, 1, 20)),
    ('salma', 'Salma', 'Hamdi', '12345604', '22000004', date(1972, 11, 30)),
    ('omar', 'Omar', 'Kefi', '12345605', '22000005', date(2001, 6, 15)),
]

# (patient, médecin, jours à partir d'aujourd'hui, heure, statut, motif)
RENDEZ_VOUS = [
    ('emna', 'ahmed', 1, 9, Status.PENDING, 'Douleurs thoraciques'),
    ('emna', 'rim12', 3, 10, Status.CONFIRMED, 'Eczéma'),
    ('AhmedBS', 'rim12', 2, 8, Status.PENDING, 'Contrôle dermatologique'),
    ('AhmedBS', 'karim', 5, 14, Status.CANCELLED, 'Baisse de la vue'),
    ('youssef', 'sami', 1, 11, Status.CONFIRMED, 'Vaccination'),
    ('youssef', 'sami', 15, 11, Status.PENDING, 'Suivi de croissance'),
    ('salma', 'leila', 4, 15, Status.PENDING, 'Migraines'),
    ('salma', 'ahmed', 7, 9, Status.CONFIRMED, 'Hypertension : suivi'),
    ('omar', 'karim', 6, 16, Status.PENDING, 'Examen de la vue'),
    ('omar', 'leila', 10, 10, Status.CANCELLED, 'Vertiges'),
]

SECRETAIRE_PASSWORD = 'Secretaire@2026'


class Command(BaseCommand):
    help = 'Ajoute spécialités, médecins, patients, rendez-vous, le groupe Secrétaires et secretaire1.'

    @transaction.atomic
    def handle(self, *args, **options):
        specialites = {nom: Specialty.objects.get_or_create(name=nom)[0] for nom in SPECIALITES}

        medecins = {}
        for username, prenom, nom, licence, tel, specs in MEDECINS:
            doctor = Doctor.objects.filter(username=username).first()
            if doctor is None:
                doctor = Doctor(username=username, first_name=prenom, last_name=nom,
                                email=f'{username}@cabinet.tn', license_number=licence, phone=tel)
                doctor.set_unusable_password()
                doctor.full_clean()
                doctor.save()
            doctor.specialties.set([specialites[s] for s in specs])
            medecins[username] = doctor

        patients = {}
        for username, prenom, nom, cin, tel, naissance in PATIENTS:
            patient = Patient.objects.filter(username=username).first()
            if patient is None:
                patient = Patient(username=username, first_name=prenom, last_name=nom,
                                  email=f'{username}@mail.tn', national_id=cin, phone=tel,
                                  birth_date=naissance)
                patient.set_unusable_password()
                patient.full_clean()
                patient.save()
            patients[username] = patient

        today = timezone.localdate()
        tz = timezone.get_current_timezone()
        nb_rdv = 0
        for p, d, jours, heure, statut, motif in RENDEZ_VOUS:
            jour = today + timedelta(days=jours)
            quand = timezone.make_aware(datetime.combine(jour, time(heure, 0)), tz)
            _, created = Appointment.objects.get_or_create(
                doctor=medecins[d], appointment_date=quand,
                defaults={'patient': patients[p], 'reason': motif, 'status': statut},
            )
            nb_rdv += created

        # Groupe « Secrétaires » : view/add/change sur Appointment, view sur le reste
        groupe, _ = Group.objects.get_or_create(name='Secrétaires')
        codenames = [
            'view_appointment', 'add_appointment', 'change_appointment',
            'view_doctor', 'view_patient', 'view_specialty',
        ]
        groupe.permissions.set(Permission.objects.filter(codename__in=codenames))

        User = get_user_model()
        secretaire, created = User.objects.get_or_create(
            username='secretaire1',
            defaults={'is_staff': True, 'is_superuser': False, 'first_name': 'Secrétaire'},
        )
        if created:
            secretaire.set_password(SECRETAIRE_PASSWORD)
            secretaire.save()
        secretaire.groups.add(groupe)

        self.stdout.write(self.style.SUCCESS(
            f'{Specialty.objects.count()} spécialités, {Doctor.objects.count()} médecins, '
            f'{Patient.objects.count()} patients, {Appointment.objects.count()} rendez-vous '
            f'({nb_rdv} nouveaux). Groupe « Secrétaires » prêt.'
        ))
        if created:
            self.stdout.write(f'Compte secretaire1 créé (mot de passe : {SECRETAIRE_PASSWORD}).')
