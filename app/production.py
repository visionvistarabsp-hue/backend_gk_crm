import os
from datetime import timedelta
from .config import Config


class ProductionConfig(Config):
    """Production configuration with enhanced security and settings."""
    
    # Security
    ENV = 'production'
    DEBUG = False
    TESTING = False
    
    # Session security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = True  # Set to True with HTTPS
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=12)
    
    # CSRF protection
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    
    # Database - override from base using env var
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL', 
        'postgresql://postgres:postgres@localhost:5432/gk_crm_production'
    )
    
    # OTP Configuration - override from base
    OTP_EXPIRY = int(os.environ.get('OTP_EXPIRY', '300'))
    OTP_MAX_RESEND = int(os.environ.get('OTP_MAX_RESEND', '5'))
    
    # Flask-Mail - override from base
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', 'your-gmail-address@gmail.com')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', 'your-gmail-app-password')
    
    # Cloudflare R2 - override from base
    R2_ACCOUNT_ID = os.environ.get('R2_ACCOUNT_ID', 'your-r2-account-id')
    R2_ACCESS_KEY_ID = os.environ.get('R2_ACCESS_KEY_ID', 'your-r2-access-key')
    R2_SECRET_ACCESS_KEY = os.environ.get('R2_SECRET_ACCESS_KEY', 'your-r2-secret-key')
    R2_BUCKET_NAME = os.environ.get('R2_BUCKET_NAME', 'your-r2-bucket-name')
    
    # Redis - override from base
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    
    # Application Siten
    SITE_GEOFENCE_RADIUS = int(os.environ.get('SITE_GEOFENCE_RADIUS', '100'))
    COMPANY_NAME = os.environ.get('COMPANY_NAME', 'GK Construction')
    SUPPORT_EMAIL = os.environ.get('SUPPORT_EMAIL', 'support@gk-crm.com')
    
    # Security headers middleware settings
    SECURITY_HEADERS = {
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'X-XSS-Protection': '1; mode=block',
        'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
    }