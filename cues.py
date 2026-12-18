"""Suggest nearby audio attacks for visual cuts in a short demo. No media writes."""
import argparse
import math
import subprocess
import numpy as np
from scipy.signal import find_peaks

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("media")
parser.add_argument("seconds", nargs="+", type=float)
parser.add_argument("--fps", type=float, default=25)
parser.add_argument("--radius", type=float, default=.43)
args = parser.parse_args()
if not all(math.isfinite(x) and x > 0 for x in [args.fps, args.radius]):
    parser.error("fps and radius must be positive")
if not all(math.isfinite(x) and x >= 0 for x in args.seconds):
    parser.error("invalid cut time")

sr, hop, win = 22050, 220, 1024
raw = subprocess.check_output(["ffmpeg", "-v", "error", "-nostdin", "-i",
    args.media, "-map", "0:a:0", "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"])
audio = np.frombuffer(raw, np.float32)
if len(audio) < win:
    parser.error("insufficient audio")
frames = np.lib.stride_tricks.sliding_window_view(audio, win)[::hop]
freq = np.fft.rfftfreq(win, 1 / sr)
window = np.hanning(win)
bands = [(35,150), (150,500), (500,2500), (2500,8000)]
masks = [(freq >= lo) & (freq < hi) for lo, hi in bands]
flux = np.zeros((len(frames), 4))
previous = None
for start in range(0, len(frames), 512):
    spectrum = np.log1p(100 * np.abs(np.fft.rfft(frames[start:start+512] * window)))
    delta = np.maximum(0, np.diff(spectrum, axis=0,
        prepend=spectrum[:1] if previous is None else previous))
    previous = spectrum[-1:]
    for i, mask in enumerate(masks):
        flux[start:start+len(delta), i] = delta[:, mask].mean(axis=1)
flux /= np.maximum(1e-7, np.quantile(flux, .95, axis=0))
strength = np.clip(flux, 0, 4) @ [.45, .22, .18, .15]
peaks, _ = find_peaks(strength, distance=round(.18 * sr / hop), prominence=.28)
times = (peaks * hop + win / 2) / sr
print("target_s -> candidate_s [frame, strength] strongest first")
for target in args.seconds:
    near = np.flatnonzero(abs(times - target) <= args.radius)
    choices = []
    for j in sorted(near, key=lambda j: -strength[peaks[j]])[:3]:
        frame = round(times[j] * args.fps)
        choices.append(f"{frame/args.fps:.3f} [{frame}, {strength[peaks[j]]:.2f}]")
    print(f"{target:.3f} ->", " | ".join(choices) or "no peak")
