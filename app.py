# app.py
from flask import Flask, request, jsonify
from flask_cors import CORS
from geopy.distance import geodesic
import requests # Import the requests library

app = Flask(__name__)
CORS(app)

@app.route('/check_proximity', methods=['POST'])
def check_proximity():
    data = request.get_json()

    # --- GEODESIC (STRAIGHT-LINE) DISTANCE CALCULATION (No changes here) ---
    warehouse_coords = tuple(data['warehouse'])
    delivery_coords = tuple(data['delivery'])
    radius = float(data.get('radius', 250))
    geodesic_distance = geodesic(warehouse_coords, delivery_coords).meters
    is_within_range = geodesic_distance <= radius

    # --- NEW: OSRM API CALL FOR DRIVING ETA ---
    # Note: OSRM expects coordinates in longitude,latitude format
    w_lng, w_lat = warehouse_coords[1], warehouse_coords[0]
    d_lng, d_lat = delivery_coords[1], delivery_coords[0]

    osrm_url = f"http://router.project-osrm.org/route/v1/driving/{d_lng},{d_lat};{w_lng},{w_lat}?overview=false"

    eta_data = {'route_distance': None, 'duration': None}
    try:
        r = requests.get(osrm_url, timeout=5)
        r.raise_for_status()  # Raise an exception for bad status codes
        routes = r.json().get('routes', [])
        if routes:
            # Get duration (in seconds) and distance (in meters) from the first route
            eta_data['duration'] = routes[0].get('duration')
            eta_data['route_distance'] = routes[0].get('distance')
    except requests.exceptions.RequestException as e:
        print(f"OSRM API call failed: {e}")


    # --- FINAL JSON RESPONSE ---
    return jsonify({
        'geodesic_distance': round(geodesic_distance, 2),
        'within_range': is_within_range,
        'route_distance': eta_data['route_distance'],
        'duration': eta_data['duration']
    })

if __name__ == '__main__':
    app.run(debug=True)