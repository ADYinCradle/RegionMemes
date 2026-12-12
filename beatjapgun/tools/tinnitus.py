"""Regenerate the local ringing tone with python -I beatjapgun/tools/tinnitus.py."""
from pathlib import Path

import numpy as np
import soundfile as sf

out = Path(__file__).resolve().parents[1] / "src/main/resources/assets/beatjapgun/sounds"
out.mkdir(exist_ok=True)
rate = 44100
t = np.arange(4 * rate) / rate
phase = 2 * np.pi * (1830 * t + 0.28 * np.sin(2 * np.pi * 1.5 * t))
tone = 0.15 * np.sin(phase) + 0.025 * np.sin(2 * np.pi * 1834 * t)
edge = np.minimum(t, 4 - t)
fade = np.sin(np.minimum(1, edge / 0.035) * np.pi / 2) ** 2
sf.write(out / "tinnitus.ogg", tone * fade, rate, subtype="VORBIS")
