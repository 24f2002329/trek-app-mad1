from app import db

# Developer Comment: Trek entity containing metadata, capacity, deadlines and assigned staff
class Trek(db.Model):
    __tablename__ = "treks"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False) # Easy, Medium, Hard
    duration = db.Column(db.Integer, nullable=False) # In days
    available_slots = db.Column(db.Integer, nullable=False)
    total_slots = db.Column(db.Integer, nullable=False, default=15)
    image_filename = db.Column(db.String(255), nullable=True) # Cover image filename
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default="Pending") # Pending, Approved, Open, Closed, Ongoing, Completed
    assigned_staff_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    booking_deadline = db.Column(db.DateTime, nullable=True) # Hiker signup deadline
    notes = db.Column(db.Text, nullable=True) # Itinerary details

    bookings = db.relationship("Booking", backref="trek", lazy=True)
    assigned_staff = db.relationship("User",backref="assigned_treks",foreign_keys=[assigned_staff_id])