import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from models import db, AttendanceSession, Instructor

with app.app_context():
    ins = Instructor.query.first()
    now = datetime.now()
    s = AttendanceSession(
        course_code="BIL497",
        title="Demo Oturum",
        center_lat=40.9899,
        center_lng=29.0244,
        radius_m=50,
        starts_at=now - timedelta(minutes=5),
        ends_at=now + timedelta(hours=2),
        instructor_id=ins.id,
    )
    db.session.add(s)
    db.session.commit()
    print("Created session id =", s.id)