from app import db

                                                                                            
class Trek(db.Model):
    __tablename__ = "treks"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)                     
    duration = db.Column(db.Integer, nullable=False)          
    available_slots = db.Column(db.Integer, nullable=False)
    total_slots = db.Column(db.Integer, nullable=False, default=15)
    image_filename = db.Column(db.String(255), nullable=True)                       
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default="Pending")                                                      
    assigned_staff_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    booking_deadline = db.Column(db.DateTime, nullable=True)                        
    notes = db.Column(db.Text, nullable=True)                    

    bookings = db.relationship("Booking", backref="trek", lazy=True)
    assigned_staff = db.relationship("User",backref="assigned_treks",foreign_keys=[assigned_staff_id])