"""A full-reply signal check. A quiet interval can trigger review, never a failed turn."""
import numpy as np
import soundfile as sf

FRAME_MS = 10
CUTOFF_DB = -40
REVIEW_MS = 200


def longest_gap(samples, rate, db=CUTOFF_DB):
    """Find the longest quiet run between active frames, ignoring leading/trailing padding."""
    x = np.asarray(samples, dtype=float)
    if x.ndim == 1:
        x = x[:, None]
    n = max(1, round(rate * FRAME_MS / 1000))
    frames = len(x) // n
    if frames < 2 or not np.all(np.isfinite(x)):
        raise ValueError("Incomplete or nonfinite audio")
    rms = np.sqrt(np.mean(x[:frames*n].reshape(frames, -1)**2, axis=1))
    maximum = rms.max()
    if maximum == 0:
        raise ValueError("Silent output")
    active = np.flatnonzero(rms >= maximum * 10**(db / 20))
    if len(active) < 2:
        raise ValueError("Too little active audio")
    k = int(np.diff(active).argmax())
    start, stop = (int(active[k])+1)*n, int(active[k+1])*n
    return {"start_ms": round(start*1000/rate) if stop > start else None,
            "gap_ms": round((stop-start)*1000/rate)}


def measure(path):
    return longest_gap(*sf.read(path))
