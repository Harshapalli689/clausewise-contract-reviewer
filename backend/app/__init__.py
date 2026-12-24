import os
from flask import Flask, jsonify
from flask_cors import CORS
from .config import Config
from .db import init_db
from .routes import api

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    os.makedirs(app.config["UPLOAD_DIR"], exist_ok=True)
    os.makedirs(os.path.dirname(app.config["DATABASE_PATH"]), exist_ok=True)
    init_db(app.config["DATABASE_PATH"])
    app.register_blueprint(api, url_prefix="/api")

    @app.errorhandler(413)
    def too_large(_):
        return jsonify({"error": "File too large. Maximum upload size is configured in the backend."}), 413

    return app
