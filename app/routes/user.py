from flask import Blueprint, render_template
from flask_login import login_required
from app.utils.decorators import trekker_required

user_bp = Blueprint('user', __name__, url_prefix='/user')

@user_bp.before_request
@login_required
@trekker_required
def require_user():
    pass

@user_bp.route('/dashboard')
def dashboard():
    return render_template('user/dashboard.html')
