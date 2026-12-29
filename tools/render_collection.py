"""Optional regeneration of the bundled review sample with an installed local voice."""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from preval.dataset import COLLECTION, VOICE, attach_audio, plan, requests
from preval.io import as_lines, write
from preval.systems import Kokoro


def render(out):
    import torch
    torch.set_num_threads(2)
    torch.manual_seed(729)
    voice=Kokoro(VOICE)
    examples=list(plan(requests()))
    clips={}
    with TemporaryDirectory() as root:
        root=Path(root)
        (root/"audio").mkdir()
        for row in examples:
            path=row["audio_path"]
            if path not in clips:
                voice.synth(row["script"],root/path)
                clips[path]=(root/path).read_bytes()
        manifest=[attach_audio(r,root) for r in examples]
    for path,raw in clips.items():
        write(out/path,raw)
    write(out/"examples.jsonl",as_lines(manifest))
    print(f"{len(manifest)} authored contexts, {len(clips)} distinct synthetic recordings. Audio awaits review.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=COLLECTION)
    render(parser.parse_args().out)
