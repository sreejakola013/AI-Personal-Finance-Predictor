
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Initialize Flask application
app = Flask(__name__)

# Enable communication with React frontend
CORS(app, origins=["http://localhost:5173"])

# Application configuration
app.config["SECRET_KEY"] = os.getenv(
    "SECRET_KEY",
    "development-secret-key"
)


# Home route
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Welcome to FinSight AI",
        "status": "Backend is running successfully"
    })


# Health check API
@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "success": True,
        "message": "FinSight AI backend is working",
        "application": "Personal Finance and Expense Prediction System"
    })


# Run Flask server
if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
