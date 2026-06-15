from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('doctor', 'Doctor'),
        ('patient', 'Patient'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('blocked', 'Blocked'),
    ]

    PATIENT_STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('emergency', 'Emergency'),
        ('admitted', 'Admitted'),
        ('discharged', 'Discharged'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone = models.CharField(max_length=15)

    # Role & approval
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')

    # Patient fields
    patient_status = models.CharField(
        max_length=20,
        choices=PATIENT_STATUS_CHOICES,
        default='active',
        null=True,
        blank=True
    )

    height = models.FloatField(null=True, blank=True)
    weight = models.FloatField(null=True, blank=True)

    # Assign doctor
    assigned_doctor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_patients'
    )

    # ✅ Doctor notes for patient
    notes = models.TextField(blank=True, null=True)

    # Doctor availability
    available = models.BooleanField(default=True)
    shift_start = models.TimeField(null=True, blank=True)
    shift_end = models.TimeField(null=True, blank=True)

    available_days = models.CharField(max_length=100, blank=True)
    max_appointments_per_day = models.IntegerField(default=10)

    # BMI calculation
    @property
    def bmi(self):
        if self.height and self.weight:
            height_m = self.height / 100
            return round(self.weight / (height_m ** 2), 2)
        return None

    def bmi_status(self):
        bmi = self.bmi
        if bmi:
            if bmi < 18.5:
                return 'Underweight'
            elif bmi < 25:
                return 'Normal'
            elif bmi < 30:
                return 'Overweight'
            else:
                return 'Obese'
        return None

    def __str__(self):
        return f"{self.user.username} ({self.role})"


# ✅ Appointment model
class Appointment(models.Model):
    patient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='patient_appointments'
    )

    doctor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='doctor_appointments'
    )

    appointment_date = models.DateField()
    appointment_time = models.TimeField()

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    symptoms = models.TextField(blank=True, null=True)

    # ✅ NEW FIELDS (VERY IMPORTANT)
    notes = models.TextField(blank=True, null=True)  # doctor notes
    diagnosis = models.TextField(blank=True, null=True)
    prescription = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.patient.first_name} → {self.doctor.first_name} ({self.appointment_date})"

class PatientNote(models.Model):
    patient = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='patient_notes')
    doctor = models.ForeignKey(User, on_delete=models.CASCADE)
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.patient.user.first_name} - {self.note[:20]}"

class AmbulanceRequest(models.Model):
    patient = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE)

    location = models.CharField(max_length=255)
    contact_number = models.CharField(max_length=15)
    notes = models.TextField(blank=True, null=True)

    status = models.CharField(max_length=20, default='pending')  # pending, dispatched, completed

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Ambulance for {self.patient.user.first_name}"

class ActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.action}"

class DoctorSchedule(models.Model):
    doctor = models.ForeignKey(User, on_delete=models.CASCADE)

    DAY_CHOICES = [
        ('mon', 'Monday'),
        ('tue', 'Tuesday'),
        ('wed', 'Wednesday'),
        ('thu', 'Thursday'),
        ('fri', 'Friday'),
        ('sat', 'Saturday'),
        ('sun', 'Sunday'),
    ]

    day = models.CharField(max_length=10, choices=DAY_CHOICES)

    shift_start = models.TimeField()
    shift_end = models.TimeField()

    slot_duration = models.IntegerField(help_text="Minutes per appointment (e.g. 15, 30)")

    max_patients = models.IntegerField(help_text="Max patients per day")

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.doctor.first_name} - {self.day}"

class MedicalRecord(models.Model):
    patient = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='records')
    doctor = models.ForeignKey(User, on_delete=models.CASCADE)

    diagnosis = models.TextField(blank=True, null=True)
    prescription = models.TextField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)

    visit_date = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.patient.user.first_name} - {self.visit_date}"

class ActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=255)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.action}"