import numpy as np
from .base import Sample

class SyntheticDataset:
    """Offline test data with exact F0 ground truth (harmonic 'voice' tones). For plumbing tests, NOT for results."""
    name = "synthetic"
    def __init__(self, n=6, seed=0, snr_db=None, sr=22050): self.n, self.seed, self.snr, self.sr = n, seed, snr_db, sr
    def samples(self):
        rng = np.random.default_rng(self.seed)
        for k in range(self.n):
            notes = [(i * .7, i * .7 + .55, int(rng.integers(52, 74))) for i in range(6)]; dur = 6 * .7 + .3
            y = np.zeros(int(dur * self.sr), np.float32); t_ref = np.arange(0, dur, .01); f_ref = np.zeros(len(t_ref))
            for on, off, m in notes:
                f = 440 * 2 ** ((m - 69) / 12); i0, i1 = int(on * self.sr), int(off * self.sr); t = np.arange(i1 - i0) / self.sr
                env = np.minimum(1, t / .03) * np.clip((off - on - t) / .03, 0, 1)
                y[i0:i1] += (.2 * env * sum(a * np.sin(2 * np.pi * f * (h + 1) * t) for h, a in enumerate((1, .6, .3, .15)))).astype(np.float32)
                f_ref[(t_ref >= on) & (t_ref < off)] = f
            if self.snr is not None: y += rng.normal(0, np.sqrt(np.mean(y ** 2)) / 10 ** (self.snr / 20), len(y)).astype(np.float32)
            yield Sample(id=f"syn{k}", singer=f"s{k % 3}", audio=y, sr=self.sr, f0_times=t_ref, f0_hz=f_ref,
                         notes=[dict(onset=a, offset=b, midi=m) for a, b, m in notes])
