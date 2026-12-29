"""Pitch trackers behind one interface: predict(y, sr) -> (times_s, f0_hz [nan = unvoiced], confidence)."""
import numpy as np

class YinTracker:
    """Pure-numpy YIN (de Cheveigné & Kawahara, 2002). Baseline; no extra dependencies."""
    name = "yin"
    def __init__(self, hop_s=.01, fmin=65, fmax=1100, thr=.15, gate=.01):
        self.hop_s, self.fmin, self.fmax, self.thr, self.gate = hop_s, fmin, fmax, thr, gate
    def predict(self, y, sr):
        W, tmax, tmin = int(.03 * sr), int(sr / self.fmin), int(sr / self.fmax); N, hop = W + tmax + 1, int(self.hop_s * sr)
        T, F, C = [], [], []
        for s in range(0, len(y) - N, hop):
            x = y[s:s + N].astype(np.float64); T.append((s + N / 2) / sr)
            if np.sqrt(np.mean(x[:W] ** 2)) < self.gate: F.append(np.nan); C.append(0.0); continue
            ex = np.concatenate([[0], np.cumsum(x ** 2)]); ar = np.arange(tmax + 1)
            d = ex[W] + (ex[ar + W] - ex[ar]) - 2 * np.correlate(x[:W + tmax], x[:W], "valid"); d[0] = 0
            cm = np.ones_like(d); cm[1:] = d[1:] * ar[1:] / np.maximum(np.cumsum(d[1:]), 1e-12)
            idx = np.where(cm[tmin:] < self.thr)[0]
            if not len(idx): F.append(np.nan); C.append(0.0); continue
            t = idx[0] + tmin
            while t + 1 <= tmax and cm[t + 1] < cm[t]: t += 1
            tt = float(t)
            if 1 <= t < tmax and cm[t - 1] - 2 * cm[t] + cm[t + 1] != 0:
                tt += .5 * (cm[t - 1] - cm[t + 1]) / (cm[t - 1] - 2 * cm[t] + cm[t + 1])
            F.append(sr / tt); C.append(float(np.clip(1 - cm[t], 0, 1)))
        return np.array(T), np.array(F), np.array(C)

class PyinTracker:
    """probabilistic YIN via librosa (ISC)."""
    name = "pyin"
    def __init__(self, hop_s=.01, fmin=65, fmax=1100): self.hop_s, self.fmin, self.fmax = hop_s, fmin, fmax
    def predict(self, y, sr):
        import librosa
        hop = int(self.hop_s * sr)
        f0, voiced, prob = librosa.pyin(y, fmin=self.fmin, fmax=self.fmax, sr=sr, frame_length=2048, hop_length=hop)
        return librosa.times_like(f0, sr=sr, hop_length=hop), np.where(voiced, f0, np.nan), np.nan_to_num(prob)

class CrepeTracker:
    """CREPE via torchcrepe (MIT). Silence gate added because CREPE can be confident on silence."""
    name = "crepe"
    def __init__(self, hop_s=.01, fmin=65, fmax=1100, model="full", periodicity_thr=.21, silence_db=-60.0, device=None):
        self.hop_s, self.fmin, self.fmax, self.model, self.thr, self.sdb, self.device = hop_s, fmin, fmax, model, periodicity_thr, silence_db, device
    def predict(self, y, sr):
        import torch, torchcrepe
        dev = self.device or ("cuda" if torch.cuda.is_available() else "cpu"); hop = int(self.hop_s * sr)
        a = torch.tensor(y, dtype=torch.float32)[None].to(dev)
        pitch, per = torchcrepe.predict(a, sr, hop, self.fmin, self.fmax, self.model, batch_size=512, device=dev, return_periodicity=True)
        per = torchcrepe.filter.median(per, 3); per = torchcrepe.threshold.Silence(self.sdb)(per, a, sr, hop)
        pitch, per = pitch[0].cpu().numpy(), per[0].cpu().numpy()
        return np.arange(len(pitch)) * hop / sr, np.where(per >= self.thr, pitch, np.nan), per

def available_trackers(include=("yin", "pyin", "crepe")):
    """Instantiate only the trackers whose dependencies are importable."""
    out = {"yin": YinTracker()} if "yin" in include else {}
    for name, cls, mods in (("pyin", PyinTracker, ("librosa",)), ("crepe", CrepeTracker, ("torch", "torchcrepe"))):
        if name not in include: continue
        try:
            for m in mods: __import__(m)
            out[name] = cls()
        except ImportError: print(f"[skip] {name}: missing {mods}")
    return out
