from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required
from app import db
from app.models import User, StaffProfile
from app.utils.decorators import admin_required

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.before_request
@login_required
@admin_required
def require_admin():
    pass

@admin_bp.route('/dashboard')
def dashboard():
    total_trekkers = User.query.filter_by(role='trekker').count()
    total_staff = User.query.filter_by(role='staff').count()
    pending_staff = StaffProfile.query.filter_by(status='Pending').count()
    return render_template('admin/dashboard.html', total_trekkers=total_trekkers, total_staff=total_staff, pending_staff=pending_staff)

@admin_bp.route('/staffs')
def staffs():
    staff_members = StaffProfile.query.all()
    return render_template('admin/staffs.html', staff_members=staff_members)

@admin_bp.route('/staffs/approve/<int:profile_id>', methods=['POST'])
def approve_staff(profile_id):
    profile = StaffProfile.query.filter_by(id=profile_id).first()
    if not profile:
        abort(404)
    profile.status = "Approved"
    db.session.commit()
    flash("Staff profile approved.", "success")
    return redirect(url_for('admin.staffs'))

@admin_bp.route('/staffs/reject/<int:profile_id>', methods=['POST'])
def reject_staff(profile_id):
    profile = StaffProfile.query.filter_by(id=profile_id).first()
    if not profile:
        abort(404)
    profile.status = "Rejected"
    db.session.commit()
    flash("Staff profile rejected.", "danger")
    return redirect(url_for('admin.staffs'))
