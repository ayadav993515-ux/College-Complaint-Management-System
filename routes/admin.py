
from flask import Blueprint, render_template
from flask_login import login_required, current_user

from models import User, Complaint
from routes.auth import LogoutForm


admin = Blueprint("admin", __name__, url_prefix="/admin")


# Admin Dashboard
@admin.route("/dashboard")
@login_required
def dashboard():

    # Only admin users can access this dashboard
    if current_user.role != "admin":
        return "Access Denied", 403

    # Database statistics
    total_complaints = Complaint.query.count()

    total_students = User.query.filter_by(
        role="student"
    ).count()

    total_staff = User.query.filter_by(
        role="staff"
    ).count()

    pending_complaints = Complaint.query.filter(
        Complaint.status.in_(["submitted", "assigned"])
    ).count()

    in_progress_complaints = Complaint.query.filter_by(
        status="in_progress"
    ).count()

    resolved_complaints = Complaint.query.filter(
        Complaint.status.in_(["resolved", "closed"])
    ).count()

    # Fetch latest complaints
    recent_complaints = (
        Complaint.query
        .order_by(Complaint.created_at.desc())
        .limit(10)
        .all()
    )

    return render_template(
        "admin/dashboard.html",
        total_complaints=total_complaints,
        total_students=total_students,
        total_staff=total_staff,
        pending_complaints=pending_complaints,
        in_progress_complaints=in_progress_complaints,
        resolved_complaints=resolved_complaints,
        recent_complaints=recent_complaints,
        logout_form=LogoutForm()
    )
