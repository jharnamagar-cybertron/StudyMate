"""
app.py
The starting point of StudyMate: creates the Flask app and its routes.
"""
from flask import Flask, redirect, render_template, session, url_for
from config import Config
from routes.auth import auth_bp
from utils.auth_helpers import admin_required, login_required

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

# Add the authentication routes (/register, /login, /logout)
app.register_blueprint(auth_bp)


@app.route("/")
def home():
    """Show the home page."""
    return render_template("index.html")


@app.route("/dashboard")
@login_required
def dashboard():
    """Student dashboard (placeholder; the real one is built in Phase 5)."""
    # Admins have their own dashboard, so send them there instead
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))
    return render_template("dashboard.html")


@app.route("/admin")
@admin_required
def admin_dashboard():
    """Admin dashboard (placeholder; the real one is built in Phase 7)."""
    return render_template("admin/dashboard.html")