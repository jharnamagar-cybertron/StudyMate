"""
app.py
The starting point of StudyMate: creates the Flask app and its routes.
"""
from flask import Flask, flash, redirect, render_template, url_for
from config import Config
from routes.admin import admin_bp
from routes.ai import ai_bp
from routes.auth import auth_bp
from routes.materials import materials_bp
from routes.quizzes import quizzes_bp
from routes.student import student_bp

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
app.register_blueprint(materials_bp) # /materials/...
app.register_blueprint(admin_bp)     # /admin/...
app.register_blueprint(ai_bp)        # /ai/...
app.register_blueprint(quizzes_bp)   # /quizzes/...


@app.errorhandler(413)
def file_too_large(error):
    """Shown when an upload is bigger than MAX_CONTENT_LENGTH (20 MB)."""
    flash("That file is too large. The maximum size is 20 MB.", "danger")
    return redirect(url_for("materials.upload"))


@app.route("/")
def home():
    """Show the home page."""
    return render_template("index.html")