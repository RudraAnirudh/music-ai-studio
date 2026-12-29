"""Content-based mood-aware recommender over a small demo catalog.

This is a real, deterministic ranking algorithm (not a neural model). The
catalog uses fictional track descriptors, so no copyrighted audio or metadata
is included. Explanations are built from the features used in the score.
"""
from __future__ import annotations

import math

# Descriptor values: valence 0-1 (sad -> happy), arousal 0-1 (calm -> energetic),
# tempo in BPM, brightness 0-1, acoustic 0-1, vocal range in MIDI note numbers.
CATALOG = [
    {"id": "t01", "title": "Paper Lanterns", "artist": "Demo Artist A", "genre": "ambient folk", "tempo": 72, "valence": 0.62, "arousal": 0.22, "brightness": 0.35, "acoustic": 0.9, "instruments": ["guitar", "pad"], "vocal_low": 57, "vocal_high": 76, "glyph": "♪", "color": "#3a2f86", "tags": ["warm", "calm", "unwind", "reflect"]},
    {"id": "t02", "title": "Slow Tide", "artist": "Demo Artist B", "genre": "neo-classical", "tempo": 64, "valence": 0.52, "arousal": 0.15, "brightness": 0.3, "acoustic": 0.95, "instruments": ["piano", "strings"], "vocal_low": 55, "vocal_high": 74, "glyph": "♫", "color": "#1f4d6b", "tags": ["calm", "focus", "reflect", "unwind"]},
    {"id": "t03", "title": "Gold Hour", "artist": "Demo Artist C", "genre": "indie pop", "tempo": 110, "valence": 0.8, "arousal": 0.68, "brightness": 0.68, "acoustic": 0.55, "instruments": ["guitar", "bass", "drums"], "vocal_low": 60, "vocal_high": 79, "glyph": "♩", "color": "#8a4b1e", "tags": ["happy", "lift", "warm", "celebrate"]},
    {"id": "t04", "title": "Neon Steps", "artist": "Demo Artist D", "genre": "synthwave", "tempo": 122, "valence": 0.72, "arousal": 0.9, "brightness": 0.82, "acoustic": 0.15, "instruments": ["synth", "bass", "drums"], "vocal_low": 57, "vocal_high": 78, "glyph": "♬", "color": "#6a1e7a", "tags": ["celebrate", "lift", "dance"]},
    {"id": "t05", "title": "Quiet Room", "artist": "Demo Artist E", "genre": "lo-fi piano", "tempo": 68, "valence": 0.45, "arousal": 0.2, "brightness": 0.28, "acoustic": 0.92, "instruments": ["piano"], "vocal_low": 55, "vocal_high": 72, "glyph": "♭", "color": "#2b3554", "tags": ["reflect", "calm", "focus"]},
    {"id": "t06", "title": "Rain on Glass", "artist": "Demo Artist F", "genre": "dream pop", "tempo": 76, "valence": 0.32, "arousal": 0.3, "brightness": 0.4, "acoustic": 0.6, "instruments": ["guitar", "pad", "bass"], "vocal_low": 57, "vocal_high": 77, "glyph": "♮", "color": "#2a3a6b", "tags": ["sad", "reflect", "calm"]},
    {"id": "t07", "title": "Morning Run", "artist": "Demo Artist G", "genre": "electro pop", "tempo": 118, "valence": 0.82, "arousal": 0.86, "brightness": 0.78, "acoustic": 0.2, "instruments": ["synth", "drums", "bass"], "vocal_low": 60, "vocal_high": 80, "glyph": "♪", "color": "#1e5b52", "tags": ["lift", "focus", "happy"]},
    {"id": "t08", "title": "Hearth", "artist": "Demo Artist H", "genre": "light folk", "tempo": 88, "valence": 0.6, "arousal": 0.35, "brightness": 0.42, "acoustic": 0.95, "instruments": ["guitar", "strings"], "vocal_low": 55, "vocal_high": 74, "glyph": "♫", "color": "#6b3f2a", "tags": ["warm", "reflect", "calm"]},
    {"id": "t09", "title": "Cedar & Rain", "artist": "Demo Artist I", "genre": "world fusion", "tempo": 80, "valence": 0.55, "arousal": 0.28, "brightness": 0.45, "acoustic": 0.85, "instruments": ["flute", "strings", "guitar"], "vocal_low": 57, "vocal_high": 76, "glyph": "♩", "color": "#2f4a3a", "tags": ["focus", "reflect", "calm"]},
    {"id": "t10", "title": "Bright Signal", "artist": "Demo Artist J", "genre": "dance pop", "tempo": 126, "valence": 0.9, "arousal": 0.93, "brightness": 0.88, "acoustic": 0.1, "instruments": ["synth", "drums", "bass"], "vocal_low": 62, "vocal_high": 82, "glyph": "♬", "color": "#7a2a5a", "tags": ["celebrate", "lift", "happy"]},
    {"id": "t11", "title": "Night Bus", "artist": "Demo Artist K", "genre": "ambient electronic", "tempo": 84, "valence": 0.4, "arousal": 0.42, "brightness": 0.35, "acoustic": 0.3, "instruments": ["pad", "synth", "bass"], "vocal_low": 55, "vocal_high": 73, "glyph": "♭", "color": "#2b2f5a", "tags": ["focus", "reflect", "calm"]},
    {"id": "t12", "title": "Sunlit Road", "artist": "Demo Artist L", "genre": "country folk", "tempo": 100, "valence": 0.78, "arousal": 0.55, "brightness": 0.62, "acoustic": 0.88, "instruments": ["guitar", "bass", "drums"], "vocal_low": 57, "vocal_high": 76, "glyph": "♪", "color": "#7a5a1e", "tags": ["happy", "warm", "lift"]},
    {"id": "t13", "title": "Soft Static", "artist": "Demo Artist M", "genre": "shoegaze", "tempo": 92, "valence": 0.38, "arousal": 0.5, "brightness": 0.5, "acoustic": 0.35, "instruments": ["guitar", "pad", "bass"], "vocal_low": 55, "vocal_high": 75, "glyph": "♮", "color": "#4a3a6b", "tags": ["reflect", "sad", "focus"]},
    {"id": "t14", "title": "Lift Off", "artist": "Demo Artist N", "genre": "funk pop", "tempo": 116, "valence": 0.85, "arousal": 0.88, "brightness": 0.75, "acoustic": 0.35, "instruments": ["bass", "drums", "synth"], "vocal_low": 62, "vocal_high": 81, "glyph": "♩", "color": "#8a3a3a", "tags": ["celebrate", "lift", "dance"]},
    {"id": "t15", "title": "Evening Tea", "artist": "Demo Artist O", "genre": "acoustic jazz", "tempo": 86, "valence": 0.58, "arousal": 0.33, "brightness": 0.45, "acoustic": 0.9, "instruments": ["piano", "bass", "flute"], "vocal_low": 55, "vocal_high": 74, "glyph": "♫", "color": "#4a5a2f", "tags": ["warm", "unwind", "reflect"]},
    {"id": "t16", "title": "First Light", "artist": "Demo Artist P", "genre": "cinematic ambient", "tempo": 70, "valence": 0.6, "arousal": 0.3, "brightness": 0.4, "acoustic": 0.8, "instruments": ["strings", "piano", "pad"], "vocal_low": 53, "vocal_high": 74, "glyph": "♬", "color": "#5a4a2f", "tags": ["warm", "focus", "unwind"]},
    {"id": "t17", "title": "Tiny Sparks", "artist": "Demo Artist Q", "genre": "indie folk", "tempo": 104, "valence": 0.7, "arousal": 0.6, "brightness": 0.6, "acoustic": 0.92, "instruments": ["guitar", "drums", "bass"], "vocal_low": 57, "vocal_high": 77, "glyph": "♪", "color": "#3f5a3a", "tags": ["happy", "warm", "lift"]},
    {"id": "t18", "title": "Deep Blue", "artist": "Demo Artist R", "genre": "trip hop", "tempo": 90, "valence": 0.3, "arousal": 0.45, "brightness": 0.3, "acoustic": 0.45, "instruments": ["bass", "pad", "drums"], "vocal_low": 55, "vocal_high": 73, "glyph": "♭", "color": "#20304f", "tags": ["focus", "reflect", "sad"]},
]

# Mood -> (valence target, arousal target) on 0-1 scales.
CURRENT_MOODS = {
    "tense": (0.35, 0.75),
    "sad": (0.25, 0.30),
    "tired": (0.45, 0.25),
    "calm": (0.60, 0.25),
    "happy": (0.80, 0.70),
    "restless": (0.45, 0.75),
}
DESIRED_MOODS = {
    "unwind": (0.58, 0.22),
    "focus": (0.52, 0.35),
    "lift": (0.82, 0.78),
    "reflect": (0.42, 0.28),
    "celebrate": (0.88, 0.88),
    "sleep": (0.50, 0.12),
}


def _clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def recommend(current: str, desired: str, limit: int = 6, diversity: float = 0.3,
              vocal_range: dict | None = None, profile: dict | None = None):
    """Rank the demo catalog for the stated current/desired mood.

    Returns dict with tracks[], explanation fields, confidence labels and
    exploratory flags. Scores are transparent weighted similarities.
    """
    cv, ca = CURRENT_MOODS.get(current, DESIRED_MOODS.get(desired, (0.5, 0.5)))
    tv, ta = DESIRED_MOODS.get(desired, (0.55, 0.4))
    profile = profile or {}
    taste = profile.get("taste", {}) or {}
    blocked = set((profile.get("constraints", {}) or {}).get("blocked_genres", []) or [])
    blocked_artists = set((profile.get("constraints", {}) or {}).get("blocked_artists", []) or [])
    liked_genres = taste.get("liked_genres", {}) or {}
    liked_instruments = taste.get("liked_instruments", {}) or {}

    user_low = user_high = None
    if vocal_range and vocal_range.get("low_midi") is not None and vocal_range.get("high_midi") is not None:
        user_low = float(vocal_range["low_midi"])
        user_high = float(vocal_range["high_midi"])

    scored = []
    for t in CATALOG:
        if t["genre"] in blocked or t["artist"] in blocked_artists:
            continue
        mood_fit = 1.0 - (abs(t["valence"] - tv) * 0.65 + abs(t["arousal"] - ta) * 0.35)
        mood_fit = _clamp(mood_fit)
        tag_bonus = 0.12 if desired in t["tags"] else 0.0
        current_penalty = 0.0
        # Avoid pushing the user further into the state they want to leave.
        if current == "sad" and desired in ("lift", "celebrate") and t["valence"] < 0.45:
            current_penalty = 0.1
        if current == "tense" and desired == "unwind" and t["arousal"] > 0.6:
            current_penalty = 0.12
        taste_bonus = 0.0
        if liked_genres:
            total_like = sum(liked_genres.values()) or 1
            taste_bonus += 0.25 * (liked_genres.get(t["genre"], 0) / total_like)
        if liked_instruments:
            total_inst = sum(liked_instruments.values()) or 1
            for inst in t["instruments"]:
                taste_bonus += 0.08 * (liked_instruments.get(inst, 0) / total_inst)

        range_fit = None
        range_note = None
        if user_low is not None and user_high is not None:
            # How much of the track's vocal range falls inside the user's range (+-2 semitones).
            lo_in = max(t["vocal_low"], user_low - 2)
            hi_in = min(t["vocal_high"], user_high + 2)
            span = max(t["vocal_high"] - t["vocal_low"], 1)
            coverage = _clamp((hi_in - lo_in) / span)
            outside = max(user_low - t["vocal_low"], t["vocal_high"] - user_high, 0)
            range_fit = _clamp(coverage - 0.02 * outside)
            range_note = (
                f"fits your range ({coverage * 100:.0f}% of the melody inside it)"
                if range_fit >= 0.8 else
                f"partly outside your range (about {int(round(outside))} semitones)"
            )

        score = 0.62 * mood_fit + 0.10 * tag_bonus + 0.55 * taste_bonus - current_penalty
        if range_fit is not None:
            score = 0.48 * mood_fit + 0.32 * range_fit + 0.10 * tag_bonus + 0.55 * taste_bonus - current_penalty
        scored.append({"track": t, "score": score, "mood_fit": mood_fit, "range_fit": range_fit,
                       "range_note": range_note, "tag_bonus": tag_bonus})

    scored.sort(key=lambda s: s["score"], reverse=True)

    # Greedy diversity-aware selection: penalize same genre/artist as already picked.
    selected = []
    remaining = scored[:]
    max_len = max(1, int(limit))
    explore_slots = 1 if max_len >= 4 else 0
    main_slots = max_len - explore_slots
    while remaining and len(selected) < main_slots:
        best_i, best_adj = 0, -1e9
        for i, s in enumerate(remaining):
            t = s["track"]
            penalty = 0.0
            for prev in selected:
                pt = prev["track"]
                if pt["genre"] == t["genre"]:
                    penalty += 0.30 * diversity
                if pt["artist"] == t["artist"]:
                    penalty += 0.25 * diversity
                if abs(pt["tempo"] - t["tempo"]) < 10:
                    penalty += 0.10 * diversity
            adj = s["score"] - penalty
            if adj > best_adj:
                best_adj, best_i = adj, i
        selected.append(remaining.pop(best_i))

    # Exploration slot: best remaining item the user probably would not pick
    # (not tagged with the desired mood, or a genre with no likes yet).
    if explore_slots and remaining:
        explore_pool = [s for s in remaining if desired not in s["track"]["tags"] or s["track"]["genre"] not in liked_genres]
        pick_pool = explore_pool or remaining
        pick_pool.sort(key=lambda s: s["score"], reverse=True)
        pick = pick_pool[0]
        pick["exploratory"] = True
        remaining.remove(pick)
        selected.append(pick)

    # Confidence: coarse label based on how close candidates are and absolute fit.
    results = []
    for s in selected:
        t = s["track"]
        exploratory = bool(s.get("exploratory"))
        top_score = selected[0]["score"] if selected else 0
        if exploratory:
            conf = "medium"
        elif s["score"] >= 0.58 and (top_score - s["score"]) < 0.06:
            conf = "high"
        elif s["score"] >= 0.45:
            conf = "medium"
        else:
            conf = "low"
        why_parts = [
            f"{t['tempo']} BPM",
            f"{'low' if t['arousal'] < 0.4 else ('medium' if t['arousal'] < 0.7 else 'high')} energy",
            f"{'acoustic' if t['acoustic'] >= 0.7 else 'produced'} sound",
            ", ".join(t["instruments"]),
        ]
        if exploratory:
            why = (
                f"Exploratory pick: {', '.join(why_parts)}. This {t['genre']} track is outside your stated “{desired}” tag "
                "or your usual genres and is included to widen variety."
            )
        else:
            why = (
                f"{', '.join(why_parts)}. Matched for “{desired}”"
                + (f" after you said you feel “{current}”" if current != desired else "")
                + "."
            )
            if s["range_note"]:
                why += f" Range: {s['range_note']}."
        results.append({
            "id": t["id"], "title": t["title"], "artist": t["artist"], "genre": t["genre"],
            "tempo": t["tempo"], "valence": t["valence"], "arousal": t["arousal"],
            "instruments": t["instruments"], "glyph": t["glyph"], "color": t["color"],
            "tags": t["tags"], "vocal_low": t["vocal_low"], "vocal_high": t["vocal_high"],
            "vocal_range": f"{_name(t['vocal_low'])}–{_name(t['vocal_high'])}",
            "score": round(float(s["score"]), 3),
            "mood_fit": round(float(s["mood_fit"]), 3),
            "range_fit": None if s["range_fit"] is None else round(float(s["range_fit"]), 3),
            "why": why,
            "confidence": conf,
            "exploratory": exploratory,
        })

    return {
        "mood": {"current": current, "desired": desired},
        "tracks": results,
        "catalog_size": len(CATALOG),
        "used_vocal_range": vocal_range,
        "explanation": (
            "Ranked by mood distance (valence and arousal), desired-mood tags, your saved taste feedback, "
            "optional vocal-range fit, then diversity re-ranking with one exploratory slot."
        ),
        "label": "Content-based demo recommender on a fictional descriptor catalog. No audio is streamed.",
    }


def _name(midi: int) -> str:
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return f"{names[int(midi) % 12]}{int(midi) // 12 - 1}"


def update_taste_from_feedback(profile: dict, track: dict | None, action: str) -> dict:
    """Update a profile taste vector from explicit track feedback.

    Actions: like, skip, too_sad, block_genre.
    Explicit feedback outranks behavior; one negative action reduces scores
    but does not permanently ban an item unless the user blocks it.
    """
    taste = profile.setdefault("taste", {})
    genres = taste.setdefault("liked_genres", {})
    insts = taste.setdefault("liked_instruments", {})
    constraints = profile.setdefault("constraints", {})
    constraints.setdefault("blocked_genres", [])
    constraints.setdefault("blocked_artists", [])

    if action == "block_genre" and track:
        if track["genre"] not in constraints["blocked_genres"]:
            constraints["blocked_genres"].append(track["genre"])
    elif track:
        delta = {"like": 1.0, "skip": -0.35, "too_sad": -0.5}.get(action, 0.0)
        genres[track["genre"]] = round(genres.get(track["genre"], 0.0) + delta, 2)
        for inst in track.get("instruments", []):
            insts[inst] = round(insts.get(inst, 0.0) + 0.5 * delta, 2)
        # Keep the map bounded and non-negative so preferences degrade slowly.
        taste["liked_genres"] = {k: max(0.0, v) for k, v in genres.items() if v != 0.0}
        taste["liked_instruments"] = {k: max(0.0, v) for k, v in insts.items() if v != 0.0}
    return profile
