from datetime import datetime
from functools import wraps
from flask import (
    Blueprint, abort, flash, redirect, render_template, request, session, url_for
)
from models import db, Instructor, AttendanceSession, AttendanceRecord

web_bp = Blueprint("web", __name__)


def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if "instructor_id" not in session:
            return redirect(url_for("web.login"))
        return fn(*a, **kw)
    return wrapper


@web_bp.get("/")
@login_required
def index():
    return redirect(url_for("web.dashboard"))


@web_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "")
        ins = Instructor.query.filter_by(username=u).first()
        if ins and ins.check_password(p):
            session["instructor_id"] = ins.id
            return redirect(url_for("web.dashboard"))
        flash("Geçersiz kullanıcı adı veya şifre.", "error")
    return render_template("login.html")


@web_bp.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("web.login"))


@web_bp.get("/dashboard")
@login_required
def dashboard():
    items = (
        AttendanceSession.query.filter_by(instructor_id=session["instructor_id"])
        .order_by(AttendanceSession.starts_at.desc())
        .all()
    )
    return render_template("dashboard.html", sessions=items, now=datetime.now())


@web_bp.route("/sessions/new", methods=["GET", "POST"])
@login_required
def session_new():
    if request.method == "POST":
        try:
            s = AttendanceSession(
                course_code=request.form["course_code"].strip(),
                title=request.form.get("title", "").strip(),
                center_lat=float(request.form["center_lat"]),
                center_lng=float(request.form["center_lng"]),
                radius_m=int(request.form["radius_m"]),
                starts_at=datetime.fromisoformat(request.form["starts_at"]),
                ends_at=datetime.fromisoformat(request.form["ends_at"]),
                instructor_id=session["instructor_id"],
            )
            db.session.add(s)
            db.session.commit()
            flash("Oturum oluşturuldu.", "ok")
            return redirect(url_for("web.session_detail", sid=s.id))
        except (KeyError, ValueError) as e:
            flash(f"Form hatası: {e}", "error")
    return render_template("session_new.html")


@web_bp.get("/sessions/<int:sid>")
@login_required
def session_detail(sid):
    s = db.session.get(AttendanceSession, sid) or abort(404)
    records = (
        AttendanceRecord.query.filter_by(session_id=sid)
        .order_by(AttendanceRecord.timestamp.desc())
        .all()
    )
    latest = {}
    for r in records:
        latest.setdefault(r.student_no, r)
    summary = {
        "total": len(latest),
        "inside": sum(1 for r in latest.values() if r.status == "inside"),
        "outside": sum(1 for r in latest.values() if r.status == "outside"),
        "mock": sum(1 for r in latest.values() if r.status == "mock"),
    }
    return render_template(
        "session_detail.html",
        s=s,
        latest=latest,
        records=records,
        summary=summary,
        now=datetime.now(),
    )