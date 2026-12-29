"""Build the offline annotation page."""
import base64
import io


def annotation_packet(tasks, folder, *, calibration=None):
    """Embed each full recording with its script, context and guide, without model identity or scores."""
    import numpy as np
    import soundfile as sf
    from rubric.build import annotation_page, build

    replies = []
    for task in tasks:
        raw = (folder / task["audio"]).read_bytes()
        samples, rate = sf.read(io.BytesIO(raw), always_2d=True)
        bins = min(500,len(samples))
        edges = np.arange(bins)*len(samples)//bins
        peaks = np.maximum.reduceat(np.abs(samples).max(axis=1),edges)
        if not peaks.max():
            raise ValueError(f"Silent recording {task['turn']}")
        replies.append(dict(turn=task["turn"], version=task["version"], context=task["context"],
                            ref=task["reference"], duration=len(samples)/rate,
                            wave=np.rint(peaks*100/peaks.max()).astype(int).tolist(),
                            audio=base64.b64encode(raw).decode("ascii")))
    if not replies:
        raise ValueError("No eligible replies in this pilot.")
    packet = {"tasks":replies}
    if calibration:
        if calibration not in {"simulation","calibration"}:
            raise ValueError("Unknown calibration source")
        packet["calibration"] = calibration
    return annotation_page(build(packet))
