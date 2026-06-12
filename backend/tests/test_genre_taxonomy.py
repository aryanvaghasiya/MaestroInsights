from unittest import TestCase

from app.services.genre_taxonomy import map_raw_genre


class GenreTaxonomyTests(TestCase):
    def test_maps_midiexplorer_examples(self) -> None:
        self.assertEqual(map_raw_genre("Alternative rock"), "rock")
        self.assertEqual(map_raw_genre("Eurodance"), "electronic")
        self.assertEqual(map_raw_genre("R&B/Soul"), "hip_hop_rnb")
        self.assertEqual(map_raw_genre("Classical"), "classical")
        self.assertEqual(map_raw_genre("Reggae rock"), "reggae")
