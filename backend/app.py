from flask import Flask, send_from_directory
from flask_cors import CORS
from routes.analyze import analyze_bp
from routes.dashboard import dashboard_bp
from routes.upload import upload_bp   # ✅ ADD THIS
import os

app = Flask(__name__)
CORS(app)

# Register API blueprints
app.register_blueprint(analyze_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(upload_bp)   # ✅ REGISTER THIS

# ===== Serve Frontend =====

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), 'frontend')

@app.route('/')
def serve_index():
    return send_from_directory(FRONTEND_DIR, 'analyzer.html')

@app.route('/<path:path>')
def serve_file(path):
    return send_from_directory(FRONTEND_DIR, path)

# ===========================

if __name__ == "__main__":
    app.run(debug=True)