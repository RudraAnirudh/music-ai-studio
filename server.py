#!/usr/bin/env python3
"""MUSIC-AI server: static site + functional JSON API.

Run locally:
    python server.py                     # http://127.0.0.1:8123
    python server.py --port 8123

Deploy (Python host):
    Start command: python server.py
    Environment:   PORT (and optional HOST; when PORT is set, HOST defaults to 0.0.0.0)
    Other env vars: OUTPUT_RETENTION_HOURS (default 24), MAX_OUTPUT_FILES (default 200),
                    PROFILE_RETENTION_DAYS (default 30), RATE_WINDOW_SECONDS (default 300),
                    RATE_LIMIT_ANALYZE (default 10), RATE_LIMIT_GENERATE (default 20),
                    RATE_LIMIT_PROFILE (default 60). Set a limit to 0 to disable it.

Endpoints:
    GET  /api/status
    GET  /api/demo-take                      -> WAV demo take (synthetic, known flat passage)
    POST /api/analyze                        -> multipart WAV upload (audio, optional reference)
    POST /api/recommend                      -> JSON mood + optional vocal range
    POST /api/generate                       -> JSON controls -> WAV + MIDI in data/outputs
    GET/POST/DELETE /api/profile             -> inspectable, editable, deletable profile
    POST /api/feedback                       -> track / interpretation feedback
    GET  /outputs/<file>                     -> generated audio/MIDI

Each browser gets its own profile through an HttpOnly cookie, stored in
data/profiles/<id>.json. No third-party web framework is required.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import secrets
import threading
import time
import traceback
from collections import deque
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = DATA_DIR / "outputs"
PROFILE_DIR = DATA_DIR / "profiles"
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
COOKIE_NAME = "musicai_sid"
SID_RE = re.compile(r"[a-f0-9]{32}")
COOKIE_RE = re.compile(r"(?:^|;\s*)musicai_sid=([a-f0-9]{32})(?:;|$)")
OUTPUT_RE = re.compile(r"[a-f0-9]{12,40}\.(wav|mid|midi)")


def _env_number(name: str, default, cast):
    try:
        return cast(os.environ.get(name, default))
    except (TypeError, ValueError):
        return cast(default)


def _env_port() -> int | None:
    """Return a usable port from $PORT, or None when $PORT is missing or invalid."""
    try:
        port = int(os.environ.get("PORT", ""))
    except (TypeError, ValueError):
        return None
    return port if 1 <= port <= 65535 else None


OUTPUT_RETENTION_HOURS = _env_number("OUTPUT_RETENTION_HOURS", "24", float)
MAX_OUTPUT_FILES = _env_number("MAX_OUTPUT_FILES", "200", int)
PROFILE_RETENTION_DAYS = _env_number("PROFILE_RETENTION_DAYS", "30", float)

# Simple in-memory limits: requests allowed per client in each time window.
RATE_WINDOW_SECONDS = _env_number("RATE_WINDOW_SECONDS", "300", float)
RATE_LIMITS = {
    "analyze": _env_number("RATE_LIMIT_ANALYZE", "10", int),
    "generate": _env_number("RATE_LIMIT_GENERATE", "20", int),
    "profile": _env_number("RATE_LIMIT_PROFILE", "60", int),
}
RATE_BUCKETS: dict[tuple[str, str], deque] = {}

LOCK = threading.Lock()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def default_profile() -> dict:
    return {
        "version": 1,
        "taste": {"liked_genres": {}, "liked_instruments": {}},
        "vocal": {
            "range_low": None, "range_high": None,
            "range_low_midi": None, "range_high_midi": None,
            "comfortable_key": None, "source": None, "updated_at": None,
        },
        "constraints": {"blocked_genres": [], "blocked_artists": []},
        "consents": {"analysis_storage": False, "model_improvement": False, "voice_synthesis": False},
        "history": [],
        "updated_at": now_iso(),
    }


def _profile_path(sid: str) -> Path:
    return PROFILE_DIR / f"{sid}.json"


def load_profile(sid: str) -> dict:
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    path = _profile_path(sid)
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            base = default_profile()
            for key, value in base.items():
                data.setdefault(key, value)
            for key in ("taste", "vocal", "constraints", "consents"):
                if isinstance(data.get(key), dict):
                    for k, v in base[key].items():
                        data[key].setdefault(k, v)
            return data
        except Exception:  # noqa: BLE001 - corrupt profile: fall back to a clean one
            pass
    return default_profile()


def save_profile(sid: str, profile: dict) -> None:
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    profile["updated_at"] = now_iso()
    path = _profile_path(sid)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def cleanup_old_files() -> int:
    """Delete old generated WAV/MIDI files and inactive browser profiles. Return the count removed."""
    removed = 0
    now = time.time()
    with LOCK:
        if OUTPUT_DIR.exists():
            outputs = []
            for p in OUTPUT_DIR.iterdir():
                try:
                    if p.is_file() and OUTPUT_RE.fullmatch(p.name):
                        outputs.append((p.stat().st_mtime, p))
                except OSError:
                    continue
            outputs.sort()
            output_max_age = OUTPUT_RETENTION_HOURS * 3600.0
            expired = [p for mtime, p in outputs if output_max_age > 0 and now - mtime > output_max_age]
            fresh = [p for mtime, p in outputs if not (output_max_age > 0 and now - mtime > output_max_age)]
            if MAX_OUTPUT_FILES > 0 and len(fresh) > MAX_OUTPUT_FILES:
                expired += fresh[:len(fresh) - MAX_OUTPUT_FILES]
            for p in expired:
                try:
                    p.unlink()
                    removed += 1
                except OSError:
                    pass
        if PROFILE_DIR.exists() and PROFILE_RETENTION_DAYS > 0:
            profile_max_age = PROFILE_RETENTION_DAYS * 86400.0
            for p in PROFILE_DIR.iterdir():
                try:
                    if p.is_file() and p.suffix == ".json" and SID_RE.fullmatch(p.stem) and now - p.stat().st_mtime > profile_max_age:
                        p.unlink()
                        removed += 1
                except OSError:
                    pass
    return removed


def check_rate_limit(client: str, group: str) -> int:
    """Record one request for this client and group. Return 0 if allowed, else seconds to wait."""
    limit = RATE_LIMITS.get(group, 0)
    if limit <= 0 or RATE_WINDOW_SECONDS <= 0:
        return 0
    now = time.monotonic()
    key = (client, group)
    with LOCK:
        bucket = RATE_BUCKETS.setdefault(key, deque())
        while bucket and now - bucket[0] >= RATE_WINDOW_SECONDS:
            bucket.popleft()
        if len(bucket) >= limit:
            return max(1, int(RATE_WINDOW_SECONDS - (now - bucket[0])) + 1)
        bucket.append(now)
        if len(RATE_BUCKETS) > 2000:
            stale = [k for k, b in RATE_BUCKETS.items() if not b or now - b[-1] >= RATE_WINDOW_SECONDS]
            for k in stale:
                RATE_BUCKETS.pop(k, None)
    return 0


def parse_int(value, default, lo, hi):
    try:
        return max(lo, min(hi, int(float(value))))
    except (TypeError, ValueError):
        return default


def parse_float(value, default, lo, hi):
    try:
        return max(lo, min(hi, float(value)))
    except (TypeError, ValueError):
        return default


def parse_multipart(body: bytes, content_type: str) -> tuple[dict[str, str], dict[str, tuple[str, bytes]]]:
    """Parse a multipart/form-data body (browsers and test clients send CRLF line breaks).

    Returns (fields, files). fields maps name -> text; files maps name -> (filename, bytes).
    """
    m = re.search(r'boundary=(?:"([^"]+)"|([^;]+))', content_type, re.I)
    if not m:
        raise ValueError("Missing multipart boundary.")
    delimiter = b"--" + (m.group(1) or m.group(2)).strip().encode("latin-1")
    fields: dict[str, str] = {}
    files: dict[str, tuple[str, bytes]] = {}
    for chunk in body.split(delimiter)[1:]:
        if chunk.startswith(b"--"):
            break  # closing boundary
        if chunk.startswith(b"\r\n"):
            chunk = chunk[2:]  # CRLF after the boundary line
        if chunk.endswith(b"\r\n"):
            chunk = chunk[:-2]  # CRLF before the next boundary
        head, sep, data = chunk.partition(b"\r\n\r\n")
        if not sep:
            continue
        disp = re.search(r"Content-Disposition:\s*form-data;([^\r\n]*)", head.decode("utf-8", "replace"), re.I)
        if not disp:
            continue
        params = disp.group(1)
        name_m = re.search(r'name="([^"]*)"', params)
        if not name_m:
            continue
        name = name_m.group(1)
        filename_m = re.search(r'filename="([^"]*)"', params)
        if filename_m:
            files[name] = (filename_m.group(1), data)
        else:
            fields[name] = data.decode("utf-8", "replace").strip()
    return fields, files


class Handler(BaseHTTPRequestHandler):
    server_version = "MUSIC-AI/0.3"
    timeout = 60  # seconds; closes stalled connections

    # ── helpers ──────────────────────────────────────────────────────────
    def _send(self, status: int, body: bytes, content_type: str = "application/json", extra_headers: dict | None = None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store" if content_type.startswith("application/json") else "no-cache")
        if getattr(self, "_set_cookie", False):
            cookie = f"{COOKIE_NAME}={self._sid_value}; Path=/; HttpOnly; SameSite=Lax; Max-Age=15552000"
            if (self.headers.get("X-Forwarded-Proto") or "").lower() == "https":
                cookie += "; Secure"
            self.send_header("Set-Cookie", cookie)
            self._set_cookie = False
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, payload: dict, extra_headers: dict | None = None):
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", extra_headers)

    def _error(self, status: int, message: str):
        self._json(status, {"ok": False, "error": message})

    def _rate_key(self) -> str:
        # Behind a host proxy, the first X-Forwarded-For entry is the client address.
        forwarded = (self.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
        return forwarded or self.client_address[0]

    def _rate_limited(self, group: str) -> bool:
        """Return True (and send a 429 reply) when this client is over the limit."""
        wait = check_rate_limit(self._rate_key(), group)
        if not wait:
            return False
        self._json(
            429,
            {"ok": False, "error": f"Too many requests. Wait {wait} seconds and try again.", "retry_after_seconds": wait},
            {"Retry-After": str(wait)},
        )
        return True

    def _sid(self) -> str:
        """Return this browser's profile id. Create one and set a cookie if missing."""
        if not getattr(self, "_sid_value", None):
            m = COOKIE_RE.search(self.headers.get("Cookie", ""))
            if m:
                self._sid_value = m.group(1)
            else:
                self._sid_value = secrets.token_hex(16)
                self._set_cookie = True
        return self._sid_value

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        if length > 2 * 1024 * 1024:
            raise ValueError("Request body is too large.")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"Invalid JSON body ({exc}).")
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object.")
        return data

    def log_message(self, fmt, *args):  # concise logs
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {self.address_string()} {fmt % args}")

    # ── static files ─────────────────────────────────────────────────────
    def _serve_file(self, path: Path, content_type: str | None = None):
        if not path.is_file():
            self._error(404, "Not found.")
            return
        ctype = content_type or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if path.suffix.lower() == ".wav":
            ctype = "audio/wav"
        elif path.suffix.lower() == ".mid" or path.suffix.lower() == ".midi":
            ctype = "audio/midi"
        data = path.read_bytes()
        self._send(200, data, ctype)

    def _static(self, rel: str):
        rel = rel.lstrip("/")
        if rel == "":
            rel = "index.html"
        target = (BASE_DIR / rel).resolve()
        try:
            target.relative_to(BASE_DIR)
        except ValueError:
            self._error(403, "Forbidden path.")
            return
        # Block access to source, data, engine, and deploy/config files through the static route.
        blocked_dirs = {"musicai_input", "app_core", "data", "scripts", "results", "paper", "__pycache__"}
        blocked_names = {
            "server.py", "requirements.txt", "Procfile", "render.yaml", "Dockerfile",
            ".gitignore", ".python-version", ".env", "licences_verified.json",
        }
        blocked_suffixes = {".py", ".pyc", ".md", ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".lock"}
        parts = target.relative_to(BASE_DIR).parts
        if parts:
            if parts[0] in blocked_dirs or target.name in blocked_names or any(p.startswith(".") for p in parts):
                self._error(403, "Forbidden path.")
                return
            if target.suffix.lower() in blocked_suffixes:
                self._error(403, "Forbidden path.")
                return
            if parts[0] != "assets" and target.suffix.lower() in {".txt", ".sh", ".bat", ".ps1"}:
                self._error(403, "Forbidden path.")
                return
        self._serve_file(target)

    # ── GET ──────────────────────────────────────────────────────────────
    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        route = unquote(parsed.path)
        try:
            if route == "/api/status":
                cleanup_old_files()
                self._json(200, {
                    "ok": True,
                    "name": "MUSIC-AI functional prototype",
                    "version": "0.3.0",
                    "components": {
                        "singing_analysis": "working (YIN pitch tracker + DTW reference alignment + quality gate)",
                        "recommendation": "working (content-based ranking on a 18-track fictional descriptor catalog)",
                        "generation": "working (rule-based symbolic composer, WAV + MIDI output)",
                        "profile": "working (per-browser JSON profile with edit/delete)",
                    },
                    "not_implemented": [
                        "trained CNN/LSTM/Transformer singing models",
                        "neural audio or symbolic (Music Transformer) generation",
                        "licensed music catalog streaming",
                        "pYIN and CREPE live inference (scored offline on vocadito and synthetic tones; the server installs only NumPy, pandas, and SciPy)",
                        "voice cloning (excluded by design)",
                    ],
                    "limitations": "Educational prototype. Outputs are not a substitute for a teacher and make no medical or grading claims.",
                })
                return
            if route == "/api/demo-take":
                from app_core.analysis_core import make_demo_take
                wav = make_demo_take()
                self._send(200, wav, "audio/wav", {"Content-Disposition": 'inline; filename="musicai-demo-take.wav"'})
                return
            if route == "/api/profile":
                sid = self._sid()
                with LOCK:
                    profile = load_profile(sid)
                self._json(200, {"ok": True, "profile": profile})
                return
            if route.startswith("/outputs/"):
                name = Path(route[len("/outputs/"):]).name
                if not re.fullmatch(r"[a-f0-9]{12,40}\.(wav|mid|midi)", name):
                    self._error(400, "Invalid output name.")
                    return
                self._serve_file(OUTPUT_DIR / name)
                return
            if route.startswith("/api/"):
                self._error(404, "Unknown API endpoint.")
                return
            self._static(route)
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            self._error(500, f"Server error: {exc}")

    def do_HEAD(self):  # noqa: N802
        self.do_GET()

    # ── DELETE ───────────────────────────────────────────────────────────
    def do_DELETE(self):  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/api/profile":
            self._error(404, "Unknown API endpoint.")
            return
        if self._rate_limited("profile"):
            return
        scope = (parse_qs(parsed.query).get("scope") or ["all"])[0]
        sid = self._sid()
        with LOCK:
            profile = load_profile(sid)
            if scope == "all":
                profile = default_profile()
            elif scope == "history":
                profile["history"] = []
            elif scope == "vocal":
                profile["vocal"] = default_profile()["vocal"]
            elif scope == "taste":
                profile["taste"] = default_profile()["taste"]
                profile["constraints"] = default_profile()["constraints"]
            else:
                self._error(400, "scope must be all, history, vocal, or taste.")
                return
            save_profile(sid, profile)
        self._json(200, {"ok": True, "profile": profile, "deleted_scope": scope})

    # ── POST ─────────────────────────────────────────────────────────────
    def do_POST(self):  # noqa: N802
        parsed = urlparse(self.path)
        route = parsed.path
        try:
            if route == "/api/analyze":
                if self._rate_limited("analyze"):
                    return
                self._handle_analyze()
            elif route == "/api/recommend":
                self._handle_recommend()
            elif route == "/api/generate":
                if self._rate_limited("generate"):
                    return
                self._handle_generate()
            elif route == "/api/feedback":
                if self._rate_limited("profile"):
                    return
                self._handle_feedback()
            elif route == "/api/profile":
                if self._rate_limited("profile"):
                    return
                self._handle_profile_update()
            else:
                self._error(404, "Unknown API endpoint.")
        except ValueError as exc:
            self._error(400, str(exc))
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            self._error(500, f"Server error: {exc}")

    def _handle_analyze(self):
        ctype = self.headers.get("Content-Type", "")
        if not ctype.lower().startswith("multipart/form-data"):
            raise ValueError("Send the audio as multipart/form-data.")
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            raise ValueError("Empty request body.")
        if length > MAX_UPLOAD_BYTES:
            self._error(413, "Audio upload is too large (limit 25 MB).")
            return
        body = self.rfile.read(length)
        fields, files = parse_multipart(body, ctype)
        if "audio" not in files:
            raise ValueError("Missing audio file field.")
        audio_bytes = files["audio"][1]
        if not audio_bytes:
            raise ValueError("The uploaded audio file is empty.")
        reference_bytes = files.get("reference", ("", b""))[1] or None
        tolerance = parse_float(fields.get("tolerance_cents", "30"), 30.0, 10.0, 150.0)
        save_to_profile = str(fields.get("save_profile", "false")).lower() == "true"

        from app_core.analysis_core import analyze_audio
        report = analyze_audio(audio_bytes, reference_bytes, tolerance)

        if save_to_profile and report.get("ok") and report.get("measured", {}).get("range_low_midi") is not None:
            sid = self._sid()
            m = report["measured"]
            with LOCK:
                profile = load_profile(sid)
                profile["vocal"].update({
                    "range_low": m["range_low"], "range_high": m["range_high"],
                    "range_low_midi": m["range_low_midi"], "range_high_midi": m["range_high_midi"],
                    "comfortable_key": profile["vocal"].get("comfortable_key"),
                    "source": "singing analysis (user consented to save)",
                    "updated_at": now_iso(),
                })
                profile["history"].append({"ts": now_iso(), "type": "analysis", "summary": f"Range {m['range_low']}–{m['range_high']}; in-tune rate {m['in_tune_rate']}"})
                profile["history"] = profile["history"][-50:]
                save_profile(sid, profile)
            report["profile_saved"] = True
        self._json(200, {"ok": True, "report": report})

    def _handle_recommend(self):
        body = self._read_json()
        current = str(body.get("current", "tense")).lower()
        desired = str(body.get("desired", "unwind")).lower()
        limit = parse_int(body.get("limit", 6), 6, 1, 10)
        diversity = parse_float(body.get("diversity", 0.3), 0.3, 0.0, 1.0)
        use_range = bool(body.get("use_vocal_range", False))
        sid = self._sid()
        with LOCK:
            profile = load_profile(sid)
        vocal_range = None
        if use_range and profile["vocal"].get("range_low_midi") is not None:
            vocal_range = {"low_midi": profile["vocal"]["range_low_midi"], "high_midi": profile["vocal"]["range_high_midi"]}
        from app_core.recommender import recommend
        result = recommend(current, desired, limit=limit, diversity=diversity, vocal_range=vocal_range, profile=profile)
        result["vocal_profile_available"] = profile["vocal"].get("range_low_midi") is not None
        self._json(200, {"ok": True, "result": result})

    def _handle_generate(self):
        body = self._read_json()
        controls = {
            "mood": str(body.get("mood", "warm")).lower(),
            "genre": str(body.get("genre", "light folk")).lower(),
            "tempo": parse_int(body.get("tempo", 90), 90, 50, 160),
            "key": str(body.get("key", "C")),
            "duration": parse_int(body.get("duration", 30), 30, 10, 60),
            "instruments": body.get("instruments") if isinstance(body.get("instruments"), list) else ["piano", "strings"],
            "seed": body.get("seed"),
            "use_vocal_range": bool(body.get("use_vocal_range", False)),
        }
        sid = self._sid()
        with LOCK:
            profile = load_profile(sid)
        if controls["use_vocal_range"] and profile["vocal"].get("range_low_midi") is not None:
            controls["vocal_range"] = {"low_midi": profile["vocal"]["range_low_midi"], "high_midi": profile["vocal"]["range_high_midi"]}
        from app_core.generator import generate
        result = generate(controls, profile)
        cleanup_old_files()
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        name = secrets.token_hex(12)
        wav_name, midi_name = f"{name}.wav", f"{name}.mid"
        (OUTPUT_DIR / wav_name).write_bytes(result["wav"])
        (OUTPUT_DIR / midi_name).write_bytes(result["midi"])
        self._json(200, {
            "ok": True,
            "id": name,
            "wav_url": f"/outputs/{wav_name}",
            "midi_url": f"/outputs/{midi_name}",
            "controls": result["controls"],
            "meta": result["meta"],
            "seed": result["seed"],
        })

    def _handle_feedback(self):
        body = self._read_json()
        action = str(body.get("action", "")).lower()
        if action not in {"like", "skip", "too_sad", "block_genre", "interpretation_disagree", "interpretation_agree", "generation_rating"}:
            raise ValueError("Unknown feedback action.")
        sid = self._sid()
        with LOCK:
            profile = load_profile(sid)
            from app_core.recommender import update_taste_from_feedback
            track = body.get("track") if isinstance(body.get("track"), dict) else None
            if action in {"like", "skip", "too_sad", "block_genre"} and track:
                profile = update_taste_from_feedback(profile, track, action)
            entry = {"ts": now_iso(), "type": "feedback", "action": action}
            if track:
                entry["track"] = {"id": track.get("id"), "title": track.get("title"), "genre": track.get("genre")}
            if body.get("interpretation_id"):
                entry["interpretation_id"] = str(body.get("interpretation_id"))[:80]
            if body.get("rating") is not None:
                entry["rating"] = parse_int(body.get("rating"), 3, 1, 5)
            profile["history"].append(entry)
            profile["history"] = profile["history"][-50:]
            save_profile(sid, profile)
        self._json(200, {"ok": True, "profile": profile})

    def _handle_profile_update(self):
        body = self._read_json()
        sid = self._sid()
        with LOCK:
            profile = load_profile(sid)
            if isinstance(body.get("consents"), dict):
                for k in ("analysis_storage", "model_improvement", "voice_synthesis"):
                    if k in body["consents"]:
                        profile["consents"][k] = bool(body["consents"][k])
            if isinstance(body.get("constraints"), dict):
                for k in ("blocked_genres", "blocked_artists"):
                    if isinstance(body["constraints"].get(k), list):
                        profile["constraints"][k] = [str(x)[:80] for x in body["constraints"][k] if isinstance(x, (str, int, float))][:30]
            if isinstance(body.get("taste"), dict):
                for k in ("liked_genres", "liked_instruments"):
                    if isinstance(body["taste"].get(k), dict):
                        profile["taste"][k] = {str(a)[:80]: float(v) for a, v in list(body["taste"][k].items())[:50] if isinstance(v, (int, float))}
            if body.get("pin_preference"):
                entry = {"ts": now_iso(), "type": "profile_edit", "action": "pin", "text": str(body["pin_preference"])[:200]}
                profile["history"].append(entry)
                profile["history"] = profile["history"][-50:]
            save_profile(sid, profile)
        self._json(200, {"ok": True, "profile": profile})


def main():
    parser = argparse.ArgumentParser(description="MUSIC-AI server")
    env_port = _env_port()
    parser.add_argument("--port", type=int, default=env_port or 8123,
                        help="Port to listen on (default: $PORT or 8123)")
    default_host = os.environ.get("HOST") or ("0.0.0.0" if env_port else "127.0.0.1")
    parser.add_argument("--host", default=default_host,
                        help="Host to bind (default: $HOST, or 0.0.0.0 when $PORT is set, else 127.0.0.1)")
    args = parser.parse_args()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    os.chdir(BASE_DIR)  # so relative paths and imports resolve from the site folder
    removed = cleanup_old_files()
    if removed:
        print(f"Startup cleanup: removed {removed} old files.")
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"MUSIC-AI server running at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
