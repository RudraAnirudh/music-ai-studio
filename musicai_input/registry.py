"""Licence gate. Nothing is loaded unless its licence is on the allow-list AND has been verified by a human.
Verification is recorded (with evidence URL and date) in ./licences_verified.json for the paper's audit trail."""
import datetime
import json
from pathlib import Path

ALLOWED = {"CC0-1.0", "CC-BY-4.0", "CC-BY-3.0", "MIT", "BSD-2-Clause", "BSD-3-Clause",
           "Apache-2.0", "ISC", "OWN-CONSENTED"}
OVERRIDES = Path("licences_verified.json")

class LicenceError(RuntimeError):
    pass

def entries(overrides_path=OVERRIDES):
    data = json.loads((Path(__file__).parent / "registry.json").read_text())
    p = Path(overrides_path)
    if p.exists():
        for k, v in json.loads(p.read_text()).items():
            if k in data: data[k].update(licence=v["licence"], verified=True, evidence=v["evidence_url"], verified_on=v["date"])
    return data

def check(name, allow_unverified=False, overrides_path=OVERRIDES):
    """Return (ok, reason)."""
    e = entries(overrides_path).get(name)
    if e is None: return False, f"'{name}' is not in the registry; add it with its licence first"
    if e.get("blocked"): return False, f"BLOCKED ({e['licence']}): {e['notes']}"
    if e["licence"] not in ALLOWED: return False, f"licence '{e['licence']}' is not on the allow-list {sorted(ALLOWED)}"
    if not e["verified"] and not allow_unverified:
        return False, f"licence '{e['licence']}' is expected but NOT verified. Read {e['url'] or 'the source'} then call mark_verified()"
    return True, f"OK ({e['licence']})"

def require_ok(name, allow_unverified=False, overrides_path=OVERRIDES):
    ok, why = check(name, allow_unverified, overrides_path)
    if not ok: raise LicenceError(f"{name}: {why}")

def mark_verified(name, licence, evidence_url, path=OVERRIDES):
    """Record that a human read the licence text. `licence` must be an SPDX id on the allow-list."""
    if licence not in ALLOWED: raise LicenceError(f"'{licence}' is not an allowed licence")
    if name not in entries(path): raise LicenceError(f"'{name}' is not in the registry")
    p = Path(path); cur = json.loads(p.read_text()) if p.exists() else {}
    cur[name] = dict(licence=licence, evidence_url=evidence_url, date=datetime.date.today().isoformat())
    p.write_text(json.dumps(cur, indent=2))
