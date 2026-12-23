import json
import secrets
import threading
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, current_app
from flask_mail import Message
from redis import Redis, RedisError
from werkzeug.security import generate_password_hash
from . import db, mail
from .models import User

# Initialize Blueprint first
auth_bp = Blueprint('auth', __name__)

# Redis client for OTP storage (initialized lazily)
redis_client = None
memory_otps = {}
memory_otps_lock = threading.Lock()

# OTP storage key pattern
OTP_KEY_PREFIX = "gk_crm:otp:"


def _get_redis_client():
    """Get Redis client, initialized from app context."""
    global redis_client
    if redis_client is None:
        try:
            redis_url = current_app.config.get('REDIS_URL', 'redis://localhost:6379/0')
            redis_client = Redis.from_url(redis_url)
            redis_client.ping()
        except (RedisError, RuntimeError):
            redis_client = None
    return redis_client


def _store_otp_in_redis(email, otp_data, expiry_seconds):
    """Store OTP in Redis, using process memory only outside production."""
    serialized = json.dumps(otp_data)
    client = _get_redis_client()
    if client:
        try:
            key = f"{OTP_KEY_PREFIX}{email}"
            client.setex(key, int(expiry_seconds), serialized)
            return True
        except RedisError:
            pass
    if current_app.config.get('ENV') == 'production':
        return False
    with memory_otps_lock:
        memory_otps[email] = (serialized, datetime.utcnow() + timedelta(seconds=expiry_seconds))
    return True


def _generate_otp():
    return f"{secrets.randbelow(1_000_000):06d}"


def _get_otp_from_redis(email):
    """Get OTP from Redis."""
    client = _get_redis_client()
    if client:
        try:
            key = f"{OTP_KEY_PREFIX}{email}"
            data = client.get(key)
            if data:
                return data.decode('utf-8') if isinstance(data, bytes) else data
        except RedisError:
            pass
    with memory_otps_lock:
        stored = memory_otps.get(email)
        if not stored:
            return None
        data, expires_at = stored
        if datetime.utcnow() >= expires_at:
            memory_otps.pop(email, None)
            return None
        return data


def _delete_otp_from_redis(email):
    """Delete OTP from Redis after verification."""
    client = _get_redis_client()
    if client:
        try:
            key = f"{OTP_KEY_PREFIX}{email}"
            client.delete(key)
        except RedisError:
            pass
    with memory_otps_lock:
        memory_otps.pop(email, None)


def send_otp_email(email: str, otp: str, app_instance):
    """Send OTP via email using Flask-Mail"""
    try:
        msg = Message(
            subject='GK Construction CRM - OTP Verification',
            recipients=[email],
            body=f'''Your OTP for GK Construction CRM verification is: {otp}

This OTP will expire in {app_instance.config.get("OTP_EXPIRY", 300) // 60} minutes.

If you did not request this verification, please ignore this email.

-- GK Construction CRM Team
'''
        )
        mail.send(msg)
        return True
    except Exception as e:
        app_instance.logger.error(f"Failed to send OTP email: {e}")
        return False


# Now define routes after auth_bp is created
@auth_bp.route('/send-otp', methods=['POST'])
def send_otp():
    """Send OTP to email for verification"""
    data = request.get_json()
    email = data.get('email', '') if data else ''
    
    if not email:
        return jsonify({'error': 'Email is required'}), 400
    
    app_instance = current_app._get_current_object()
    
    # Generate 6-digit OTP
    otp = _generate_otp()
    expiry = datetime.utcnow() + timedelta(seconds=app_instance.config.get('OTP_EXPIRY', 300))
    
    otp_data = {
        'otp': otp,
        'expiry': expiry.isoformat(),
        'attempts': 0,
        'max_attempts': 5,
    }
    
    # Store OTP in Redis or local memory if Redis is unavailable.
    if not _store_otp_in_redis(email, otp_data, app_instance.config.get('OTP_EXPIRY', 300)):
        return jsonify({'error': 'OTP storage is unavailable. Please try again later.'}), 503
    
    # Send email
    if not send_otp_email(email, otp, app_instance):
        _delete_otp_from_redis(email)
        return jsonify({'error': 'Could not send verification email. Check the mail server configuration.'}), 503
    
    return jsonify({
        'message': 'OTP sent successfully',
        'otp_expires_in': app_instance.config.get('OTP_EXPIRY', 300)
    }), 200


@auth_bp.route('/verify-otp', methods=['POST'])
def verify_otp():
    """Verify OTP and login user"""
    data = request.get_json()
    email = data.get('email', '') if data else ''
    otp = data.get('otp', '') if data else ''
    
    if not email or not otp:
        return jsonify({'error': 'Email and OTP are required'}), 400
    
    # Get OTP from Redis
    stored_data = _get_otp_from_redis(email)
    
    if not stored_data:
        return jsonify({'error': 'OTP not found or expired'}), 400
    
    try:
        stored = json.loads(stored_data)
    except (TypeError, ValueError):
        _delete_otp_from_redis(email)
        return jsonify({'error': 'Stored verification code is invalid. Request a new code.'}), 400
    
    # Check expiry
    expiry_str = stored.get('expiry', '')
    if expiry_str:
        try:
            expiry_dt = datetime.fromisoformat(expiry_str)
        except ValueError:
            _delete_otp_from_redis(email)
            return jsonify({'error': 'Stored verification code is invalid. Request a new code.'}), 400
        if datetime.utcnow() > expiry_dt:
            _delete_otp_from_redis(email)
            return jsonify({'error': 'OTP has expired'}), 400
    
    # Check attempts
    attempts = stored.get('attempts', 0)
    if attempts >= stored.get('max_attempts', 5):
        _delete_otp_from_redis(email)
        return jsonify({'error': 'Maximum OTP attempts exceeded'}), 400
    
    # Verify OTP
    if stored.get('otp') != otp:
        attempts += 1
        if attempts >= stored.get('max_attempts', 5):
            _delete_otp_from_redis(email)
            return jsonify({'error': 'Maximum OTP attempts exceeded'}), 400
        _store_otp_in_redis(email, {
            'otp': stored.get('otp'),
            'expiry': stored.get('expiry'),
            'attempts': attempts,
            'max_attempts': stored.get('max_attempts', 5),
        }, current_app.config.get('OTP_EXPIRY', 300))
        return jsonify({'error': 'Invalid OTP'}), 400
    
    # Find or create user
    user = User.query.filter_by(email=email).first()
    if not user:
        # Create new user
        user = User(
            email=email,
            full_name=email.split('@')[0].title(),
            designation='Supervisor',  # Default, will be updated
            password_hash=generate_password_hash(secrets.token_urlsafe(32)),
            is_active=True,
        )
        db.session.add(user)
        db.session.commit()
    
    # Update user status
    user.is_active = True
    db.session.commit()
    
    # Remove OTP after successful verification
    _delete_otp_from_redis(email)
    
    # Return user info
    return jsonify({
        'message': 'OTP verified successfully',
        'user': user.to_dict()
    }), 200


@auth_bp.route('/signup', methods=['POST'])
def signup():
    """Register new user"""
    data = request.get_json()
    email = data.get('email', '') if data else ''
    full_name = data.get('fullName', '') if data else ''
    mobile = data.get('mobile', '') if data else ''
    password = data.get('password', '') if data else ''
    
    if not all([email, full_name, password]):
        return jsonify({'error': 'Missing required fields'}), 400
    if len(password) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400
    
    # Check if user already exists
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already registered'}), 409
    
    # Create user
    user = User(
        email=email,
        full_name=full_name,
        mobile=mobile,
        designation='Supervisor',
        password_hash=generate_password_hash(password),
        is_active=False,  # Will be activated via OTP
    )
    db.session.add(user)
    db.session.commit()
    
    # Send OTP for verification
    otp = _generate_otp()
    expiry = datetime.utcnow() + timedelta(seconds=current_app.config.get('OTP_EXPIRY', 300))
    
    otp_data = {
        'otp': otp,
        'expiry': expiry.isoformat(),
        'attempts': 0,
        'max_attempts': 5,
    }
    
    # Store OTP
    if not _store_otp_in_redis(email, otp_data, current_app.config.get('OTP_EXPIRY', 300)):
        db.session.delete(user)
        db.session.commit()
        return jsonify({'error': 'OTP storage is unavailable. Please try again later.'}), 503
    
    # Send email
    if not send_otp_email(email, otp, current_app._get_current_object()):
        _delete_otp_from_redis(email)
        db.session.delete(user)
        db.session.commit()
        return jsonify({'error': 'Could not send verification email. Check the mail server configuration.'}), 503
    
    return jsonify({
        'message': 'Account created. OTP sent for verification.',
        'userId': user.id
    }), 201


@auth_bp.route('/resend-otp', methods=['POST'])
def resend_otp():
    """Resend OTP"""
    data = request.get_json()
    email = data.get('email', '') if data else ''
    
    if not email:
        return jsonify({'error': 'Email is required'}), 400
    
    # Get existing OTP
    stored_data = _get_otp_from_redis(email)
    
    if not stored_data:
        return jsonify({'error': 'No OTP found for this email'}), 404
    
    try:
        stored = json.loads(stored_data)
    except (TypeError, ValueError):
        _delete_otp_from_redis(email)
        return jsonify({'error': 'Stored verification code is invalid. Request a new code.'}), 400
    
    # Check if we can resend (attempts limit)
    if stored.get('attempts', 0) >= stored.get('max_attempts', 5):
        return jsonify({'error': 'Too many attempts. Please try again later.'}), 400
    
    # Generate new OTP
    new_otp = _generate_otp()
    stored['otp'] = new_otp
    stored['attempts'] = 0  # Reset attempts
    
    # Update expiry
    expiry = datetime.utcnow() + timedelta(seconds=current_app.config.get('OTP_EXPIRY', 300))
    stored['expiry'] = expiry.isoformat()
    
    # Store new OTP
    if not _store_otp_in_redis(email, stored, current_app.config.get('OTP_EXPIRY', 300)):
        return jsonify({'error': 'OTP storage is unavailable. Please try again later.'}), 503
    
    # Send email
    if not send_otp_email(email, new_otp, current_app._get_current_object()):
        _delete_otp_from_redis(email)
        return jsonify({'error': 'Could not send verification email. Check the mail server configuration.'}), 503
    
    return jsonify({
        'message': 'OTP resent successfully',
        'otp_expires_in': current_app.config.get('OTP_EXPIRY', 300)
    }), 200