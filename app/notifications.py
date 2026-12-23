from flask import Blueprint, request, jsonify
from . import db
from .models import Notification, User


notifications_bp = Blueprint('notifications', __name__)


@notifications_bp.route('/notifications', methods=['GET'])
def get_notifications():
    """Get notifications for a user"""
    user_id = request.args.get('user_id', type=int)
    status = request.args.get('status', '')
    
    from .models import Notification as NotificationModel
    
    query = NotificationModel.query
    
    if user_id:
        query = query.filter(NotificationModel.user_id == user_id)
    if status:
        query = query.filter(NotificationModel.status == status)
    
    notifications = query.order_by(NotificationModel.created_at.desc()).all()
    return jsonify([n.to_dict() for n in notifications]), 200


@notifications_bp.route('/notification', methods=['POST'])
def create_notification():
    """Create notification"""
    data = request.get_json()
    user_id = data.get('user_id', type=int)
    type_ = data.get('type', 'general')
    title = data.get('title', '')
    message = data.get('message', '')
    related_id = data.get('related_id', type=int)
    
    if not all([user_id, title, message]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    notification = NotificationModel(
        user_id=user_id,
        type=type_,
        title=title,
        message=message,
        related_id=related_id,
        status='Unread',
    )
    db.session.add(notification)
    db.session.commit()
    
    return jsonify(notification.to_dict()), 201