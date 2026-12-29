# Pronunciation in a car assistant

**Can the driver understand the whole reply and act on it?** Compare spoken output, locate a problem in the audio and turn the findings into specific training examples.

[Customer PDF](output/pdf/pronunciation-report.pdf) · [Results and methods](reports/demo/report.md) · [Rubric](FRAMEWORK.md) · [Dataset](data/DATASET.md) · [Validation and limitations](VALIDATION.md) · [Reviewer QA](qa/README.md)

## Open the demo

[Download the repository](https://github.com/aelshen/pronunciation-eval/archive/refs/heads/main.zip), extract it and open **reports/demo/report.html** in a browser. The HTML pages work offline with embedded, machine-generated speech. GitHub displays HTML as source. No installation, account or model downloads are needed to review the examples.

- **Compare voices.** Expand **Play whole replies from all six categories** in Findings. Switch between the noun and verb readings of “resume” or compare Houston in Manhattan and Texas. The examples are separate from the pilot.
- **Hear the issue.** In the report, choose **Timing**. The same navigation instruction passed the word check twice. Its longest internal pause changed from 290 ms to 60 ms. Listen for how the final phrase connects to the turn. Whether this matters to drivers remains a testable question.
- **Rate a few replies.** Open [annotation.html](reports/demo/annotation.html). The header shows 12 available replies and tracks completed or unfinished work. Each task covers a whole reply. Replay freely, mark one or more spans, drag either edge, attach words and add a reason. The question marks and **Rubric** open the decision criteria. A [single practice task](reports/turns/review-one.html) is separate.
- **Add your judgments.** Enter a reviewer code and choose **Download completed** before closing the tab. In [report.html](reports/demo/report.html), choose **Human review → Add reviews** and select that file. **Print / Save PDF** captures the aggregate results. The browser keeps imports in memory and never uploads them. See [the review guide](TURN_EVAL.md) for multiple reviewers and private reports.
- **Stress-test the reviewers.** [Reviewer QA](qa/README.md) shows how an always-approve simulation agreed on both repeats and missed every inserted dropout. A waveform-only simulation found every dropout without playing audio. These were artificial strategies in a separate queue. The model report accepts only the real pilot format.

## What the comparison means

The setting is a speech-to-speech assistant. With no driver recordings, we isolate the output side by asking two neural text-to-speech models to deliver the same 415 English replies. We cannot infer what the driver said or whether the assistant understood it.

| Evidence | What it covers | What we learned |
|---|---|---|
| [Human or audio judge](rubric/README.md) | Context, valid sounds, stress, speech clarity, effort, coherence, ambiguity and actionability | The shared pilot awaits human ratings. Effort is human-only and diagnostic. No LLM judge was run. |
| [Whole-reply measurements](reports/demo/programmatic.jsonl) | Gaps, uninterrupted speech and estimated sounds from start to finish | All 830 replies were timed. Sound comparison was available for 829. Automatic measurements never fill in ratings. |
| [Target-word screen](reports/demo/report.md) | One challenging expression per script, using a draft pronunciation guide | Kokoro flagged 169/415 and Supertonic 3 flagged 251/415. Thresholds were tuned on Kokoro controls. These counts cannot rank driver comprehension. |
| [Learning experiment](data/reading_study/DESIGN.md) | A trained text reader chooses how a written value should be spoken | Complete number pairs rose from 0/16 to [13/16 on Kokoro](reports/learning/kokoro.md) and [12/16 on Supertonic 3](reports/learning/supertonic-3.md). Only 4 original scripts changed. The neural voices stayed fixed. |

## Run locally

Tested on Apple silicon with Python 3.11, uv and ffmpeg. The lock file records the tested packages. Install once in a fresh environment.

~~~bash
uv venv --python 3.11
uv pip install --no-deps -r requirements.txt
.venv/bin/python -m unittest discover -s tests
.venv/bin/python rubric/build.py --check
.venv/bin/python tools/check_dataset.py
~~~

The commands above use the bundled examples. To score new audio, first install the [phone recognizer](https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft) in the default Hugging Face cache. To synthesize the comparison voices, also fetch the two optional voice snapshots. Skip files you already have. Review each model's terms before use.

~~~bash
.venv/bin/hf download facebook/wav2vec2-lv-60-espeak-cv-ft config.json preprocessor_config.json vocab.json pytorch_model.bin --revision ae45363bf3413b374fecd9dc8bc1df0e24c3b7f4
.venv/bin/hf download hexgrad/Kokoro-82M config.json kokoro-v1_0.pth voices/af_heart.pt --revision f3ff3571791e39611d31c381e3a41a3af07b4987 --local-dir models/kokoro
.venv/bin/hf download Supertone/supertonic-3 LICENSE config.json voice_styles/F1.json onnx/tts.json onnx/unicode_indexer.json onnx/duration_predictor.onnx onnx/text_encoder.onnx onnx/vector_estimator.onnx onnx/vocoder.onnx --revision 3cadd1ee6394adea1bd021217a0e650ede09a323 --local-dir models/supertonic-3
export HF_HUB_OFFLINE=1
~~~

**Run a new voice with one command.** Supply one complete WAV per [script ID](data/items.jsonl), for example homograph-read-present.wav. The ID joins audio to the intended words. Do not force an unscripted response onto an unrelated reference. Keep the input folder separate from generated files.

~~~bash
HF_HUB_OFFLINE=1 .venv/bin/python -m preval evaluate --system my-voice --audio-dir /path/to/replies
~~~

**Reproduce the two-voice comparison** with the same command using the built-in names.

~~~bash
HF_HUB_OFFLINE=1 .venv/bin/python -m preval evaluate --system kokoro,supertonic-3
~~~

Both commands build the bank, score the recordings, measure the full replies and write reports/turns/report.html and reports/turns/annotation.html. No paid services are used. Results are cached by system. Use --refresh after changing a built-in voice. A new executable can also be registered in [systems.py](preval/systems.py). On a shared Mac, prefix longer commands with taskpolicy -c utility env.

The [run guide](TURN_EVAL.md) covers optional controlled edits, paired training runs, private labels and rerendering without inference. Model weights and personal exports stay outside version control.

## Sources

The demo uses [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) with af_heart and [Supertonic 3](https://huggingface.co/Supertone/supertonic-3) with F1 via the [Supertonic SDK](https://pypi.org/project/supertonic/). Supertonic 3 uses the [BigScience Open RAIL-M license](https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE). The script sources include draft pronunciations, alternatives and simulated context. See the [CMUdict notice](notices/CMUdict.txt) and [wordfreq](https://github.com/rspeer/wordfreq).
