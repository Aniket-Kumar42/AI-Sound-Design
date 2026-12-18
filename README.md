# HearMe — AI Sound Design Assistant

**HearMe** is a full-stack Flask web application for generating AI sound effects and custom voice previews from natural language prompts using the ElevenLabs API. Designed around a chat-style interface, it keeps all API credentials server-side in `.env`, proxies all ElevenLabs requests through a modular backend service, and stores every generated MP3 in a centralized `outputs/` directory.

---

## Key Features

- **Sound Effects Generation**: Turns text descriptions (e.g., *"thunderstorm"*, *"sci-fi laser"*) into playable and downloadable MP3 sound effects via ElevenLabs' `/v1/sound-generation` endpoint.
- **Text-to-Voice Design**: Creates custom voice previews via `/v1/text-to-voice/create-previews` with tunable **Voice Description**, **Guidance Scale** (`0–100`), **Loudness** (`-1` to `1`), and **Quality** (`-1` to `1`) controls.
- **Voice Dictation Input**: Uses the browser's Web Speech API (`SpeechRecognition`) for hands-free prompt entry with continuous dictation support.
- **Centralized Output Library**: Persists every generated audio file (`sound_<timestamp>.mp3` / `voice_<timestamp>.mp3`) inside `outputs/` and exposes an in-app **Outputs** drawer to browse, replay, and download past generations.
- **Adaptive Glassmorphic UI**: Responsive chat interface with light/dark theme persistence (`localStorage`) and cycling background visuals from `images/`.

---

## Project Structure

```text
Sound-Design/
├── app/
│   ├── __init__.py            # Application factory (create_app), CORS, and API error handlers
│   ├── config.py              # Environment-backed Config dataclass loaded via python-dotenv
│   ├── routes/
│   │   ├── main.py            # Page rendering (/), /health, and media serving (/images, /outputs)
│   │   └── audio.py           # Audio generation endpoints and output listing (/api/*, /generate)
│   └── services/
│       └── elevenlabs.py      # ElevenLabs API client, validation, error extraction, and MP3 storage
├── static/
│   ├── css/style.css          # Themeable glassmorphic layout and responsive styles
│   └── js/app.js              # Chat state, mode switching, API calls, outputs drawer, speech input
├── templates/
│   └── index.html             # Semantic UI shell rendered by Flask
├── images/                    # Background images dynamically discovered at startup
├── outputs/                   # Single directory storing all generated .mp3 files
├── tests/
│   └── test_app.py            # Pytest suite covering routes, validation, error handling, and storage
├── .env / .env.example        # Environment secrets & runtime configuration
├── pyproject.toml             # Pytest configuration
├── requirements.txt           # Pinned Python dependencies
└── run.py                     # WSGI/dev entry point
```

---

## Workflow

```text
User Prompt (Text / Mic)
   │
   ▼
Frontend (static/js/app.js)
   │  POST /api/sound-effects  or  POST /api/text-to-voice
   ▼
Flask Audio Blueprint (app/routes/audio.py)
   │  Validates prompt & numeric slider bounds
   ▼
ElevenLabsService (app/services/elevenlabs.py)
   │  Attaches xi-api-key from .env, calls ElevenLabs API with timeout
   ▼
Audio Persistence (outputs/)
   │  Writes MP3 bytes (or decoded audio_base_64) to outputs/*.mp3
   ▼
JSON Response ({ filename, audio_url })
   │
   ▼
Chat Audio Player & Outputs Drawer (replay / download via /outputs/<filename>)
```

1. **Request Initiation**: The user chooses **Sound Effects** or **Text to Voice**, enters a prompt (by typing or microphone dictation), and submits the form.
2. **Backend Proxy & Validation**: `audio_bp` parses the JSON/form payload, validates required fields and slider ranges, and delegates to `ElevenLabsService`.
3. **External Generation**: `ElevenLabsService` reads `ELEVENLABS_API_KEY` from `Config`, calls the appropriate ElevenLabs REST endpoint with timeout protection, and normalizes any upstream errors.
4. **Storage & Delivery**: Generated audio is saved as a timestamped `.mp3` inside `outputs/`, and the frontend renders an inline audio player and download link pointing to `/outputs/<filename>`.

---

## API Overview

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/` | Renders the HearMe web interface with dynamic background images. |
| `GET` | `/health` | Readiness probe returning `{"status": "ok"}`. |
| `POST` | `/api/sound-effects` | Generates a sound effect MP3, saves it to `outputs/`, and returns its URL. |
| `POST` | `/api/text-to-voice` | Generates a voice preview MP3 from text/style sliders, saves it, and returns its URL. |
| `POST` | `/generate` | Legacy sound-effect endpoint returning the raw MP3 stream directly. |
| `GET` | `/api/outputs` | Lists saved `.mp3` files in `outputs/` sorted newest first. |
| `GET` | `/outputs/<filename>` | Serves a generated MP3 file from `outputs/`. |
| `GET` | `/images/<filename>` | Serves background images from `images/`. |

---

## Tech Stack

- **Backend**: Python 3.12, Flask 3.1, Flask-CORS, Requests, python-dotenv
- **Frontend**: HTML5, CSS3 (CSS Variables & Glassmorphism), Vanilla JavaScript, Web Speech API
- **AI Provider**: ElevenLabs Sound Generation & Text-to-Voice REST APIs
- **Testing**: Pytest (with mocked HTTP responses)

---

## Prerequisites
- **Python 3.10 or higher** installed on your system
- A free **ElevenLabs Account & API Key**

### ElevenLabs API Key Setup (Important)
1. Sign up or log in at [ElevenLabs](https://elevenlabs.io).
2. Go to **Profile → API Keys** and click **Create API Key**.
3. Under permissions/scopes, enable:
   - **Text to Speech:** `Access`
   - **Sound Effects:** `Access`
   - **Voices:** `Read`
   - *(Keep **Voice Generation** set to `No Access` on the free tier)*
4. Copy the generated key (`sk_...`).

---

## Installation & Running Locally

### 1. Clone the Repository
```bash
git clone https://github.com/Aniket-Kumar42/AI-Sound-Design
cd Sound-Design
```

---

### 2. Create & Activate a Virtual Environment

#### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
```

#### Windows (Command Prompt / PowerShell)
```cmd
python -m venv .venv
.venv\Scripts\activate
```
*(If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once and try activating again.)*

---

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

### 4. Configure Environment Variables
Create a `.env` file in the root folder by copying `.env.example`:

#### macOS / Linux
```bash
cp .env.example .env
```

#### Windows
```cmd
copy .env.example .env
```

Open `.env` and paste your ElevenLabs API key:
```env
ELEVENLABS_API_KEY=sk_your_actual_api_key_here
```

---

### 5. Run the Application
```bash
python run.py
```

Open your browser and go to:
**http://127.0.0.1:5001**