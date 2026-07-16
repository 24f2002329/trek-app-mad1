from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app import db
from app.models import User, StaffProfile, Trek, Booking
from app.utils.decorators import staff_required
from app.utils.helpers import clean_and_validate_phone

staff_bp = Blueprint('staff', __name__, url_prefix='/staff')

@staff_bp.before_request
@login_required
@staff_required
def require_staff():
    pass

@staff_bp.route('/dashboard')
def dashboard():
    staff_profile_record = current_user.staff_profile
    if not staff_profile_record:
        abort(404)
    
    # Retrieve all treks assigned to the logged in guide
    assigned_treks = Trek.query.filter_by(assigned_staff_id=current_user.id).all()
    
    total_bookings = 0
    active_treks_count = 0
    # Varying name styling: use 'trek_summary_list' instead of perfect match
    trek_summary_list = []
    
    for trek in assigned_treks:
        if trek.status == 'Open':
            active_treks_count += 1
            
        # Count only non-cancelled bookings. Cancelled ones do not block slots.
        count = Booking.query.filter_by(trek_id=trek.id).filter(Booking.status != 'Cancelled').count()
        total_bookings += count
        
        # Student inline calculation: percentage capacity filled
        capacity = trek.total_slots
        occupancy_val = int((count / capacity) * 100) if capacity > 0 else 0
        
        trek_summary_list.append({
            "name": trek.name,
            "booked_slots": count,
            "available_slots": trek.available_slots,
            "total_slots": capacity,
            "occupancy": occupancy_val
        })
        
    # TODO: Add SMS notification alerts when a trek capacity exceeds 90%
    return render_template('staff/dashboard.html', profile=staff_profile_record, total_treks=len(assigned_treks),
                           active_treks_count=active_treks_count, total_bookings=total_bookings,
                           trek_stats=trek_summary_list)

@staff_bp.route('/treks')
def list_treks():
    profile = current_user.staff_profile
    if not profile:
        abort(404)
    all_treks = Trek.query.filter_by(assigned_staff_id=current_user.id).all()

    active_treks = [t for t in all_treks if t.status != 'Completed']
    completed_treks = [t for t in all_treks if t.status == 'Completed']

    ## Calculate booking counts for each trek (except Cancelled)
    trek_bookings_counts = {}
    for trek in all_treks:
        count = Booking.query.filter_by(trek_id=trek.id).filter(Booking.status != 'Cancelled').count()
        trek_bookings_counts[trek.id] = count

    return render_template('staff/treks.html', active_treks=active_treks,
        completed_treks=completed_treks, bookings_counts=trek_bookings_counts)

@staff_bp.route('/profile/edit', methods=['GET', 'POST'])
def edit_profile():
    profile = current_user.staff_profile
    if not profile:
        abort(404)
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        contact = request.form.get('contact', '').strip()
        experience = request.form.get('experience_years', '0').strip()
        certifications = request.form.get('certifications', '').strip()
        bio = request.form.get('bio', '').strip()
        emergency_contact = request.form.get('emergency_contact', '').strip()

        import re
        if not name or len(name) < 2 or len(name) > 50:
            flash("Full name must be between 2 and 50 characters.", "danger")
            return redirect(url_for('staff.edit_profile'))
        if not re.match(r"^[a-zA-Z\s\-']+$", name):
            flash("Full name can only contain letters, spaces, hyphens, or apostrophes.", "danger")
            return redirect(url_for('staff.edit_profile'))

        from app.utils.helpers import clean_and_validate_phone
        cleaned_phone = clean_and_validate_phone(contact)
        if contact and not cleaned_phone:
            flash("Invalid phone number format. Please provide a valid number.", "danger")
            return redirect(url_for('staff.edit_profile'))
            
        try:
            experience_years = int(experience)
            if experience_years < 0 or experience_years > 50:
                raise ValueError()
        except ValueError:
            flash("Years of experience must be an integer between 0 and 50.", "danger")
            return redirect(url_for('staff.edit_profile'))

        if emergency_contact:
            if len(emergency_contact) < 2 or len(emergency_contact) > 100:
                flash("Emergency contact details must be between 2 and 100 characters.", "danger")
                return redirect(url_for('staff.edit_profile'))

        current_user.name = name
        profile.contact = cleaned_phone
        profile.experience_years = experience_years
        profile.certifications = certifications if certifications else None
        profile.bio = bio if bio else None
        profile.emergency_contact = emergency_contact if emergency_contact else None
        db.session.commit()
        flash("Profile updated successfully!", "success")
        return redirect(url_for('staff.dashboard'))
        
    return render_template('staff/profile_edit.html', profile=profile)

@staff_bp.route('/treks/<int:trek_id>')
def trek_detail(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != current_user.id:
        flash("You are not authorized to view or manage this trek.", "danger")
        return redirect(url_for('staff.dashboard'))
    bookings = Booking.query.filter_by(trek_id=trek_id).all()
    return render_template('staff/trek_detail.html', trek=trek, bookings=bookings)

@staff_bp.route('/treks/<int:trek_id>/update_slots', methods=['POST'])
def update_slots(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != current_user.id:
        flash("You are not authorized to manage this trek.", "danger")
        return redirect(url_for('staff.dashboard'))
    try:
        slots = int(request.form.get('available_slots'))
        if slots < 0:
            raise ValueError
    except (ValueError, TypeError):
        flash("Available slots must be a non-negative integer.", "danger")
        return redirect(url_for('staff.trek_detail', trek_id=trek_id))

    trek.available_slots = slots
    db.session.commit()
    flash("Available slots updated successfully!", "success")
    return redirect(url_for('staff.trek_detail', trek_id=trek_id))

@staff_bp.route('/treks/<int:trek_id>/update_status', methods=['POST'])
def update_status(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != current_user.id:
        flash("You are not authorized to manage this trek.", "danger")
        return redirect(url_for('staff.dashboard'))
    status = request.form.get('status')
    if status not in ['Pending', 'Approved', 'Open', 'Closed', 'Ongoing', 'Completed']:
        flash("Invalid trek status selected.", "danger")
        return redirect(url_for('staff.trek_detail', trek_id=trek_id))

    trek.status = status
    db.session.commit()
    flash("Trek status updated successfully!", "success")
    return redirect(url_for('staff.trek_detail', trek_id=trek_id))

@staff_bp.route('/bookings/<int:booking_id>/update_status', methods=['POST'])
def update_booking_status(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.trek.assigned_staff_id != current_user.id:
        flash("You are not authorized to manage participants for this trek.", "danger")
        return redirect(url_for('staff.dashboard'))
    
    if booking.trek.status in ['Ongoing', 'Completed']:
        flash("Cannot modify booking status once the trek has started or completed.", "danger")
        return redirect(request.referrer or url_for('staff.trek_detail', trek_id=booking.trek_id))

    old_status = booking.status
    new_status = request.form.get('status')
    if new_status not in ['Booked', 'Cancelled']:
        flash("Invalid status selected.", "danger")
        return redirect(url_for('staff.trek_detail', trek_id=booking.trek_id))
        
    if new_status == old_status:
        flash(f"Booking status is already {new_status}.", "warning")
        return redirect(request.referrer or url_for('staff.trek_detail', trek_id=booking.trek_id))

    ## Adjust slot counts based on status transition
    if old_status == 'Booked' and new_status == 'Cancelled':
        booking.trek.available_slots += 1
    elif old_status == 'Cancelled' and new_status == 'Booked':
        if booking.trek.available_slots <= 0:
            flash("Cannot confirm booking. No available slots left for this trek.", "danger")
            return redirect(request.referrer or url_for('staff.trek_detail', trek_id=booking.trek_id))
        booking.trek.available_slots -= 1

    booking.status = new_status
    db.session.commit()
    flash(f"Participant booking status updated to {new_status}.", "success")

    ## Redirect back to the page the user was on (Participants or Trek Details)
    next_url = request.referrer or url_for('staff.trek_detail', trek_id=booking.trek_id)
    return redirect(next_url)

@staff_bp.route('/participants')
def list_participants():
    profile = current_user.staff_profile
    if not profile:
        abort(404)
    assigned_treks = Trek.query.filter_by(assigned_staff_id=current_user.id).all()
    trek_ids = [t.id for t in assigned_treks]
    if trek_ids:
        bookings = Booking.query.filter(Booking.trek_id.in_(trek_ids)).order_by(Booking.booking_date.desc()).all()
    else:
        bookings = []
    return render_template('staff/participants.html', bookings=bookings)

