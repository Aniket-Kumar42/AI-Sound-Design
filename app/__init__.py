"""HearMe Flask application factory."""

from __future__ import annotations

from typing import Any

from flask import Flask, jsonify, request
from flask_cors import CORS

from app.config import BASE_DIR, Config
from app.routes import audio_bp, main_bp
from app.services import ElevenLabsService


def create_app(config_override: dict[str, Any] | None = None) -> Flask:
    """Create and configure the HearMe Flask application."""
    cfg = Config.from_env()

    flask_app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "templates"),
        static_folder=str(BASE_DIR / "static"),
    )

    flask_app.config.update(
        SECRET_KEY=cfg.SECRET_KEY,
        DEBUG=cfg.DEBUG,
        HOST=cfg.HOST,
        PORT=cfg.PORT,
        ELEVENLABS_API_KEY=cfg.ELEVENLABS_API_KEY,
        ELEVENLABS_BASE_URL=cfg.ELEVENLABS_BASE_URL,
        OUTPUT_DIR=cfg.OUTPUT_DIR,
        IMAGES_DIR=cfg.IMAGES_DIR,
        REQUEST_TIMEOUT=cfg.REQUEST_TIMEOUT,
        CORS_ORIGINS=cfg.CORS_ORIGINS,
    )

    if config_override:
        flask_app.config.update(config_override)

    flask_app.config["OUTPUT_DIR"].mkdir(parents=True, exist_ok=True)

    CORS(
        flask_app,
        resources={r"/api/*": {"origins": flask_app.config["CORS_ORIGINS"]}},
    )

    flask_app.extensions["elevenlabs"] = ElevenLabsService(
        api_key=flask_app.config["ELEVENLABS_API_KEY"],
        base_url=flask_app.config["ELEVENLABS_BASE_URL"],
        output_dir=flask_app.config["OUTPUT_DIR"],
        timeout=flask_app.config["REQUEST_TIMEOUT"],
    )

    flask_app.register_blueprint(main_bp)
    flask_app.register_blueprint(audio_bp)

    @flask_app.errorhandler(404)
    def handle_not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Endpoint not found."}), 404
        return error

    @flask_app.errorhandler(405)
    def handle_method_not_allowed(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Method not allowed."}), 405
        return error

    @flask_app.errorhandler(500)
    def handle_server_error(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error."}), 500
        return error

    return flask_app
