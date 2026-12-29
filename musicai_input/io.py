import wave
import numpy as np

def _read_wav(path):
    with wave.open(str(path), "rb") as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth(); raw = w.readframes(w.getnframes())
    if sw != 2: raise ValueError("Fallback reader supports 16-bit PCM only; install soundfile")
    y = np.frombuffer(raw, "<i2").astype(np.float32) / 32768
    return (y.reshape(-1, ch).mean(1) if ch > 1 else y), sr

def resample(y, fs, sr):
    if fs == sr: return y
    try:
        import librosa
        return librosa.resample(y, orig_sr=fs, target_sr=sr)
    except ImportError:
        n = int(len(y) * sr / fs); return np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y).astype(np.float32)

def load_audio(path, sr=22050):
    """Mono float32 at `sr`."""
    try:
        import soundfile as sf
        y, fs = sf.read(str(path), dtype="float32", always_2d=True); y = y.mean(1)
    except ImportError:
        y, fs = _read_wav(path)
    return resample(y, fs, sr).astype(np.float32)
