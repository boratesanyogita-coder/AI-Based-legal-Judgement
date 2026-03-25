from flask import Blueprint, jsonify
from storage import case_history

history_bp = Blueprint("history", __name__)

@history_bp.route("/case-history", methods=["GET"])
def get_case_history():
    return jsonify(case_history)
