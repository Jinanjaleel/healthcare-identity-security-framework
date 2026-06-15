from django.contrib import admin
from .models import UserProfile, Appointment
from .models import ActivityLog

admin.site.register(UserProfile)
admin.site.register(Appointment)
admin.site.register(ActivityLog)
