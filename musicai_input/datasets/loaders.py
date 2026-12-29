"""Dataset loaders. Every loader passes through the licence gate first."""
from pathlib import Path
import numpy as np
import pandas as pd
from ..registry import require_ok
from .base import Sample

def _read_f0_csv(path):
    df = pd.read_csv(path, header=None, names=["t", "f"]).apply(pd.to_numeric, errors="coerce").dropna()
    return df["t"].to_numpy(), np.clip(df["f"].to_numpy(), 0, None)   # negatives/0 -> unvoiced

class VocaditoDataset:
    """vocadito via mirdata. NOT run against the real download in the authoring environment (no network):
    in Colab, run the 'inspect' cell and fix attribute names here if mirdata differs."""
    name = "vocadito"
    def __init__(self, data_home=None, download=False, allow_unverified=False):
        require_ok("vocadito", allow_unverified)
        import mirdata
        self.ds = mirdata.initialize("vocadito", data_home=data_home)
        if download: self.ds.download()
    def samples(self):
        for tid in self.ds.track_ids:
            tr = self.ds.track(tid); f0 = getattr(tr, "f0", None)
            if f0 is None: continue
            hz = np.asarray(f0.frequencies, float); v = getattr(f0, "voicing", None)
            if v is not None: hz = np.where(np.asarray(v) > 0, hz, 0.0)
            notes = []; nd = getattr(tr, "notes_a1", None) or getattr(tr, "notes", None)
            if nd is not None and hasattr(nd, "intervals"):
                notes = [dict(onset=float(a), offset=float(b), midi=float(69 + 12 * np.log2(max(p, 1e-6) / 440)))
                         for (a, b), p in zip(nd.intervals, nd.pitches)]
            yield Sample(id=str(tid), singer=str(getattr(tr, "singer_id", tid)), audio_path=tr.audio_path,
                         f0_times=np.asarray(f0.times, float), f0_hz=hz, notes=notes)

class FolderDataset:
    """Your own consented recordings. manifest.csv columns: id,audio,singer,consent_id[,f0_csv]  (paths relative to the manifest).
    f0_csv: two columns (time_s, hz), 0 = unvoiced. A row without consent_id is rejected."""
    name = "own_recordings"
    def __init__(self, manifest, allow_unverified=False):
        require_ok("own_recordings", allow_unverified)
        self.manifest = Path(manifest); self.df = pd.read_csv(self.manifest, dtype=str).fillna("")
        missing = [c for c in ("id", "audio", "singer", "consent_id") if c not in self.df.columns]
        if missing: raise ValueError(f"manifest missing columns: {missing}")
        bad = self.df[self.df["consent_id"].str.strip() == ""]
        if len(bad): raise ValueError(f"consent_id missing for: {list(bad['id'])}. Do not use unconsented recordings.")
    def samples(self):
        base = self.manifest.parent
        for r in self.df.to_dict("records"):
            s = Sample(id=r["id"], singer=r["singer"], audio_path=str(base / r["audio"]), meta=dict(consent_id=r["consent_id"]))
            if r.get("f0_csv"): s.f0_times, s.f0_hz = _read_f0_csv(base / r["f0_csv"])
            yield s
