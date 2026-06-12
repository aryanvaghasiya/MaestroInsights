from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.services.features import extract_features
from app.services.midi_parser import MidiParseError, parse_midi
from app.services.model_features import FEATURE_COLUMNS, flatten_model_features


def extract_training_features(
    manifest: Path,
    output: Path,
    failures_output: Path | None = None,
    limit_per_class: int | None = None,
    exclude_other: bool = True,
) -> dict:
    rows = []
    failures = []
    class_seen: dict[str, int] = defaultdict(int)

    with manifest.open("r", encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        for manifest_row in reader:
            label = manifest_row["broad_genre"]
            if exclude_other and label == "other":
                continue
            if limit_per_class is not None and class_seen[label] >= limit_per_class:
                continue

            midi_path = Path(manifest_row["midi_path"])
            try:
                midi = parse_midi(midi_path.read_bytes())
                feature_row = flatten_model_features(extract_features(midi).features)
            except (OSError, MidiParseError, ValueError) as exc:
                failures.append({"midi_path": str(midi_path), "broad_genre": label, "error": str(exc)})
                continue

            rows.append(
                {
                    "midi_path": str(midi_path),
                    "catalog_key": manifest_row["catalog_key"],
                    "raw_genre": manifest_row["raw_genre"],
                    "broad_genre": label,
                    **feature_row,
                }
            )
            class_seen[label] += 1

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(
            target,
            fieldnames=["midi_path", "catalog_key", "raw_genre", "broad_genre", *FEATURE_COLUMNS],
        )
        writer.writeheader()
        writer.writerows(rows)

    if failures_output:
        failures_output.parent.mkdir(parents=True, exist_ok=True)
        with failures_output.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=["midi_path", "broad_genre", "error"])
            writer.writeheader()
            writer.writerows(failures)

    return {"rows": len(rows), "failures": len(failures), "label_counts": Counter(row["broad_genre"] for row in rows)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract model-ready features from a labeled MIDI manifest.")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--failures-output", type=Path)
    parser.add_argument("--limit-per-class", type=int)
    parser.add_argument("--include-other", action="store_true")
    args = parser.parse_args()

    stats = extract_training_features(
        args.manifest,
        args.output,
        args.failures_output,
        limit_per_class=args.limit_per_class,
        exclude_other=not args.include_other,
    )
    print(f"Wrote {args.output}")
    print(f"Rows: {stats['rows']}")
    print(f"Failures: {stats['failures']}")
    for label, count in stats["label_counts"].most_common():
        print(f"{label}\t{count}")


if __name__ == "__main__":
    main()
