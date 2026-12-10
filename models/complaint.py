from extensions import db


class Complaint(db.Model):
    __tablename__ = "complaints"

    complaint_id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    student_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.department_id"),
        nullable=True
    )

    assigned_to = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=True
    )

    title = db.Column(db.String(200), nullable=False)

    description = db.Column(db.Text, nullable=True)

    category = db.Column(db.String(100), nullable=False)

    priority = db.Column(
        db.Enum("low", "medium", "high", "urgent"),
        default="medium"
    )

    status = db.Column(
        db.Enum(
            "submitted",
            "assigned",
            "in_progress",
            "resolved",
            "closed",
            "withdrawn"
        ),
        default="submitted"
    )

    physical_copy_required = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )
    attachments = db.relationship(
        "ComplaintAttachment",
        backref="complaint",
        cascade="all, delete-orphan"
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    updated_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp(),
        onupdate=db.func.current_timestamp()
    )