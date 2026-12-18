"""Service layer for interacting with the ElevenLabs audio APIs."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import requests


class ElevenLabsError(Exception):
    """Raised when an ElevenLabs request fails or is misconfigured."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class ElevenLabsService:
    """Encapsulates ElevenLabs sound-effect and text-to-speech generation."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        output_dir: Path,
        timeout: int = 30,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.output_dir = Path(output_dir)
        self.timeout = timeout

    def _build_headers(self) -> dict[str, str]:
        if not self.api_key or self.api_key == "your_elevenlabs_api_key_here":
            raise ElevenLabsError(
                "ELEVENLABS_API_KEY is missing. Set it in your .env file.",
                status_code=500,
            )
        return {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json",
        }

    def _save_output(self, audio_bytes: bytes, prefix: str) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        target = self.output_dir / f"{prefix}_{timestamp}.mp3"
        target.write_bytes(audio_bytes)
        return target

    @staticmethod
    def _extract_error_message(response: requests.Response) -> str:
        try:
            payload: Any = response.json()
        except ValueError:
            text = response.text.strip()
            return text or f"Upstream API error ({response.status_code})"

        if isinstance(payload, dict):
            detail = payload.get("detail")
            if isinstance(detail, dict):
                return str(detail.get("message") or detail)
            if detail:
                return str(detail)
            if payload.get("error"):
                return str(payload["error"])
            if payload.get("message"):
                return str(payload["message"])
        return str(payload)

    def _post(self, endpoint: str, json_payload: dict[str, Any]) -> requests.Response:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            response = requests.post(
                url,
                headers=self._build_headers(),
                json=json_payload,
                timeout=self.timeout,
            )
        except requests.Timeout as exc:
            raise ElevenLabsError(
                "ElevenLabs request timed out. Please try again.",
                status_code=504,
            ) from exc
        except requests.RequestException as exc:
            raise ElevenLabsError(
                f"Unable to reach ElevenLabs API: {exc}",
                status_code=502,
            ) from exc

        if response.status_code != 200:
            raise ElevenLabsError(
                self._extract_error_message(response),
                status_code=response.status_code,
            )
        return response

    def _get_available_voice_id(self) -> str:
        """Fetch the first voice ID permitted on this account's free tier."""
        url = f"{self.base_url}/voices"
        try:
            response = requests.get(
                url,
                headers=self._build_headers(),
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise ElevenLabsError(
                f"Unable to fetch voices from ElevenLabs: {exc}",
                status_code=502,
            ) from exc

        if response.status_code != 200:
            raise ElevenLabsError(
                self._extract_error_message(response),
                status_code=response.status_code,
            )

        voices = response.json().get("voices", [])
        if not voices:
            raise ElevenLabsError(
                "No voices found on your ElevenLabs account. Add a free voice in your dashboard.",
                status_code=400,
            )
        return voices[0]["voice_id"]

    def generate_sound_effect(self, prompt: str) -> Path:
        """Generate a sound effect MP3 from text and save it to OUTPUT_DIR."""
        response = self._post("sound-generation", {"text": prompt})
        if not response.content:
            raise ElevenLabsError("ElevenLabs returned an empty audio response.", 502)
        return self._save_output(response.content, prefix="sound")

    def generate_voice_preview(
        self,
        text: str,
        voice_description: str = "",
        guidance_scale: float = 5.0,
        loudness: float = 0.5,
        quality: float = 0.9,
    ) -> Path:
        """Generate a Text-to-Speech MP3 using a voice available on your account."""
        voice_id = self._get_available_voice_id()
        payload = {
            "text": text,
            "model_id": "eleven_multilingual_v2",
        }
        response = self._post(f"text-to-speech/{voice_id}", payload)

        if not response.content:
            raise ElevenLabsError("ElevenLabs returned an empty audio response.", 502)

        return self._save_output(response.content, prefix="voice")
