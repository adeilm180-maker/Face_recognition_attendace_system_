import json
import csv
import base64
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.core.files.base import ContentFile
from django.utils import timezone

from .models import Student, Attendance
from .face_recognition_utils import get_face_encoding_from_base64, compare_faces, get_average_encoding_from_multiple
from .geo_utils import is_within_campus

def landing_page(request):
    """
    Renders the main landing page with navigation options.
    """
    return render(request, 'landing.html')

def admin_login(request):
    """
    Handles admin authentication.
    """
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(request, username=u, password=p)
        if user is not None:
            login(request, user)
            return redirect('admin_dashboard')
        else:
            return render(request, 'login.html', {'error': 'Invalid credentials'})
    return render(request, 'login.html')

def admin_logout(request):
    """
    Logs out the admin user.
    """
    logout(request)
    return redirect('landing_page')

@login_required(login_url='admin_login')
def admin_dashboard(request):
    """
    Displays the admin dashboard with analytics.
    """
    today = timezone.localtime().date()
    total_students = Student.objects.count()
    present_today = Attendance.objects.filter(date=today, status='PRESENT').count()
    late_today = Attendance.objects.filter(date=today, status='LATE').count()
    
    # Calculate absent students
    absent_today = total_students - (present_today + late_today)

    # Get recent attendance logs
    recent_logs = Attendance.objects.filter(date=today).order_by('-entry_time')[:10]

    context = {
        'total_students': total_students,
        'present_today': present_today,
        'late_today': late_today,
        'absent_today': absent_today,
        'recent_logs': recent_logs,
    }
    return render(request, 'dashboard.html', context)

@login_required(login_url='admin_login')
def attendance_report(request):
    """
    Displays attendance logs with filtering and export capabilities.
    """
    # Filter by date
    query_date = request.GET.get('date', timezone.localtime().date().strftime('%Y-%m-%d'))
    logs = Attendance.objects.filter(date=query_date).select_related('student')

    # Export to CSV
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="attendance_{query_date}.csv"'
        writer = csv.writer(response)
        writer.writerow(['Name', 'Roll Number', 'Department', 'Date', 'Entry Time', 'Exit Time', 'Status'])
        for log in logs:
            writer.writerow([
                log.student.name, 
                log.student.roll_number, 
                log.student.department, 
                log.date, 
                log.entry_time, 
                log.exit_time, 
                log.status
            ])
        return response

    context = {
        'logs': logs,
        'query_date': query_date
    }
    return render(request, 'report.html', context)

@csrf_exempt
def register_student(request):
    """
    Handles new student registration using webcam photo.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            name = data.get('name')
            roll = data.get('roll_number')
            dept = data.get('department')
            images_data = data.get('images') # List of Base64 strings from webcam

            if not all([name, roll, dept, images_data]) or not isinstance(images_data, list) or len(images_data) == 0:
                return JsonResponse({'status': 'error', 'message': 'All fields are required, and multiple images must be provided.'})

            if Student.objects.filter(roll_number=roll).exists():
                return JsonResponse({'status': 'error', 'message': 'Student with this roll number already exists.'})

            # Get face encoding from the images
            encoding_json, error = get_average_encoding_from_multiple(images_data)
            if error:
                return JsonResponse({'status': 'error', 'message': error})

            # Initialize new student object
            student = Student(
                name=name,
                roll_number=roll,
                department=dept,
                face_encoding=encoding_json
            )
            
            # Save the first base64 image as an actual file
            first_image = images_data[0]
            format, imgstr = first_image.split(';base64,') 
            ext = format.split('/')[-1] 
            student.photo.save(f"{roll}.{ext}", ContentFile(base64.b64decode(imgstr)), save=False)
            student.save()

            return JsonResponse({'status': 'success', 'message': 'Student registered successfully!'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})

    return render(request, 'register.html')

@csrf_exempt
def mark_attendance(request):
    """
    Handles attendance marking via webcam face match and geolocation.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            image_data = data.get('image')
            lat = data.get('latitude')
            lon = data.get('longitude')
            
            # 1. Geo-location validation
            if not is_within_campus(lat, lon):
                return JsonResponse({
                    'status': 'error', 
                    'message': 'You are outside the campus radius. Attendance denied.'
                })

            # 2. Extract face encoding from submitted image
            unknown_encoding_json, error = get_face_encoding_from_base64(image_data)
            if error:
                return JsonResponse({'status': 'error', 'message': error})

            # 3. Compare with all registered students
            students = Student.objects.exclude(face_encoding__isnull=True)
            matched_student = None
            
            for student in students:
                if student.face_encoding:
                    is_match = compare_faces(student.face_encoding, unknown_encoding_json)
                    if is_match:
                        matched_student = student
                        break
            
            if not matched_student:
                return JsonResponse({'status': 'error', 'message': 'Face not recognized. Please register first.'})

            # 4. Mark Attendance Logic
            today = timezone.localtime().date()
            now_time = timezone.localtime().time()
            
            # Check if attendance already exists for today
            attendance, created = Attendance.objects.get_or_create(
                student=matched_student,
                date=today,
                defaults={
                    'entry_time': now_time,
                    'status': 'PRESENT', # You could add logic here for LATE depending on time
                    'location_lat': str(lat),
                    'location_long': str(lon)
                }
            )

            if not created:
                # If record already exists, we mark the exit time.
                if attendance.exit_time:
                    return JsonResponse({
                        'status': 'error', 
                        'message': f'Attendance cycle for {matched_student.name} is already complete for today.'
                    })
                
                attendance.exit_time = now_time
                attendance.save()
                return JsonResponse({
                    'status': 'success', 
                    'message': f'Exit marked successfully for {matched_student.name} at {now_time.strftime("%H:%M:%S")}'
                })
            
            return JsonResponse({
                'status': 'success', 
                'message': f'Entry marked successfully for {matched_student.name} at {now_time.strftime("%H:%M:%S")}'
            })

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})

    return render(request, 'attendance.html')
