from extensions import db


class ComplaintHistory(db.Model):
    __tablename__ = "complaint_history"

    history_id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    complaint_id = db.Column(
        db.Integer,
        db.ForeignKey("complaints.complaint_id"),
        nullable=False
    )

    changed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=True
    )

    old_status = db.Column(db.String(30), nullable=True)

    new_status = db.Column(db.String(30), nullable=False)

    remarks = db.Column(db.Text, nullable=True)

    changed_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )