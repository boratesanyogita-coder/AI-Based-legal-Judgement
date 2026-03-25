from flask import Blueprint, request, jsonify
from storage import saved_reports

reports_bp = Blueprint("reports", __name__)

@reports_bp.route("/save-report", methods=["POST"])
def save_report():
    data = request.json
    saved_reports.append(data)
    return jsonify({"message": "Report saved successfully"})

@reports_bp.route("/saved-reports", methods=["GET"])
def get_saved_reports():
    return jsonify(saved_reports)
