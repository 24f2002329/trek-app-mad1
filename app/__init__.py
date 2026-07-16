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

                                                            
        import shutil
        default_img_dest = os.path.join(app.root_path, 'static', 'images', 'default_trek.png')
        if not os.path.exists(default_img_dest):
            src_img = '/home/devendra/.gemini/antigravity-ide/brain/6ff6b9d7-020f-4247-a779-844d32442298/default_trek_1784203561264.png'
            if os.path.exists(src_img):
                shutil.copy(src_img, default_img_dest)

        os.makedirs(os.path.join(app.root_path, 'static', 'uploads', 'treks'), exist_ok=True)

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

                                                     
        from app.models import StaffProfile, Trek
        staff_user = User.query.filter_by(role="staff").first()
        if not staff_user:
            staff_user = User(
                name="Rohan Sharma",
                email="rohan@trekkingapp.com",
                role="staff",
                is_active=True
            )
            staff_user.set_password("staff123")
            db.session.add(staff_user)
            db.session.flush()

            profile = StaffProfile(
                user_id=staff_user.id,
                contact="+919876543210",
                status="Approved",
                experience_years=5,
                bio="Certified mountain guide and first-responder.",
                emergency_contact="Amit Sharma (+919876543211)"
            )
            db.session.add(profile)
            db.session.commit()

                                                         
        trekker_user = User.query.filter_by(role="trekker").first()
        if not trekker_user:
            trekker_user = User(
                name="Devendra Kumar",
                email="trekker@trekkingapp.com",
                role="trekker",
                is_active=True,
                contact="+919988776655",
                blood_group="O+",
                emergency_contact_name="Sanjay Kumar",
                emergency_contact_phone="+919988776650",
                medical_conditions="Mild Asthma"
            )
            trekker_user.set_password("trekker123")
            db.session.add(trekker_user)
            db.session.commit()

                                          
        if not Trek.query.first():
            from datetime import date, timedelta, datetime
            today = date.today()
            
            t1 = Trek(
                name="Triund Ridge Trail",
                location="Dharamshala, Himachal Pradesh",
                difficulty="Easy",
                duration=2,
                total_slots=20,
                available_slots=20,
                start_date=today + timedelta(days=10),
                end_date=today + timedelta(days=12),
                status="Open",
                assigned_staff_id=staff_user.id,
                booking_deadline=datetime.combine(today + timedelta(days=9), datetime.min.time()),
                notes="A beautiful beginner-friendly trek offering stunning views of the Dhauladhar range.\nCarry warm clothes and comfortable hiking shoes."
            )
            
            t2 = Trek(
                name="Kedarkantha Peak Winter Trek",
                location="Uttarkashi, Uttarakhand",
                difficulty="Medium",
                duration=5,
                total_slots=15,
                available_slots=15,
                start_date=today + timedelta(days=20),
                end_date=today + timedelta(days=25),
                status="Open",
                assigned_staff_id=staff_user.id,
                booking_deadline=datetime.combine(today + timedelta(days=18), datetime.min.time()),
                notes="Famous winter trek through pine forests and snow-covered meadows.\nHigh altitude gear and warm layers are mandatory."
            )
            
            t3 = Trek(
                name="Hampta Pass Trek",
                location="Manali, Himachal Pradesh",
                difficulty="Hard",
                duration=6,
                total_slots=10,
                available_slots=10,
                start_date=today + timedelta(days=30),
                end_date=today + timedelta(days=36),
                status="Open",
                assigned_staff_id=staff_user.id,
                booking_deadline=datetime.combine(today + timedelta(days=28), datetime.min.time()),
                notes="A challenging crossing from Kullu valley's lush green fields to Spiti's cold desert.\nPrior trekking experience is highly recommended."
            )
            db.session.add_all([t1, t2, t3])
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