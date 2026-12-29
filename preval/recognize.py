"""Turn audio into sound sequences. Cached runs need the vocabulary, not the torch runtime."""
import json
import subprocess
from pathlib import Path

import numpy as np

SNAPS = Path.home() / ".cache/huggingface/hub/models--facebook--wav2vec2-lv-60-espeak-cv-ft/snapshots"
SKIP = {"<pad>", "<s>", "</s>", "<unk>", "|"}


class Recognizer:
    def __init__(self):
        self.snap = next(p for p in sorted(SNAPS.iterdir())
                         if (p / "config.json").exists() and (p / "vocab.json").exists())
        self.tokens = {i: t for t, i in json.loads((self.snap / "vocab.json").read_text()).items()}
        self.model = None

    def _forward(self, path):
        import torch
        if self.model is None:
            from transformers import Wav2Vec2ForCTC
            torch.set_num_threads(4)
            self.model = Wav2Vec2ForCTC.from_pretrained(str(self.snap), local_files_only=True).eval()
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ar", "16000", "-ac", "1",
                              "-f", "s16le", "-"], check=True, capture_output=True).stdout
        x = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768
        if len(x) < 400:
            raise ValueError(f"Clip too short to recognize: {path.name}")
        inp = torch.from_numpy((x - x.mean()) / (x.std() + 1e-7))[None]
        with torch.no_grad():
            logits = self.model(inp).logits[0]
            return (torch.log_softmax(logits, -1).numpy().astype(np.float16),
                    logits.argmax(-1).tolist(), len(x) / 16000)

    def analyze(self, path):
        """Keep best tokens, times and probabilities from the same inference."""
        emissions, ids, dur = self._forward(path)
        step, out, at, i = dur / len(ids), [], [], 0
        while i < len(ids):
            j = i
            while j + 1 < len(ids) and ids[j + 1] == ids[i]:
                j += 1
            if self.tokens[ids[i]] not in SKIP:
                out.append(self.tokens[ids[i]])
                at.append(round((i + j + 1) / 2 * step, 3))
            i = j + 1
        return out, at, emissions

    def emissions(self, path):
        return self._forward(path)[0]

    def phones(self, path, times=False):
        phones, at, _ = self.analyze(path)
        return (phones, at) if times else phones
