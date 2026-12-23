import os
from datetime import timedelta

class Config:
    # Flask configuration
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here'
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'your-jwt-secret-here'
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL', 'sqlite:///gk_crm_test.db'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # OTP configuration
    OTP_EXPIRY = int(os.environ.get('OTP_EXPIRY', '300'))  # 5 minutes in seconds
    OTP_MAX_RESEND = int(os.environ.get('OTP_MAX_RESEND', '5'))
    
    # Flask-Mail configuration (Gmail SMTP)
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', '587'))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'True').lower() in ('true', '1', 't')
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', 'your-email@gmail.com')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', 'your-app-password')
    MAIL_DEFAULT_SENDER = MAIL_USERNAME
    
    # Application
    ENV = os.environ.get('ENV', 'development')
    DEBUG = os.environ.get('DEBUG', 'True').lower() in ('true', '1', 't')
    TESTING = os.environ.get('TESTING', 'False').lower() in ('true', '1', 't')
    
    # CORS
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*').split(',')