from flask import Flask
from config import Config
from extensions import db
import models

app = Flask(__name__)
app.config.from_object(Config)

# Initialize database with Flask
db.init_app(app)


@app.route("/")
def home():
    return """
    <h1>Welcome to CCMS</h1>
    <h2>College Complaint Management System</h2>
    <p>Your campus, your voice, our responsibility.</p>
    <p>Database integration is in progress.</p>
    """


@app.route("/db-test")
def db_test():
    try:
        from sqlalchemy import text

        with db.engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return "SUCCESS: Flask is connected to MySQL!"

    except Exception as e:
        return f"Database connection failed: {e}", 500


if __name__ == "__main__":
    app.run(debug=True)