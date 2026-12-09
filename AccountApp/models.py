from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MinLengthValidator, RegexValidator
from django.db import models
from django.utils import timezone


# ---------------------------------------------------------------------------
# Validators
# ---------------------------------------------------------------------------
phone_validator = RegexValidator(
    regex=r'^\d{8}$',
    message='Le numéro de téléphone doit contenir exactement 8 chiffres.',
)

cin_validator = RegexValidator(
    regex=r'^\d{8}$',
    message='Le numéro de CIN doit contenir exactement 8 chiffres.',
)


def validate_past_date(value):
    """La date de naissance doit être antérieure à la date du jour."""
    if value >= timezone.localdate():
        raise ValidationError("La date de naissance doit être antérieure à aujourd'hui.")


# ---------------------------------------------------------------------------
# Modèles
# ---------------------------------------------------------------------------
class User(AbstractUser):
    """Modèle utilisateur personnalisé : point d'extension du projet."""
    pass


class Specialty(models.Model):
    name = models.CharField('nom', max_length=100)

    class Meta:
        verbose_name = 'Spécialité'
        verbose_name_plural = 'Spécialités'
        ordering = ['name']

    def __str__(self):
        return self.name


class Doctor(User):
    # username, password, email, first_name, last_name sont hérités de User
    license_number = models.CharField(
        "numéro d'inscription",
        max_length=6,
        unique=True,
        validators=[MinLengthValidator(6)],
    )
    phone = models.CharField('téléphone', max_length=8, validators=[phone_validator])
    specialties = models.ManyToManyField(
        Specialty,
        related_name='doctors',
        blank=True,
        verbose_name='spécialités',
    )

    class Meta:
        verbose_name = 'Médecin'
        verbose_name_plural = 'Médecins'

    def __str__(self):
        full_name = self.get_full_name()
        return f"Dr {full_name}" if full_name else self.username


class Patient(User):
    # le nom et le prénom du patient correspondent à last_name et first_name
    national_id = models.CharField(
        'CIN',
        max_length=8,
        unique=True,
        validators=[cin_validator],
    )
    phone = models.CharField('téléphone', max_length=8, validators=[phone_validator])
    birth_date = models.DateField('date de naissance', validators=[validate_past_date])

    class Meta:
        verbose_name = 'Patient'
        verbose_name_plural = 'Patients'

    def __str__(self):
        full_name = self.get_full_name()
        return full_name if full_name else self.username
