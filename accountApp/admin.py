from django.contrib import admin
from .models import Doctor, Patient, Speciality, User
from AppointmentApp.models import Appointment
from django.contrib.auth.admin import UserAdmin

# Register your models here.
#admin.site.register(User)
@admin.register(User)
class UserAdminPerso(UserAdmin):
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Information", {'fields': ('email', 'first_name', 'last_name',)}),
    )

class PattientPersoClass(admin.ModelAdmin):
    def save_model(self,request,obj,form,change): #
        if not change: #si c'est un ajout
            obj.set_password(obj.password) #hashage du mot de passe
        return super().save_model(request,obj,form,change) #appel de la méthode save_model de la classe parente

admin.site.register(Patient, PattientPersoClass)


class AppointmentStacked(admin.StackedInline):
    model = Appointment
    extra = 1
class DoctorPersoClass(admin.ModelAdmin):
    inlines = [AppointmentStacked,] #affichage de formulaire dans un autre formulaire
    def save_model(self,request,obj,form,change): #
        if not change: #si c'est un ajout
            obj.set_password(obj.password) #hashage du mot de passe
        return super().save_model(request,obj,form,change) #appel de la méthode save_model de la classe parente

admin.site.register(Doctor, DoctorPersoClass)
admin.site.register(Speciality)