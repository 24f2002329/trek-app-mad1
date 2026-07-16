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
        name = request.form.get('name', '').strip()
        location = request.form.get('location', '').strip()
        difficulty = request.form.get('difficulty')
        
                           
        if not name or len(name) < 3 or len(name) > 100:
            flash("Trek name must be between 3 and 100 characters.", "danger")
            return redirect(url_for('admin.create_trek'))
            
        if not location or len(location) < 3 or len(location) > 100:
            flash("Location must be between 3 and 100 characters.", "danger")
            return redirect(url_for('admin.create_trek'))

        try:
            duration = int(request.form.get('duration'))
                                                                                              
            total_slots = int(request.form.get('total_slots', 15))
            if duration < 1 or duration > 365:
                raise ValueError("Duration out of bounds")
            if total_slots < 0 or total_slots > 1000:
                raise ValueError("Slots out of bounds")
        except (ValueError, TypeError):
            flash("Duration must be between 1 and 365 days, and slots must be between 0 and 1000.", "danger")
            return redirect(url_for('admin.create_trek'))
            
        try:
            start_date = datetime.strptime(request.form.get('start_date'), '%d/%m/%Y').date()
            end_date = datetime.strptime(request.form.get('end_date'), '%d/%m/%Y').date()
        except (ValueError, TypeError):
            flash("Invalid date format. Use DD/MM/YYYY.", "danger")
            return redirect(url_for('admin.create_trek'))
            
        if end_date < start_date:
            flash("End Date must be on or after Start Date.", "danger")
            return redirect(url_for('admin.create_trek'))

        status = request.form.get('status', 'Pending')
        staff_id = request.form.get('assigned_staff_id')
        assigned_staff_id = int(staff_id) if staff_id and staff_id.strip() else None

        booking_deadline_str = request.form.get('booking_deadline')
        booking_deadline = None
        if booking_deadline_str and booking_deadline_str.strip():
            try:
                booking_deadline = datetime.strptime(booking_deadline_str, '%d/%m/%Y %H:%M')
                if booking_deadline.date() > start_date:
                    flash("Booking deadline must be on or before the Trek Start Date.", "danger")
                    return redirect(url_for('admin.create_trek'))
            except ValueError:
                flash("Invalid format for Last Booking Date and Time. Use DD/MM/YYYY HH:MM.", "danger")
                return redirect(url_for('admin.create_trek'))
        notes = request.form.get('notes')

                                   
        import os
        from flask import current_app
        from werkzeug.utils import secure_filename
        import uuid
        
        image_file = request.files.get('image')
        image_filename = None
        
        if image_file and image_file.filename != '':
            allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
            file_ext = image_file.filename.rsplit('.', 1)[-1].lower() if '.' in image_file.filename else ''
            if file_ext not in allowed_extensions:
                flash("Invalid image format. Supported formats: PNG, JPG, JPEG, GIF, WEBP.", "danger")
                return redirect(url_for('admin.create_trek'))
            
                                     
            image_filename = f"{uuid.uuid4().hex}_{secure_filename(image_file.filename)}"
            upload_path = os.path.join(current_app.root_path, 'static', 'uploads', 'treks', image_filename)
            image_file.save(upload_path)

        new_trek = Trek(
            name=name,
            location=location,
            difficulty=difficulty,
            duration=duration,
            total_slots=total_slots,
            available_slots=total_slots,                                             
            start_date=start_date,
            end_date=end_date,
            status=status,
            assigned_staff_id=assigned_staff_id,
            booking_deadline=booking_deadline,
            notes=notes,
            image_filename=image_filename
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
        name = request.form.get('name', '').strip()
        location = request.form.get('location', '').strip()
        difficulty = request.form.get('difficulty')

        if not name or len(name) < 3 or len(name) > 100:
            flash("Trek name must be between 3 and 100 characters.", "danger")
            return redirect(url_for('admin.edit_trek', trek_id=trek_id))
            
        if not location or len(location) < 3 or len(location) > 100:
            flash("Location must be between 3 and 100 characters.", "danger")
            return redirect(url_for('admin.edit_trek', trek_id=trek_id))

        try:
            duration = int(request.form.get('duration'))
            total_slots = int(request.form.get('total_slots'))
            if duration < 1 or duration > 365:
                raise ValueError("Duration out of bounds")
            if total_slots < 0 or total_slots > 1000:
                raise ValueError("Slots out of bounds")
        except (ValueError, TypeError):
            flash("Duration must be between 1 and 365 days, and slots must be between 0 and 1000.", "danger")
            return redirect(url_for('admin.edit_trek', trek_id=trek_id))

        try:
            start_date = datetime.strptime(request.form.get('start_date'), '%d/%m/%Y').date()
            end_date = datetime.strptime(request.form.get('end_date'), '%d/%m/%Y').date()
        except (ValueError, TypeError):
            flash("Invalid date format. Use DD/MM/YYYY.", "danger")
            return redirect(url_for('admin.edit_trek', trek_id=trek_id))

        if end_date < start_date:
            flash("End Date must be on or after Start Date.", "danger")
            return redirect(url_for('admin.edit_trek', trek_id=trek_id))

                                                                                     
        booked_slots = Booking.query.filter_by(trek_id=trek.id, status='Booked').count()
        if total_slots < booked_slots:
            flash(f"Cannot shrink total slots to {total_slots} because there are already {booked_slots} active bookings.", "danger")
            return redirect(url_for('admin.edit_trek', trek_id=trek_id))

        trek.name = name
        trek.location = location
        trek.difficulty = difficulty
        trek.duration = duration
        trek.total_slots = total_slots
        trek.available_slots = total_slots - booked_slots                                      
        trek.start_date = start_date
        trek.end_date = end_date

        status = request.form.get('status')
        trek.status = status
        staff_id = request.form.get('assigned_staff_id')
        trek.assigned_staff_id = int(staff_id) if staff_id and staff_id.strip() else None

        booking_deadline_str = request.form.get('booking_deadline')
        if booking_deadline_str and booking_deadline_str.strip():
            try:
                booking_deadline = datetime.strptime(booking_deadline_str, '%d/%m/%Y %H:%M')
                if booking_deadline.date() > start_date:
                    flash("Booking deadline must be on or before the Trek Start Date.", "danger")
                    return redirect(url_for('admin.edit_trek', trek_id=trek_id))
                trek.booking_deadline = booking_deadline
            except ValueError:
                flash("Invalid format for Last Booking Date and Time. Use DD/MM/YYYY HH:MM.", "danger")
                return redirect(url_for('admin.edit_trek', trek_id=trek_id))
        else:
            trek.booking_deadline = None
        trek.notes = request.form.get('notes')

                                   
        import os
        from flask import current_app
        from werkzeug.utils import secure_filename
        import uuid
        
        image_file = request.files.get('image')
        if image_file and image_file.filename != '':
            allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
            file_ext = image_file.filename.rsplit('.', 1)[-1].lower() if '.' in image_file.filename else ''
            if file_ext not in allowed_extensions:
                flash("Invalid image format. Supported formats: PNG, JPG, JPEG, GIF, WEBP.", "danger")
                return redirect(url_for('admin.edit_trek', trek_id=trek_id))
            
                                     
            filename = f"{uuid.uuid4().hex}_{secure_filename(image_file.filename)}"
            upload_path = os.path.join(current_app.root_path, 'static', 'uploads', 'treks', filename)
            image_file.save(upload_path)
            
                                                                 
            if trek.image_filename:
                old_path = os.path.join(current_app.root_path, 'static', 'uploads', 'treks', trek.image_filename)
                if os.path.exists(old_path):
                    try:
                        os.remove(old_path)
                    except OSError:
                        pass                               
            
            trek.image_filename = filename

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
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        contact = request.form.get('contact', '').strip()
        password = request.form.get('password', '')

        import re
        if not name or len(name) < 2 or len(name) > 50:
            flash("Full name must be between 2 and 50 characters.", "danger")
            return redirect(url_for('admin.create_staff'))
        if not re.match(r"^[a-zA-Z\s\-']+$", name):
            flash("Full name can only contain letters, spaces, hyphens, or apostrophes.", "danger")
            return redirect(url_for('admin.create_staff'))

        email_regex = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        if not email or not re.match(email_regex, email):
            flash("Please enter a valid email address.", "danger")
            return redirect(url_for('admin.create_staff'))
        from app.utils.helpers import clean_and_validate_phone
        cleaned_contact = clean_and_validate_phone(contact)
        if not cleaned_contact:
            flash("Invalid phone number format. Please enter a valid mobile number.", "danger")
            return redirect(url_for('admin.create_staff'))

        try:
            experience_years = int(request.form.get('experience_years', 0))
            if experience_years < 0 or experience_years > 50:
                raise ValueError()
        except ValueError:
            flash("Years of experience must be an integer between 0 and 50.", "danger")
            return redirect(url_for('admin.create_staff'))

        if not password or len(password) < 8 or len(password) > 64 or password.strip() == "":
            flash("Password must be between 8 and 64 characters long and cannot be just spaces.", "danger")
            return redirect(url_for('admin.create_staff'))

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
