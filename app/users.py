from flask import Blueprint, request, jsonify
from . import db
from .models import User


users_bp = Blueprint('users', __name__)


@users_bp.route('/profile', methods=['GET'])
def get_profile():
    """Get user profile"""
    user_id = request.args.get('user_id', type=int)
    if user_id:
        user = User.query.get(user_id)
        if user:
            return jsonify(user.to_dict()), 200
    return jsonify({'error': 'User not found'}), 404


@users_bp.route('/profile', methods=['PUT'])
def update_profile():
    """Update user profile"""
    data = request.get_json()
    user_id = data.get('user_id', type=int)
    
    if not user_id:
        return jsonify({'error': 'User ID required'}), 400
    
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    # Update allowed fields
    if 'fullName' in data:
        user.full_name = data['fullName']
    if 'mobile' in data:
        user.mobile = data['mobile']
    if 'designation' in data:
        user.designation = data['designation']
    
    db.session.commit()
    return jsonify(user.to_dict()), 200


@users_bp.route('/list', methods=['GET'])
def list_users():
    """List all users (admin only)"""
    users = User.query.all()
    return jsonify([u.to_dict() for u in users]), 200