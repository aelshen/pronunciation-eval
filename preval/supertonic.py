"""Run the official preset locally. No automatic downloads, cloning or reference prompts."""
from hashlib import sha256

import numpy as np
import soundfile as sf

from . import ROOT

MODEL = "supertonic-3"
REVISION = "3cadd1ee6394adea1bd021217a0e650ede09a323"


class Supertonic:
    def __init__(self, voice="F1"):
        import onnxruntime
        onnxruntime.disable_telemetry_events()
        from supertonic import TTS

        self.voice = voice
        self.engine = TTS(model=MODEL, model_dir=ROOT / "models" / MODEL, auto_download=False,
                          intra_op_num_threads=2, inter_op_num_threads=1)
        self.style = self.engine.get_voice_style(voice)

    def synth(self, text, out):
        # The SDK samples the initial latent with NumPy. Seed each script independently
        # so resumed and reordered runs receive the same noise as a full run.
        seed = int.from_bytes(sha256(text.encode()).digest()[:4], "big")
        state = np.random.get_state()
        try:
            np.random.seed(seed)
            samples, _ = self.engine.synthesize(text, voice_style=self.style, lang="en",
                                                speed=1.05, total_steps=8)
        finally:
            np.random.set_state(state)
        audio = samples[0]
        if not len(audio) or not np.isfinite(audio).all() or np.max(np.abs(audio)) == 0:
            raise ValueError("Invalid synthesized waveform")
        sf.write(out, audio, self.engine.sample_rate, subtype="PCM_16", format="WAV")
        return {"voice": self.voice, "seed": seed, "steps": 8, "speed": 1.05, "language": "en"}
