# GuardianID - Secure Attendance & Entry System

**Author**: Mohd Adil

A production-ready Django web application for face recognition-based student attendance and tracking.

## Features
- **Student Registration:** Registers students with webcam photo capture and extracts facial encodings.
- **Biometric Attendance:** Marks entry and exit times dynamically via webcam matching.
- **Geo-location Validation:** Ensures students are within the allowed campus radius before marking attendance.
- **Admin Dashboard:** Real-time analytics, total present/absent, and activity logs.
- **Detailed Reports:** Filter attendance records by date and export to CSV.

## Tech Stack
- **Backend:** Python, Django 4.x
- **Computer Vision & AI:** OpenCV (Haar Cascades for face detection and matching)
- **Database:** SQLite3 (Default for easy setup)
- **Frontend:** HTML5, CSS3, Bootstrap 5, JavaScript (WebRTC API for Camera)

## Project Setup Instructions

### 1. Prerequisites
- Python 3.8+ installed (Tested up to Python 3.13)

### 2. Install Dependencies
It is highly recommended to use a virtual environment.
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Apply Migrations
Generate the SQLite database and tables:
```bash
python manage.py makemigrations attendance
python manage.py migrate
```

### 5. Create Superuser (Admin)
Create an admin account to access the dashboard and Django Administration.
```bash
python manage.py createsuperuser
```

### 6. Run the Application
Start the development server:
```bash
python manage.py runserver
```
Navigate to `http://127.0.0.1:8000/` in your browser.

## Usage Guide
1. **Admin Login:** Go to Admin Login on the navbar to access the dashboard.
2. **Registration:** Go to "Register Student" and use the webcam to register a face encoding and details.
3. **Attendance:** Go to "Mark Attendance". After granting camera and location permissions, scan the face. If within the campus (check `attendance/geo_utils.py` to change campus coordinates), attendance relies on a successful facial match.

---

**Note for demonstration (viva):**
The code handles base64 image strings dynamically using JavaScript Canvas, and posts them to Django views where OpenCV decodes and the `face_recognition` library computes the 128-d structural encoding of the face. The Haversine formula is used to calculate the physical distance between the detected geolocation and the preset campus location to validate physical presence.
