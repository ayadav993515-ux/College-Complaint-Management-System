
from flask import Flask

# Create Flask application
app = Flask(__name__)


# Home page
@app.route("/")
def home():
    return """
    <h1>Welcome to CCMS</h1>
    <h2>College Complaint Management System</h2>
    <p>Your campus, your voice, our responsibility.</p>
    <p>Our system is under development.</p>
    """


# Run application
if __name__ == "__main__":
    app.run(debug=True)
