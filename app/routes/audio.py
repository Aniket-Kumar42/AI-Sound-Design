"""Audio generation and output listing API routes."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_file, url_for

from app.services import ElevenLabsError, ElevenLabsService

audio_bp = Blueprint("audio", __name__)


def _get_service() -> ElevenLabsService:
    return current_app.extensions["elevenlabs"]


def _extract_payload() -> dict:
    if request.is_json:
        return request.get_json(silent=True) or {}
    if request.form:
        return request.form.to_dict()
    return {}


def _parse_float(
    data: dict,
    key: str,
    default: float,
    minimum: float,
    maximum: float,
) -> float:
    raw = data.get(key, default)
    try:
        value = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"'{key}' must be a valid number.") from exc
    if value < minimum or value > maximum:
        raise ValueError(f"'{key}' must be between {minimum} and {maximum}.")
    return value


@audio_bp.post("/api/sound-effects")
def generate_sound_effect():
    """Generate a sound effect MP3, save it to outputs/, and return its URL."""
    data = _extract_payload()
    prompt = str(data.get("prompt", "")).strip()
    if not prompt:
        return jsonify({"error": "Please provide a prompt."}), 400

    try:
        output_path = _get_service().generate_sound_effect(prompt)
    except ElevenLabsError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    return (
        jsonify(
            {
                "filename": output_path.name,
                "audio_url": url_for("main.serve_output", filename=output_path.name),
            }
        ),
        201,
    )


@audio_bp.post("/generate")
def legacy_generate_sound():
    """Backward-compatible endpoint returning the generated MP3 stream directly."""
    data = _extract_payload()
    prompt = str(data.get("prompt", "")).strip()
    if not prompt:
        return jsonify({"error": "Please provide a prompt."}), 400

    try:
        output_path = _get_service().generate_sound_effect(prompt)
    except ElevenLabsError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    return send_file(
        output_path,
        mimetype="audio/mpeg",
        as_attachment=False,
        download_name=output_path.name,
    )


@audio_bp.post("/api/text-to-voice")
def generate_text_to_voice():
    """Generate a voice preview MP3 via backend proxy, save to outputs/, return URL."""
    data = _extract_payload()
    text = str(data.get("text", "")).strip()
    if not text:
        return jsonify({"error": "Please provide text for voice generation."}), 400

    voice_description = str(data.get("voice_description", "")).strip() or text

    try:
        guidance_scale = _parse_float(data, "guidance_scale", 5.0, 0.0, 100.0)
        loudness = _parse_float(data, "loudness", 0.5, -1.0, 1.0)
        quality = _parse_float(data, "quality", 0.9, -1.0, 1.0)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    try:
        output_path = _get_service().generate_voice_preview(
            text=text,
            voice_description=voice_description,
            guidance_scale=guidance_scale,
            loudness=loudness,
            quality=quality,
        )
    except ElevenLabsError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    return (
        jsonify(
            {
                "filename": output_path.name,
                "audio_url": url_for("main.serve_output", filename=output_path.name),
            }
        ),
        201,
    )


@audio_bp.get("/api/outputs")
def list_outputs():
    """List generated MP3 files stored in the outputs directory, newest first."""
    output_dir: Path = current_app.config["OUTPUT_DIR"]
    if not output_dir.exists():
        return jsonify({"outputs": []}), 200

    files = sorted(
        (p for p in output_dir.iterdir() if p.is_file() and p.suffix.lower() == ".mp3"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    items = [
        {
            "filename": path.name,
            "audio_url": url_for("main.serve_output", filename=path.name),
            "size_bytes": path.stat().st_size,
            "created_at": datetime.fromtimestamp(
                path.stat().st_mtime, tz=timezone.utc
            ).isoformat(),
        }
        for path in files
    ]
    return jsonify({"outputs": items}), 200
