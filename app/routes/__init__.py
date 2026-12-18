"""Flask route blueprints."""

from .audio import audio_bp
from .main import main_bp

__all__ = ["audio_bp", "main_bp"]
