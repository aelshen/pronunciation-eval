"""Speech systems under test. Each one turns a sentence into a wav file. Add a system by adding an entry to SYSTEMS below."""
import shlex, subprocess
import numpy as np, soundfile as sf
from . import ROOT

class Kokoro:
    """Kokoro-82M, an open text-to-speech model. Its front end also reports the pronunciation it chose, before any audio is made."""
    def __init__(self, voice="af_heart"):
        from kokoro import KModel, KPipeline
        d = ROOT / "models/kokoro"
        model = KModel(repo_id="hexgrad/Kokoro-82M", config=str(d / "config.json"), model=str(d / "kokoro-v1_0.pth")).eval()
        self.pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M", model=model)
        self.voice = str(d / "voices" / f"{voice}.pt")
    def synth(self, text, out):
        audio, chosen = [], []
        for r in self.pipe(text, voice=self.voice):
            audio.append(r.audio.numpy()); chosen.append(r.phonemes)
        sf.write(out, np.concatenate(audio), 24000)
        return {"chosen": " ".join(chosen)}

class Command:
    """Any system that can be run from a shell command with {text} and {out} placeholders."""
    def __init__(self, command): self.command = command
    def synth(self, text, out):
        subprocess.run(self.command.format(text=shlex.quote(text), out=shlex.quote(str(out))), shell=True, check=True, capture_output=True)
        return {}

def espeak():
    from .espeak import ESpeak
    return ESpeak()

def supertonic():
    from .supertonic import Supertonic
    return Supertonic()

SYSTEMS = {
    "supertonic-3": supertonic,
    "espeak-ng": espeak,
    "kokoro": lambda: Kokoro("af_heart"),
    "macos-samantha": lambda: Command("say -v Samantha -o {out} --data-format=LEI16@22050 {text}"),
}

def scored(need="results.jsonl"):
    """Systems with output in runs/. Other folders there (known, judge) are tests, not systems."""
    supplied = {p.parent.name for p in (ROOT/"runs").glob("*/supplied-audio")}
    return [s for s in sorted(set(SYSTEMS) | supplied) if (ROOT / "runs" / s / need).is_file()]
