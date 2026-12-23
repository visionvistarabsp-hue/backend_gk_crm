from flask import Blueprint, request, jsonify
from . import db
from .models import Site, User


sites_bp = Blueprint('sites', __name__)


@sites_bp.route('/sites', methods=['GET'])
def get_sites():
    """Get all sites"""
    sites = Site.query.all()
    return jsonify([s.to_dict() for s in sites]), 200


@sites_bp.route('/sites', methods=['POST'])
def create_site():
    """Create new site"""
    data = request.get_json()
    name = data.get('name', '')
    address = data.get('address', '')
    latitude = data.get('latitude', 0.0)
    longitude = data.get('longitude', 0.0)
    geofence_radius = data.get('geofenceRadius', 100.0)
    
    if not name:
        return jsonify({'error': 'Site name is required'}), 400
    
    site = Site(
        name=name,
        address=address,
        latitude=latitude,
        longitude=longitude,
        geofence_radius=geofence_radius,
    )
    db.session.add(site)
    db.session.commit()
    
    return jsonify(site.to_dict()), 201


@sites_bp.route('/sites/<int:site_id>', methods=['GET'])
def get_site(site_id):
    """Get specific site"""
    site = Site.query.get(site_id)
    if site:
        return jsonify(site.to_dict()), 200
    return jsonify({'error': 'Site not found'}), 404


@sites_bp.route('/sites/<int:site_id>', methods=['PUT'])
def update_site(site_id):
    """Update site"""
    site = Site.query.get(site_id)
    if not site:
        return jsonify({'error': 'Site not found'}), 404
    
    data = request.get_json()
    if 'name' in data:
        site.name = data['name']
    if 'address' in data:
        site.address = data['address']
    if 'latitude' in data:
        site.latitude = data['latitude']
    if 'longitude' in data:
        site.longitude = data['longitude']
    if 'geofenceRadius' in data:
        site.geofence_radius = data['geofenceRadius']
    
    db.session.commit()
    return jsonify(site.to_dict()), 200