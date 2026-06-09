import math

# Coordinates for the campus center (example)
# COER University, Roorkee
CAMPUS_LATITUDE = 29.9025  # COER University latitude
CAMPUS_LONGITUDE = 77.9407 # COER University longitude
MAX_RADIUS_METERS = 50000   # 50 km radius for campus check

def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    Returns distance in meters.
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(math.radians, [lon1, lat1, lon2, lat2])

    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a)) 
    r = 6371000 # Radius of earth in meters
    return c * r

def is_within_campus(lat, lon):
    """
    Check if given coordinates are within the campus radius.
    """
    if lat is None or lon is None:
        return False
        
    try:
        lat = float(lat)
        lon = float(lon)
        distance = haversine(CAMPUS_LATITUDE, CAMPUS_LONGITUDE, lat, lon)
        return distance <= MAX_RADIUS_METERS
    except (ValueError, TypeError):
        return False
