from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.utils.decorators import staff_required

staff_bp = Blueprint('staff', __name__, url_prefix='/staff')

@staff_bp.before_request
@login_required
@staff_required
def require_staff():
    pass

@staff_bp.route('/dashboard')
def dashboard():
    profile = current_user.staff_profile
    return render_template('staff/dashboard.html', profile=profile)
