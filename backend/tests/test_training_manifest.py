from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.build_training_manifest import build_manifest


class TrainingManifestTests(TestCase):
    def test_matches_numbered_midi_variants(self) -> None:
        with TemporaryDirectory() as tempdir:
            root = Path(tempdir)
            clean = root / "clean_midi"
            artist = clean / "ABBA"
            artist.mkdir(parents=True)
            (artist / "Dancing Queen.4.mid").write_bytes(b"")

            genre_tsv = root / "genre.tsv"
            genre_tsv.write_text("ABBA/Dancing Queen\tDisco\n", encoding="utf-8")
            output = root / "manifest.csv"

            stats = build_manifest(clean, genre_tsv, output)

            self.assertEqual(stats["matched_rows"], 1)
            self.assertIn("Dancing Queen.4.mid", output.read_text(encoding="utf-8"))
