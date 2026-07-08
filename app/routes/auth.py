from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@login_required
def redirect_dashboard():
    if current_user.role == "admin":
        return redirect(url_for("admin.dashboard"))
    elif current_user.role == "staff":
        return redirect(url_for("staff.dashboard"))
    else:
        return redirect(url_for("user.dashboard"))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect_dashboard()

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        from app.models import User
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            if user.role == "staff":
                if not user.staff_profile or user.staff_profile.status != "Approved":
                    flash("Your Trek Staff account is pending approval by the Admin.", "warning")
                    return redirect(url_for('auth.login'))
            login_user(user)
            flash("Logged in successfully!", "success")
            return redirect_dashboard()
        else:
            flash("Invalid email or password.", "danger")

    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect_dashboard()

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role', 'trekker')

        if role not in ['trekker', 'staff']:
            flash("Invalid role selection.", "danger")
            return redirect(url_for('auth.register'))

        from app import db
        from app.models import User, StaffProfile

        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "danger")
            return redirect(url_for('auth.register'))

        new_user = User(name=name, email=email, role=role)
        new_user.set_password(password)
        db.session.add(new_user)

        if role == 'staff':
            contact = request.form.get('contact')
            try:
                experience_years = int(request.form.get('experience_years', 0))
            except ValueError:
                experience_years = 0
            
            new_profile = StaffProfile(
                contact=contact,
                experience_years=experience_years,
                status="Pending",
                user=new_user
            )
            db.session.add(new_profile)
            db.session.commit()
            
            flash("Registration successful! Your staff account is pending admin approval.", "info")
            return redirect(url_for('auth.login'))
        else:
            db.session.commit()
            login_user(new_user)
            flash("Registration successful!", "success")
            return redirect_dashboard()

    return render_template('auth/register.html')



@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out successfully!", "success")
    return redirect(url_for('home'))
