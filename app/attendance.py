from flask import Blueprint, request, jsonify
from . import db
from .models import Attendance, Site, User, haversine_distance
from .models import User as UserModel


attendance_bp = Blueprint('attendance', __name__)


@attendance_bp.route('/attendance/mark', methods=['POST'])
def mark_attendance():
    """Mark attendance (location-based)"""
    data = request.get_json()
    user_id = data.get('user_id', type=int)
    site_id = data.get('site_id', type=int)
    labour_id = data.get('labour_id', type=int)
    latitude = data.get('latitude', 0.0)
    longitude = data.get('longitude', 0.0)
    accuracy = data.get('accuracy', 0.0)
    
    if not user_id or not site_id:
        return jsonify({'error': 'User ID and Site ID required'}), 400
    
    # Geofence validation
    site = Site.query.get(site_id)
    if site:
        # Calculate distance from site center
        from math import radians, cos, sin, asin, sqrt
        
        def haversine(lat1, lon1, lat2, lon2):
            R = 6371000  # Earth radius in meters
            dlat = radians(lat2 - lat1)
            dlon = radians(lon2 - lon1)
            a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
            c = 2 * asin(sqrt(a))
            return R * c
        
        distance = haversine(latitude, longitude, site.latitude, site.longitude)
        
        if distance > site.geofence_radius:
            return jsonify({
                'error': f'Attendance rejected. You are {distance:.0f}m from site center, outside the {site.geofence_radius}m radius.'
            }), 400
    
    # Check for duplicate attendance (same user, site, date and labour)
    from datetime import datetime
    today = datetime.utcnow().date()
    existing = Attendance.query.filter(
        Attendance.user_id == user_id,
        Attendance.site_id == site_id,
        db.func.date(Attendance.timestamp) == today,
        Attendance.labour_id == labour_id
    ).first()
    
    if existing:
        return jsonify({'error': 'Attendance already marked for this user, site, and date'}), 400
    
    # Mark attendance
    attendance = Attendance(
        user_id=user_id,
        site_id=site_id,
        labour_id=labour_id,
        latitude=latitude,
        longitude=longitude,
        accuracy=accuracy,
        status='present',
    )
    db.session.add(attendance)
    db.session.commit()
    
    return jsonify(attendance.to_dict()), 201


@attendance_bp.route('/attendance/history', methods=['GET'])
def get_attendance_history():
    """Get attendance history"""
    user_id = request.args.get('user_id', type=int)
    site_id = request.args.get('site_id', type=int)
    labour_id = request.args.get('labour_id', type=int)
    
    query = Attendance.query
    
    if user_id:
        query = query.filter(Attendance.user_id == user_id)
    if site_id:
        query = query.filter(Attendance.site_id == site_id)
    if labour_id:
        query = query.filter(Attendance.labour_id == labour_id)
    
    attendances = query.order_by(Attendance.timestamp.desc()).all()
    return jsonify([a.to_dict() for a in attendances]), 200