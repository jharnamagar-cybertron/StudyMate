"""
routes/ai.py
AI features for study materials. All AI work happens in services/ai_service.py;
these routes only check permissions, call the services, and show the result.
"""
import os

from flask import Blueprint, current_app, flash, redirect, url_for

from db import run_change
from routes.materials import can_delete, get_viewable_material_or_404
from services.ai_service import AIServiceError, summarise
from services.pdf_service import PdfTextError, extract_text
from utils.auth_helpers import login_required

ai_bp = Blueprint("ai", __name__, url_prefix="/ai")


def get_material_text(material):
    """Read the text of a material's PDF (raises PdfTextError if it can't)."""
    file_path = os.path.join(current_app.config["UPLOAD_FOLDER"], material["stored_filename"])
    return extract_text(file_path)


@ai_bp.route("/materials/<int:material_id>/summary", methods=["POST"])
@login_required
def generate_summary(material_id):
    """Create (or recreate) the AI summary of a material and save it."""
    material = get_viewable_material_or_404(material_id)
    detail_page = url_for("materials.detail", material_id=material_id) + "#summary"

    # Anyone who can see the material may create the first summary.
    # Replacing an existing summary is only for the uploader or an admin.
    if material["summary"] and not can_delete(material):
        flash("This material already has a summary.", "info")
        return redirect(detail_page)

    try:
        text = get_material_text(material)
        summary = summarise(text)
    except (PdfTextError, AIServiceError) as error:
        flash(str(error), "danger")
        return redirect(detail_page)

    run_change("UPDATE materials SET summary = %s WHERE id = %s", (summary, material_id))
    flash("AI summary created.", "success")
    return redirect(detail_page)