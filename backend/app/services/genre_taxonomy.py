from __future__ import annotations


BROAD_GENRES = [
    "pop",
    "rock",
    "jazz",
    "classical",
    "electronic",
    "hip_hop_rnb",
    "country_folk",
    "latin_world",
    "metal_punk",
    "reggae",
    "other",
]


KEYWORD_RULES = [
    ("hip_hop_rnb", ["hip-hop", "hip hop", "rap", "r&b", "soul", "funk", "rhythm and blues"]),
    ("metal_punk", ["metal", "punk", "hardcore", "grunge"]),
    ("electronic", ["electronic", "electronica", "dance", "edm", "house", "techno", "trance", "eurodance", "synth"]),
    ("country_folk", ["country", "folk", "americana", "bluegrass", "songwriter"]),
    ("latin_world", ["latin", "world", "salsa", "reggaeton", "bossa", "afro"]),
    ("classical", ["classical", "baroque", "romantic", "opera", "orchestral", "symphony", "chamber"]),
    ("jazz", ["jazz", "swing", "bebop", "ragtime"]),
    ("reggae", ["reggae", "ska", "dub"]),
    ("rock", ["rock", "alternative", "indie", "blues rock", "rock and roll", "psychedelia", "new wave"]),
    ("pop", ["pop", "disco", "schlager", "easy listening", "children"]),
]


def map_raw_genre(raw_genre: str) -> str:
    normalized = raw_genre.strip().lower().replace("/", " ")
    for broad, keywords in KEYWORD_RULES:
        if any(keyword in normalized for keyword in keywords):
            return broad
    return "other"
