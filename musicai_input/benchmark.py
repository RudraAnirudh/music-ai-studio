import time
from pathlib import Path
import numpy as np
import pandas as pd
from .io import load_audio
from .metrics import melody_metrics, bootstrap_ci
from .quality import check_quality

METRICS = ["RPA", "RCA", "voicing_recall", "voicing_false_alarm", "overall_accuracy", "mean_abs_cents"]

def run_benchmark(dataset, trackers, sr=22050, limit=None, gate=False):
    """One row per (sample, tracker). gate=True skips recordings that fail the quality gate (and logs them)."""
    rows, skipped = [], []
    for k, s in enumerate(dataset.samples()):
        if limit and k >= limit: break
        if s.f0_hz is None: continue
        y = s.audio if s.audio is not None else load_audio(s.audio_path, sr); fs = s.sr if s.audio is not None else sr
        if gate:
            q = check_quality(y, fs)
            if not q["ok"]: skipped.append((s.id, q["reasons"])); continue
        for name, tr in trackers.items():
            t0 = time.perf_counter(); t, f, _ = tr.predict(y, fs); dt = time.perf_counter() - t0
            rows.append(dict(sample=s.id, singer=s.singer, tracker=name, **melody_metrics(s.f0_times, s.f0_hz, t, f),
                             seconds=dt, audio_seconds=len(y) / fs))
    df = pd.DataFrame(rows); df.attrs["skipped"] = skipped
    return df

def summarize(df):
    """Mean per tracker with 95% bootstrap CI over samples (not frames)."""
    out = []
    for name, g in df.groupby("tracker"):
        r = dict(tracker=name, n_samples=g["sample"].nunique(), n_singers=g["singer"].nunique(), real_time_factor=round((g["seconds"] / g["audio_seconds"]).mean(), 3))
        for m in METRICS:
            lo, hi = bootstrap_ci(g[m].to_numpy()); r[m] = f"{g[m].mean():.3f} [{lo:.3f}, {hi:.3f}]"
        out.append(r)
    return pd.DataFrame(out)

def save(df, out_dir="results"):
    p = Path(out_dir); p.mkdir(parents=True, exist_ok=True); df.to_csv(p / "per_sample.csv", index=False)
    s = summarize(df); (p / "summary.md").write_text(s.to_markdown(index=False) if _has_tabulate() else s.to_string(index=False)); return s

def _has_tabulate():
    try: import tabulate; return True
    except ImportError: return False
