"""Rule-based symbolic composer (demo generator).

It builds a short chord progression and melody from simple music rules, then
renders a WAV with additive synthesis and writes a Standard MIDI File (SMF type 1).
This is NOT a trained neural generation model. It is an honest, steerable
symbolic baseline so the end-to-end flow (controls -> candidates -> feedback)
can be tested and demonstrated.
"""
from __future__ import annotations

import io
import math
import random
import struct
import wave

import numpy as np

SR = 22050

KEYS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
KEY_INDEX = {k: i for i, k in enumerate(KEYS)}
KEY_INDEX.update({"Bb": 10, "Eb": 3, "Db": 1, "Gb": 6, "Ab": 8})
MAJOR = [0, 2, 4, 5, 7, 9, 11]
MINOR = [0, 2, 3, 5, 7, 8, 10]

# Chords as scale-degree offsets (semitones from tonic) for major/minor.
PROGRESSIONS = {
    "major": [[0, 4, 7], [7, 11, 14], [9, 12, 16], [5, 9, 12]],
    "minor": [[0, 3, 7], [8, 12, 15], [3, 7, 10], [10, 14, 17]],
}
GENRE_TEMPO_BAND = {
    "light folk": (80, 100), "ambient": (60, 78), "pop": (100, 120),
    "cinematic": (65, 85), "lo-fi": (70, 90),
}
MOOD_SETTINGS = {
    # valence, arousal, mode, density, brightness, waveform tilt
    "warm": (0.62, 0.35, "major", 0.6, 0.45, 0.8),
    "nostalgic": (0.48, 0.35, "major", 0.5, 0.4, 1.0),
    "calm": (0.55, 0.20, "major", 0.4, 0.35, 0.9),
    "bright": (0.80, 0.68, "major", 0.75, 0.75, 0.7),
    "energetic": (0.72, 0.86, "minor", 0.9, 0.7, 0.6),
    "dark": (0.28, 0.45, "minor", 0.6, 0.3, 1.1),
}


def _midi_hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12.0)


def _add_note(buf: np.ndarray, start_s: float, dur_s: float, midi: float, amp: float,
              instrument: str, brightness: float, rng: random.Random):
    sr = SR
    i0 = int(start_s * sr)
    i1 = min(len(buf), int((start_s + dur_s) * sr))
    if i1 <= i0:
        return
    t = np.arange(i1 - i0) / sr
    f = _midi_hz(midi)
    inst = instrument.lower()

    if inst in ("piano", "synth"):
        harm = [(1, 1.0), (2, 0.45 + 0.25 * brightness), (3, 0.25 * brightness), (4, 0.12 * brightness)]
        env = np.exp(-t * (2.2 if inst == "piano" else 1.2)) * np.minimum(1, t / 0.012)
        wave_ = sum(a * np.sin(2 * np.pi * f * h * t + rng.uniform(0, 6.28)) for h, a in harm)
    elif inst == "guitar":
        # Plucked tone: fast decay, extra upper partials, slight detune.
        harm = [(1, 1.0), (2, 0.5), (3, 0.3), (4, 0.15), (5, 0.08)]
        env = np.exp(-t * 3.8) * np.minimum(1, t / 0.006)
        wave_ = sum(a * np.sin(2 * np.pi * f * h * t) for h, a in harm)
        wave_ += 0.15 * np.sin(2 * np.pi * f * 1.006 * t)
    elif inst in ("strings", "pad"):
        harm = [(1, 0.8), (2, 0.35), (3, 0.2), (4, 0.1)]
        attack = 0.25 if inst == "strings" else 0.12
        env = np.minimum(1, t / attack) * np.clip((dur_s - t) / 0.25, 0, 1)
        wave_ = sum(a * np.sin(2 * np.pi * f * h * 0.998 * t) + a * np.sin(2 * np.pi * f * h * 1.003 * t) * 0.6 for h, a in harm)
    elif inst == "bass":
        env = np.exp(-t * 2.5) * np.minimum(1, t / 0.01)
        wave_ = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)
    elif inst == "flute":
        env = np.minimum(1, t / 0.06) * np.clip((dur_s - t) / 0.08, 0, 1)
        wave_ = np.sin(2 * np.pi * f * t) + 0.18 * np.sin(2 * np.pi * 2 * f * t) + 0.05 * np.sin(2 * np.pi * 3 * f * t)
        wave_ += 0.03 * np.sin(2 * np.pi * 5.6 * t)  # breath-like wobble
    else:  # generic
        env = np.exp(-t * 2.0)
        wave_ = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)

    buf[i0:i1] += (amp * env * wave_).astype(np.float32)


def generate(controls: dict, profile: dict | None = None) -> dict:
    """Generate a short symbolic piece. Returns metadata and WAV/MIDI bytes."""
    mood = str(controls.get("mood", "warm")).lower()
    if mood not in MOOD_SETTINGS:
        mood = "warm"
    valence, arousal, mode, density, brightness, tilt = MOOD_SETTINGS[mood]
    genre = str(controls.get("genre", "light folk")).lower()
    tempo = int(controls.get("tempo", 90))
    tempo = max(50, min(160, tempo))
    key = str(controls.get("key", "C"))
    if key not in KEY_INDEX:
        key = "C"
    tonic = KEY_INDEX[key]
    duration = float(controls.get("duration", 30))
    duration = max(10, min(60, duration))
    instruments = [i for i in controls.get("instruments", ["piano", "strings"]) if isinstance(i, str)]
    instruments = list(dict.fromkeys(instruments))[:6]
    if not instruments:
        instruments = ["piano"]
    seed_val = controls.get("seed")
    seed = int(seed_val) if seed_val is not None else random.randint(1, 999999)
    seed = seed % (2 ** 31)
    rng = random.Random(seed)
    vocal_range = controls.get("vocal_range") if controls.get("use_vocal_range") else None

    # Mode override from mood; minor moods get a minor progression.
    scale = MAJOR if mode == "major" else MINOR
    progression = PROGRESSIONS[mode]
    beat_s = 60.0 / tempo
    bar_s = 4 * beat_s
    bars = max(2, int(math.ceil(duration / bar_s)))
    total_s = bars * bar_s
    n_samples = int(total_s * SR)
    buf = np.zeros(n_samples, np.float32)

    # Song structure: gentle intro bar, main body, short outro tail.
    for bar in range(bars):
        bar_t = bar * bar_s
        chord = progression[bar % len(progression)]
        chord_midi = [48 + tonic + c for c in chord]  # around C3..C4
        # Chords on beat 1 (and beat 3 for brighter/energetic moods).
        pad_instruments = [i for i in instruments if i in ("strings", "pad", "piano", "guitar")]
        if pad_instruments:
            inst = pad_instruments[0]
            _add_note(buf, bar_t, bar_s * 0.98, chord_midi[0], 0.20, inst, brightness, rng)
            _add_note(buf, bar_t, bar_s * 0.98, chord_midi[1], 0.14, inst, brightness, rng)
            _add_note(buf, bar_t, bar_s * 0.98, chord_midi[2], 0.12, inst, brightness, rng)
            if "strings" in instruments:
                _add_note(buf, bar_t, bar_s * 0.98, chord_midi[1] + 12, 0.07, "strings", brightness, rng)
        # Arpeggio pattern for guitar/piano.
        if "guitar" in instruments or "piano" in instruments:
            arp_inst = "guitar" if "guitar" in instruments else "piano"
            steps = 8 if density >= 0.6 else 4
            for k in range(steps):
                if rng.random() > density:
                    continue
                note = chord_midi[(k + bar) % 3] + (12 if k % 4 == 2 else 0)
                _add_note(buf, bar_t + k * bar_s / steps, bar_s / steps * 0.9, note, 0.09, arp_inst, brightness, rng)
        # Bass.
        if "bass" in instruments:
            root = chord_midi[0] - 12
            _add_note(buf, bar_t, beat_s * 1.8, root, 0.24, "bass", brightness, rng)
            _add_note(buf, bar_t + 2 * beat_s, beat_s * 1.6, root, 0.20, "bass", brightness, rng)
        # Drums (simple kick + hat pattern).
        if "drums" in instruments:
            for beat in range(4):
                if beat in (0, 2):
                    _add_note(buf, bar_t + beat * beat_s, 0.16, 36, 0.16, "bass", brightness, rng)
                hat_t = bar_t + beat * beat_s + beat_s * 0.5
                i0 = int(hat_t * SR)
                i1 = min(n_samples, i0 + int(0.04 * SR))
                if i1 > i0:
                    noise = np.array([rng.uniform(-1, 1) for _ in range(i1 - i0)], np.float32)
                    decay = np.exp(-np.arange(i1 - i0) / (0.012 * SR))
                    buf[i0:i1] += (0.035 * noise * decay).astype(np.float32)
        # Melody: one note per beat, chosen from the scale with contour rules.
        melody_inst = next((i for i in instruments if i in ("flute", "piano", "guitar", "synth", "strings")), instruments[0])
        if bar == 0:
            continue  # one-bar intro
        low = 60 + tonic
        high = 72 + tonic
        if vocal_range and vocal_range.get("low_midi") is not None:
            low = max(55, int(round(float(vocal_range["low_midi"]))) )
            high = min(84, int(round(float(vocal_range["high_midi"]))))
            if high - low < 5:
                low, high = 60 + tonic, 72 + tonic
        n_mel = min(4, max(2, int(round(3 + density * 2))))
        for k in range(n_mel):
            if rng.random() > 0.15 + 0.75 * density:
                continue
            # Prefer chord tones: pick from chord tones or adjacent scale notes.
            tone_base = (bar * 0 + 60 + tonic)
            chord_pcs = {(tonic + (c % 12)) % 12 for c in chord}
            candidates = []
            for octv in (0, 12):
                for deg in scale:
                    m = 60 + tonic + deg + octv
                    if low <= m <= high:
                        candidates.append((m, 2 if (m % 12) in chord_pcs else 1))
            if not candidates:
                candidates = [(60 + tonic, 1)]
            weights = [c[1] for c in candidates]
            if k == 0 or k == n_mel - 1:
                weights = [w * (3 if (c[1] == 2) else 1) for w, c in zip(weights, candidates)]
            midi = rng.choices([c[0] for c in candidates], weights=weights, k=1)[0]
            dur = beat_s * rng.choice([0.9, 0.9, 1.9])
            _add_note(buf, bar_t + k * beat_s, dur, midi, 0.20 * (1.0 - 0.25 * tilt), melody_inst, brightness, rng)

    # Soft fade in/out and normalize.
    fade = int(0.02 * SR)
    if n_samples > 2 * fade:
        buf[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
        buf[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    peak = float(np.max(np.abs(buf))) if n_samples else 1.0
    if peak > 0:
        buf = buf / max(peak, 1e-6) * 0.85
        buf = np.tanh(buf * 1.05) * 0.9
    pcm = np.clip(buf, -1, 1)
    wav_buf = io.BytesIO()
    with wave.open(wav_buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((pcm * 32767).astype("<i2").tobytes())

    midi_bytes = _write_midi(tempo, tonic, mode, progression, bars, instruments, density, rng, duration, vocal_range)

    return {
        "seed": seed,
        "controls": {
            "mood": mood, "genre": genre, "tempo": tempo, "key": key, "mode": mode,
            "duration_s": round(total_s, 2), "instruments": instruments,
            "density": density, "use_vocal_range": bool(vocal_range),
            "vocal_range": vocal_range,
        },
        "wav": wav_buf.getvalue(),
        "midi": midi_bytes,
        "meta": {
            "ai_generated": True,
            "engine": "rule-based symbolic composer v0.2 (demo baseline, not a neural model)",
            "disclosure": "AI-generated music. Created by the MUSIC-AI symbolic demo generator.",
        },
    }


def _vlq(value: int) -> bytes:
    value = max(0, int(value))
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(out))


def _track(events: list[tuple[int, bytes]]) -> bytes:
    events = sorted(events, key=lambda e: e[0])
    body = b"".join(_vlq(t - (events[i - 1][0] if i else 0)) + d for i, (t, d) in enumerate(events))
    body += b"\x00\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(body)) + body


def _write_midi(tempo, tonic, mode, progression, bars, instruments, density, rng, duration, vocal_range) -> bytes:
    tpb = 480
    beat_ms = int(60000 / tempo)
    scale = MAJOR if mode == "major" else MINOR

    def channel_events(ch, program, notes):
        ev: list[tuple[int, bytes]] = [(0, bytes([0xC0 | ch, program]))]
        for (start_tick, dur_tick, midi, vel) in notes:
            ev.append((start_tick, bytes([0x90 | ch, midi & 0x7F, vel & 0x7F])))
            ev.append((start_tick + max(1, dur_tick), bytes([0x80 | ch, midi & 0x7F, 0])))
        return _track(ev)

    meta = _track([(0, b"\xff\x51\x03" + struct.pack(">I", beat_ms)[1:]), (0, b"\xff\x58\x04\x04\x02\x18\x08")])

    # Chord pad track
    pad = []
    for bar in range(bars):
        for c in progression[bar % len(progression)]:
            pad.append((bar * 4 * tpb, int(3.9 * tpb), 48 + tonic + c, 64))
    tracks = [meta, channel_events(0, 0, pad)]

    # Bass track
    bass = []
    if "bass" in instruments:
        for bar in range(bars):
            root = 36 + tonic + progression[bar % len(progression)][0]
            bass.append((bar * 4 * tpb, int(1.8 * tpb), root, 80))
            bass.append(((bar * 4 + 2) * tpb, int(1.6 * tpb), root, 70))
    tracks.append(channel_events(1, 33, bass))

    # Melody track
    mel = []
    low, high = 60 + tonic, 72 + tonic
    if vocal_range and vocal_range.get("low_midi") is not None:
        low = max(55, int(round(float(vocal_range["low_midi"]))))
        high = min(84, int(round(float(vocal_range["high_midi"]))))
        if high - low < 5:
            low, high = 60 + tonic, 72 + tonic
    for bar in range(1, bars):
        steps = 4
        for k in range(steps):
            if rng.random() > 0.2 + 0.75 * density:
                continue
            candidates = [(60 + tonic + d + o, 2 if d in (0, 4, 7) else 1) for o in (0, 12) for d in scale
                          if low <= 60 + tonic + d + o <= high]
            if not candidates:
                candidates = [(60 + tonic, 1)]
            weights = [c[1] for c in candidates]
            if k == 0:
                weights = [w * 3 if c[1] == 2 else w for w, c in zip(weights, candidates)]
            midi = rng.choices([c[0] for c in candidates], weights=weights, k=1)[0]
            dur = tpb if rng.random() < 0.75 else tpb * 2
            mel.append(((bar * 4 + k) * tpb, dur, midi, 84))
    tracks.append(channel_events(2, 73 if "flute" in instruments else 0, mel))

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), tpb)
    return header + b"".join(tracks)
