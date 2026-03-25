from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
import json
import os
from dotenv import load_dotenv
from openai import OpenAI
from PyPDF2 import PdfReader
from docx import Document
import pytesseract
from PIL import Image

from storage import save_case, get_all_cases, save_report

load_dotenv()

# ============================================
# OPENROUTER CLIENT
# ============================================

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

analyze_bp = Blueprint("analyze", __name__)

# ============================================
# ANALYZE ROUTE
# ============================================

@analyze_bp.route("/analyze", methods=["POST"])
def analyze_text():

    data = request.get_json()

    if not data or "judgment" not in data:
        return jsonify({"error": "No judgment text provided"}), 400

    judgment_text = data.get("judgment", "").strip()

    if not judgment_text:
        return jsonify({"error": "Judgment text is empty"}), 400

    prompt = f"""
You are a professional legal analyst.

Return STRICT valid JSON only:

{{
  "summary": "Short 2-3 line summary",
  "detailed_summary": {{
      "facts": "",
      "legal_issues": "",
      "court_analysis": "",
      "conclusion": ""
  }},
  "sections": [
    {{
      "section": "",
      "explanation": ""
    }}
  ],
  "entities": [
    {{
      "name": "",
      "role": "",
      "impact": ""
    }}
  ],
  "verdict": "",
  "verdict_details": "",
  "category": ""
}}

Judgment:
{judgment_text}
"""

    try:
        response = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Return ONLY valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )

        raw = response.choices[0].message.content.strip()

        # Remove markdown formatting
        if raw.startswith("```"):
            raw = raw.replace("```json", "").replace("```", "").strip()

        try:
            ai_data = json.loads(raw)
        except json.JSONDecodeError:
            print("JSON PARSE ERROR. RAW RESPONSE:")
            print(raw)

            return jsonify({
                "summary": "AI returned invalid JSON.",
                "detailed_summary": {},
                "legal_sections": [],
                "entities": [],
                "verdict": "Parsing failed.",
                "verdict_details": "",
                "category": "Other"
            }), 200

    except Exception as e:
        print("AI ERROR:", e)

        return jsonify({
            "summary": "AI analysis failed.",
            "detailed_summary": {},
            "legal_sections": [],
            "entities": [],
            "verdict": "Error during analysis.",
            "verdict_details": "",
            "category": "Other"
        }), 200

    # ============================================
    # NORMALIZE DATA FOR FRONTEND
    # ============================================

    now = datetime.now()
    detailed = ai_data.get("detailed_summary", {})

    result = {
        "judgment": judgment_text,
        "summary": ai_data.get("summary", ""),
        "detailed_summary": {
            "facts": detailed.get("facts", ""),
            "legal_issues": detailed.get("legal_issues", ""),
            "court_analysis": detailed.get("court_analysis", ""),
            "conclusion": detailed.get("conclusion", "")
        },
        "legal_sections": ai_data.get("sections", []),
        "entities": ai_data.get("entities", []),
        "verdict": ai_data.get("verdict", ""),
        "verdict_details": ai_data.get("verdict_details", ""),
        "category": ai_data.get("category", "Other"),
        "status": "pending",
        "start_date": now.isoformat(),
        "due_date": (now + timedelta(days=30)).isoformat(),
        "end_date": None,
        "date": now.isoformat()
    }

    saved_case = save_case(result)
    return jsonify(saved_case)


# ============================================
# CASE HISTORY
# ============================================

@analyze_bp.route("/history", methods=["GET"])
def history():
    return jsonify(get_all_cases())


# ============================================
# SAVED REPORTS
# ============================================

@analyze_bp.route("/saved-reports", methods=["GET"])
def saved_reports():
    cases = get_all_cases()
    saved = [case for case in cases if case.get("saved") is True]
    return jsonify(saved)


# ============================================
# SAVE REPORT
# ============================================

@analyze_bp.route("/save-report/<case_id>", methods=["POST"])
def save_report_route(case_id):
    return jsonify(save_report(case_id))


# ============================================
# FILE UPLOAD
# ============================================

@analyze_bp.route("/upload", methods=["POST"])
def upload_file():

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    filename = file.filename.lower()
    extracted_text = ""

    try:

        # PDF
        if filename.endswith(".pdf"):
            reader = PdfReader(file)
            for page in reader.pages:
                extracted_text += page.extract_text() or ""

        # DOCX
        elif filename.endswith(".docx"):
            doc = Document(file)
            for para in doc.paragraphs:
                extracted_text += para.text + "\n"

        # TXT
        elif filename.endswith(".txt"):
            extracted_text = file.read().decode("utf-8", errors="ignore")

        # Images (OCR)
        elif filename.endswith((".png", ".jpg", ".jpeg")):
            image = Image.open(file)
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