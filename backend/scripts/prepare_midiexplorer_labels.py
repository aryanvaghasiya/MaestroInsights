from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.services.genre_taxonomy import map_raw_genre


def prepare_labels(genre_tsv: Path, output: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    output.parent.mkdir(parents=True, exist_ok=True)

    with genre_tsv.open("r", encoding="utf-8", errors="replace", newline="") as source:
        reader = csv.reader(source, delimiter="\t")
        with output.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(
                target,
                fieldnames=["catalog_key", "artist", "title", "raw_genre", "broad_genre", "label_source"],
            )
            writer.writeheader()
            for row in reader:
                if len(row) < 2 or not row[0].strip() or not row[1].strip():
                    continue
                catalog_key = row[0].strip()
                artist, title = _split_catalog_key(catalog_key)
                broad = map_raw_genre(row[1])
                counts[broad] = counts.get(broad, 0) + 1
                writer.writerow(
                    {
                        "catalog_key": catalog_key,
                        "artist": artist,
                        "title": title,
                        "raw_genre": row[1].strip(),
                        "broad_genre": broad,
                        "label_source": "midiexplorer_genre_tsv",
                    }
                )

    return counts


def _split_catalog_key(value: str) -> tuple[str, str]:
    if "/" not in value:
        return value, ""
    artist, title = value.split("/", 1)
    return artist, title


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare broad genre labels from Midiexplorer genre.tsv.")
    parser.add_argument("--genre-tsv", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    counts = prepare_labels(args.genre_tsv, args.output)
    print(f"Wrote {args.output}")
    for label, count in sorted(counts.items(), key=lambda item: item[1], reverse=True):
        print(f"{label}\t{count}")


if __name__ == "__main__":
    main()
