import os

from dotenv import load_dotenv

# Load .env before importing the files that read it
load_dotenv()

from flask import Flask, jsonify
from flask_cors import CORS
from pymongo.errors import PyMongoError

import db
from ai_routes import ai_bp
from analytics import analytics_bp
from auth import auth_bp
from budgets import budgets_bp
from transactions import transactions_bp


def create_app():
    app = Flask(__name__)
    app.json.sort_keys = False
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # CSV upload limit: 2 MB

    if not app.config["SECRET_KEY"] or len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("Set SECRET_KEY in backend/.env (32 characters or more)")

    # Several allowed origins can be given, separated by commas
    origins = os.getenv("FRONTEND_URL", "http://localhost:5173").split(",")
    CORS(app, origins=[o.strip().rstrip("/") for o in origins])

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(transactions_bp, url_prefix="/api/transactions")
    app.register_blueprint(budgets_bp, url_prefix="/api/budgets")
    app.register_blueprint(analytics_bp, url_prefix="/api/analytics")
    app.register_blueprint(ai_bp, url_prefix="/api/ai")

    @app.get("/")
    def home():
        return jsonify({
            "message": "Welcome to FinSight AI",
            "status": "Backend is running successfully",
        })

    @app.get("/api/health")
    def health():
        connected = db.is_connected()
        return jsonify({
            "success": True,
            "message": "FinSight AI backend is working",
            "database": "connected" if connected else "not connected",
        })

    @app.errorhandler(PyMongoError)
    def database_error(error):
        app.logger.error("Database error: %s", error)
        return jsonify({"error": "Database is not reachable. Check MONGO_URI."}), 503

    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(413)
    def too_large(_):
        return jsonify({"error": "The file is larger than 2 MB"}), 413

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)