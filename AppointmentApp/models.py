from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Status(models.TextChoices):
    PENDING = 'PENDING', 'En attente'
    CONFIRMED = 'CONFIRMED', 'Confirmé'
    CANCELLED = 'CANCELLED', 'Annulé'


class Appointment(models.Model):
    # Deux relations one-to-many indépendantes (praticien / demandeur)
    doctor = models.ForeignKey(
        'AccountApp.Doctor',
        on_delete=models.CASCADE,
        related_name='appointments',
        verbose_name='médecin',
    )
    patient = models.ForeignKey(
        'AccountApp.Patient',
        on_delete=models.CASCADE,
        related_name='appointments',
        verbose_name='patient',
    )
    reason = models.TextField('motif')
    prescription = models.FileField(
        'ordonnance',
        upload_to='prescriptions/',
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])],
    )
    status = models.CharField(
        'statut',
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    duration_minutes = models.PositiveIntegerField('durée (minutes)', default=30)
    appointment_date = models.DateTimeField('date du rendez-vous')
    created_at = models.DateTimeField('créé le', auto_now_add=True)
    updated_at = models.DateTimeField('modifié le', auto_now=True)

    class Meta:
        verbose_name = 'Rendez-vous'
        verbose_name_plural = 'Rendez-vous'
        ordering = ['appointment_date']
        constraints = [
            models.UniqueConstraint(
                fields=['doctor', 'appointment_date'],
                name='unique_doctor_appointment_date',
                violation_error_message='Ce médecin a déjà un rendez-vous à cette date.',
            ),
        ]

    def clean(self):
        super().clean()
        if self.appointment_date is None:
            return
        # La règle ne s'applique qu'à la création ou si la date est modifiée :
        # un rendez-vous passé doit rester modifiable (ex. ajout de l'ordonnance).
        date_changed = self._state.adding or not Appointment.objects.filter(
            pk=self.pk, appointment_date=self.appointment_date
        ).exists()
        if date_changed and self.appointment_date <= timezone.now():
            raise ValidationError(
                {'appointment_date': 'La date du rendez-vous doit être postérieure à maintenant.'}
            )

    def get_absolute_url(self):
        return reverse('appointment_detail', kwargs={'pk': self.pk})

    def __str__(self):
        date = timezone.localtime(self.appointment_date) if self.appointment_date else None
        date_txt = date.strftime('%d/%m/%Y %H:%M') if date else '?'
        return f"{self.patient} avec {self.doctor} le {date_txt}"
