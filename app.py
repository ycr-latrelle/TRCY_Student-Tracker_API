import os
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from config.firebase_config import init_firebase
from extensions import cache, limiter
from routes.auth_routes import auth_bp
from routes.schedule_routes import schedule_bp
from routes.task_routes import task_bp
from routes.profile_routes import profile_bp

load_dotenv()
init_firebase()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")
app.config["CACHE_TYPE"] = "SimpleCache"
app.config["CACHE_DEFAULT_TIMEOUT"] = 300

cache.init_app(app)
limiter.init_app(app)

# Production-ready CORS - allow your Flutter web app domain
render_url = os.getenv("RENDER_EXTERNAL_URL", "")
allowed_origins = ["*"] if os.getenv("FLASK_ENV") != "production" else [
    "https://your-app-name.onrender.com",  # Replace with your Render URL
    "http://localhost:62987",  # Flutter web dev
    "http://localhost:5000",   # Flutter web dev fallback
]


# Fixed CORS configuration
CORS(app, resources={r"/api/*": {"origins": "*"}})  # type: ignore[arg-type]

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(schedule_bp)
app.register_blueprint(task_bp)
app.register_blueprint(profile_bp)

@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "TRCY API is running ✅"}), 200

@app.errorhandler(404)
def not_found(e):
    return jsonify({"success": False, "message": "Endpoint not found."}), 404

@app.errorhandler(429)
def rate_limit_exceeded(e):
    return jsonify({
        "success": False,
        "message": "Too many requests. Please slow down."
    }), 429

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_ENV") == "development"
    app.run(host="0.0.0.0", port=port, debug=debug)