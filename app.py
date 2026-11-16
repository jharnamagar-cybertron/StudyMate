"""
app.py
The starting point of StudyMate: creates the Flask app and its routes.
"""
from flask import Flask, render_template
from config import Config
from routes.auth import auth_bp
from routes.student import student_bp
from utils.auth_helpers import admin_required

# Create the Flask application
app = Flask(__name__)

# Load all settings from config.py
app.config.from_object(Config)

# Stop immediately with a clear message if the secret key is missing
if not app.config["SECRET_KEY"]:
    raise RuntimeError("FLASK_SECRET_KEY is missing. Check your .env file.")

# Session cookie safety:
# HttpOnly -> JavaScript cannot read the cookie
# SameSite=Lax -> the browser won't send it with form posts from other websites
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Add the route groups (Blueprints)
app.register_blueprint(auth_bp)      # /register, /login, /logout
app.register_blueprint(student_bp)   # /dashboard, /subjects, /bookmarks


@app.route("/")
def home():
    """Show the home page."""
    return render_template("index.html")


@app.route("/admin")
@admin_required
def admin_dashboard():
    """Admin dashboard (placeholder; the real one is built in Phase 7)."""
    return render_template("admin/dashboard.html")