from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import datetime, date
from app import db
from app.models import User, Trek, Booking
from app.utils.decorators import trekker_required
from app.utils.helpers import get_ist_now, get_ist_today

user_bp = Blueprint('user', __name__, url_prefix='/user')

@user_bp.before_request
@login_required
@trekker_required
def require_user():
    pass

@user_bp.route('/dashboard')
def dashboard():
    bookings_count = Booking.query.filter_by(user_id=current_user.id).filter(Booking.status != 'Cancelled').count()
    finished_count = Booking.query.join(Trek).filter(Booking.user_id == current_user.id, Booking.status.in_(['Booked', 'Completed']), Trek.status == 'Completed').count()
    active_bookings_count = Booking.query.join(Trek).filter(Booking.user_id == current_user.id, Booking.status == 'Booked', Trek.status.notin_(['Completed'])).count()
    
                                                                         
    status_summary = db.session.query(Booking.status, db.func.count(Booking.id)).filter(Booking.user_id == current_user.id).group_by(Booking.status).all()
    stats_by_status = {status: count for status, count in status_summary}
    
    difficulty_summary = db.session.query(Trek.difficulty, db.func.count(Booking.id)).join(Booking).filter(Booking.user_id == current_user.id).group_by(Trek.difficulty).all()
    stats_by_difficulty = {diff: count for diff, count in difficulty_summary}
    
                                                      
    from flask import session
    recently_viewed_ids = session.get('recently_viewed', [])
    recently_viewed_treks = []
    if recently_viewed_ids:
                             
        fetched_treks = Trek.query.filter(Trek.id.in_(recently_viewed_ids)).all()
                                        
        trek_map = {t.id: t for t in fetched_treks}
        recently_viewed_treks = [trek_map[tid] for tid in recently_viewed_ids if tid in trek_map]
        
                                                           
                                      
    upcoming_alert_trek = None
    days_left = 999
    
                         
    active_user_bookings = Booking.query.filter_by(user_id=current_user.id, status='Booked').all()
    for b in active_user_bookings:
        if b.trek.status not in ['Ongoing', 'Completed']:
            diff = (b.trek.start_date - get_ist_today()).days
            if 0 <= diff <= 7:
                if diff < days_left:
                    days_left = diff
                    upcoming_alert_trek = b.trek
                    
                                                                                                 
    return render_template('user/dashboard.html', total_bookings=bookings_count, completed_count=finished_count,
                           active_bookings_count=active_bookings_count,
                           booking_status_stats=stats_by_status,
                           difficulty_stats=stats_by_difficulty,
                           recently_viewed=recently_viewed_treks,
                           upcoming_trek=upcoming_alert_trek,
                           upcoming_days=days_left)

@user_bp.route('/profile/edit', methods=['GET', 'POST'])
def edit_profile():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        contact = request.form.get('contact', '').strip()
        emergency_contact_name = request.form.get('emergency_contact_name', '').strip()
        emergency_contact_phone = request.form.get('emergency_contact_phone', '').strip()
        blood_group = request.form.get('blood_group', '').strip()
        medical_conditions = request.form.get('medical_conditions', '').strip()

        import re
        if not name or len(name) < 2 or len(name) > 50:
            flash("Display name must be between 2 and 50 characters.", "danger")
            return redirect(url_for('user.edit_profile'))
        if not re.match(r"^[a-zA-Z\s\-']+$", name):
            flash("Display name can only contain letters, spaces, hyphens, or apostrophes.", "danger")
            return redirect(url_for('user.edit_profile'))

        if emergency_contact_name:
            if len(emergency_contact_name) < 2 or len(emergency_contact_name) > 50:
                flash("Emergency contact name must be between 2 and 50 characters.", "danger")
                return redirect(url_for('user.edit_profile'))
            if not re.match(r"^[a-zA-Z\s\-']+$", emergency_contact_name):
                flash("Emergency contact name can only contain letters, spaces, hyphens, or apostrophes.", "danger")
                return redirect(url_for('user.edit_profile'))

        allowed_bg = ['A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-']
        if blood_group and blood_group not in allowed_bg:
            flash("Invalid blood group selected.", "danger")
            return redirect(url_for('user.edit_profile'))

        from app.utils.helpers import clean_and_validate_phone
        cleaned_phone = clean_and_validate_phone(contact)
        if contact and not cleaned_phone:
            flash("Invalid contact number format. Please provide a valid phone number.", "danger")
            return redirect(url_for('user.edit_profile'))

        cleaned_emerg_phone = clean_and_validate_phone(emergency_contact_phone)
        if emergency_contact_phone and not cleaned_emerg_phone:
            flash("Invalid emergency contact phone number. Please provide a valid phone number.", "danger")
            return redirect(url_for('user.edit_profile'))

        current_user.name = name
        current_user.contact = cleaned_phone
        current_user.emergency_contact_name = emergency_contact_name if emergency_contact_name else None
        current_user.emergency_contact_phone = cleaned_emerg_phone if cleaned_emerg_phone else None
        current_user.blood_group = blood_group if blood_group else None
        current_user.medical_conditions = medical_conditions if medical_conditions else None

        db.session.commit()
        flash("Profile updated successfully!", "success")
        return redirect(url_for('user.dashboard'))
    return render_template('user/profile_edit.html')

@user_bp.route('/treks')
def list_treks():
    query = Trek.query.filter(Trek.status == 'Open')
    
    q = request.args.get('q', '').strip()
    month = request.args.get('month', '').strip()
    sort_by = request.args.get('sort_by', '').strip()
    
    if q:
        query = query.filter((Trek.name.ilike(f'%{q}%')) | (Trek.location.ilike(f'%{q}%')) | (Trek.difficulty.ilike(f'%{q}%')))
        
    if month:
        from sqlalchemy import extract
                                                                                   
        query = query.filter(extract('month', Trek.start_date) == int(month))
        
    treks = query.all()
    
                                                                                                             
    if sort_by == 'duration_asc':
        treks.sort(key=lambda t: t.duration)
    elif sort_by == 'duration_desc':
        treks.sort(key=lambda t: t.duration, reverse=True)
    elif sort_by == 'difficulty_asc':
        diff_order = {'Easy': 1, 'Medium': 2, 'Hard': 3}
        treks.sort(key=lambda t: diff_order.get(t.difficulty, 0))
    elif sort_by == 'difficulty_desc':
        diff_order = {'Easy': 1, 'Medium': 2, 'Hard': 3}
        treks.sort(key=lambda t: diff_order.get(t.difficulty, 0), reverse=True)
        
                                                                  
    return render_template('user/treks.html', treks=treks)

@user_bp.route('/treks/<int:trek_id>')
def trek_detail(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    
                                                 
    from flask import session
    if 'recently_viewed' not in session:
        session['recently_viewed'] = []
        
    recently_viewed_list = list(session['recently_viewed'])
    if trek_id in recently_viewed_list:
        recently_viewed_list.remove(trek_id)
    recently_viewed_list.insert(0, trek_id)
    session['recently_viewed'] = recently_viewed_list[:4]
    session.modified = True

    existing_booking = Booking.query.filter_by(user_id=current_user.id, trek_id=trek_id).first()
    return render_template('user/trek_detail.html', trek=trek, booking=existing_booking, now=get_ist_now())

@user_bp.route('/treks/<int:trek_id>/book', methods=['POST'])
def book_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.status != 'Open':
        flash("This trek is currently closed or not open for bookings.", "danger")
        return redirect(url_for('user.trek_detail', trek_id=trek_id))
        
    if trek.booking_deadline and get_ist_now() > trek.booking_deadline:
        flash("The last booking date and time for this trek has passed.", "danger")
        return redirect(url_for('user.trek_detail', trek_id=trek_id))
        
    existing_booking = Booking.query.filter_by(user_id=current_user.id, trek_id=trek_id).first()
    if existing_booking and existing_booking.status == 'Booked':
        flash("You have already booked this trek.", "warning")
        return redirect(url_for('user.trek_detail', trek_id=trek_id))
        
    if trek.available_slots <= 0:
        flash("Sorry, this trek is fully booked.", "danger")
        return redirect(url_for('user.trek_detail', trek_id=trek_id))
        
    if existing_booking and existing_booking.status == 'Cancelled':
        existing_booking.status = 'Booked'
        existing_booking.booking_date = get_ist_now()
        trek.available_slots -= 1
    else:
        new_booking = Booking(user_id=current_user.id, trek_id=trek_id, status='Booked')
        trek.available_slots -= 1
        db.session.add(new_booking)

                                               
    if trek.available_slots <= 0:
        trek.status = 'Closed'
        flash("Trek booked successfully! All slots are now full, registrations have been closed.", "success")
    else:
        flash("Trek booked successfully!", "success")

    from sqlalchemy.exc import IntegrityError
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("You have already booked this trek.", "warning")
        return redirect(url_for('user.trek_detail', trek_id=trek_id))
        
    return redirect(url_for('user.bookings'))

@user_bp.route('/bookings')
def bookings():
    all_bookings = Booking.query.filter_by(user_id=current_user.id).all()
    
    active_bookings = []
    cancelled_bookings = []
    
    for b in all_bookings:
        if b.status == 'Cancelled':
            cancelled_bookings.append(b)
        elif b.status in ['Booked', 'Completed'] and b.trek.status != 'Completed':
            active_bookings.append(b)

    return render_template('user/bookings.html', active_bookings=active_bookings,
                           cancelled_bookings=cancelled_bookings)

@user_bp.route('/history')
def history():
    all_bookings = Booking.query.filter_by(user_id=current_user.id).all()
    
    past_bookings = [b for b in all_bookings if b.status in ['Booked', 'Completed'] and b.trek.status == 'Completed']

    return render_template('user/history.html', past_bookings=past_bookings)

@user_bp.route('/bookings/<int:booking_id>/cancel', methods=['POST'])
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
                                                                                                 
    if booking.user_id != current_user.id:
        abort(403)
    if booking.status == 'Cancelled':
        flash("This booking is already cancelled.", "warning")
        return redirect(url_for('user.bookings'))
        
                                                                                            
    if booking.trek.status in ['Ongoing', 'Completed']:
        flash("You cannot cancel a booking once the trek has started or completed.", "danger")
        return redirect(url_for('user.bookings'))

    booking.status = 'Cancelled'
                                                                                               
    booking.trek.available_slots += 1
                                                           
    if booking.trek.status == 'Closed' and booking.trek.available_slots > 0:
        booking.trek.status = 'Open'
    db.session.commit()
                                                                 
    flash("Booking cancelled successfully.", "success")
    return redirect(url_for('user.bookings'))
