from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')



def redirect_dashboard():
    """Redirect authenticated user to their role dashboard."""
    if current_user.role == "admin":
        return redirect(url_for("admin.dashboard"))
    elif current_user.role == "staff":
        return redirect(url_for("staff.dashboard"))
    else:
        return redirect(url_for("user.dashboard"))



@auth_bp.route('/login/admin')
def login_admin():
    if current_user.is_authenticated:
        return redirect_dashboard()
    return render_template('auth/login_admin.html')


@auth_bp.route('/login/staff')
def login_staff():
    if current_user.is_authenticated:
        return redirect_dashboard()
    return render_template('auth/login_staff.html')


@auth_bp.route('/login/trekker')
def login_trekker():
    if current_user.is_authenticated:
        return redirect_dashboard()
    return render_template('auth/login_trekker.html')


@auth_bp.route('/register/staff')
def register_staff():
    if current_user.is_authenticated:
        return redirect_dashboard()
    return render_template('auth/register_staff.html')


@auth_bp.route('/register/trekker')
def register_trekker():
    if current_user.is_authenticated:
        return redirect_dashboard()
    return render_template('auth/register_trekker.html')



@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        if current_user.is_authenticated:
            return redirect_dashboard()
        return redirect(url_for('home'))

    email = request.form.get('email')
    password = request.form.get('password')
    role_hint = request.form.get('role_hint', '')

    ##Choose where to send the user back on failure
    if role_hint == 'admin':
        back = url_for('auth.login_admin')
    elif role_hint == 'staff':
        back = url_for('auth.login_staff')
    else:
        back = url_for('auth.login_trekker')

    from app.models import User
    user = User.query.filter_by(email=email).first()

    if user and user.check_password(password):
        if not user.is_active:
            flash("Your account has been deactivated. Please contact the administrator.", "danger")
            return redirect(back)

        if role_hint and user.role != role_hint:
            flash(
                f"Invalid credentials for {role_hint}. Try again","danger")
            return redirect(back)

        if user.role == "staff":
            if not user.staff_profile or user.staff_profile.status != "Approved":
                flash("Your Trek Staff account is pending approval by the Admin.", "warning")
                return redirect(back)
        
        # Record last login in session for display, then update DB with current time
        from flask import session
        from app.utils.helpers import get_ist_now
        
        # TODO: Later integrate email alerts for login from new devices
        session['last_login_display'] = user.last_login.strftime('%d/%m/%Y %I:%M %p') if user.last_login else 'First login'
        user.last_login = get_ist_now()
        db.session.commit()

        login_user(user)
        flash("Logged in successfully!", "success")
        return redirect_dashboard()
    else:
        # Developer Comment: Don't tell the user if it was the email or password that failed for security
        flash("Invalid email or password.", "danger")
        return redirect(back)



@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        if current_user.is_authenticated:
            return redirect_dashboard()
        return redirect(url_for('home'))

    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()
    password = request.form.get('password', '')
    role = request.form.get('role', 'trekker')

    ##Choose where to send back on failure
    back = url_for('auth.register_staff') if role == 'staff' else url_for('auth.register_trekker')

    if role not in ['trekker', 'staff']:
        flash("Invalid role selection.", "danger")
        return redirect(url_for('home'))

    import re
    if not name or len(name) < 2 or len(name) > 50:
        flash("Full name must be between 2 and 50 characters.", "danger")
        return redirect(back)
    if not re.match(r"^[a-zA-Z\s\-']+$", name):
        flash("Full name can only contain letters, spaces, hyphens, or apostrophes.", "danger")
        return redirect(back)

    email_regex = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not email or not re.match(email_regex, email):
        flash("Please enter a valid email address.", "danger")
        return redirect(back)

    if not password or len(password) < 8 or len(password) > 64 or password.strip() == "":
        flash("Password must be between 8 and 64 characters long and cannot be just spaces.", "danger")
        return redirect(back)

    from app import db
    from app.models import User, StaffProfile

    if User.query.filter_by(email=email).first():
        flash("Email already registered.", "danger")
        return redirect(back)

    new_user = User(name=name, email=email, role=role)
    new_user.set_password(password)
    db.session.add(new_user)

    if role == 'staff':
        contact = request.form.get('contact', '').strip()
        from app.utils.helpers import clean_and_validate_phone
        cleaned_contact = clean_and_validate_phone(contact)
        if not cleaned_contact:
            flash("Invalid phone number format. Please enter a valid mobile number.", "danger")
            return redirect(back)

        exp_str = request.form.get('experience_years', '0').strip()
        try:
            experience_years = int(exp_str)
            if experience_years < 0 or experience_years > 50:
                raise ValueError()
        except ValueError:
            flash("Years of experience must be an integer between 0 and 50.", "danger")
            return redirect(back)

        new_profile = StaffProfile(
            contact=cleaned_contact,
            experience_years=experience_years,
            status="Pending",
            user=new_user
        )
        db.session.add(new_profile)
        db.session.commit()

        flash("Registration successful! Your staff account is pending admin approval.", "info")
        return redirect(url_for('auth.login_staff'))
    else:
        db.session.commit()
        login_user(new_user)
        flash("Registration successful!", "success")
        return redirect_dashboard()



@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out successfully!", "success")
    return redirect(url_for('home'))
