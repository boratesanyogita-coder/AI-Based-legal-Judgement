import json
import os
import uuid
from datetime import datetime  # ✅ FIXED

DATA_FILE = "cases.json"


# ---------------------------
# Ensure file exists safely
# ---------------------------
def initialize_storage():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            json.dump([], f)


# ---------------------------
# Safe read function
# ---------------------------
def read_cases():
    initialize_storage()

    try:
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        # Reset corrupted file
        with open(DATA_FILE, "w") as f:
            json.dump([], f)
        return []
    except Exception:
        return []


# ---------------------------
# Safe write function
# ---------------------------
def write_cases(cases):
    with open(DATA_FILE, "w") as f:
        json.dump(cases, f, indent=4)


# ---------------------------
# Save Case (Auto History)
# ---------------------------
def save_case(case_data):
    cases = read_cases()

    case_data["id"] = str(uuid.uuid4())
    case_data["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    case_data["saved"] = False

    cases.append(case_data)
    write_cases(cases)

    return case_data


# ---------------------------
# Get All Cases (History)
# ---------------------------
def get_all_cases():
    return read_cases()


# ---------------------------
# Save Report
# ---------------------------
def save_report(case_id):
    cases = read_cases()
    updated = False

    for case in cases:
        if case.get("id") == case_id:
            case["saved"] = True
            updated = True
            break

    if updated:
        write_cases(cases)
        return {"message": "Report saved successfully"}
    else:
        return {"message": "Case not found"}