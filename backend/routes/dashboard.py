from flask import Blueprint, jsonify
from storage import get_all_cases
from collections import Counter
from datetime import datetime, timedelta
import statistics

dashboard_bp = Blueprint("dashboard", __name__)


# -----------------------------
# SAFE DATE PARSER
# -----------------------------
def safe_date(date_string):
    try:
        if date_string:
            return datetime.fromisoformat(date_string)
    except Exception:
        pass
    return None


@dashboard_bp.route("/dashboard", methods=["GET"])
def dashboard():

    case_history = get_all_cases()

    if not case_history:
        return jsonify({
            "message": "No cases available",
            "total_cases": 0,
            "saved_reports": 0,
            "pending_cases": 0,
            "overdue_cases": 0,
            "prediction_accuracy": 0,
            "win_rate": 0,
            "avg_resolution_days": 0,
            "recent_activity": 0,
            "case_types": {},
            "top_categories": [],
            "last_analysis": None
        }), 200

    total_cases = len(case_history)

    # -----------------------------
    # Saved Reports Count
    # -----------------------------
    saved_reports_count = len([
        c for c in case_history if c.get("saved") is True
    ])

    # -----------------------------
    # Case Categories
    # -----------------------------
    case_types = Counter(
        case.get("category", "Unknown") for case in case_history
    )

    # -----------------------------
    # Prediction Accuracy
    # -----------------------------
    ai_predictions = [
        case for case in case_history
        if case.get("ai_prediction") is not None
        and case.get("actual_outcome") is not None
    ]

    prediction_accuracy = (
        len([
            p for p in ai_predictions
            if p["ai_prediction"] == p["actual_outcome"]
        ]) / len(ai_predictions) * 100
        if ai_predictions else 0
    )

    # -----------------------------
    # Win Rate
    # -----------------------------
    closed_cases = [
        case for case in case_history
        if case.get("status") == "closed"
    ]

    win_rate = (
        len([
            c for c in closed_cases
            if c.get("outcome") == "win"
        ]) / len(closed_cases) * 100
        if closed_cases else 0
    )

    # -----------------------------
    # Pending & Overdue
    # -----------------------------
    now = datetime.now()
    pending_cases = 0
    overdue_cases = 0
    resolution_times = []

    for case in case_history:

        start_date = safe_date(case.get("start_date")) or now
        due_date = safe_date(case.get("due_date")) or now

        if case.get("status") == "pending":
            pending_cases += 1
            if due_date and due_date < now:
                overdue_cases += 1

        if case.get("status") == "closed":
            end_date = safe_date(case.get("end_date"))
            if end_date:
                resolution_times.append((end_date - start_date).days)

    avg_resolution_days = (
        statistics.mean(resolution_times)
        if resolution_times else 0
    )

    # -----------------------------
    # Recent Activity (Last 7 Days)
    # -----------------------------
    recent_cases = [
        case for case in case_history
        if safe_date(case.get("date"))
        and safe_date(case.get("date")) > now - timedelta(days=7)
    ]

    # -----------------------------
    # Last Analysis (Most Recent Date)
    # -----------------------------
    valid_dates = [
        safe_date(c.get("date"))
        for c in case_history
        if safe_date(c.get("date"))
    ]

    last_analysis = (
        max(valid_dates).isoformat()
        if valid_dates else None
    )

    # -----------------------------
    # Final Response
    # -----------------------------
    return jsonify({
        "total_cases": total_cases,
        "saved_reports": saved_reports_count,
        "last_analysis": last_analysis,
        "case_types": dict(case_types.most_common(5)),
        "prediction_accuracy": round(prediction_accuracy, 2),
        "win_rate": round(win_rate, 2),
        "pending_cases": pending_cases,
        "overdue_cases": overdue_cases,
        "avg_resolution_days": round(avg_resolution_days, 1),
        "recent_activity": len(recent_cases),
        "top_categories": [
            {"type": k, "count": v}
            for k, v in case_types.most_common(3)
        ]
    })