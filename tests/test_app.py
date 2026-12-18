"""Automated tests for the HearMe sound design application."""

from __future__ import annotations

import base64
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from app import create_app


@pytest.fixture()
def client(tmp_path: Path):
    """Create a Flask test client backed by an isolated temporary output directory."""
    flask_app = create_app(
        {
            "TESTING": True,
            "ELEVENLABS_API_KEY": "test-secret-key",
            "ELEVENLABS_BASE_URL": "https://api.elevenlabs.io/v1",
            "OUTPUT_DIR": tmp_path / "outputs",
        }
    )
    with flask_app.test_client() as test_client:
        yield test_client, flask_app


def test_home_page_never_exposes_api_key(client):
    test_client, _ = client
    response = test_client.get("/")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "test-secret-key" not in html
    assert "sk_" not in html
    assert "/static/css/style.css" in html
    assert "/static/js/app.js" in html


def test_health_endpoint(client):
    test_client, _ = client
    response = test_client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_sound_effects_requires_prompt(client):
    test_client, _ = client
    response = test_client.post("/api/sound-effects", json={"prompt": "   "})
    assert response.status_code == 400
    assert "error" in response.get_json()


@patch("app.services.elevenlabs.requests.post")
def test_sound_effects_saves_mp3_in_outputs_and_serves_it(mock_post, client):
    test_client, flask_app = client
    fake_mp3 = b"ID3-fake-mp3-bytes"
    mock_post.return_value = Mock(status_code=200, content=fake_mp3)

    response = test_client.post("/api/sound-effects", json={"prompt": "thunderstorm"})
    data = response.get_json()

    assert response.status_code == 201
    assert data["filename"].startswith("sound_")
    assert data["filename"].endswith(".mp3")

    saved_file = flask_app.config["OUTPUT_DIR"] / data["filename"]
    assert saved_file.exists()
    assert saved_file.read_bytes() == fake_mp3

    audio_resp = test_client.get(data["audio_url"])
    assert audio_resp.status_code == 200
    assert audio_resp.data == fake_mp3


@patch("app.services.elevenlabs.requests.post")
def test_legacy_generate_route_saves_to_outputs(mock_post, client):
    test_client, flask_app = client
    fake_mp3 = b"ID3-legacy-mp3"
    mock_post.return_value = Mock(status_code=200, content=fake_mp3)

    response = test_client.post("/generate", data={"prompt": "ocean waves"})
    assert response.status_code == 200
    assert response.data == fake_mp3
    assert len(list(flask_app.config["OUTPUT_DIR"].glob("*.mp3"))) == 1


def test_text_to_voice_validates_inputs(client):
    test_client, _ = client
    missing_text = test_client.post("/api/text-to-voice", json={"text": ""})
    assert missing_text.status_code == 400

    bad_slider = test_client.post(
        "/api/text-to-voice",
        json={"text": "Hello world", "loudness": 5.0},
    )
    assert bad_slider.status_code == 400


@patch("app.services.elevenlabs.requests.post")
def test_text_to_voice_saves_mp3_and_lists_outputs(mock_post, client):
    test_client, flask_app = client
    fake_voice = b"ID3-fake-voice-mp3"
    encoded = base64.b64encode(fake_voice).decode("ascii")
    mock_post.return_value = Mock(
        status_code=200,
        json=lambda: {"previews": [{"audio_base_64": encoded}]},
    )

    response = test_client.post(
        "/api/text-to-voice",
        json={
            "text": "Welcome to HearMe studio.",
            "voice_description": "Warm calm narrator",
            "guidance_scale": 5,
            "loudness": 0.5,
            "quality": 0.9,
        },
    )
    data = response.get_json()

    assert response.status_code == 201
    assert data["filename"].startswith("voice_")
    saved_file = flask_app.config["OUTPUT_DIR"] / data["filename"]
    assert saved_file.read_bytes() == fake_voice

    outputs_resp = test_client.get("/api/outputs")
    assert outputs_resp.status_code == 200
    filenames = [item["filename"] for item in outputs_resp.get_json()["outputs"]]
    assert data["filename"] in filenames


@patch("app.services.elevenlabs.requests.post")
def test_non_json_upstream_error_handled_cleanly(mock_post, client):
    test_client, _ = client
    bad_response = Mock(status_code=502, text="Bad Gateway")
    bad_response.json.side_effect = ValueError("No JSON")
    mock_post.return_value = bad_response

    response = test_client.post("/api/sound-effects", json={"prompt": "laser"})
    assert response.status_code == 502
    assert response.get_json()["error"] == "Bad Gateway"


def test_missing_api_key_returns_500(tmp_path: Path):
    flask_app = create_app(
        {
            "TESTING": True,
            "ELEVENLABS_API_KEY": "",
            "OUTPUT_DIR": tmp_path / "outputs",
        }
    )
    with flask_app.test_client() as test_client:
        response = test_client.post("/api/sound-effects", json={"prompt": "rain"})
        assert response.status_code == 500
        assert "ELEVENLABS_API_KEY" in response.get_json()["error"]
