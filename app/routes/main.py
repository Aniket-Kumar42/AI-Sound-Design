"""Main UI, static media, and health routes."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, current_app, render_template, send_from_directory

main_bp = Blueprint("main", __name__)

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif"}


@main_bp.get("/")
def home():
    """Render the main chat UI with available background image paths."""
    images_dir: Path = current_app.config["IMAGES_DIR"]
    image_urls: list[str] = []
    if images_dir.exists():
        image_urls = [
            f"/images/{path.name}"
            for path in sorted(images_dir.iterdir())
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
        ]
    return render_template("index.html", background_images=image_urls)


@main_bp.get("/health")
def health():
    """Simple readiness probe."""
    return {"status": "ok"}, 200


@main_bp.get("/images/<path:filename>")
def serve_image(filename: str):
    """Serve background images safely from the images directory."""
    return send_from_directory(current_app.config["IMAGES_DIR"], filename)


@main_bp.get("/outputs/<path:filename>")
def serve_output(filename: str):
    """Serve generated MP3 files safely from the outputs directory."""
    return send_from_directory(
        current_app.config["OUTPUT_DIR"],
        filename,
        mimetype="audio/mpeg",
    )
