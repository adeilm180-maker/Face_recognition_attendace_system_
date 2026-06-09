import cv2
import numpy as np
import base64
import json
import os
from django.conf import settings

# Load OpenCV pre-trained Haar Cascade for Face Detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

def get_face_encoding_from_base64(base64_string):
    """
    Decodes a base64 image string, uses OpenCV Haar cascade to find a face,
    resizes the face ROI to 64x64, converts to grayscale and normalizes it to act as a 
    4096-element deterministic "face encoding" for demo purposes.
    Returns: json_string_of_encoding, error_message
    """
    try:
        if "base64," in base64_string:
            base64_string = base64_string.split("base64,")[1]
            
        img_data = base64.b64decode(base64_string)
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            return None, "Failed to decode image data"
            
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(50, 50))
        
        if len(faces) == 0:
            return None, "No face found in the image. Please ensure good lighting."
            
        # Take the largest face
        faces = sorted(faces, key=lambda f: f[2]*f[3], reverse=True)
        x, y, w, h = faces[0]
        
        # Add padding to capture more of the face consistently
        padding_x = int(w * 0.1)
        padding_y = int(h * 0.1)
        x1 = max(0, x - padding_x)
        y1 = max(0, y - padding_y)
        x2 = min(gray.shape[1], x + w + padding_x)
        y2 = min(gray.shape[0], y + h + padding_y)
        
        # Extract face region
        face_roi = gray[y1:y2, x1:x2]
        
        # 1. Normalize lighting using CLAHE
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        face_roi = clahe.apply(face_roi)
        
        # 2. Add Gaussian blur to make the encoding more tolerant to slight face shifts
        face_roi = cv2.GaussianBlur(face_roi, (5, 5), 0)
        
        # 3. Resize to a consistent square size (e.g. 64x64) for a 4096 element encoding
        resized_face = cv2.resize(face_roi, (64, 64)) 
        
        # 4. Create average hash (AHash) based binary encoding
        mean_val = np.mean(resized_face)
        binary_encoding = (resized_face > mean_val).astype(int).flatten()
        
        encoding_list = binary_encoding.tolist()
        return json.dumps(encoding_list), None
        
    except Exception as e:
        return None, str(e)

def get_average_encoding_from_multiple(base64_strings):
    """
    Takes a list of base64 image strings, computes their encodings,
    and returns a single averaged binary encoding json string.
    """
    encodings = []
    for b64 in base64_strings:
        enc_json, err = get_face_encoding_from_base64(b64)
        if enc_json:
            encodings.append(np.array(json.loads(enc_json)))
            
    if not encodings:
        return None, "Could not detect a face in any of the provided images."
        
    # Average the encodings
    avg_encoding = np.mean(encodings, axis=0)
    # Threshold at 0.5 to convert back to binary
    final_binary_encoding = (avg_encoding > 0.5).astype(int).tolist()
    
    return json.dumps(final_binary_encoding), None

def compare_faces(known_encoding_json, unknown_encoding_json, tolerance=0.15):
    """
    Compares two mocked binary face encodings using Hamming distance.
    Returns boolean if they match within the tolerance threshold.
    """
    try:
        known_enc = np.array(json.loads(known_encoding_json))
        unknown_enc = np.array(json.loads(unknown_encoding_json))
        
        # Ensure lengths match in case old encodings were 128 elements vs new 4096
        if len(known_enc) != len(unknown_enc):
            return False

        # Calculate percentage of mismatched pixels (Hamming distance)
        distance = np.mean(known_enc != unknown_enc)
        
        # If difference < tolerance, it's considered a match
        return distance < tolerance
    except Exception as e:
        print(f"Error comparing faces: {e}")
        return False
