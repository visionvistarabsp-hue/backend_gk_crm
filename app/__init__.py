import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import Config

from datetime import timedelta
from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from flask_mail import Mail

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()
mail = Mail()
migrate = Migrate()
mail = Mail()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app, resources={r"/api/*": {"origins": "*"}},
         methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
         allow_headers=["Content-Type", "Authorization"])
    mail.init_app(app)
    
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
        return jsonify({'status': 'ok', 'message': 'GK CRM API is running'})
    
    # Database tables will be created via migrations (flask db migrate/init)
    # db.create_all() is intentionally skipped to avoid requiring PostgreSQL at import time
    # Run: flask db init && flask db migrate && flask db upgrade to set up tables
    
    return app