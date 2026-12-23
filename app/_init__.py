import os
from datetime import timedelta
from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from flask_mail import Mail
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from .production import ProductionConfig

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()
mail = Mail()
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

def create_app(config_class=ProductionConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app, resources={r"/api/*": {"origins": app.config.get('ALLOWED_HOSTS', ['localhost'])}},
         methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
         allow_headers=["Content-Type", "Authorization"])
    mail.init_app(app)
    limiter.init_app(app)
    
    # Security headers middleware
    @app.after_request
    def set_security_headers(response):
        for header, value in app.config.get('SECURITY_HEADERS', {}).items():
            response.headers[header] = value
        # Add CSP if configured
        csp = app.config.get('CSP_DEFAULT_SRC')
        if csp:
            response.headers['Content-Security-Policy'] = '; '.join(
                [f"{key} {' '.join(value)}" for key, value in {
                    'Content-Security-Policy': csp,
                    'X-Content-Type-Options': app.config.get('SECURITY_HEADERS', {}).get('X-Content-Type-Options'),
                    'X-Frame-Options': app.config.get('SECURITY_HEADERS', {}).get('X-Frame-Options'),
                    'X-XSS-Protection': app.config.get('SECURITY_HEADERS', {}).get('X-XSS-Protection'),
                }.items() if value]
            )
        return response
    
    # Rate limiting error handler
    @app.errorhandler(429)
    def ratelimit_handler(e):
        return jsonify({
            'error': 'Rate limit exceeded',
            'message': 'Too many requests. Please try again later.',
            'retry_after': e.description
        }), 429
    
    # Register blueprints
    from .auth import auth_bp
    from .users import users_bp
    from .sites import sites_bp
    from .attendance import attendance_bp
    from .labour import labour_bp
    from .material import material_bp
    from .expenses import expenses_bp
    from .tasks import tasks_bp
    from .notifications import notifications_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(users_bp, url_prefix='/api')
    app.register_blueprint(sites_bp, url_prefix='/api')
    app.register_blueprint(attendance_bp, url_prefix='/api')
    app.register_blueprint(labour_bp, url_prefix='/api')
    app.register_blueprint(material_bp, url_prefix='/api')
    app.register_blueprint(expenses_bp, url_prefix='/api')
    app.register_blueprint(tasks_bp, url_prefix='/api')
    app.register_blueprint(notifications_bp, url_prefix='/api')
    
    # Health check
    @app.route('/api/health', methods=['GET'])
    def health():
        return jsonify({'status': 'ok', 'message': 'GK CRM API is running', 'environment': app.config.get('ENV')})
    
    # API root
    @app.route('/api/', methods=['GET'])
    def api_root():
        return jsonify({
            'message': 'GK Construction CRM API',
            'version': '1.0.0',
            'environment': app.config.get('ENV'),
            'endpoints': {
                'auth': '/api/auth/*',
                'users': '/api/users/*',
                'sites': '/api/sites/*',
                'attendance': '/api/attendance/*',
                'labour': '/api/labour/*',
                'material': '/api/material/*',
                'expenses': '/api/expenses/*',
                'tasks': '/api/tasks/*',
                'notifications': '/api/notifications/*',
            }
        })
    
    # Create database tables if they don't exist
    with app.app_context():
        # Import all models to ensure they're registered
        from .models import *
        db.create_all()
    
    return app