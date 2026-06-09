from django.contrib import admin
from .models import Student, Attendance

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('name', 'roll_number', 'department', 'created_at')
    search_fields = ('name', 'roll_number', 'department')
    list_filter = ('department', 'created_at')

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'entry_time', 'exit_time', 'status')
    list_filter = ('date', 'status', 'student__department')
    search_fields = ('student__name', 'student__roll_number')
    date_hierarchy = 'date'
