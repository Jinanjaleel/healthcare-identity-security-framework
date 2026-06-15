from django.urls import path
import healthh.views

urlpatterns = [
    # Home Page
    path('', healthh.views.home, name='home'),

    # Authentication Pages
    path('login/', healthh.views.login_view, name='login'),
    path('signup/', healthh.views.signup_view, name='signup'),
    path('logout/', healthh.views.logout_view, name='logout'),

    # Dashboard Pages
    path('admin-dashboard/', healthh.views.admin_dashboard, name='admin_dashboard'),
    path('doctor-dashboard/', healthh.views.doctor_dashboard, name='doctor_dashboard'),
    path('patient-dashboard/', healthh.views.patient_dashboard, name='patient_dashboard'),

    # Management
    path('manage-doctors/', healthh.views.manage_doctors, name='manage_doctors'),
    path('manage-patients/', healthh.views.manage_patients, name='manage_patients'),
    path('appointments/', healthh.views.appointments, name='appointments'),

    # Doctor actions
    path('approve-doctor/<int:doctor_id>/', healthh.views.approve_doctor, name='approve_doctor'),
    path('block-doctor/<int:doctor_id>/', healthh.views.block_doctor, name='block_doctor'),
    path('add-doctor/', healthh.views.add_doctor, name='add_doctor'),
    path('edit-doctor/<int:doctor_id>/', healthh.views.edit_doctor, name='edit_doctor'),
    path('delete-doctor/<int:doctor_id>/', healthh.views.delete_doctor, name='delete_doctor'),

    # Patient actions
    path('add-patient/', healthh.views.add_patient, name='add_patient'),
    path('update-patient-status/<int:patient_id>/<str:status>/', healthh.views.update_patient_status, name='update_patient_status'),
    path('assign-doctor/<int:patient_id>/<int:doctor_id>/', healthh.views.assign_doctor, name='assign_doctor'),

    # Appointment actions
    path('appointments/', healthh.views.appointments, name='appointments'),
    path('add-appointment/', healthh.views.add_appointment, name='add_appointment'),
    path('update-appointment-status/<int:appointment_id>/<str:status>/', healthh.views.update_appointment_status, name='update_appointment_status'),

    # ✅ NEW NAME
    path('book-op-appointment/', healthh.views.book_op_appointment, name='book_op_appointment'),
    path('doctor-patients/', healthh.views.doctor_patients, name='doctor_patients'),
    path('add-note/<int:patient_id>/', healthh.views.add_patient_note, name='add_patient_note'),
    path('request-ambulance/<int:patient_id>/', healthh.views.request_ambulance, name='request_ambulance'),
    path('doctor-appointments/', healthh.views.doctor_appointments, name='doctor_appointments'),
    path('approve-appointment/<int:id>/', healthh.views.approve_appointment, name='approve_appointment'),
    path('reject-appointment/<int:id>/', healthh.views.reject_appointment, name='reject_appointment'),
    path('add-appointment-note/<int:id>/', healthh.views.add_appointment_note, name='add_appointment_note'),
    path('complete-appointment/<int:id>/', healthh.views.complete_appointment, name='complete_appointment'),
    path('patient-dashboard/', healthh.views.patient_dashboard, name='patient_dashboard'),
    path('trigger-sos/', healthh.views.trigger_sos, name='trigger_sos'),
    path('toggle-emergency/<int:patient_id>/', healthh.views.toggle_emergency, name='toggle_emergency'),
    path('cancel-sos/', healthh.views.cancel_sos, name='cancel_sos'),
    path('patient-book/', healthh.views.patient_book_appointment, name='patient_book_appointment'),
    path('my-appointments/', healthh.views.patient_appointments, name='patient_appointments'),
    path('manage-schedule/', healthh.views.manage_schedule, name='manage_schedule'),
    path('add-schedule/', healthh.views.add_schedule, name='add_schedule'),
    path('delete-appointment/<int:appointment_id>/', healthh.views.delete_appointment, name='delete_appointment'),
    path('update-appointment-notes/', healthh.views.update_appointment_notes, name='update_appointment_notes'),
    path('my-doctors/', healthh.views.patient_my_doctors, name='patient_my_doctors'),
    path('patient-medical-records/', healthh.views.patient_medical_records, name='patient_medical_records'),
    path('update-notes/', healthh.views.update_appointment_notes, name='update_appointment_notes'),
    path('quick-update/<int:appt_id>/<str:status>/', healthh.views.quick_update_status, name='quick_update_status'),

]
