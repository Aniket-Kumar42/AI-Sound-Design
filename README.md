# HearMe — AI Sound Design Assistant

A Flask web application for generating sound effects and voice previews using the ElevenLabs API, with all secrets stored in `.env` and all generated MP3 files organized in `outputs/`.

## Project Structure

```text
Sound-Design/
├── app/
│   ├── __init__.py            # Flask app factory, CORS, error handlers
│   ├── config.py              # Environment-backed Config loaded via python-dotenv
│   ├── routes/
│   │   ├── main.py            # UI (/), /health, /images/<file>, /outputs/<file>
│   │   └── audio.py           # /api/sound-effects, /api/text-to-voice, /api/outputs, /generate
│   └── services/
│       └── elevenlabs.py      # ElevenLabs API client & MP3 file persistence
├── static/
│   ├── css/style.css          # Themeable glassmorphic UI styles
│   └── js/app.js              # Frontend logic (sound, voice, saved outputs, speech input)
├── templates/index.html       # Main HTML template
├── images/                    # Background images cycled in the UI
├── outputs/                   # All generated .mp3 output files
├── tests/test_app.py          # Pytest unit & route tests (mocked API calls)
├── .env                       # Local environment variables (gitignored)
├── .env.example               # Template of required environment variables
├── requirements.txt           # Pinned Python dependencies
└── run.py                     # Application entry point
```

## Setup & Run

1. **Activate the virtual environment**:
   ```bash
   source .venv/bin/activate
   ```
   *(If setting up fresh on another machine: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`)*

2. **Configure `.env`**:
   Copy `.env.example` to `.env` if needed and set `ELEVENLABS_API_KEY`.

3. **Start the server**:
   ```bash
   python run.py
   ```
   Open `http://127.0.0.1:5001` in your browser.

4. **Run tests**:
   ```bash
   pytest
   ```
