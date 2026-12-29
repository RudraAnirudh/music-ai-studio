from dataclasses import dataclass, field
from typing import Optional
import numpy as np

@dataclass
class Sample:
    id: str
    singer: str = "unknown"
    audio_path: Optional[str] = None
    audio: Optional[np.ndarray] = None          # in-memory audio (synthetic data)
    sr: int = 22050
    f0_times: Optional[np.ndarray] = None       # seconds
    f0_hz: Optional[np.ndarray] = None          # Hz, 0 = unvoiced
    notes: list = field(default_factory=list)   # dicts: onset, offset, midi
    meta: dict = field(default_factory=dict)
