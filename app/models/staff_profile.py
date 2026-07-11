from app import db

class StaffProfile(db.Model):
    __tablename__ = "staff_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    contact = db.Column(db.String(20))
    status = db.Column(db.String(20), default="Pending")
    experience_years = db.Column(db.Integer,default=0)
    certifications = db.Column(db.Text)
    bio = db.Column(db.Text)
    emergency_contact = db.Column(db.String(100))

    user =  db.relationship("User", backref=db.backref("staff_profile", uselist=False))
    