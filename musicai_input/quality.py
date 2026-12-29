"""Input quality gate: decide whether a recording is usable BEFORE any analysis."""
import numpy as np

def check_quality(y, sr, min_dur=1.0, clip_frac=.01, silence_db=-50.0, min_snr_db=12.0):
    reasons, dur = [], len(y) / sr
    if dur < min_dur: reasons.append(f"too short ({dur:.1f}s < {min_dur}s)")
    peak = float(np.max(np.abs(y))) if len(y) else 0.0
    clipped = float(np.mean(np.abs(y) >= .99)) if len(y) else 0.0
    rms_db = 20 * np.log10(np.sqrt(np.mean(y ** 2)) + 1e-12) if len(y) else -120.0
    h = int(.03 * sr); frames = [np.sqrt(np.mean(y[i:i + h] ** 2) + 1e-12) for i in range(0, max(len(y) - h, 1), h)]
    snr = float(20 * np.log10(np.percentile(frames, 90) / np.percentile(frames, 10))) if len(frames) > 5 else 0.0
    if rms_db < silence_db: reasons.append(f"too quiet or silent ({rms_db:.0f} dBFS)")
    if clipped > clip_frac: reasons.append(f"clipping ({clipped:.1%} of samples)")
    elif rms_db >= silence_db and snr < min_snr_db: reasons.append(f"noisy or no clear signal (dynamic range {snr:.0f} dB)")
    return dict(ok=not reasons, reasons=reasons, duration_s=round(dur, 2), peak=round(peak, 3), rms_dbfs=round(float(rms_db), 1),
                clipped_fraction=round(clipped, 4), snr_proxy_db=round(snr, 1))
