from .auth import auth_bp
from .admin import admin_bp
from .staff import staff_bp
from .user import user_bp
from .api import api_bp, swaggerui_blueprint

def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(swaggerui_blueprint)
