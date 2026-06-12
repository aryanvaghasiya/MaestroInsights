from unittest import TestCase

from app.services.features import extract_features
from app.services.midi_parser import parse_midi


def _vlq(value: int) -> bytes:
    buffer = value & 0x7F
    value >>= 7
    while value:
        buffer <<= 8
        buffer |= ((value & 0x7F) | 0x80)
        value >>= 7
    output = bytearray()
    while True:
        output.append(buffer & 0xFF)
        if buffer & 0x80:
            buffer >>= 8
        else:
            break
    return bytes(output)


def _minimal_midi() -> bytes:
    header = b"MThd" + (6).to_bytes(4, "big") + (1).to_bytes(2, "big") + (1).to_bytes(2, "big") + (480).to_bytes(2, "big")
    events = bytearray()
    events += _vlq(0) + bytes([0xFF, 0x51, 0x03, 0x07, 0xA1, 0x20])
    events += _vlq(0) + bytes([0xC0, 0])
    events += _vlq(0) + bytes([0x90, 60, 90])
    events += _vlq(480) + bytes([0x80, 60, 0])
    events += _vlq(0) + bytes([0xFF, 0x2F, 0x00])
    return header + b"MTrk" + len(events).to_bytes(4, "big") + bytes(events)


class MidiParserTests(TestCase):
    def test_parses_minimal_note(self) -> None:
        midi = parse_midi(_minimal_midi())
        self.assertEqual(midi.ticks_per_beat, 480)
        self.assertEqual(len(midi.notes), 1)
        self.assertEqual(midi.notes[0].pitch, 60)
        self.assertAlmostEqual(midi.notes[0].end, 0.5)

    def test_extracts_basic_features(self) -> None:
        analysis = extract_features(parse_midi(_minimal_midi()))
        self.assertEqual(analysis.features["note_count"], 1)
        self.assertEqual(analysis.features["tempo_bpm"], 120.0)
        self.assertEqual(analysis.features["estimated_key"]["name"], "C major")
