from functools import wraps
from flask import abort, redirect, url_for, flash
from flask_login import current_user

def logout_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.is_authenticated:
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash("Access denied. Admin role required.", "danger")
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

def staff_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'staff':
            flash("Access denied. Staff role required.", "danger")
            return redirect(url_for('home'))
        if not current_user.staff_profile or current_user.staff_profile.status != 'Approved':
            flash("Access denied. Your staff account is pending approval by the Admin.", "warning")
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

def trekker_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'trekker':
            flash("Access denied.", "danger")
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function
