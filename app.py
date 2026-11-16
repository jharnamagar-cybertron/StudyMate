"""
app.py
The starting point of StudyMate: creates the Flask app and its routes.
"""
from flask import Flask, render_template
from config import Config

# Create the Flask application
app = Flask(__name__)

# Load all settings from config.py
app.config.from_object(Config)

# Stop immediately with a clear message if the secret key is missing
if not app.config["SECRET_KEY"]:
    raise RuntimeError("FLASK_SECRET_KEY is missing. Check your .env file.")


@app.route("/")
def home():
    """Show the home page."""
    return render_template("index.html")
