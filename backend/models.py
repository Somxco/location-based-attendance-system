from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class Instructor(db.Model):
    __tablename__ = "instructors"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    sessions = db.relationship("AttendanceSession", backref="instructor", lazy=True)

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)


class AttendanceSession(db.Model):
    __tablename__ = "sessions"
    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(32), nullable=False)
    title = db.Column(db.String(120))
    center_lat = db.Column(db.Float, nullable=False)
    center_lng = db.Column(db.Float, nullable=False)
    radius_m = db.Column(db.Integer, nullable=False, default=50)
    starts_at = db.Column(db.DateTime, nullable=False)
    ends_at = db.Column(db.DateTime, nullable=False)
    instructor_id = db.Column(db.Integer, db.ForeignKey("instructors.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    records = db.relationship(
        "AttendanceRecord",
        backref="session",
        lazy=True,
        cascade="all, delete-orphan",
    )


class AttendanceRecord(db.Model):
    """
    Mahremiyet notu: Ham lat/lng SAKLANMAZ.
    Yalnızca 'inside/outside/mock' sonucu, sahte konum bayrağı,
    konum hassasiyeti ve zaman damgası tutulur.
    """
    __tablename__ = "attendance_records"
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("sessions.id"), nullable=False)
    student_no = db.Column(db.String(32), nullable=False)
    status = db.Column(db.String(16), nullable=False)  # inside | outside | mock
    is_mock = db.Column(db.Boolean, default=False, nullable=False)
    accuracy_m = db.Column(db.Float, nullable=True)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.now)