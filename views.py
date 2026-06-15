from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.utils.timezone import now
from .models import AmbulanceRequest, ActivityLog
from django.contrib.auth.decorators import login_required
from datetime import date
from django.db.models import Count, Max
from .models import UserProfile, Appointment, PatientNote, MedicalRecord
from django.contrib import messages
from django.utils.timezone import localdate
from datetime import datetime
from django.utils.html import escape




# ---------------- HOME ----------------
def home(request):
    return render(request, 'home.html')


# ---------------- LOGIN ----------------
def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        user = authenticate(request, username=email, password=password)

        if user is not None:
            try:
                profile = UserProfile.objects.get(user=user)

                # 🚫 Doctor approval checks
                if profile.role == 'doctor':
                    if profile.status == 'pending':
                        return render(request, 'login.html', {
                            'error': 'Doctor account is pending approval'
                        })

                    elif profile.status == 'blocked':
                        return render(request, 'login.html', {
                            'error': 'Doctor account is blocked'
                        })

                login(request, user)

                # ✅ AUTO REDIRECT BASED ON ROLE
                if profile.role == 'admin':
                    return redirect('admin_dashboard')

                elif profile.role == 'doctor':
                    return redirect('doctor_dashboard')

                elif profile.role == 'patient':
                    return redirect('patient_dashboard')

            except UserProfile.DoesNotExist:
                return render(request, 'login.html', {
                    'error': 'User profile not found'
                })

        else:
            return render(request, 'login.html', {
                'error': 'Invalid email or password'
            })

    return render(request, 'login.html')

# ---------------- SIGNUP ----------------
def signup_view(request):
    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        password = request.POST.get('password')
        role = request.POST.get('role')

        if User.objects.filter(username=email).exists():
            return render(request, 'signup.html', {'error': 'Email already exists'})

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=fullname
        )

        UserProfile.objects.create(
            user=user,
            phone=phone,
            role=role,
            status='pending' if role == 'doctor' else 'approved',
            patient_status='active'
        )

        return redirect('login')

    return render(request, 'signup.html')


# ---------------- LOGOUT ----------------
def logout_view(request):
    logout(request)
    return redirect('home')


# ---------------- ADMIN DASHBOARD ----------------
def admin_dashboard(request):
    today = now().date()

    today_appointments = Appointment.objects.filter(appointment_date=today)

    active_count = UserProfile.objects.filter(role='patient', patient_status='active').count()
    emergency_count = UserProfile.objects.filter(role='patient', patient_status='emergency').count()
    admitted_count = UserProfile.objects.filter(role='patient', patient_status='admitted').count()
    discharged_count = UserProfile.objects.filter(role='patient', patient_status='discharged').count()

    doctors = UserProfile.objects.filter(role='doctor')
    doctor_data = []

    for doctor in doctors:
        count = Appointment.objects.filter(
            doctor=doctor.user,
            appointment_date=today
        ).count()

        doctor_data.append({
            'name': doctor.user.first_name,
            'count': count
        })

    return render(request, 'admin_dashboard.html', {
        'today_appointments': today_appointments,
        'active_count': active_count,
        'emergency_count': emergency_count,
        'admitted_count': admitted_count,
        'discharged_count': discharged_count,
        'doctor_data': doctor_data,
    })


# ---------------- DASHBOARDS ----------------
def doctor_dashboard(request):
    today = localdate()  # ✅ FIXED
    doctor = request.user

    # ✅ TODAY APPOINTMENTS (ORDERED BY TIME)
    today_appointments = Appointment.objects.filter(
        doctor=doctor,
        appointment_date__gte=today  # ✅ FIXED
    ).order_by('appointment_time')

    # ✅ PRIORITY LOGIC
    for appt in today_appointments:

        symptoms = (appt.symptoms or "").lower()

        if hasattr(appt.patient, "userprofile") and appt.patient.userprofile.patient_status == "emergency":
            appt.priority = "Emergency"

        elif any(word in symptoms for word in ["chest pain", "breathing", "stroke", "unconscious"]):
            appt.priority = "High"

        else:
            appt.priority = "Normal"

    # ✅ NEXT APPOINTMENT (NEW)
    next_appointment = today_appointments.filter(
        status__in=['pending', 'approved']
    ).first()

    # ✅ COUNTS
    total_today = today_appointments.count()
    pending = today_appointments.filter(status='pending').count()
    completed = today_appointments.filter(status='completed').count()


    if request.method == 'POST':
        appointment_id = request.POST.get('appointment_id')
        notes = escape(request.POST.get('notes'))
        diagnosis = escape(request.POST.get('diagnosis'))
        prescription = escape(request.POST.get('prescription'))

        appointment = Appointment.objects.get(id=appointment_id)

        appointment.notes = notes
        appointment.diagnosis = diagnosis
        appointment.prescription = prescription

        appointment.save()


        ActivityLog.objects.create(
            user=request.user,
            action=f"Updated diagnosis for appointment {appointment.id}"
        )

        return redirect('doctor_dashboard')

    return render(request, 'doctor_dashboard.html', {
        'today_appointments': today_appointments,
        'total_today': total_today,
        'pending': pending,
        'completed': completed,
        'next_appointment': next_appointment,
    })


# ---------------- MANAGE DOCTORS ----------------
def manage_doctors(request):
    doctors = UserProfile.objects.filter(role='doctor')

    for doc in doctors:

        # ✅ Count only today's active appointments
        total_booked = Appointment.objects.filter(
            doctor=doc.user,
            appointment_date=date.today(),
            status__in=['pending', 'approved']
        ).count()

        doc.booked = total_booked
        doc.remaining_slots = (
            doc.max_appointments_per_day - total_booked
        )

    return render(request, 'manage_doctors.html', {
        'doctors': doctors
    })
# ---------------- MANAGE PATIENTS ----------------
def manage_patients(request):
    query = request.GET.get('q')

    patients = UserProfile.objects.filter(role='patient')

    if query:
        patients = patients.filter(
            user__first_name__icontains=query
        )

    doctors = User.objects.filter(userprofile__role='doctor')

    return render(request, 'manage_patients.html', {
        'patients': patients,
        'doctors': doctors
    })


# ---------------- APPOINTMENTS ----------------
def appointments(request):
    query = request.GET.get('q')

    appointments = Appointment.objects.all().order_by('-appointment_date')

    if query:
        appointments = appointments.filter(
            patient__first_name__icontains=query
        ) | appointments.filter(
            doctor__first_name__icontains=query
        )

    return render(request, 'appointments.html', {
        'appointments': appointments
    })


def update_appointment_status(request, appointment_id, status):
    appointment = get_object_or_404(Appointment, id=appointment_id)
    appointment.status = status
    appointment.save()

    return redirect('appointments')


# ---------------- DOCTOR ACTIONS ----------------
def approve_doctor(request, doctor_id):
    doctor = get_object_or_404(UserProfile, id=doctor_id)
    doctor.status = 'approved'
    doctor.save()
    return redirect('manage_doctors')


def block_doctor(request, doctor_id):
    doctor = get_object_or_404(UserProfile, id=doctor_id)
    doctor.status = 'blocked'
    doctor.save()
    return redirect('manage_doctors')


def add_doctor(request):
    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        password = request.POST.get('password')

        if User.objects.filter(username=email).exists():
            return render(request, 'add_doctor.html', {'error': 'Email exists'})

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=fullname
        )

        UserProfile.objects.create(
            user=user,
            phone=phone,
            role='doctor',
            status='approved'
        )

        return redirect('manage_doctors')

    return render(request, 'add_doctor.html')


# ---------------- EDIT DOCTOR (FIXED) ----------------
def edit_doctor(request, doctor_id):
    doctor = get_object_or_404(UserProfile, id=doctor_id, role='doctor')
    user = doctor.user

    if request.method == 'POST':
        user.first_name = request.POST.get('name')
        user.email = request.POST.get('email')

        doctor.phone = request.POST.get('phone')

        # ✅ Availability
        doctor.available = request.POST.get('available') == 'on'

        # ✅ Shift timing
        doctor.shift_start = request.POST.get('shift_start') or None
        doctor.shift_end = request.POST.get('shift_end') or None

        # ✅ Available days
        doctor.available_days = request.POST.get('available_days') or ""

        # ✅ FIXED: convert to integer
        max_appt = request.POST.get('max_appointments')
        doctor.max_appointments_per_day = int(max_appt) if max_appt else 0

        user.save()
        doctor.save()

        return redirect('manage_doctors')

    return render(request, 'edit_doctor.html', {'doctor': doctor})

def delete_doctor(request, doctor_id):
    doctor = get_object_or_404(UserProfile, id=doctor_id)
    doctor.user.delete()
    return redirect('manage_doctors')


# ---------------- PATIENT ----------------
def add_patient(request):
    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        password = request.POST.get('password')

        if User.objects.filter(username=email).exists():
            return render(request, 'add_patient.html', {'error': 'Email exists'})

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=fullname
        )

        UserProfile.objects.create(
            user=user,
            phone=phone,
            role='patient',
            status='approved',
            patient_status='active'
        )

        return redirect('manage_patients')

    return render(request, 'add_patient.html')


def update_patient_status(request, patient_id, status):
    patient = get_object_or_404(UserProfile, id=patient_id)
    patient.patient_status = status
    patient.save()
    return redirect('manage_patients')


def assign_doctor(request, patient_id, doctor_id):
    patient = get_object_or_404(UserProfile, id=patient_id)
    doctor = get_object_or_404(User, id=doctor_id)

    patient.assigned_doctor = doctor
    patient.save()

    return redirect('manage_patients')


# ---------------- BOOK OP APPOINTMENT ----------------
def book_op_appointment(request):
    if request.method == 'POST':
        patient_name = request.POST.get('patient_name')
        doctor_id = request.POST.get('doctor')
        appointment_date = request.POST.get('appointment_date')

        if appointment_date:
            appointment_date = datetime.strptime(appointment_date, "%Y-%m-%d").date()
        time = request.POST.get('appointment_time')
        symptoms = request.POST.get('symptoms')

        patient, created = User.objects.get_or_create(
            username=patient_name,
            defaults={'first_name': patient_name}
        )

        doctor = User.objects.get(id=doctor_id)
        doctor_profile = UserProfile.objects.get(user=doctor)

        # ✅ COUNT EXISTING BOOKINGS FOR THAT DAY
        booked_count = Appointment.objects.filter(
            doctor=doctor,
            appointment_date=appointment_date
        ).count()

        # ✅ CHECK LIMIT
        if booked_count >= doctor_profile.max_appointments_per_day:
            return render(request, 'book_op_appointment.html', {
                'error': 'No slots available for this doctor on this day',
                'doctors': UserProfile.objects.filter(role='doctor')
            })

        # ✅ CREATE APPOINTMENT
        Appointment.objects.create(
            patient=patient,
            doctor=doctor,
            appointment_date=appointment_date,
            appointment_time=time,
            symptoms=symptoms,
            status='pending'
        )

        return redirect('appointments')

    doctors = UserProfile.objects.filter(role='doctor')
    return render(request, 'book_op_appointment.html', {'doctors': doctors})

# ---------------- ADD APPOINTMENT ----------------
def add_appointment(request):
    patients = User.objects.all()
    doctors = User.objects.filter(userprofile__role='doctor')

    if request.method == 'POST':
        patient_id = request.POST.get('patient')
        doctor_id = request.POST.get('doctor')

        Appointment.objects.create(
            patient=User.objects.get(id=patient_id),
            doctor=User.objects.get(id=doctor_id),
            appointment_date=request.POST.get('appointment_date'),
            appointment_time=request.POST.get('appointment_time'),
            symptoms=request.POST.get('symptoms'),
            status=request.POST.get('status')
        )

        return redirect('appointments')

    return render(request, 'add_appointment.html', {
        'patients': patients,
        'doctors': doctors
    })

def doctor_patients(request):
    doctor = request.user

    patients = UserProfile.objects.filter(assigned_doctor=doctor)

    # 🔍 SEARCH
    query = request.GET.get('q')
    if query:
        patients = patients.filter(user__first_name__icontains=query)

    total_patients = patients.count()

    return render(request, 'doctor_patients.html', {
        'patients': patients,
        'total_patients': total_patients
    })

def add_patient_note(request, patient_id):
    patient = get_object_or_404(UserProfile, id=patient_id)

    if request.method == 'POST':
        note_text = request.POST.get('note')

        if note_text:
            PatientNote.objects.create(
                patient=patient,
                doctor=request.user,
                note=note_text
            )
    ActivityLog.objects.create(
        user=patient.user,
        action=f"📝 Doctor added note: {note_text}"
    )

    return redirect('doctor_patients')

def request_ambulance(request, patient_id):
    patient = get_object_or_404(UserProfile, id=patient_id)

    if request.method == 'POST':
        location = request.POST.get('location')
        contact = request.POST.get('contact')
        notes = request.POST.get('notes')

        AmbulanceRequest.objects.create(
            patient=patient,
            requested_by=request.user,
            location=location,
            contact_number=contact,
            notes=notes
        )

        return redirect(request.META.get('HTTP_REFERER'))

    return redirect('admin_dashboard')


from datetime import date, datetime

def doctor_appointments(request):
    appointments = Appointment.objects.filter(doctor=request.user)

    # search
    q = request.GET.get('q')
    if q:
        appointments = appointments.filter(patient__first_name__icontains=q)

    # filter
    status = request.GET.get('status')
    if status:
        appointments = appointments.filter(status=status)

    # today count
    today = date.today()
    today_count = appointments.filter(appointment_date=today).count()

    # upcoming
    now = datetime.now()
    upcoming = appointments.filter(
        appointment_date=now.date(),
        appointment_time__gt=now.time()
    ).first()

    return render(request, 'doctor_appointments.html', {
        'appointments': appointments,
        'today_count': today_count,
        'upcoming': upcoming
    })

def approve_appointment(request, id):
    appt = Appointment.objects.get(id=id)
    appt.status = 'approved'
    appt.save()
    return redirect('doctor_appointments')


def reject_appointment(request, id):
    appt = Appointment.objects.get(id=id)
    appt.status = 'cancelled'
    appt.save()
    return redirect('doctor_appointments')

def add_appointment_note(request, id):
    if request.method == "POST":
        appt = Appointment.objects.get(id=id)
        appt.notes = request.POST.get('note')
        appt.status = 'completed'
        appt.save()
    return redirect('doctor_appointments')

def complete_appointment(request, id):
    appt = Appointment.objects.get(id=id)
    appt.status = 'completed'
    appt.save()
    return redirect('doctor_appointments')

@login_required
@login_required
def patient_dashboard(request):
    profile = UserProfile.objects.get(user=request.user)

    upcoming = Appointment.objects.filter(
        patient=request.user,
        status='approved'
    ).count()

    doctors = UserProfile.objects.filter(role='doctor', available=True).count()


    activities = ActivityLog.objects.filter(user=request.user).order_by('-id')[:5]


    notes = PatientNote.objects.filter(patient=profile).order_by('-id')[:5]

    context = {
        'upcoming': upcoming,
        'doctors': doctors,
        'profile': profile,
        'activities': activities,   # ✅ NEW
        'notes': notes,             # ✅ NEW
    }

    return render(request, 'patient_dashboard.html', context)



@login_required
def toggle_emergency(request, patient_id):
    patient = get_object_or_404(UserProfile, id=patient_id)

    if patient.patient_status == 'emergency':
        patient.patient_status = 'active'
    else:
        patient.patient_status = 'emergency'

    patient.save()
    return redirect('doctor_patients')


@login_required
def trigger_sos(request):
    profile = UserProfile.objects.get(user=request.user)
    profile.patient_status = 'emergency'
    profile.save()

    ActivityLog.objects.create(
        user=request.user,
        action="🚨 Emergency triggered"
    )

    return redirect('patient_dashboard')


@login_required
def cancel_sos(request):
    profile = UserProfile.objects.get(user=request.user)
    profile.patient_status = 'active'
    profile.save()

    ActivityLog.objects.create(
        user=request.user,
        action="✅ Emergency cancelled"
    )

    return redirect('patient_dashboard')

@login_required

def patient_book_appointment(request):
    selected_date = request.GET.get('date')

    # ✅ FIX: ensure valid date
    if not selected_date:
        selected_date = date.today().strftime('%Y-%m-%d')

    doctors = UserProfile.objects.filter(role='doctor')

    doctor_data = []

    for doc in doctors:

        # ✅ FIXED: count only active appointments
        booked = Appointment.objects.filter(
            doctor=doc.user,
            appointment_date=selected_date,
            status__in=['pending', 'approved']
        ).count()

        remaining = doc.max_appointments_per_day - booked

        doctor_data.append({
            'doctor': doc,
            'remaining': remaining
        })

    if request.method == 'POST':
        doctor_id = request.POST.get('doctor')
        appointment_date = request.POST.get('appointment_date')
        appointment_time = request.POST.get('appointment_time')
        symptoms = request.POST.get('symptoms')

        if appointment_date:
            appointment_date = datetime.strptime(
                appointment_date,
                "%Y-%m-%d"
            ).date()

        if not appointment_time:
            return render(request, 'patient_book_appointment.html', {
                'doctor_data': doctor_data,
                'selected_date': selected_date,
                'error': 'Please select time properly'
            })

        if not appointment_date:
            appointment_date = selected_date

        doctor_user = User.objects.get(id=doctor_id)
        doctor_profile = UserProfile.objects.get(user=doctor_user)

        # ✅ FIXED: count only active appointments
        booked = Appointment.objects.filter(
            doctor=doctor_user,
            appointment_date=appointment_date,
            status__in=['pending', 'approved']
        ).count()

        remaining = doctor_profile.max_appointments_per_day - booked

        if remaining <= 0:
            return render(request, 'patient_book_appointment.html', {
                'doctor_data': doctor_data,
                'selected_date': selected_date,
                'error': 'No slots available!'
            })

        appointment = Appointment.objects.create(
            patient=request.user,
            doctor=doctor_user,
            appointment_date=appointment_date,
            appointment_time=appointment_time,
            symptoms=symptoms,
            status='pending'
        )

        # ✅ CREATE MEDICAL RECORD
        patient_profile = UserProfile.objects.get(user=request.user)

        MedicalRecord.objects.create(
            patient=patient_profile,
            doctor=doctor_user,
            diagnosis="",
            prescription="",
            notes=symptoms or "No symptoms provided"
        )

        return redirect('patient_appointments')

    return render(request, 'patient_book_appointment.html', {
        'doctor_data': doctor_data,
        'selected_date': selected_date
    })
@login_required
def patient_appointments(request):
    appointments = Appointment.objects.filter(patient=request.user)

    total = appointments.count()
    pending = appointments.filter(status='pending').count()
    approved = appointments.filter(status='approved').count()
    completed = appointments.filter(status='completed').count()

    return render(request, 'patient_appointments.html', {
        'appointments': appointments,
        'total': total,
        'pending': pending,
        'approved': approved,
        'completed': completed,
    })

def manage_schedule(request):
    schedules = DoctorSchedule.objects.select_related('doctor').all()
    doctors = User.objects.filter(userprofile__role='doctor')

    return render(request, 'manage_schedule.html', {
        'schedules': schedules,
        'doctors': doctors
    })

def add_schedule(request):
    if request.method == 'POST':
        doctor_id = request.POST.get('doctor')
        day = request.POST.get('day')
        start = request.POST.get('shift_start')
        end = request.POST.get('shift_end')
        duration = request.POST.get('slot_duration')
        max_patients = request.POST.get('max_patients')

        DoctorSchedule.objects.create(
            doctor=User.objects.get(id=doctor_id),
            day=day,
            shift_start=start,
            shift_end=end,
            slot_duration=duration,
            max_patients=max_patients
        )

        return redirect('manage_schedule')

    doctors = User.objects.filter(userprofile__role='doctor')
    return render(request, 'add_schedule.html', {'doctors': doctors})

def delete_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)

    doctor_profile = UserProfile.objects.get(user=appointment.doctor)
    doctor_profile.max_appointments_per_day += 1
    doctor_profile.save()

    appointment.delete()
    return redirect('appointments')

def update_appointment_notes(request):
    if request.method == 'POST':
        appointment_id = request.POST.get('appointment_id')
        notes = request.POST.get('notes')

        appointment = Appointment.objects.get(id=appointment_id)
        appointment.notes = notes
        appointment.save()

    return redirect('doctor_dashboard')

def patient_my_doctors(request):
    appointments = Appointment.objects.filter(patient=request.user)

    doctor_data = (
        appointments.values('doctor')
        .annotate(
            total_visits=Count('id'),
            last_visit=Max('appointment_date')
        )
    )

    final_data = []

    for item in doctor_data:
        doctor_user = User.objects.get(id=item['doctor'])
        doctor_profile = UserProfile.objects.get(user=doctor_user)

        latest_note = Appointment.objects.filter(
            patient=request.user,
            doctor=doctor_user
        ).order_by('-appointment_date').first()

        final_data.append({
            'doctor': doctor_profile,
            'total_visits': item['total_visits'],
            'last_visit': item['last_visit'],
            'latest_note': latest_note.symptoms if latest_note else ''
        })

    return render(request, 'patient_my_doctors.html', {
        'doctor_data': final_data
    })

def patient_medical_records(request):
    records = Appointment.objects.all()   # 👈 TEMP TEST

    return render(request, 'patient_medical_records.html', {
        'records': records
    })
def update_appointment_notes(request):
    if request.method == 'POST':
        appointment_id = request.POST.get('appointment_id')
        notes = request.POST.get('notes')
        diagnosis = request.POST.get('diagnosis')
        prescription = request.POST.get('prescription')

        print("FORM DATA:", appointment_id, notes, diagnosis, prescription)  # 🔥 DEBUG

        appt = get_object_or_404(Appointment, id=appointment_id)

        # SAVE DATA
        appt.notes = notes
        appt.diagnosis = diagnosis
        appt.prescription = prescription
        appt.save()

        print("SAVED SUCCESSFULLY")  # 🔥 DEBUG

    return redirect('doctor_dashboard')

def quick_update_status(request, appt_id, status):
    appointment = get_object_or_404(Appointment, id=appt_id)

    appointment.status = status
    appointment.save()

    return redirect('doctor_dashboard')

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    return x_forwarded_for.split(',')[0] if x_forwarded_for else request.META.get('REMOTE_ADDR')