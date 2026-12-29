"""Melody-extraction metrics (same definitions as mir_eval.melody): RPA, RCA, voicing recall / false alarm, overall accuracy."""
import numpy as np

def _nearest(est_t, ref_t, tol):
    j = np.clip(np.searchsorted(est_t, ref_t), 1, len(est_t) - 1)
    j = np.where(np.abs(est_t[j] - ref_t) < np.abs(est_t[j - 1] - ref_t), j, j - 1)
    return j, np.abs(est_t[j] - ref_t) <= tol

def melody_metrics(ref_t, ref_hz, est_t, est_hz, tol_cents=50.0, tol_s=.02):
    ref_t, ref_hz, est_t, est_hz = map(np.asarray, (ref_t, ref_hz, est_t, est_hz)); est_hz = np.nan_to_num(est_hz, nan=0.0)
    j, near = _nearest(est_t, ref_t, tol_s); e = np.where(near, est_hz[j], 0.0)
    rv, ev = ref_hz > 0, e > 0
    both = rv & ev; cents = np.zeros(len(ref_t)); cents[both] = 1200 * np.log2(e[both] / ref_hz[both])
    fold = cents - 1200 * np.round(cents / 1200)
    nv = max(int(rv.sum()), 1); nu = max(int((~rv).sum()), 1)
    return dict(RPA=float(np.sum(both & (np.abs(cents) <= tol_cents)) / nv), RCA=float(np.sum(both & (np.abs(fold) <= tol_cents)) / nv),
                voicing_recall=float(np.sum(rv & ev) / nv), voicing_false_alarm=float(np.sum(~rv & ev) / nu),
                overall_accuracy=float((np.sum(both & (np.abs(cents) <= tol_cents)) + np.sum(~rv & ~ev)) / len(ref_t)),
                mean_abs_cents=float(np.mean(np.abs(cents[both]))) if both.any() else float("nan"))

def bootstrap_ci(values, n=2000, seed=0, alpha=.05):
    v = np.asarray([x for x in values if not np.isnan(x)]); 
    if len(v) < 2: return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed); m = [rng.choice(v, len(v)).mean() for _ in range(n)]
    return float(np.percentile(m, 100 * alpha / 2)), float(np.percentile(m, 100 * (1 - alpha / 2)))
