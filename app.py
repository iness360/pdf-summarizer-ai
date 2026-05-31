"""
app.py — Serveur Flask principal
Générateur automatique de résumés de documents PDF
"""

import os
import uuid
from flask import Flask, request, jsonify, render_template, send_file
from werkzeug.utils import secure_filename

from utils.pdf_extractor import extract_text_from_pdf, extract_pages_separately
from utils.summarizer import generate_summaries
from utils.pdf_report import generate_pdf_report

app = Flask(__name__)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"pdf"}
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32 MB
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload_pdf():
    if "pdf" not in request.files:
        return jsonify({"error": "Aucun fichier PDF reçu."}), 400

    file = request.files["pdf"]
    if file.filename == "":
        return jsonify({"error": "Nom de fichier vide."}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Seuls les fichiers .pdf sont acceptés."}), 400

    unique_name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
    file.save(file_path)

    try:
        # 1. Extraction texte global (pour affichage et keywords)
        full_text = extract_text_from_pdf(file_path)

        if not full_text or len(full_text.strip()) < 50:
            return jsonify({"error": "Le PDF semble vide ou illisible."}), 422

        # 2. Extraction page par page (pour pipeline hiérarchique)
        pages = extract_pages_separately(file_path)

        # 3. Pipeline de résumé hiérarchique document-entier
        summaries = generate_summaries(full_text, pages=pages)

        word_count = len(full_text.split())
        char_count = len(full_text)

        return jsonify({
            "success": True,
            "extracted_text": full_text[:3000],
            "summaries": summaries,
            "stats": {
                "word_count": word_count,
                "char_count": char_count,
                "total_pages": summaries.get("total_pages", len(pages)),
                "total_points": summaries.get("total_points", 0),
            },
        })

    except Exception as e:
        return jsonify({"error": f"Erreur lors du traitement : {str(e)}"}), 500

    finally:
        if os.path.exists(file_path):
            os.remove(file_path)


@app.route("/download-pdf", methods=["POST"])
def download_pdf():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Données manquantes."}), 400

    summaries = data.get("summaries", {})
    filename = data.get("filename", "document")

    pdf_path = os.path.join(UPLOAD_FOLDER, f"{uuid.uuid4().hex}_rapport.pdf")

    try:
        generate_pdf_report(summaries, pdf_path, filename)
        from io import BytesIO
        with open(pdf_path, "rb") as f:
            pdf_data = f.read()
        return send_file(
            BytesIO(pdf_data),
            as_attachment=True,
            download_name=f"{filename}_resume.pdf",
            mimetype="application/pdf"
        )
    except Exception as e:
        return jsonify({"error": f"Erreur génération PDF : {str(e)}"}), 500
    finally:
        if os.path.exists(pdf_path):
            os.remove(pdf_path)


if __name__ == "__main__":
    print("[Server] Starting Flask server...")
    print("[Server] http://localhost:5000")
    app.run(debug=True, use_reloader=False, host="0.0.0.0", port=5000)
