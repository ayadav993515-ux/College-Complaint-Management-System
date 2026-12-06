
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    current_app
)

from flask_login import login_required, current_user

from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    SelectField,
    TextAreaField,
    SubmitField
)
from wtforms.validators import DataRequired, Length

from extensions import db
from models import Complaint, ComplaintHistory


student = Blueprint("student", __name__, url_prefix="/student")


# Complaint Submission Form
class ComplaintForm(FlaskForm):

    title = StringField(
        "Complaint Title",
        validators=[
            DataRequired(),
            Length(max=200)
        ]
    )

    category = SelectField(
        "Category",
        choices=[
            ("", "Select Category"),
            ("Academic", "Academic"),
            ("Infrastructure", "Infrastructure"),
            ("Hostel", "Hostel"),
            ("Mess", "Mess"),
            ("Library", "Library"),
            ("Other", "Other")
        ],
        validators=[DataRequired()]
    )

    priority = SelectField(
        "Priority",
        choices=[
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("urgent", "Urgent")
        ],
        default="medium",
        validators=[DataRequired()]
    )

    description = TextAreaField(
        "Description",
        validators=[
            DataRequired(),
            Length(max=5000)
        ]
    )

    submit = SubmitField("Submit Complaint")


# Student Dashboard
@student.route("/dashboard")
@login_required
def dashboard():

    if current_user.role != "student":
        return "Access Denied", 403

    complaints = (
        Complaint.query
        .filter_by(student_id=current_user.user_id)
        .order_by(Complaint.created_at.desc())
        .all()
    )

    total_complaints = len(complaints)

    pending_complaints = sum(
        1 for complaint in complaints
        if complaint.status in ("submitted", "assigned")
    )

    in_progress_complaints = sum(
        1 for complaint in complaints
        if complaint.status == "in_progress"
    )

    resolved_complaints = sum(
        1 for complaint in complaints
        if complaint.status in ("resolved", "closed")
    )

    return render_template(
        "student/dashboard.html",
        complaints=complaints,
        total_complaints=total_complaints,
        pending_complaints=pending_complaints,
        in_progress_complaints=in_progress_complaints,
        resolved_complaints=resolved_complaints
    )


# Submit Complaint Route
@student.route("/complaint/new", methods=["GET", "POST"])
@login_required
def submit_complaint():

    if current_user.role != "student":
        return "Access Denied", 403

    form = ComplaintForm()

    if form.validate_on_submit():

        new_complaint = Complaint(
            student_id=current_user.user_id,
            title=form.title.data.strip(),
            category=form.category.data,
            priority=form.priority.data,
            description=form.description.data.strip(),
            status="submitted"
        )

        try:
            db.session.add(new_complaint)

            # Generate complaint ID before creating history
            db.session.flush()

            history = ComplaintHistory(
                complaint_id=new_complaint.complaint_id,
                changed_by=current_user.user_id,
                old_status=None,
                new_status="submitted",
                remarks="Complaint submitted by student."
            )

            db.session.add(history)

            # Save complaint and history together
            db.session.commit()

            flash(
                "Complaint submitted successfully!",
                "success"
            )

            return redirect(url_for("student.dashboard"))

        except Exception:
            db.session.rollback()

            current_app.logger.exception(
                "Complaint submission failed."
            )

            flash(
                "Unable to submit complaint. Please try again.",
                "danger"
            )

    return render_template(
        "student/submit_complaint.html",
        form=form
    )
