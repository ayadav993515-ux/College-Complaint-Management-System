
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash
)

from flask_login import login_required, current_user

from flask_wtf import FlaskForm
from wtforms import SelectField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Optional, Length

from extensions import db
from models import Complaint, ComplaintHistory
from routes.auth import LogoutForm


staff = Blueprint("staff", __name__, url_prefix="/staff")


# ==========================================
# COMPLAINT STATUS UPDATE FORM
# ==========================================

class ComplaintStatusForm(FlaskForm):

    status = SelectField(
        "Update Status",
        choices=[
            ("in_progress", "In Progress"),
            ("resolved", "Resolved")
        ],
        validators=[DataRequired()]
    )

    remarks = TextAreaField(
        "Resolution Remarks",
        validators=[Optional(), Length(max=2000)]
    )

    submit = SubmitField("Update Complaint")


# ==========================================
# STAFF DASHBOARD
# ==========================================

@staff.route("/dashboard")
@login_required
def dashboard():

    if current_user.role != "staff":
        return "Access Denied", 403

    assigned_complaints = (
        Complaint.query
        .filter_by(assigned_to=current_user.user_id)
        .order_by(Complaint.created_at.desc())
        .all()
    )

    status_forms = {}

    for complaint in assigned_complaints:

        form = ComplaintStatusForm(
            prefix=f"status-{complaint.complaint_id}"
        )

        form.status.data = (
            complaint.status
            if complaint.status in ["in_progress", "resolved"]
            else "in_progress"
        )

        status_forms[complaint.complaint_id] = form

    return render_template(
        "staff/dashboard.html",
        assigned_complaints=assigned_complaints,
        status_forms=status_forms,
        logout_form=LogoutForm()
    )


# ==========================================
# UPDATE COMPLAINT STATUS
# ==========================================

@staff.route(
    "/complaint/<int:complaint_id>/update",
    methods=["POST"]
)
@login_required
def update_complaint(complaint_id):

    if current_user.role != "staff":
        return "Access Denied", 403

    complaint = Complaint.query.filter_by(
        complaint_id=complaint_id,
        assigned_to=current_user.user_id
    ).first_or_404()

    if complaint.status in ["closed", "withdrawn"]:
        flash(
            "This complaint can no longer be updated.",
            "danger"
        )
        return redirect(url_for("staff.dashboard"))

    form = ComplaintStatusForm(
        prefix=f"status-{complaint_id}"
    )

    if form.validate_on_submit():

        new_status = form.status.data
        old_status = complaint.status
        remarks = (form.remarks.data or "").strip()

        if new_status == "resolved" and not remarks:
            flash(
                "Please enter resolution remarks before resolving the complaint.",
                "danger"
            )
            return redirect(url_for("staff.dashboard"))

        if new_status == old_status and not remarks:
            flash(
                "No changes were made.",
                "warning"
            )
            return redirect(url_for("staff.dashboard"))

        complaint.status = new_status

        history = ComplaintHistory(
            complaint_id=complaint.complaint_id,
            changed_by=current_user.user_id,
            old_status=old_status,
            new_status=new_status,
            remarks=remarks or None
        )

        try:
            db.session.add(history)
            db.session.commit()

            flash(
                "Complaint status updated successfully!",
                "success"
            )

        except Exception:
            db.session.rollback()

            flash(
                "Unable to update complaint status.",
                "danger"
            )

    else:
        flash(
            "Invalid complaint update. Please check the form.",
            "danger"
        )

    return redirect(url_for("staff.dashboard"))
