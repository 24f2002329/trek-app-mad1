import os
from flask import Flask, render_template, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from dotenv import load_dotenv

from config import DevConfig, ProdConfig

db = SQLAlchemy()
login_manager = LoginManager()

def create_app():

    load_dotenv()
    app = Flask(__name__)

    configName = os.environ.get("FLASK_ENV", "development")

    if configName == "production":
        app.config.from_object(ProdConfig)
    else:
        app.config.from_object(DevConfig)

    from app import models
    from app.models import User

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.session_protection = "strong"

    from app.routes import register_blueprints
    register_blueprints(app)

    with app.app_context():
        db.create_all()

        if not User.query.filter_by(role="admin").first():
            admin = User(
                name="admin",
                email="admin@trekkingapp.com",
                role="admin",
            )
            password = os.environ.get("ADMIN_PASSWORD", "admin123")
            admin.set_password(password)
            db.session.add(admin)
            db.session.commit()

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.route('/')
    def home():
        if current_user.is_authenticated:
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif current_user.role == 'staff':
                return redirect(url_for('staff.dashboard'))
            else:
                return redirect(url_for('user.dashboard'))
        return render_template("index.html")

    return app