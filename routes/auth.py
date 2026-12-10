
from flask import Blueprint, render_template, redirect, url_for, flash
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
from flask_login import (
    login_user,
    logout_user,
    current_user,
    login_required
)

from extensions import db
from models import User


auth = Blueprint("auth", __name__)


# ==========================================
# STUDENT REGISTRATION FORM
# ==========================================

class RegistrationForm(FlaskForm):

    name = StringField(
        "Full Name",
        validators=[DataRequired(), Length(max=100)]
    )

    email = StringField(
        "Email Address",
        validators=[DataRequired(), Email(), Length(max=100)]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=8)]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match.")
        ]
    )

    submit = SubmitField("Register")


# ==========================================
# LOGIN FORM
# ==========================================

class LoginForm(FlaskForm):

    email = StringField(
        "Email Address",
        validators=[DataRequired(), Email(), Length(max=100)]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired()]
    )

    submit = SubmitField("Login")


# ==========================================
# COMMON ROLE-BASED REDIRECT
# ==========================================

def redirect_by_role(user):

    if user.role == "admin":
        return redirect(url_for("admin.dashboard"))

    elif user.role == "student":
        return redirect(url_for("student.dashboard"))

    elif user.role == "staff":
        return redirect(url_for("staff.dashboard"))

    return redirect(url_for("auth.login"))


# ==========================================
# STUDENT REGISTRATION
# ==========================================

@auth.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect_by_role(current_user)

    form = RegistrationForm()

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

            return render_template(
                "auth/register.html",
                form=form
            )

        new_user = User(
            name=form.name.data.strip(),
            email=email,
            password=generate_password_hash(form.password.data),
            role="student"
        )

        try:

            db.session.add(new_user)
            db.session.commit()

            flash(
                "Registration successful! You can now log in.",
                "success"
            )

            return redirect(url_for("auth.login"))

        except IntegrityError:

            db.session.rollback()

            flash(
                "This email is already registered.",
                "danger"
            )

        except Exception:

            db.session.rollback()

            flash(
                "Registration failed. Please try again.",
                "danger"
            )

    return render_template(
        "auth/register.html",
        form=form
    )


# ==========================================
# LOGIN
# ==========================================

@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect_by_role(current_user)

    form = LoginForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        user = User.query.filter_by(
            email=email
        ).first()

        if user and check_password_hash(
            user.password,
            form.password.data
        ):

            login_user(user)

            flash(
                "Login successful! Welcome to CCMS.",
                "success"
            )

            return redirect_by_role(user)

        flash(
            "Invalid email or password.",
            "danger"
        )

    return render_template(
        "auth/login.html",
        form=form
    )


# ==========================================
# LOGOUT FORM
# ==========================================

class LogoutForm(FlaskForm):

    submit = SubmitField("Logout")


# ==========================================
# LOGOUT
# ==========================================

@auth.route("/logout", methods=["POST"])
@login_required
def logout():

    form = LogoutForm()

    if form.validate_on_submit():

        logout_user()

        flash(
            "You have been logged out successfully.",
            "success"
        )

        return redirect(url_for("auth.login"))

    flash(
        "Invalid logout request. Please try again.",
        "danger"
    )

    return redirect(url_for("home"))
