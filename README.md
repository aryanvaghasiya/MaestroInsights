# MaestroInsights

MaestroInsights is a small MIDI-analysis app that uploads a `.mid` / `.midi` file, extracts musical structure and features, predicts a genre label, and presents an interpretation panel for the result.

## What it does

- Upload and analyze MIDI files in the browser
- Parse note, channel, chord, and timing information from the MIDI stream
- Generate feature summaries such as tempo, note density, pitch range, and polyphony
- Predict a broad genre label using the included model
- Show a simple piano-roll-style visualization and timeline-based segments

## Project structure

- `backend/` — FastAPI API, MIDI parser, feature extraction, and genre analysis logic
- `frontend/` — React + Vite dashboard for uploading files and viewing results
- `data/` — local model/data files used by the app
- `docs/` — roadmap and project notes

## Requirements

- Docker Desktop or Docker Engine + Docker Compose
- Node.js 22+ (for local frontend development)
- Python 3.11+ (for local backend development)

## Quick start with Docker

From the repository root:

```bash
docker compose up --build
```

Then open:

- Frontend: http://localhost:5173
- Backend health check: http://localhost:8001/health

## Local development

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Notes

- The backend uses the model file in `data/models/genre_classifier.joblib` when available.
- The frontend expects the backend on `http://localhost:8001` by default.

## Roadmap notes

See [docs/ROADMAP.md](docs/ROADMAP.md) for the current project direction and planned improvements.
