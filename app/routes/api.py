from flask import Blueprint, jsonify, request, abort
from flask_swagger_ui import get_swaggerui_blueprint
from datetime import datetime
from app import db
from app.models import User, Trek, Booking
from app.utils.helpers import get_ist_now

api_bp = Blueprint('api', __name__, url_prefix='/api')

SWAGGER_URL = '/api'
API_URL = '/static/swagger.json'

swaggerui_blueprint = get_swaggerui_blueprint(SWAGGER_URL, API_URL, config={'app_name': "TrekSphere API Docs"})

def get_authenticated_user():
    auth = request.authorization
    if auth and auth.username and auth.password:
        user = User.query.filter_by(email=auth.username).first()
        if user and user.check_password(auth.password):
            if user.is_active:
                if user.role == 'staff':
                    if not user.staff_profile or user.staff_profile.status != 'Approved':
                        return None
                return user
            return None
            
    ## Fallback to session authentication (if accessed via browser)
    from flask_login import current_user
    if current_user.is_authenticated and current_user.is_active:
        if current_user.role == 'staff':
            if not current_user.staff_profile or current_user.staff_profile.status != 'Approved':
                return None
        return current_user
        
    return None


def require_auth(role=None, trek=None):
    user = get_authenticated_user()
    if not user:
        response = jsonify({"error": "Authentication required. Please provide valid HTTP Basic Auth credentials."})
        response.status_code = 401
        response.headers['WWW-Authenticate'] = 'Basic realm="TrekSphere API"'
        abort(response)
        
    if role == 'admin' and user.role != 'admin':
        response = jsonify({"error": "Forbidden. Admin role required."})
        response.status_code = 403
        abort(response)
        
    if role == 'staff' and user.role not in ['admin', 'staff']:
        response = jsonify({"error": "Forbidden. Staff or Admin role required."})
        response.status_code = 403
        abort(response)
        
    if trek and user.role == 'staff' and trek.assigned_staff_id != user.id:
        response = jsonify({"error": "Forbidden. You are not assigned to this trek."})
        response.status_code = 403
        abort(response)
        
    return user


# -------------------------------------- TREKS API ------------------------------------

@api_bp.route('/treks', methods=['GET'])
def get_treks():
    treks = Trek.query.all()
    result = []
    for t in treks:
        result.append({
            "id": t.id,
            "name": t.name,
            "location": t.location,
            "difficulty": t.difficulty,
            "duration": t.duration,
            "available_slots": t.available_slots,
            "start_date": t.start_date.isoformat(),
            "end_date": t.end_date.isoformat(),
            "status": t.status,
            "assigned_staff_id": t.assigned_staff_id,
            "booking_deadline": t.booking_deadline.isoformat() if t.booking_deadline else None,
            "notes": t.notes
        })
    return jsonify(result), 200


@api_bp.route('/treks/<int:trek_id>', methods=['GET'])
def get_trek(trek_id):
    t = Trek.query.get_or_404(trek_id)
    return jsonify({
        "id": t.id,
        "name": t.name,
        "location": t.location,
        "difficulty": t.difficulty,
        "duration": t.duration,
        "available_slots": t.available_slots,
        "start_date": t.start_date.isoformat(),
        "end_date": t.end_date.isoformat(),
        "status": t.status,
        "assigned_staff_id": t.assigned_staff_id,
        "booking_deadline": t.booking_deadline.isoformat() if t.booking_deadline else None,
        "notes": t.notes
    }), 200


@api_bp.route('/treks', methods=['POST'])
def create_trek():
    require_auth(role='admin')
    data = request.get_json() or {}
    
    required_fields = ['name', 'location', 'difficulty', 'duration', 'available_slots', 'start_date', 'end_date']
    if not all(field in data for field in required_fields):
        return jsonify({"error": "Missing required fields."}), 400
        
    name = str(data.get('name', '')).strip()
    location = str(data.get('location', '')).strip()
    difficulty = str(data.get('difficulty', '')).strip()
    
    if len(name) < 3 or len(name) > 100:
        return jsonify({"error": "Trek name must be between 3 and 100 characters."}), 400
        
    if len(location) < 3 or len(location) > 100:
        return jsonify({"error": "Location must be between 3 and 100 characters."}), 400
        
    if difficulty not in ['Easy', 'Medium', 'Hard']:
        return jsonify({"error": "Difficulty level must be Easy, Medium, or Hard."}), 400

    try:
        duration = int(data['duration'])
        available_slots = int(data['available_slots'])
        if duration < 1 or duration > 365:
            raise ValueError()
        if available_slots < 0 or available_slots > 1000:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify({"error": "Duration must be between 1 and 365 days, and slots must be between 0 and 1000."}), 400

    try:
        start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
        end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid date format. Use YYYY-MM-DD."}), 400
        
    if end_date < start_date:
        return jsonify({"error": "End Date must be on or after Start Date."}), 400

    try:
        booking_deadline = None
        if data.get('booking_deadline'):
            booking_deadline = datetime.fromisoformat(data['booking_deadline'])
            if booking_deadline.date() > start_date:
                return jsonify({"error": "Booking deadline must be on or before the Trek Start Date."}), 400
            
        trek = Trek(
            name=name,
            location=location,
            difficulty=difficulty,
            duration=duration,
            available_slots=available_slots,
            start_date=start_date,
            end_date=end_date,
            status=data.get('status', 'Pending'),
            assigned_staff_id=data.get('assigned_staff_id'),
            booking_deadline=booking_deadline,
            notes=data.get('notes')
        )
        db.session.add(trek)
        db.session.commit()
        return jsonify({"message": "Trek created successfully.", "trek_id": trek.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


@api_bp.route('/treks/<int:trek_id>', methods=['PUT'])
def update_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    user = require_auth(role='staff', trek=trek)
    
    data = request.get_json() or {}
    
    new_name = str(data.get('name', trek.name)).strip()
    new_location = str(data.get('location', trek.location)).strip()
    new_difficulty = str(data.get('difficulty', trek.difficulty)).strip()
    
    if len(new_name) < 3 or len(new_name) > 100:
        return jsonify({"error": "Trek name must be between 3 and 100 characters."}), 400
    if len(new_location) < 3 or len(new_location) > 100:
        return jsonify({"error": "Location must be between 3 and 100 characters."}), 400
    if new_difficulty not in ['Easy', 'Medium', 'Hard']:
        return jsonify({"error": "Difficulty level must be Easy, Medium, or Hard."}), 400
        
    try:
        new_duration = int(data.get('duration', trek.duration))
        new_slots = int(data.get('available_slots', trek.available_slots))
        if new_duration < 1 or new_duration > 365:
            raise ValueError()
        if new_slots < 0 or new_slots > 1000:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify({"error": "Duration must be between 1 and 365 days, and slots must be between 0 and 1000."}), 400

    try:
        new_start = datetime.strptime(data['start_date'], '%Y-%m-%d').date() if 'start_date' in data else trek.start_date
        new_end = datetime.strptime(data['end_date'], '%Y-%m-%d').date() if 'end_date' in data else trek.end_date
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid date format. Use YYYY-MM-DD."}), 400
        
    if new_end < new_start:
        return jsonify({"error": "End Date must be on or after Start Date."}), 400

    new_deadline = trek.booking_deadline
    if 'booking_deadline' in data:
        if data['booking_deadline']:
            try:
                new_deadline = datetime.fromisoformat(data['booking_deadline'])
            except ValueError:
                return jsonify({"error": "Invalid date-time format for booking deadline."}), 400
        else:
            new_deadline = None

    if new_deadline and new_deadline.date() > new_start:
        return jsonify({"error": "Booking deadline must be on or before the Trek Start Date."}), 400

    try:
        trek.name = new_name
        trek.location = new_location
        trek.difficulty = new_difficulty
        trek.duration = new_duration
        trek.available_slots = new_slots
        trek.start_date = new_start
        trek.end_date = new_end
        
        if 'status' in data:
            trek.status = data['status']
        if 'assigned_staff_id' in data and user.role == 'admin':
            trek.assigned_staff_id = data['assigned_staff_id']
        trek.booking_deadline = new_deadline
        if 'notes' in data:
            trek.notes = data['notes']
            
        db.session.commit()
        return jsonify({"message": "Trek updated successfully."}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


@api_bp.route('/treks/<int:trek_id>', methods=['DELETE'])
def delete_trek(trek_id):
    require_auth(role='admin')
    trek = Trek.query.get_or_404(trek_id)
    try:
        for b in trek.bookings:
            db.session.delete(b)
        db.session.delete(trek)
        db.session.commit()
        return jsonify({"message": "Trek deleted successfully."}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


# -------------------------------------- BOOKINGS API ------------------------------------

@api_bp.route('/bookings', methods=['GET'])
def get_bookings():
    user = require_auth()
    
    if user.role == 'admin':
        bookings = Booking.query.all()
    elif user.role == 'staff':
        assigned_treks = Trek.query.filter_by(assigned_staff_id=user.id).all()
        trek_ids = [t.id for t in assigned_treks]
        bookings = Booking.query.filter(Booking.trek_id.in_(trek_ids)).all()
    else:
        bookings = Booking.query.filter_by(user_id=user.id).all()
        
    result = []
    for b in bookings:
        result.append({
            "id": b.id,
            "user_id": b.user_id,
            "trek_id": b.trek_id,
            "booking_date": b.booking_date.isoformat(),
            "status": b.status
        })
    return jsonify(result), 200


@api_bp.route('/bookings/<int:booking_id>', methods=['GET'])
def get_booking(booking_id):
    b = Booking.query.get_or_404(booking_id)
    user = require_auth()
    
    if user.role != 'admin' and b.user_id != user.id:
        if user.role == 'staff' and b.trek.assigned_staff_id == user.id:
            pass
        else:
            return jsonify({"error": "Forbidden."}), 403
            
    return jsonify({
        "id": b.id,
        "user_id": b.user_id,
        "trek_id": b.trek_id,
        "booking_date": b.booking_date.isoformat(),
        "status": b.status
    }), 200


@api_bp.route('/bookings', methods=['POST'])
def create_booking():
    user = require_auth()
    if user.role != 'trekker':
        return jsonify({"error": "Forbidden. Only trekkers can make bookings."}), 403
        
    data = request.get_json() or {}
    trek_id = data.get('trek_id')
    if not trek_id:
        return jsonify({"error": "Missing trek_id."}), 400
        
    trek = Trek.query.get_or_404(trek_id)
    if trek.status != 'Open':
        return jsonify({"error": "Trek is not open for bookings."}), 400
        
    if trek.booking_deadline and get_ist_now() > trek.booking_deadline:
        return jsonify({"error": "Booking deadline has passed."}), 400
        
    existing_booking = Booking.query.filter_by(user_id=user.id, trek_id=trek_id).first()
    if existing_booking and existing_booking.status == 'Booked':
        return jsonify({"error": "You have already booked this trek."}), 400
        
    if trek.available_slots <= 0:
        return jsonify({"error": "No available slots left."}), 400
        
    from sqlalchemy.exc import IntegrityError
    try:
        if existing_booking and existing_booking.status == 'Cancelled':
            existing_booking.status = 'Booked'
            existing_booking.booking_date = get_ist_now()
            trek.available_slots -= 1
            booking_id = existing_booking.id
        else:
            new_booking = Booking(user_id=user.id, trek_id=trek_id, status='Booked')
            trek.available_slots -= 1
            db.session.add(new_booking)
            db.session.flush()
            booking_id = new_booking.id
            
        if trek.available_slots <= 0:
            trek.status = 'Closed'
            
        db.session.commit()
        return jsonify({"message": "Booking successful.", "booking_id": booking_id}), 201
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "You have already booked this trek."}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


@api_bp.route('/bookings/<int:booking_id>', methods=['PUT'])
def update_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    user = require_auth()
    
    if user.role != 'admin' and booking.user_id != user.id:
        if user.role == 'staff' and booking.trek.assigned_staff_id == user.id:
            pass
        else:
            return jsonify({"error": "Forbidden."}), 403
            
    data = request.get_json() or {}
    new_status = data.get('status')
    if not new_status or new_status not in ['Booked', 'Cancelled']:
        return jsonify({"error": "Invalid status value."}), 400
        
    if booking.status == new_status:
        return jsonify({"message": "Status is already set to target value."}), 200
        
    if booking.trek.status in ['Ongoing', 'Completed']:
        return jsonify({"error": "Cannot modify booking status once the trek has started or completed."}), 400
        
    try:
        if booking.status == 'Booked' and new_status == 'Cancelled':
            booking.trek.available_slots += 1
            if booking.trek.status == 'Closed' and booking.trek.available_slots > 0:
                booking.trek.status = 'Open'
        elif booking.status == 'Cancelled' and new_status == 'Booked':
            if booking.trek.available_slots <= 0:
                return jsonify({"error": "No available slots left."}), 400
            booking.trek.available_slots -= 1
            if booking.trek.available_slots <= 0:
                booking.trek.status = 'Closed'
                
        booking.status = new_status
        db.session.commit()
        return jsonify({"message": "Booking status updated successfully."}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


@api_bp.route('/bookings/<int:booking_id>', methods=['DELETE'])
def delete_booking(booking_id):
    require_auth(role='admin')
    booking = Booking.query.get_or_404(booking_id)
    try:
        if booking.status == 'Booked' and booking.trek.status not in ['Completed']:
            booking.trek.available_slots += 1
            if booking.trek.status == 'Closed' and booking.trek.available_slots > 0:
                booking.trek.status = 'Open'
        db.session.delete(booking)
        db.session.commit()
        return jsonify({"message": "Booking record purged successfully."}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


# -------------------------------------- USERS API ------------------------------------

@api_bp.route('/users', methods=['GET'])
def get_users():
    require_auth(role='admin')
    role = request.args.get('role')
    query = User.query
    if role:
        query = query.filter_by(role=role)
        
    users = query.all()
    result = []
    for u in users:
        result.append({
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "role": u.role,
            "is_active": u.is_active,
            "contact": u.contact,
            "blood_group": u.blood_group
        })
    return jsonify(result), 200


@api_bp.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    user = require_auth()
    if user.role != 'admin' and user.id != user_id:
        return jsonify({"error": "Forbidden."}), 403
        
    u = User.query.get_or_404(user_id)
    return jsonify({
        "id": u.id,
        "name": u.name,
        "email": u.email,
        "role": u.role,
        "is_active": u.is_active,
        "contact": u.contact,
        "emergency_contact_name": u.emergency_contact_name,
        "emergency_contact_phone": u.emergency_contact_phone,
        "medical_conditions": u.medical_conditions,
        "blood_group": u.blood_group
    }), 200


@api_bp.route('/users', methods=['POST'])
def create_user():
    require_auth(role='admin')
    data = request.get_json() or {}
    
    email = str(data.get('email', '')).strip()
    password = str(data.get('password', ''))
    name = str(data.get('name', '')).strip()
    role = str(data.get('role', 'trekker')).strip()
    
    if not email or not password or not name:
        return jsonify({"error": "Missing required user fields."}), 400
        
    import re
    if len(name) < 2 or len(name) > 50 or not re.match(r"^[a-zA-Z\s\-']+$", name):
        return jsonify({"error": "Full name must be between 2 and 50 characters and contain only letters, spaces, hyphens, or apostrophes."}), 400

    email_regex = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(email_regex, email):
        return jsonify({"error": "Invalid email address format."}), 400

    if len(password) < 8 or len(password) > 64 or password.strip() == "":
        return jsonify({"error": "Password must be between 8 and 64 characters long and cannot be just spaces."}), 400

    if role not in ['admin', 'staff', 'trekker']:
        return jsonify({"error": "Invalid user role."}), 400

    from app.utils.helpers import clean_and_validate_phone
    contact = data.get('contact')
    cleaned_contact = None
    if contact:
        contact = str(contact).strip()
        cleaned_contact = clean_and_validate_phone(contact)
        if not cleaned_contact:
            return jsonify({"error": "Invalid contact number format."}), 400

    emergency_contact_phone = data.get('emergency_contact_phone')
    cleaned_emerg_phone = None
    if emergency_contact_phone:
        emergency_contact_phone = str(emergency_contact_phone).strip()
        cleaned_emerg_phone = clean_and_validate_phone(emergency_contact_phone)
        if not cleaned_emerg_phone:
            return jsonify({"error": "Invalid emergency contact phone number."}), 400

    emergency_contact_name = data.get('emergency_contact_name')
    if emergency_contact_name:
        emergency_contact_name = str(emergency_contact_name).strip()
        if len(emergency_contact_name) < 2 or len(emergency_contact_name) > 50 or not re.match(r"^[a-zA-Z\s\-']+$", emergency_contact_name):
            return jsonify({"error": "Emergency contact name must be between 2 and 50 characters and contain only letters, spaces, hyphens, or apostrophes."}), 400
            
    blood_group = data.get('blood_group')
    if blood_group:
        blood_group = str(blood_group).strip()
        if blood_group not in ['A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-']:
            return jsonify({"error": "Invalid blood group."}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered."}), 400
        
    try:
        new_user = User(
            name=name,
            email=email,
            role=role,
            contact=cleaned_contact,
            emergency_contact_name=emergency_contact_name if emergency_contact_name else None,
            emergency_contact_phone=cleaned_emerg_phone if cleaned_emerg_phone else None,
            medical_conditions=data.get('medical_conditions'),
            blood_group=blood_group if blood_group else None
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        return jsonify({"message": "User created successfully.", "user_id": new_user.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


@api_bp.route('/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    user = require_auth()
    if user.role != 'admin' and user.id != user_id:
        return jsonify({"error": "Forbidden."}), 403
        
    u = User.query.get_or_404(user_id)
    data = request.get_json() or {}
    
    import re
    from app.utils.helpers import clean_and_validate_phone
    
    try:
        if 'name' in data:
            name = str(data['name']).strip()
            if len(name) < 2 or len(name) > 50 or not re.match(r"^[a-zA-Z\s\-']+$", name):
                return jsonify({"error": "Full name must be between 2 and 50 characters and contain only letters, spaces, hyphens, or apostrophes."}), 400
            u.name = name
            
        if 'contact' in data:
            contact = data['contact']
            if contact:
                contact = str(contact).strip()
                cleaned_contact = clean_and_validate_phone(contact)
                if not cleaned_contact:
                    return jsonify({"error": "Invalid contact number format."}), 400
                u.contact = cleaned_contact
            else:
                u.contact = None
                
        if 'emergency_contact_name' in data:
            emergency_contact_name = data['emergency_contact_name']
            if emergency_contact_name:
                emergency_contact_name = str(emergency_contact_name).strip()
                if len(emergency_contact_name) < 2 or len(emergency_contact_name) > 50 or not re.match(r"^[a-zA-Z\s\-']+$", emergency_contact_name):
                    return jsonify({"error": "Emergency contact name must be between 2 and 50 characters and contain only letters, spaces, hyphens, or apostrophes."}), 400
                u.emergency_contact_name = emergency_contact_name
            else:
                u.emergency_contact_name = None
                
        if 'emergency_contact_phone' in data:
            emergency_contact_phone = data['emergency_contact_phone']
            if emergency_contact_phone:
                emergency_contact_phone = str(emergency_contact_phone).strip()
                cleaned_emerg_phone = clean_and_validate_phone(emergency_contact_phone)
                if not cleaned_emerg_phone:
                    return jsonify({"error": "Invalid emergency contact phone number."}), 400
                u.emergency_contact_phone = cleaned_emerg_phone
            else:
                u.emergency_contact_phone = None
                
        if 'medical_conditions' in data:
            u.medical_conditions = data['medical_conditions']
            
        if 'blood_group' in data:
            blood_group = data['blood_group']
            if blood_group:
                blood_group = str(blood_group).strip()
                if blood_group not in ['A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-']:
                    return jsonify({"error": "Invalid blood group."}), 400
                u.blood_group = blood_group
            else:
                u.blood_group = None
                
        if 'is_active' in data and user.role == 'admin':
            u.is_active = bool(data['is_active'])
            
        if 'role' in data and user.role == 'admin':
            u.role = data['role']
            
        db.session.commit()
        return jsonify({"message": "User profile updated successfully."}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


@api_bp.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    require_auth(role='admin')
    u = User.query.get_or_404(user_id)
    
    if u.role == 'admin':
        return jsonify({"error": "Cannot delete admin profile."}), 400
        
    try:
        for b in u.bookings:
            db.session.delete(b)
        if u.staff_profile:
            db.session.delete(u.staff_profile)
        db.session.delete(u)
        db.session.commit()
        return jsonify({"message": "User profile deleted successfully."}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400
