# Pronunciation in an in-car speech assistant

Evaluate one complete spoken reply. Does the pronunciation fit the situation? Can the driver make out the words? Is the intended action clear?

**[Evaluation framework](FRAMEWORK.md)** · [Reviewer guide](rubric/README.md) · [Example results](reports/demo/report.md) · [Run a review](TURN_EVAL.md)

## Try it offline

Download the repository and open [reports/demo/annotation.html](reports/demo/annotation.html) in a browser. GitHub displays the source of HTML files, so open the downloaded copy. The recordings are embedded. Nothing is uploaded.

- **Annotation** offers unlimited playback, the source script, a draft guide and a waveform. Mark several spans, adjust either edge and attach the relevant words to a rating. Go back to revise a reply or download finished reviews.
- **Rubric** separates [human or LLM judgment](FRAMEWORK.md#human-or-llm-judgment) from [programmatic checks](FRAMEWORK.md#programmatic-checks). Each question has a decision table and worked cases with audio. Only people rate their own effort. The programmatic checks never fill in reviewer answers.
- [Practice on one reply](reports/turns/review-one.html) or [compare two versions of a navigation instruction](reports/demo/timing.html). The second demo changes only a punctuation cue within each matched pair.

The pilot uses scripted US English text-to-speech as a controlled test of the output side of a speech-to-speech product. We have no driver speech. A result cannot identify input recognition errors or establish driver comprehension. Model estimates and draft guides need independent review.

## Run locally

Tested on Apple silicon with Python 3.11, ffmpeg and uv. The HTML examples require none of these. For the Python harness, use the recorded package versions without automatic dependency resolution.

~~~bash
uv venv --python 3.11
uv pip install --no-deps -r requirements.txt
export HF_HUB_OFFLINE=1
.venv/bin/python rubric/build.py --check
.venv/bin/python -m unittest discover -s tests
~~~

To score new audio, supply a local snapshot of [the phone recognizer](https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft) in the default Hugging Face cache. For [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), place config.json, kokoro-v1_0.pth and voices/af_heart.pt under models/kokoro/. The eSpeak NG engine comes with espeakng-loader. Model weights and private reviews stay local.

~~~bash
export HF_HUB_OFFLINE=1
.venv/bin/python -m preval all --system kokoro
.venv/bin/python -m preval all --system espeak-ng
.venv/bin/python -m preval turns --system kokoro,espeak-ng
~~~

The first two commands render the same scripts and score a pronunciation of interest in each. The third measures the entire reply, builds an annotation packet and writes reports/turns/report.md. The six categories cover people, places, medicines, words with context-dependent readings, borrowed words, and numbers or short forms. The 415 scripts form a challenge set. Its mix does not estimate road prevalence.

For another model, add one entry to SYSTEMS in [preval/systems.py](preval/systems.py). The command must write a WAV at the supplied path.

~~~python
"my-model": lambda: Command("my-tts --text {text} --out {out}"),
~~~

Run the commands for that system name. Use --refresh when changing a voice. A short --limit preview writes to a separate folder. [The run guide](TURN_EVAL.md) explains exports, evidence files and controlled experiments.

## Materials

- [Script sources](data/src/) and [compiled references](data/items.jsonl) contain the written prompts, accepted readings and plausible alternatives. All pronunciations are drafts.
- [Full rubric](rubric/index.html) and [Markdown criteria](rubric/) describe the same decisions.
- [CMUdict notice](notices/CMUdict.txt) covers dictionary pronunciations. Word frequency features use [wordfreq](https://github.com/rspeer/wordfreq). The examples contain synthesized audio.
