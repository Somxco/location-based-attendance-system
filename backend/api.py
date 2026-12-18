import math
from datetime import datetime
from flask import Blueprint, jsonify, request, session
from models import db, AttendanceSession, AttendanceRecord, Instructor

api_bp = Blueprint("api", __name__)


def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _session_active(s, now=None):
    now = now or datetime.now()
    return s.starts_at <= now <= s.ends_at


@api_bp.post("/auth/login")
def api_login():
    data = request.get_json(force=True, silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    ins = Instructor.query.filter_by(username=username).first()
    if not ins or not ins.check_password(password):
        return jsonify({"error": "invalid credentials"}), 401
    session["instructor_id"] = ins.id
    return jsonify({"ok": True, "instructor_id": ins.id})


@api_bp.get("/sessions/active")
def active_sessions():
    now = datetime.now()
    items = (
        AttendanceSession.query.filter(
            AttendanceSession.starts_at <= now,
            AttendanceSession.ends_at >= now,
        )
        .order_by(AttendanceSession.starts_at.desc())
        .all()
    )
    return jsonify(
        [
            {
                "id": s.id,
                "course_code": s.course_code,
                "title": s.title,
                "starts_at": s.starts_at.isoformat(),
                "ends_at": s.ends_at.isoformat(),
                "radius_m": s.radius_m,
            }
            for s in items
        ]
    )


@api_bp.post("/attendance/checkin")
def checkin():
    """
    Android uygulamasından çağrılır.
    Body:
      {
        "session_id": 1,
        "student_no": "23120205010",
        "latitude": 40.9899,
        "longitude": 29.0244,
        "accuracy": 8.5,
        "is_mock": false
      }
    """
    data = request.get_json(force=True, silent=True) or {}
    try:
        session_id = int(data["session_id"])
        student_no = str(data["student_no"]).strip()
        lat = float(data["latitude"])
        lng = float(data["longitude"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "missing or invalid fields"}), 400

    accuracy = data.get("accuracy")
    is_mock = bool(data.get("is_mock", False))

    s = db.session.get(AttendanceSession, session_id)
    if not s:
        return jsonify({"error": "session not found"}), 404

    now = datetime.now()
    in_window = _session_active(s, now)
    distance = haversine_m(lat, lng, s.center_lat, s.center_lng)

    if not in_window:
        status, message = "outside", "Session is not active."
    elif is_mock:
        status, message = "mock", "Mock location detected; attendance rejected."
    elif distance <= s.radius_m:
        status, message = "inside", "Attendance accepted."
    else:
        status, message = "outside", "Outside geofence."

    rec = AttendanceRecord(
        session_id=s.id,
        student_no=student_no,
        status=status,
        is_mock=is_mock,
        accuracy_m=float(accuracy) if accuracy is not None else None,
        timestamp=now,
    )
    db.session.add(rec)
    db.session.commit()

    return jsonify(
        {
            "status": status,
            "distance_m": round(distance, 2),
            "message": message,
            "recorded_at": now.isoformat(),
        }
    )