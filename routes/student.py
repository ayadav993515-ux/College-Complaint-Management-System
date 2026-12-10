
import os
import uuid
import warnings
from datetime import datetime, timedelta

from PIL import Image, UnidentifiedImageError

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    current_app,
    send_from_directory
)

from flask_login import login_required, current_user

from flask_wtf import FlaskForm
from flask_wtf.file import MultipleFileField

from wtforms import (
    StringField,
    SelectField,
    SubmitField
)

from wtforms.validators import DataRequired, Length

from werkzeug.utils import secure_filename

from extensions import db
from models import (
    Complaint,
    ComplaintHistory,
    ComplaintAttachment,
    Department,
    User
)
from routes.auth import LogoutForm


student = Blueprint("student", __name__, url_prefix="/student")


# ==========================================
# COMPLAINT SUBMISSION FORM
# ==========================================

class ComplaintForm(FlaskForm):

    title = StringField(
        "Complaint Title",
        validators=[DataRequired(), Length(max=200)]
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

    application_files = MultipleFileField("Formal Application")

    submit = SubmitField("Submit Complaint")


# ==========================================
# VALIDATE APPLICATION FILES
# ==========================================

def validate_application_files(files):

    files = [
        file for file in files
        if file and file.filename
    ]

    if not files:
        return None, "Please upload your formal application."

    extensions = [
        os.path.splitext(file.filename)[1].lower()
        for file in files
    ]

    if any(ext not in (".pdf", ".png") for ext in extensions):
        return None, "Only PDF and PNG files are allowed."

    if len(set(extensions)) > 1:
        return None, "Please upload either one PDF or multiple PNG files. Do not mix formats."

    if extensions[0] == ".pdf" and len(files) != 1:
        return None, "Please upload only one PDF containing all application pages."

    for file, extension in zip(files, extensions):

        original_name = secure_filename(file.filename)

        if not original_name:
            return None, "Invalid filename. Please rename your application and try again."

        if extension == ".pdf":

            file.stream.seek(0)
            signature = file.stream.read(5)
            file.stream.seek(0)

            if signature != b"%PDF-":
                return None, "The uploaded file does not appear to be a valid PDF."

        elif extension == ".png":

            try:
                file.stream.seek(0)

                with warnings.catch_warnings():
                    warnings.simplefilter(
                        "error",
                        Image.DecompressionBombWarning
                    )

                    with Image.open(file.stream) as image:

                        if image.format != "PNG":
                            return None, "One or more uploaded files are not valid PNG images."

                        if image.width * image.height > 25_000_000:
                            return None, "An uploaded PNG image is too large to process."

                        image.verify()

                file.stream.seek(0)

            except (
                UnidentifiedImageError,
                OSError,
                Image.DecompressionBombError,
                Image.DecompressionBombWarning
            ):
                return None, "One or more PNG images are invalid or corrupted."

    return files, None


# ==========================================
# STUDENT DASHBOARD
# ==========================================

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
        resolved_complaints=resolved_complaints,
        logout_form=LogoutForm()
    )


# ==========================================
# COMPLAINT DETAILS AND TRACKING
# ==========================================

@student.route("/complaint/<int:complaint_id>")
@login_required
def complaint_details(complaint_id):

    if current_user.role != "student":
        return "Access Denied", 403

    complaint = Complaint.query.filter_by(
        complaint_id=complaint_id,
        student_id=current_user.user_id
    ).first_or_404()

    department = None
    assigned_staff = None

    if complaint.department_id:
        department = db.session.get(
            Department,
            complaint.department_id
        )

    if complaint.assigned_to:
        assigned_staff = db.session.get(
            User,
            complaint.assigned_to
        )

    history = (
        ComplaintHistory.query
        .filter_by(complaint_id=complaint.complaint_id)
        .order_by(ComplaintHistory.changed_at.asc())
        .all()
    )

    history_users = {}

    user_ids = {
        entry.changed_by
        for entry in history
        if entry.changed_by is not None
    }

    if user_ids:
        users = User.query.filter(
            User.user_id.in_(user_ids)
        ).all()

        history_users = {
            user.user_id: user
            for user in users
        }

    attachments = ComplaintAttachment.query.filter_by(
        complaint_id=complaint.complaint_id
    ).all()

    # Calculate withdrawal eligibility
    can_withdraw = False
    remaining_seconds = 0

    if (
        complaint.status in ("submitted", "assigned", "in_progress")
        and complaint.created_at
    ):
        deadline = complaint.created_at + timedelta(hours=1)
        remaining_seconds = max(
            0,
            int((deadline - datetime.now()).total_seconds())
        )

        can_withdraw = remaining_seconds > 0

    return render_template(
        "student/complaint_details.html",
        complaint=complaint,
        department=department,
        assigned_staff=assigned_staff,
        history=history,
        history_users=history_users,
        attachments=attachments,
        can_withdraw=can_withdraw,
        remaining_seconds=remaining_seconds,
        withdraw_form=FlaskForm()
    )


# ==========================================
# STUDENT APPLICATION DOWNLOAD
# ==========================================

@student.route("/attachment/<int:attachment_id>/download")
@login_required
def download_attachment(attachment_id):

    if current_user.role != "student":
        return "Access Denied", 403

    attachment = ComplaintAttachment.query.filter_by(
        attachment_id=attachment_id
    ).first_or_404()

    complaint = attachment.complaint

    # A student can download only their own complaint application.
    if complaint.student_id != current_user.user_id:
        return "Access Denied", 403

    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        attachment.stored_filename,
        as_attachment=True,
        download_name=attachment.original_filename
    )


# ==========================================
# WITHDRAW COMPLAINT
# ==========================================

@student.route(
    "/complaint/<int:complaint_id>/withdraw",
    methods=["POST"]
)
@login_required
def withdraw_complaint(complaint_id):

    if current_user.role != "student":
        return "Access Denied", 403

    complaint = Complaint.query.filter_by(
        complaint_id=complaint_id,
        student_id=current_user.user_id
    ).first_or_404()

    if complaint.status not in ("submitted", "assigned", "in_progress"):
        flash(
            "This complaint cannot be withdrawn in its current status.",
            "danger"
        )
        return redirect(
            url_for("student.complaint_details", complaint_id=complaint_id)
        )

    if not complaint.created_at:
        flash(
            "Unable to verify the complaint submission time.",
            "danger"
        )
        return redirect(
            url_for("student.complaint_details", complaint_id=complaint_id)
        )

    deadline = complaint.created_at + timedelta(hours=1)

    if datetime.now() > deadline:
        flash(
            "The one-hour withdrawal period has expired.",
            "danger"
        )
        return redirect(
            url_for("student.complaint_details", complaint_id=complaint_id)
        )

    old_status = complaint.status

    try:
        complaint.status = "withdrawn"

        history = ComplaintHistory(
            complaint_id=complaint.complaint_id,
            changed_by=current_user.user_id,
            old_status=old_status,
            new_status="withdrawn",
            remarks="Complaint withdrawn by the student within the allowed time."
        )

        db.session.add(history)
        db.session.commit()

        flash(
            "Your complaint has been withdrawn successfully.",
            "success"
        )

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "Complaint withdrawal failed."
        )

        flash(
            "Unable to withdraw complaint. Please try again.",
            "danger"
        )

    return redirect(
        url_for("student.complaint_details", complaint_id=complaint_id)
    )


# ==========================================
# SUBMIT COMPLAINT
# ==========================================

@student.route("/complaint/new", methods=["GET", "POST"])
@login_required
def submit_complaint():

    if current_user.role != "student":
        return "Access Denied", 403

    form = ComplaintForm()

    if form.validate_on_submit():

        uploaded_files, validation_error = validate_application_files(
            form.application_files.data or []
        )

        if validation_error:
            flash(validation_error, "danger")

        else:

            saved_paths = []

            try:

                new_complaint = Complaint(
                    student_id=current_user.user_id,
                    title=form.title.data.strip(),
                    category=form.category.data,
                    priority=form.priority.data,
                    description=None,
                    status="submitted"
                )

                db.session.add(new_complaint)
                db.session.flush()

                upload_folder = current_app.config["UPLOAD_FOLDER"]
                os.makedirs(upload_folder, exist_ok=True)

                for file in uploaded_files:

                    original_name = secure_filename(file.filename)
                    extension = os.path.splitext(original_name)[1].lower()

                    stored_filename = f"{uuid.uuid4().hex}{extension}"

                    file_path = os.path.join(
                        upload_folder,
                        stored_filename
                    )

                    file.save(file_path)
                    saved_paths.append(file_path)

                    attachment = ComplaintAttachment(
                        complaint_id=new_complaint.complaint_id,
                        original_filename=original_name,
                        stored_filename=stored_filename,
                        file_type=extension.lstrip(".")
                    )

                    db.session.add(attachment)

                history = ComplaintHistory(
                    complaint_id=new_complaint.complaint_id,
                    changed_by=current_user.user_id,
                    old_status=None,
                    new_status="submitted",
                    remarks="Complaint submitted with formal application."
                )

                db.session.add(history)
                db.session.commit()

                flash(
                    "Complaint and formal application submitted successfully!",
                    "success"
                )

                return redirect(url_for("student.dashboard"))

            except Exception:

                db.session.rollback()

                for path in saved_paths:
                    try:
                        if os.path.exists(path):
                            os.remove(path)
                    except OSError:
                        current_app.logger.exception(
                            "Unable to remove uploaded file after failed submission."
                        )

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
