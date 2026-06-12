from __future__ import annotations

from dataclasses import dataclass
from typing import BinaryIO
import io
import struct


class MidiParseError(ValueError):
    pass


@dataclass(frozen=True)
class ParsedNote:
    channel: int
    program: int
    pitch: int
    velocity: int
    start_tick: int
    end_tick: int
    start: float
    end: float


@dataclass(frozen=True)
class ParsedMidi:
    ticks_per_beat: int
    duration: float
    tempos: list[tuple[int, int]]
    notes: list[ParsedNote]
    programs: dict[int, int]


@dataclass(frozen=True)
class _RawNote:
    channel: int
    program: int
    pitch: int
    velocity: int
    start_tick: int
    end_tick: int


def parse_midi(data: bytes) -> ParsedMidi:
    stream = io.BytesIO(data)
    if _read_exact(stream, 4) != b"MThd":
        raise MidiParseError("Invalid MIDI header. Expected MThd.")

    header_length = _read_u32(stream)
    header = _read_exact(stream, header_length)
    if len(header) < 6:
        raise MidiParseError("Invalid MIDI header length.")

    midi_format, track_count, division = struct.unpack(">HHH", header[:6])
    if midi_format not in {0, 1, 2}:
        raise MidiParseError(f"Unsupported MIDI format: {midi_format}.")
    if division & 0x8000:
        raise MidiParseError("SMPTE time division is not supported yet.")

    ticks_per_beat = division
    tempos: list[tuple[int, int]] = [(0, 500000)]
    raw_notes: list[_RawNote] = []
    programs: dict[int, int] = {channel: 0 for channel in range(16)}

    for _ in range(track_count):
        chunk_type = _read_exact(stream, 4)
        chunk_length = _read_u32(stream)
        chunk = _read_exact(stream, chunk_length)
        if chunk_type != b"MTrk":
            continue
        track_notes, track_tempos, track_programs = _parse_track(chunk, programs)
        raw_notes.extend(track_notes)
        tempos.extend(track_tempos)
        programs.update(track_programs)

    if not raw_notes:
        raise MidiParseError("No note events were found in this MIDI file.")

    tempos = sorted(set(tempos), key=lambda item: item[0])
    notes = [
        ParsedNote(
            channel=note.channel,
            program=note.program,
            pitch=note.pitch,
            velocity=note.velocity,
            start_tick=note.start_tick,
            end_tick=note.end_tick,
            start=_tick_to_seconds(note.start_tick, tempos, ticks_per_beat),
            end=_tick_to_seconds(note.end_tick, tempos, ticks_per_beat),
        )
        for note in raw_notes
        if note.end_tick > note.start_tick
    ]

    if not notes:
        raise MidiParseError("All parsed notes had zero duration.")

    duration = max(note.end for note in notes)
    return ParsedMidi(
        ticks_per_beat=ticks_per_beat,
        duration=duration,
        tempos=tempos,
        notes=sorted(notes, key=lambda note: (note.start, note.pitch, note.channel)),
        programs=programs,
    )


def _parse_track(
    chunk: bytes,
    initial_programs: dict[int, int],
) -> tuple[list[_RawNote], list[tuple[int, int]], dict[int, int]]:
    stream = io.BytesIO(chunk)
    absolute_tick = 0
    running_status: int | None = None
    programs = dict(initial_programs)
    active: dict[tuple[int, int], list[tuple[int, int, int]]] = {}
    notes: list[_RawNote] = []
    tempos: list[tuple[int, int]] = []

    while stream.tell() < len(chunk):
        absolute_tick += _read_varlen(stream)
        status_byte = _read_byte(stream)

        if status_byte < 0x80:
            if running_status is None:
                raise MidiParseError("Running status appeared before any status byte.")
            stream.seek(-1, io.SEEK_CUR)
            status = running_status
        else:
            status = status_byte
            if status < 0xF0:
                running_status = status

        if status == 0xFF:
            meta_type = _read_byte(stream)
            length = _read_varlen(stream)
            payload = _read_exact(stream, length)
            if meta_type == 0x2F:
                break
            if meta_type == 0x51 and length == 3:
                tempos.append((absolute_tick, int.from_bytes(payload, "big")))
            continue

        if status in {0xF0, 0xF7}:
            length = _read_varlen(stream)
            _read_exact(stream, length)
            continue

        event_type = status & 0xF0
        channel = status & 0x0F

        if event_type in {0x80, 0x90}:
            pitch = _read_byte(stream)
            velocity = _read_byte(stream)
            key = (channel, pitch)
            if event_type == 0x90 and velocity > 0:
                active.setdefault(key, []).append((absolute_tick, velocity, programs.get(channel, 0)))
            else:
                starts = active.get(key)
                if starts:
                    start_tick, start_velocity, program = starts.pop(0)
                    notes.append(
                        _RawNote(
                            channel=channel,
                            program=program,
                            pitch=pitch,
                            velocity=start_velocity,
                            start_tick=start_tick,
                            end_tick=absolute_tick,
                        )
                    )
            continue

        if event_type == 0xC0:
            programs[channel] = _read_byte(stream)
            continue

        if event_type == 0xD0:
            _read_byte(stream)
            continue

        if event_type in {0xA0, 0xB0, 0xE0}:
            _read_byte(stream)
            _read_byte(stream)
            continue

        raise MidiParseError(f"Unsupported MIDI event status: 0x{status:02x}.")

    return notes, tempos, programs


def _tick_to_seconds(tick: int, tempos: list[tuple[int, int]], ticks_per_beat: int) -> float:
    seconds = 0.0
    last_tick = 0
    current_tempo = tempos[0][1]

    for tempo_tick, tempo in tempos[1:]:
        if tempo_tick >= tick:
            break
        seconds += (tempo_tick - last_tick) * current_tempo / 1_000_000 / ticks_per_beat
        last_tick = tempo_tick
        current_tempo = tempo

    seconds += (tick - last_tick) * current_tempo / 1_000_000 / ticks_per_beat
    return round(seconds, 6)


def _read_exact(stream: BinaryIO, size: int) -> bytes:
    data = stream.read(size)
    if len(data) != size:
        raise MidiParseError("Unexpected end of MIDI data.")
    return data


def _read_u32(stream: BinaryIO) -> int:
    return struct.unpack(">I", _read_exact(stream, 4))[0]


def _read_byte(stream: BinaryIO) -> int:
    data = stream.read(1)
    if not data:
        raise MidiParseError("Unexpected end of MIDI event data.")
    return data[0]


def _read_varlen(stream: BinaryIO) -> int:
    value = 0
    for _ in range(4):
        byte = _read_byte(stream)
        value = (value << 7) | (byte & 0x7F)
        if byte < 0x80:
            return value
    raise MidiParseError("Invalid variable-length MIDI value.")
