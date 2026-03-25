from flask import Blueprint, request, jsonify
from PyPDF2 import PdfReader
from docx import Document
from PIL import Image
import pytesseract
import io

# Set Tesseract path (Windows only)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

upload_bp = Blueprint("upload", __name__)

@upload_bp.route("/upload", methods=["POST"])
def upload():

    if "file" not in request.files:
        return jsonify({"error": "No file part"}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    filename = file.filename.lower()
    extracted_text = ""

    try:

        # Reset file pointer to start (important for some file types)
        file.stream.seek(0)

        # ✅ PDF
        if filename.endswith(".pdf"):
            reader = PdfReader(file)
            for page in reader.pages:
                extracted_text += page.extract_text() or ""

        # ✅ DOCX
        elif filename.endswith(".docx"):
            doc = Document(file)
            for para in doc.paragraphs:
                extracted_text += para.text + "\n"

        # ✅ TXT
        elif filename.endswith(".txt"):
            extracted_text = file.read().decode("utf-8", errors="ignore")

        # ✅ Images (OCR)
        elif filename.endswith((".png", ".jpg", ".jpeg")):
            image_bytes = file.read()
            image = Image.open(io.BytesIO(image_bytes))
            extracted_text = pytesseract.image_to_string(image)

        else:
            return jsonify({"error": "Unsupported file type"}), 400

        if not extracted_text.strip():
            return jsonify({"error": "File is empty or unreadable"}), 400

        return jsonify({
            "text": extracted_text,
            "file_name": file.filename
        })

    except Exception as e:
        print("UPLOAD ERROR:", e)
        return jsonify({"error": "File processing failed"}), 500