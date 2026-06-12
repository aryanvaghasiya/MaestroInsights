from __future__ import annotations

from dataclasses import dataclass
from math import log2, sqrt
from statistics import mean

from .midi_parser import ParsedMidi, ParsedNote


PITCH_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]

MAJOR_PROFILE = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
MINOR_PROFILE = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]

CHORD_TYPES = {
    (0, 4, 7): "maj",
    (0, 3, 7): "min",
    (0, 3, 6): "dim",
    (0, 4, 8): "aug",
    (0, 7): "5",
    (0, 4, 7, 10): "7",
    (0, 3, 7, 10): "m7",
    (0, 3, 6, 10): "m7b5",
    (0, 4, 7, 11): "maj7",
    (0, 4, 7, 9): "6",
    (0, 3, 7, 9): "m6",
    (0, 5, 7): "sus",
    (0, 2, 4, 7, 10): "9",
    (0, 2, 3, 7, 10): "m9",
    (0, 2, 4, 7, 11): "maj9",
}


@dataclass(frozen=True)
class FeatureAnalysis:
    features: dict
    notes: list[dict]
    channels: list[dict]
    chords: list[dict]
    segments: list[dict]


def extract_features(midi: ParsedMidi) -> FeatureAnalysis:
    notes = midi.notes
    pitches = [note.pitch for note in notes if note.channel != 9]
    velocities = [note.velocity for note in notes]
    durations = [max(note.end - note.start, 0.0) for note in notes]
    pitch_classes = [pitch % 12 for pitch in pitches]

    pitch_hist = _histogram(pitch_classes, 12)
    pitch_entropy = _entropy(pitch_hist)
    key = _estimate_key(pitch_hist)
    chords = _chord_timeline(notes, midi.ticks_per_beat)
    channels = _channel_summaries(notes, midi.duration)
    segments = _segments(notes, midi.duration)
    tempos_bpm = [round(60_000_000 / tempo, 2) for _, tempo in midi.tempos if tempo > 0]
    tempo_bpm = tempos_bpm[0] if tempos_bpm else 120.0

    features = {
        "duration_seconds": round(midi.duration, 3),
        "tempo_bpm": tempo_bpm,
        "tempo_change_count": max(len(midi.tempos) - 1, 0),
        "instrument_count": len({(note.channel, note.program) for note in notes if note.channel != 9}),
        "channel_count": len({note.channel for note in notes}),
        "drum_present": any(note.channel == 9 for note in notes),
        "note_count": len(notes),
        "note_density_per_second": round(len(notes) / midi.duration, 3) if midi.duration else 0.0,
        "pitch_mean": _safe_round(_mean(pitches), 3),
        "pitch_std": _safe_round(_std(pitches), 3),
        "pitch_min": min(pitches) if pitches else None,
        "pitch_max": max(pitches) if pitches else None,
        "pitch_range": (max(pitches) - min(pitches)) if pitches else 0,
        "velocity_mean": _safe_round(_mean(velocities), 3),
        "velocity_std": _safe_round(_std(velocities), 3),
        "note_duration_mean": _safe_round(_mean(durations), 3),
        "polyphony_estimate": _polyphony(notes),
        "pitch_class_histogram": [round(value, 4) for value in pitch_hist],
        "pitch_class_entropy": round(pitch_entropy, 4),
        "pitch_class_perplexity": round(2**pitch_entropy, 4),
        "estimated_key": key,
        "chord_count": len(chords),
        "most_common_chords": _top_chords(chords),
    }

    return FeatureAnalysis(
        features=features,
        notes=[
            {
                "channel": note.channel + 1,
                "program": note.program,
                "pitch": note.pitch,
                "velocity": note.velocity,
                "start": note.start,
                "end": note.end,
            }
            for note in notes[:8000]
        ],
        channels=channels,
        chords=chords[:600],
        segments=segments,
    )


def _channel_summaries(notes: list[ParsedNote], duration: float) -> list[dict]:
    summaries = []
    for channel in sorted({note.channel for note in notes}):
        channel_notes = [note for note in notes if note.channel == channel]
        pitches = [note.pitch for note in channel_notes if channel != 9]
        velocities = [note.velocity for note in channel_notes]
        active_start = min(note.start for note in channel_notes)
        active_end = max(note.end for note in channel_notes)
        spread = (active_end - active_start) / duration if duration else 0.0
        summaries.append(
            {
                "channel": channel + 1,
                "program": _most_common([note.program for note in channel_notes]),
                "is_drum": channel == 9,
                "note_count": len(channel_notes),
                "pitch_mean": _safe_round(_mean(pitches), 2),
                "pitch_range": (max(pitches) - min(pitches)) if pitches else 0,
                "velocity_mean": _safe_round(_mean(velocities), 2),
                "velocity_std": _safe_round(_std(velocities), 2),
                "active_spread": round(spread, 3),
            }
        )
    return summaries


def _chord_timeline(notes: list[ParsedNote], ticks_per_beat: int) -> list[dict]:
    beat_to_pitches: dict[int, set[int]] = {}
    beat_to_time: dict[int, float] = {}
    for note in notes:
        if note.channel == 9:
            continue
        beat = note.start_tick // ticks_per_beat
        beat_to_pitches.setdefault(beat, set()).add(note.pitch % 12)
        beat_to_time[beat] = min(beat_to_time.get(beat, note.start), note.start)

    chords = []
    for beat in sorted(beat_to_pitches):
        pitch_classes = sorted(beat_to_pitches[beat])
        if len(pitch_classes) < 2:
            continue
        chord = _identify_chord(pitch_classes)
        if chord:
            chords.append({"beat": beat, "time": round(beat_to_time[beat], 3), "chord": chord})
    return chords


def _identify_chord(pitch_classes: list[int]) -> str | None:
    pcs = sorted(set(pitch_classes))
    for root in pcs:
        intervals = tuple(sorted((pc - root) % 12 for pc in pcs))
        if intervals in CHORD_TYPES:
            return f"{PITCH_NAMES[root]}{CHORD_TYPES[intervals]}"
        triad = tuple(interval for interval in intervals if interval in {0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11})
        if triad in CHORD_TYPES:
            return f"{PITCH_NAMES[root]}{CHORD_TYPES[triad]}"
    return None


def _segments(notes: list[ParsedNote], duration: float) -> list[dict]:
    if duration <= 0:
        return []
    segment_count = min(8, max(3, int(duration // 20) + 1))
    width = duration / segment_count
    segments = []
    for index in range(segment_count):
        start = index * width
        end = duration if index == segment_count - 1 else (index + 1) * width
        segment_notes = [note for note in notes if start <= note.start < end]
        density = len(segment_notes) / max(end - start, 0.001)
        velocity = _mean([note.velocity for note in segment_notes])
        if index == 0:
            label = "intro"
        elif index == segment_count - 1:
            label = "outro"
        elif density > _mean([len([n for n in notes if i * width <= n.start < (i + 1) * width]) / width for i in range(segment_count)]) * 1.25:
            label = "high_intensity"
        elif density < 1.0:
            label = "sparse"
        else:
            label = "development"
        segments.append(
            {
                "label": label,
                "start": round(start, 3),
                "end": round(end, 3),
                "note_count": len(segment_notes),
                "density": round(density, 3),
                "velocity_mean": _safe_round(velocity, 2),
            }
        )
    return segments


def _estimate_key(histogram: list[float]) -> dict:
    if not histogram or sum(histogram) == 0:
        return {"name": "unknown", "confidence": 0.0}
    candidates: list[tuple[float, str]] = []
    for root in range(12):
        major = _rotate(MAJOR_PROFILE, root)
        minor = _rotate(MINOR_PROFILE, root)
        candidates.append((_cosine(histogram, major), f"{PITCH_NAMES[root]} major"))
        candidates.append((_cosine(histogram, minor), f"{PITCH_NAMES[root]} minor"))
    candidates.sort(reverse=True)
    best, name = candidates[0]
    second = candidates[1][0] if len(candidates) > 1 else 0.0
    return {"name": name, "confidence": round(max(best - second, 0.0), 4)}


def _top_chords(chords: list[dict]) -> list[dict]:
    counts: dict[str, int] = {}
    for chord in chords:
        counts[chord["chord"]] = counts.get(chord["chord"], 0) + 1
    return [
        {"chord": chord, "count": count}
        for chord, count in sorted(counts.items(), key=lambda item: item[1], reverse=True)[:8]
    ]


def _polyphony(notes: list[ParsedNote]) -> int:
    events = []
    for note in notes:
        events.append((note.start, 1))
        events.append((note.end, -1))
    current = 0
    peak = 0
    for _, delta in sorted(events):
        current += delta
        peak = max(peak, current)
    return peak


def _histogram(values: list[int], size: int) -> list[float]:
    counts = [0 for _ in range(size)]
    for value in values:
        counts[value] += 1
    total = sum(counts)
    return [count / total for count in counts] if total else [0.0 for _ in range(size)]


def _entropy(probabilities: list[float]) -> float:
    return -sum(value * log2(value) for value in probabilities if value > 0)


def _mean(values: list[float] | list[int]) -> float | None:
    return mean(values) if values else None


def _std(values: list[float] | list[int]) -> float | None:
    if not values:
        return None
    avg = mean(values)
    return sqrt(sum((value - avg) ** 2 for value in values) / len(values))


def _safe_round(value: float | None, digits: int) -> float | None:
    return round(value, digits) if value is not None else None


def _rotate(values: list[float], amount: int) -> list[float]:
    return values[-amount:] + values[:-amount] if amount else values


def _cosine(a: list[float], b: list[float]) -> float:
    numerator = sum(x * y for x, y in zip(a, b))
    denom_a = sqrt(sum(x * x for x in a))
    denom_b = sqrt(sum(y * y for y in b))
    if denom_a == 0 or denom_b == 0:
        return 0.0
    return numerator / (denom_a * denom_b)


def _most_common(values: list[int]) -> int | None:
    if not values:
        return None
    counts: dict[int, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return max(counts.items(), key=lambda item: item[1])[0]
