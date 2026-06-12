from __future__ import annotations


def build_rule_based_report(features: dict, prediction: dict) -> dict:
    observations = []
    limitations = []

    tempo = features.get("tempo_bpm") or 0
    density = features.get("note_density_per_second") or 0
    velocity_std = features.get("velocity_std") or 0
    pitch_range = features.get("pitch_range") or 0
    perplexity = features.get("pitch_class_perplexity") or 0
    polyphony = features.get("polyphony_estimate") or 0
    key = features.get("estimated_key", {})

    if tempo >= 140:
        observations.append("The tempo is high, which points toward dance-driven, energetic, or aggressive material.")
    elif tempo <= 75:
        observations.append("The tempo is slow, giving the piece more room for lyrical, ballad-like, or atmospheric phrasing.")
    else:
        observations.append("The tempo sits in a moderate range, leaving genre cues to harmony, instrumentation, and density.")

    if density >= 12:
        observations.append("The note density is high, so the arrangement is busy and likely has layered accompaniment or ornamentation.")
    elif density <= 3:
        observations.append("The note density is sparse, which can make melodic contour and instrumentation more important than texture.")
    else:
        observations.append("The note density is balanced enough for both melody and accompaniment to read clearly.")

    if velocity_std >= 20:
        observations.append("Velocity variation is broad, suggesting expressive performance dynamics or humanized sequencing.")
    elif velocity_std <= 7:
        observations.append("Velocity variation is tight, suggesting quantized or mechanically even programming.")

    if pitch_range >= 48:
        observations.append("The pitch range spans at least four octaves, so the file likely combines bass, harmony, and lead material.")
    elif pitch_range <= 18:
        observations.append("The pitch range is narrow, which may indicate a melody-focused or single-register excerpt.")

    if perplexity >= 8:
        observations.append("Pitch-class perplexity is high, implying broad chromatic usage or frequent harmonic color.")
    elif 0 < perplexity <= 4:
        observations.append("Pitch-class perplexity is low, implying a compact tonal palette or repetitive pitch material.")

    if polyphony >= 10:
        observations.append("The polyphony estimate is high, which points to dense chords, overlapping parts, or full-band arrangement.")

    if key.get("name") and key.get("name") != "unknown":
        observations.append(
            f"The global pitch-class profile most closely resembles {key['name']}, with confidence {key.get('confidence', 0)}."
        )

    if prediction.get("status") != "ok":
        limitations.append("Genre prediction is not enabled yet because no trained model artifact was found.")

    limitations.append("This first-pass report uses symbolic MIDI events only, not rendered audio timbre.")

    return {
        "title": "First-pass MIDI analysis",
        "summary": _summary(features, prediction),
        "observations": observations,
        "limitations": limitations,
        "prompt_version": "rule_based_v0",
    }


def _summary(features: dict, prediction: dict) -> str:
    label = prediction.get("label", "untrained")
    duration = features.get("duration_seconds", 0)
    notes = features.get("note_count", 0)
    tempo = features.get("tempo_bpm", 0)
    if prediction.get("status") == "ok":
        genre_text = f"The current classifier predicts {label}."
    else:
        genre_text = "The genre classifier is not trained yet."
    return f"{genre_text} The file is {duration:.1f} seconds long, contains {notes} notes, and has an estimated tempo of {tempo:.1f} BPM."
