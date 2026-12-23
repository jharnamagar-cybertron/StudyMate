"""
app.py
The starting point of StudyMate: creates the Flask app, its routes,
security settings and error pages.
"""
from urllib.parse import urlparse

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect

from config import Config
from routes.admin import admin_bp
from routes.ai import ai_bp
from routes.auth import auth_bp
from routes.materials import materials_bp
from routes.quizzes import quizzes_bp
from routes.student import student_bp
from services.formatting import format_ai_text
from utils.quiz_code import quiz_code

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

# CSRF protection: every POST form must include the secret token from csrf_token().
# Tokens stay valid for the whole login session (no 1-hour expiry), so a student
# can spend as long as they need on a quiz page.
app.config["WTF_CSRF_TIME_LIMIT"] = None
csrf = CSRFProtect(app)

# Add the route groups (Blueprints)
app.register_blueprint(auth_bp)      # /register, /login, /logout
app.register_blueprint(student_bp)   # /dashboard, /subjects, /bookmarks
app.register_blueprint(materials_bp) # /materials/...
app.register_blueprint(admin_bp)     # /admin/...
app.register_blueprint(ai_bp)        # /ai/...
app.register_blueprint(quizzes_bp)   # /quizzes/...

# Lets templates write {{ quiz.id | quiz_code }} to show a code such as QZ-DUCV
app.add_template_filter(quiz_code, "quiz_code")

# Phase 11: lets templates write {{ material.summary | ai_format }} to show AI text
# (Markdown + maths) as SAFE HTML. See services/formatting.py.
app.add_template_filter(format_ai_text, "ai_format")


# ------------------------------------------------------------------
# Security headers, added to every response
# ------------------------------------------------------------------
@app.after_request
def add_security_headers(response):
    # Don't let other websites show StudyMate inside a frame (prevents "clickjacking")
    response.headers["X-Frame-Options"] = "DENY"
    # Browsers must trust our Content-Type instead of guessing (prevents MIME sniffing)
    response.headers["X-Content-Type-Options"] = "nosniff"
    # Only send the full page address to our own site, never to other websites
    response.headers["Referrer-Policy"] = "same-origin"
    return response


# ------------------------------------------------------------------
# Error pages
# ------------------------------------------------------------------
@app.errorhandler(CSRFError)
def csrf_error(error):
    """The form's security token was missing or wrong (e.g. the page was open before logging in again)."""
    flash("Your form expired or was not valid. Please try again.", "warning")
    # Go back to the page the form was on, but only if it is on our own site
    previous_page = request.referrer
    if previous_page and urlparse(previous_page).netloc == request.host:
        return redirect(previous_page)
    return redirect(url_for("home"))


@app.errorhandler(413)
def file_too_large(error):
    """Shown when an upload is bigger than MAX_CONTENT_LENGTH (20 MB)."""
    flash("That file is too large. The maximum size is 20 MB.", "danger")
    return redirect(url_for("materials.upload"))


@app.errorhandler(403)
def forbidden(error):
    return render_template(
        "error.html", code=403, title="Access denied",
        message="You do not have permission to do that.",
    ), 403


@app.errorhandler(404)
def not_found(error):
    return render_template(
        "error.html", code=404, title="Page not found",
        message="The page you are looking for does not exist or is not available to you.",
    ), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return render_template(
        "error.html", code=405, title="Action not allowed",
        message="This page cannot be opened this way. Please use the buttons in StudyMate.",
    ), 405


@app.errorhandler(500)
def server_error(error):
    return render_template(
        "error.html", code=500, title="Something went wrong",
        message="An unexpected error happened on our side. Please try again in a moment.",
    ), 500


@app.route("/")
def home():
    """Show the home page."""
    return render_template("index.html")