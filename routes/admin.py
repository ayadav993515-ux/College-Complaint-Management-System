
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
from wtforms import (
    BooleanField,
    SubmitField,
    StringField,
    PasswordField,
    SelectField
)
from wtforms.validators import DataRequired, Email, Length
from werkzeug.security import generate_password_hash
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import (
    User,
    Complaint,
    ComplaintAttachment,
    Department,
    ComplaintHistory
)
from routes.auth import LogoutForm


admin = Blueprint("admin", __name__, url_prefix="/admin")


# ==========================================
# FORMS
# ==========================================

# Form for physical copy requirement
class PhysicalCopyForm(FlaskForm):

    physical_copy_required = BooleanField(
        "Physical Copy Required"
    )

    submit = SubmitField("Save")


# Form for creating staff accounts
class CreateStaffForm(FlaskForm):

    name = StringField(
        "Staff Name",
        validators=[DataRequired(), Length(max=100)]
    )

    email = StringField(
        "Email Address",
        validators=[DataRequired(), Email(), Length(max=100)]
    )

    password = PasswordField(
        "Initial Password",
        validators=[DataRequired(), Length(min=8)]
    )

    department_id = SelectField(
        "Department",
        coerce=int,
        validators=[DataRequired()]
    )

    submit = SubmitField("Create Staff Account")


# Form for assigning complaints
class AssignmentForm(FlaskForm):

    department_id = SelectField(
        "Department",
        coerce=int,
        validators=[DataRequired()]
    )

    assigned_to = SelectField(
        "Assign Staff",
        coerce=int,
        validators=[DataRequired()]
    )

    submit = SubmitField("Assign Complaint")


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@admin.route("/dashboard")
@login_required
def dashboard():

    if current_user.role != "admin":
        return "Access Denied", 403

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

    recent_complaints = (
        Complaint.query
        .order_by(Complaint.created_at.desc())
        .limit(10)
        .all()
    )

    departments = Department.query.order_by(
        Department.department_name
    ).all()

    staff_members = User.query.filter_by(
        role="staff"
    ).order_by(User.name).all()

    physical_copy_forms = {}
    assignment_forms = {}

    for complaint in recent_complaints:

        # Physical copy form
        physical_copy_forms[complaint.complaint_id] = (
            PhysicalCopyForm(
                prefix=f"physical-{complaint.complaint_id}"
            )
        )

        # Assignment form
        form = AssignmentForm(
            prefix=f"assign-{complaint.complaint_id}"
        )

        form.department_id.choices = [
            (0, "Select Department")
        ] + [
            (department.department_id, department.department_name)
            for department in departments
        ]

        form.assigned_to.choices = [
            (0, "Select Staff")
        ] + [
            (staff.user_id, staff.name)
            for staff in staff_members
        ]

        form.department_id.data = (
            complaint.department_id or 0
        )

        form.assigned_to.data = (
            complaint.assigned_to or 0
        )

        assignment_forms[complaint.complaint_id] = form

    return render_template(
        "admin/dashboard.html",
        total_complaints=total_complaints,
        total_students=total_students,
        total_staff=total_staff,
        pending_complaints=pending_complaints,
        in_progress_complaints=in_progress_complaints,
        resolved_complaints=resolved_complaints,
        recent_complaints=recent_complaints,
        physical_copy_forms=physical_copy_forms,
        assignment_forms=assignment_forms,
        logout_form=LogoutForm()
    )


# ==========================================
# DOWNLOAD COMPLAINT APPLICATION
# ==========================================

@admin.route("/attachment/<int:attachment_id>/download")
@login_required
def download_attachment(attachment_id):

    attachment = ComplaintAttachment.query.filter_by(
        attachment_id=attachment_id
    ).first_or_404()

    complaint = attachment.complaint

    # Admin can download every application
    if current_user.role == "admin":
        pass

    # Staff can download only assigned complaints
    elif (
        current_user.role == "staff"
        and complaint.assigned_to == current_user.user_id
    ):
        pass

    else:
        return "Access Denied", 403

    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        attachment.stored_filename,
        as_attachment=True,
        download_name=attachment.original_filename
    )


# ==========================================
# UPDATE PHYSICAL COPY REQUIREMENT
# ==========================================

@admin.route(
    "/complaint/<int:complaint_id>/physical-copy",
    methods=["POST"]
)
@login_required
def update_physical_copy(complaint_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    complaint = db.session.get(Complaint, complaint_id)

    if complaint is None:
        return "Complaint Not Found", 404

    form = PhysicalCopyForm(
        prefix=f"physical-{complaint_id}"
    )

    if form.validate_on_submit():

        complaint.physical_copy_required = (
            form.physical_copy_required.data
        )

        try:
            db.session.commit()

            flash(
                "Physical copy requirement updated successfully.",
                "success"
            )

        except Exception:
            db.session.rollback()

            flash(
                "Unable to update physical copy requirement.",
                "danger"
            )

    else:

        flash(
            "Unable to update physical copy requirement.",
            "danger"
        )

    return redirect(url_for("admin.dashboard"))


# ==========================================
# CREATE STAFF ACCOUNT
# ==========================================

@admin.route("/staff/create", methods=["GET", "POST"])
@login_required
def create_staff():

    if current_user.role != "admin":
        return "Access Denied", 403

    form = CreateStaffForm()

    departments = Department.query.order_by(
        Department.department_name
    ).all()

    form.department_id.choices = [
        (department.department_id, department.department_name)
        for department in departments
    ]

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            flash(
                "An account with this email already exists.",
                "danger"
            )

        else:

            staff = User(
                name=form.name.data.strip(),
                email=email,
                password=generate_password_hash(form.password.data),
                role="staff",
                department_id=form.department_id.data
            )

            try:
                db.session.add(staff)
                db.session.commit()

                flash(
                    "Staff account created successfully!",
                    "success"
                )

                return redirect(url_for("admin.create_staff"))

            except IntegrityError:
                db.session.rollback()

                flash(
                    "This email is already registered.",
                    "danger"
                )

            except Exception:
                db.session.rollback()

                flash(
                    "Unable to create staff account.",
                    "danger"
                )

    return render_template(
        "admin/create_staff.html",
        form=form,
        logout_form=LogoutForm()
    )


# ==========================================
# ASSIGN COMPLAINT TO DEPARTMENT AND STAFF
# ==========================================

@admin.route(
    "/complaint/<int:complaint_id>/assign",
    methods=["POST"]
)
@login_required
def assign_complaint(complaint_id):

    if current_user.role != "admin":
        return "Access Denied", 403

    complaint = db.session.get(Complaint, complaint_id)

    if complaint is None:
        return "Complaint Not Found", 404

    form = AssignmentForm(
        prefix=f"assign-{complaint_id}"
    )

    departments = Department.query.order_by(
        Department.department_name
    ).all()

    staff_members = User.query.filter_by(
        role="staff"
    ).all()

    # Populate choices before validation
    form.department_id.choices = [
        (0, "Select Department")
    ] + [
        (department.department_id, department.department_name)
        for department in departments
    ]

    form.assigned_to.choices = [
        (0, "Select Staff")
    ] + [
        (staff.user_id, staff.name)
        for staff in staff_members
    ]

    if form.validate_on_submit():

        department_id = form.department_id.data
        staff_id = form.assigned_to.data

        # Verify staff belongs to selected department
        staff = User.query.filter_by(
            user_id=staff_id,
            role="staff",
            department_id=department_id
        ).first()

        if not staff:

            flash(
                "Selected staff member does not belong to this department.",
                "danger"
            )

            return redirect(url_for("admin.dashboard"))

        old_status = complaint.status

        complaint.department_id = department_id
        complaint.assigned_to = staff_id
        complaint.status = "assigned"

        history = ComplaintHistory(
            complaint_id=complaint.complaint_id,
            changed_by=current_user.user_id,
            old_status=old_status,
            new_status="assigned",
            remarks=f"Assigned to {staff.name}."
        )

        try:
            db.session.add(history)
            db.session.commit()

            flash(
                "Complaint assigned successfully!",
                "success"
            )

        except Exception:
            db.session.rollback()

            flash(
                "Unable to assign complaint.",
                "danger"
            )

    else:

        flash(
            "Invalid assignment details.",
            "danger"
        )

    return redirect(url_for("admin.dashboard"))
