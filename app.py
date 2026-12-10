
from flask import Flask, render_template
from flask_login import LoginManager, login_required

from config import Config
from extensions import db
import models

from routes.auth import auth, LogoutForm
from routes.student import student
from routes.admin import admin
from routes.staff import staff


app = Flask(__name__)
app.config.from_object(Config)


# Initialize database
db.init_app(app)


# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "auth.login"


# Register Blueprints
app.register_blueprint(auth)
app.register_blueprint(student)
app.register_blueprint(admin)
app.register_blueprint(staff)


# Load logged-in user
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(models.User, int(user_id))


# Protected home route
@app.route("/")
@login_required
def home():
    return render_template(
        "home.html",
        logout_form=LogoutForm()
    )


# Database connection test route
@app.route("/db-test")
def db_test():

    try:
        from sqlalchemy import text

        with db.engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return "SUCCESS: Flask is connected to MySQL!"

    except Exception:
        app.logger.exception("Database connection test failed")
        return "Database connection failed.", 500


if __name__ == "__main__":
    app.run(debug=True)
