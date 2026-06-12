from __future__ import annotations

import os
import time
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .services.features import extract_features
from .services.genre import predict_genre
from .services.insights import build_rule_based_report
from .services.midi_parser import MidiParseError, parse_midi


app = FastAPI(title="MaestroInsights API", version="0.1.0")

default_origins = "http://localhost:5173,http://127.0.0.1:5173,http://0.0.0.0:5173"
origins = [
    origin.strip()
    for origin in os.getenv("BACKEND_CORS_ORIGINS", default_origins).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyze")
async def analyze_midi(file: UploadFile = File(...)) -> dict:
    request_id = str(uuid4())
    started = time.perf_counter()

    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")

    lower_name = file.filename.lower()
    if not lower_name.endswith((".mid", ".midi")):
        raise HTTPException(status_code=400, detail="Upload a .mid or .midi file.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded MIDI file is empty.")

    try:
        parse_started = time.perf_counter()
        midi = parse_midi(content)
        parse_ms = round((time.perf_counter() - parse_started) * 1000, 2)

        feature_started = time.perf_counter()
        analysis = extract_features(midi)
        feature_ms = round((time.perf_counter() - feature_started) * 1000, 2)
    except MidiParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    prediction = predict_genre(analysis.features)
    report = build_rule_based_report(analysis.features, prediction)
    total_ms = round((time.perf_counter() - started) * 1000, 2)

    return {
        "request_id": request_id,
        "filename": file.filename,
        "file_size_bytes": len(content),
        "features": analysis.features,
        "notes": analysis.notes,
        "channels": analysis.channels,
        "chords": analysis.chords,
        "segments": analysis.segments,
        "genre_prediction": prediction,
        "analysis": report,
        "timings_ms": {
            "parse": parse_ms,
            "feature_extraction": feature_ms,
            "total": total_ms,
        },
    }
