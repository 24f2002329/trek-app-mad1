from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required
from datetime import datetime
from app import db
from app.models import User, StaffProfile, Trek, Booking
from app.utils.decorators import admin_required

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.before_request
@login_required
@admin_required
def require_admin():
    pass

@admin_bp.route('/dashboard')
def dashboard():
    total_treks = Trek.query.count()
    total_trekkers = User.query.filter_by(role='trekker').count()
    total_staff = User.query.filter_by(role='staff').count()
    total_bookings = Booking.query.count()
    pending_staff = StaffProfile.query.filter_by(status='Pending').count()
    
    
    difficulty_data = db.session.query(Trek.difficulty, db.func.count(Trek.id)).group_by(Trek.difficulty).all()
    difficulty_stats = {diff: count for diff, count in difficulty_data}
    
    booking_data = db.session.query(Booking.status, db.func.count(Booking.id)).group_by(Booking.status).all()
    booking_stats = {status: count for status, count in booking_data}
    
    role_data = db.session.query(User.role, db.func.count(User.id)).group_by(User.role).all()
    role_stats = {role: count for role, count in role_data}
    
    return render_template('admin/dashboard.html', total_treks=total_treks, total_trekkers=total_trekkers, 
                           total_staff=total_staff, total_bookings=total_bookings, pending_staff=pending_staff,
                           difficulty_stats=difficulty_stats, booking_stats=booking_stats,
                           role_stats=role_stats)

# Trek Management
@admin_bp.route('/treks')
def treks():
    q = request.args.get('q', '').strip()
    if q:
        try:
            trek_id = int(q)
            treks = Trek.query.filter((Trek.id == trek_id) | (Trek.name.ilike(f'%{q}%'))).all()
        except ValueError:
            treks = Trek.query.filter(Trek.name.ilike(f'%{q}%')).all()
    else:
        treks = Trek.query.all()
    return render_template('admin/treks.html', treks=treks, search_query=q)

@admin_bp.route('/treks/create', methods=['GET', 'POST'])
def create_trek():
    approved_staff = User.query.filter_by(role='staff').join(StaffProfile).filter(StaffProfile.status == 'Approved').all()
    
    if request.method == 'POST':
        name = request.form.get('name')
        location = request.form.get('location')
        difficulty = request.form.get('difficulty')
        try:
            duration = int(request.form.get('duration'))
            available_slots = int(request.form.get('available_slots'))
        except (ValueError, TypeError):
            flash("Invalid numeric value for duration or slots.", "danger")
            return redirect(url_for('admin.create_trek'))
            
        try:
            start_date = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
            end_date = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()
        except (ValueError, TypeError):
            flash("Invalid date format.", "danger")
            return redirect(url_for('admin.create_trek'))
            
        status = request.form.get('status', 'Pending')
        staff_id = request.form.get('assigned_staff_id')
        assigned_staff_id = int(staff_id) if staff_id and staff_id.strip() else None

        booking_deadline_str = request.form.get('booking_deadline')
        booking_deadline = None
        if booking_deadline_str and booking_deadline_str.strip():
            try:
                booking_deadline = datetime.strptime(booking_deadline_str, '%Y-%m-%dT%H:%M')
            except ValueError:
                flash("Invalid format for Last Booking Date and Time.", "danger")
                return redirect(url_for('admin.create_trek'))
        notes = request.form.get('notes')

        new_trek = Trek(
            name=name,
            location=location,
            difficulty=difficulty,
            duration=duration,
            available_slots=available_slots,
            start_date=start_date,
            end_date=end_date,
            status=status,
            assigned_staff_id=assigned_staff_id,
            booking_deadline=booking_deadline,
            notes=notes
        )
        db.session.add(new_trek)
        db.session.commit()
        flash("Trek created successfully!", "success")
        return redirect(url_for('admin.treks'))

    return render_template('admin/trek_form.html', approved_staff=approved_staff, title="Create Trek", action_url=url_for('admin.create_trek'), trek=None)

@admin_bp.route('/treks/edit/<int:trek_id>', methods=['GET', 'POST'])
def edit_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    approved_staff = User.query.filter_by(role='staff').join(StaffProfile).filter(StaffProfile.status == 'Approved').all()

    if request.method == 'POST':
        trek.name = request.form.get('name')
        trek.location = request.form.get('location')
        trek.difficulty = request.form.get('difficulty')
        try:
            trek.duration = int(request.form.get('duration'))
            trek.available_slots = int(request.form.get('available_slots'))
        except (ValueError, TypeError):
            flash("Invalid numeric value for duration or slots.", "danger")
            return redirect(url_for('admin.edit_trek', trek_id=trek_id))

        try:
            trek.start_date = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
            trek.end_date = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()
        except (ValueError, TypeError):
            flash("Invalid date format.", "danger")
            return redirect(url_for('admin.edit_trek', trek_id=trek_id))

        status = request.form.get('status')
        trek.status = status
        staff_id = request.form.get('assigned_staff_id')
        trek.assigned_staff_id = int(staff_id) if staff_id and staff_id.strip() else None

        booking_deadline_str = request.form.get('booking_deadline')
        if booking_deadline_str and booking_deadline_str.strip():
            try:
                trek.booking_deadline = datetime.strptime(booking_deadline_str, '%Y-%m-%dT%H:%M')
            except ValueError:
                flash("Invalid format for Last Booking Date and Time.", "danger")
                return redirect(url_for('admin.edit_trek', trek_id=trek_id))
        else:
            trek.booking_deadline = None
        trek.notes = request.form.get('notes')

        db.session.commit()
        flash("Trek updated successfully!", "success")
        return redirect(url_for('admin.treks'))

    return render_template('admin/trek_form.html', approved_staff=approved_staff, title="Edit Trek", action_url=url_for('admin.edit_trek', trek_id=trek_id), trek=trek)

@admin_bp.route('/treks/delete/<int:trek_id>', methods=['POST'])
def delete_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    for booking in trek.bookings:
        db.session.delete(booking)
    db.session.delete(trek)
    db.session.commit()
    flash("Trek deleted successfully.", "success")
    return redirect(url_for('admin.treks'))

# Hiker/Trekker User Management
@admin_bp.route('/users')
def users():
    q = request.args.get('q', '').strip()
    if q:
        try:
            user_id = int(q)
            users_list = User.query.filter_by(role='trekker').filter(
                (User.id == user_id) | (User.name.ilike(f'%{q}%')) | (User.email.ilike(f'%{q}%'))
            ).all()
        except ValueError:
            users_list = User.query.filter_by(role='trekker').filter(
                (User.name.ilike(f'%{q}%')) | (User.email.ilike(f'%{q}%'))
            ).all()
    else:
        users_list = User.query.filter_by(role='trekker').all()
    return render_template('admin/users.html', users=users_list, search_query=q)

@admin_bp.route('/users/toggle_status/<int:user_id>', methods=['POST'])
def toggle_user_status(user_id):
    user = User.query.filter_by(id=user_id, role='trekker').first_or_404()
    user.is_active = not user.is_active
    db.session.commit()
    status_str = "activated" if user.is_active else "deactivated"
    flash(f"User account {user.name} has been {status_str}.", "info")
    return redirect(url_for('admin.users'))

# Staff Management
@admin_bp.route('/staffs')
def staffs():
    q = request.args.get('q', '').strip()
    if q:
        try:
            staff_id = int(q)
            staff_members = StaffProfile.query.join(User).filter(
                (StaffProfile.id == staff_id) | (User.name.ilike(f'%{q}%')) | (User.email.ilike(f'%{q}%'))
            ).all()
        except ValueError:
            staff_members = StaffProfile.query.join(User).filter(
                (User.name.ilike(f'%{q}%')) | (User.email.ilike(f'%{q}%'))
            ).all()
    else:
        staff_members = StaffProfile.query.all()
    return render_template('admin/staffs.html', staff_members=staff_members, search_query=q)

@admin_bp.route('/staffs/create', methods=['GET', 'POST'])
def create_staff():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        contact = request.form.get('contact')
        from app.utils.helpers import clean_and_validate_phone
        cleaned_contact = clean_and_validate_phone(contact)
        if not cleaned_contact:
            flash("Invalid phone number format. Please enter a valid 10-digit mobile number.", "danger")
            return redirect(url_for('admin.create_staff'))

        try:
            experience_years = int(request.form.get('experience_years', 0))
        except ValueError:
            experience_years = 0
        password = request.form.get('password')

        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "danger")
            return redirect(url_for('admin.create_staff'))

        new_user = User(name=name, email=email, role='staff', is_active=True)
        new_user.set_password(password)
        db.session.add(new_user)

        new_profile = StaffProfile(
            contact=cleaned_contact,
            experience_years=experience_years,
            status="Approved",
            user=new_user
        )
        db.session.add(new_profile)
        db.session.commit()

        flash("Trek Staff account created and approved successfully!", "success")
        return redirect(url_for('admin.staffs'))

    return render_template('admin/staff_form.html')

@admin_bp.route('/staffs/toggle_status/<int:user_id>', methods=['POST'])
def toggle_staff_status(user_id):
    user = User.query.filter_by(id=user_id, role='staff').first_or_404()
    user.is_active = not user.is_active
    db.session.commit()
    status_str = "activated" if user.is_active else "deactivated"
    flash(f"Staff account {user.name} has been {status_str}.", "info")
    return redirect(url_for('admin.staffs'))

@admin_bp.route('/staffs/delete/<int:user_id>', methods=['POST'])
def delete_staff(user_id):
    user = User.query.filter_by(id=user_id, role='staff').first_or_404()
    if user.staff_profile:
        db.session.delete(user.staff_profile)
    assigned_treks = Trek.query.filter_by(assigned_staff_id=user.id).all()
    for trek in assigned_treks:
        trek.assigned_staff_id = None
    db.session.delete(user)
    db.session.commit()
    flash("Staff account deleted successfully.", "success")
    return redirect(url_for('admin.staffs'))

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

# Bookings Records & History
@admin_bp.route('/bookings')
def bookings():
    q = request.args.get('q', '').strip()
    if q:
        bookings_list = Booking.query.join(User).join(Trek).filter(
            (User.name.ilike(f'%{q}%')) | (Trek.name.ilike(f'%{q}%'))
        ).all()
    else:
        bookings_list = Booking.query.all()
    return render_template('admin/bookings.html', bookings=bookings_list, search_query=q)
