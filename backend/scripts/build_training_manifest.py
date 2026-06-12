from __future__ import annotations

import argparse
import csv
import re
from collections import Counter
from pathlib import Path
import sys
from typing import Iterable

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.services.genre_taxonomy import map_raw_genre


def build_manifest(clean_midi_root: Path, genre_tsv: Path, output: Path, unmatched_output: Path | None = None) -> dict:
    midi_index = _index_midi_files(clean_midi_root)
    rows = []
    unmatched = []

    with genre_tsv.open("r", encoding="utf-8", errors="replace", newline="") as source:
        reader = csv.reader(source, delimiter="\t")
        for row in reader:
            if len(row) < 2 or "/" not in row[0] or not row[1].strip():
                continue
            artist, title = row[0].split("/", 1)
            key = (_normalize(artist), _normalize_title(title))
            matches = midi_index.get(key, [])
            if not matches:
                unmatched.append(
                    {
                        "catalog_key": row[0],
                        "artist": artist,
                        "title": title,
                        "raw_genre": row[1].strip(),
                        "broad_genre": map_raw_genre(row[1]),
                    }
                )
                continue
            for path in matches:
                rows.append(
                    {
                        "midi_path": str(path),
                        "catalog_key": row[0],
                        "artist": artist,
                        "title": title,
                        "raw_genre": row[1].strip(),
                        "broad_genre": map_raw_genre(row[1]),
                        "match_quality": "artist_title_normalized",
                    }
                )

    output.parent.mkdir(parents=True, exist_ok=True)
    _write_csv(output, rows, ["midi_path", "catalog_key", "artist", "title", "raw_genre", "broad_genre", "match_quality"])
    if unmatched_output:
        unmatched_output.parent.mkdir(parents=True, exist_ok=True)
        _write_csv(unmatched_output, unmatched, ["catalog_key", "artist", "title", "raw_genre", "broad_genre"])

    return {
        "indexed_midi_files": sum(len(paths) for paths in midi_index.values()),
        "matched_rows": len(rows),
        "unmatched_labels": len(unmatched),
        "label_counts": Counter(row["broad_genre"] for row in rows),
    }


def _index_midi_files(root: Path) -> dict[tuple[str, str], list[Path]]:
    index: dict[tuple[str, str], list[Path]] = {}
    for path in _midi_files(root):
        try:
            relative = path.relative_to(root)
        except ValueError:
            continue
        if len(relative.parts) < 2:
            continue
        artist = relative.parts[0]
        title = path.stem
        key = (_normalize(artist), _normalize_title(title))
        index.setdefault(key, []).append(path)
    return index


def _midi_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".mid", ".midi"}:
            yield path


def _normalize(value: str) -> str:
    value = value.casefold()
    value = value.replace("&", "and")
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def _normalize_title(value: str) -> str:
    value = re.sub(r"\.\d+$", "", value.strip())
    return _normalize(value)


def _write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Join Midiexplorer genre labels to Clean MIDI file paths.")
    parser.add_argument("--clean-midi-root", required=True, type=Path)
    parser.add_argument("--genre-tsv", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--unmatched-output", type=Path)
    args = parser.parse_args()

    stats = build_manifest(args.clean_midi_root, args.genre_tsv, args.output, args.unmatched_output)
    print(f"Wrote {args.output}")
    print(f"Indexed MIDI files: {stats['indexed_midi_files']}")
    print(f"Matched rows: {stats['matched_rows']}")
    print(f"Unmatched labels: {stats['unmatched_labels']}")
    for label, count in stats["label_counts"].most_common():
        print(f"{label}\t{count}")


if __name__ == "__main__":
    main()
