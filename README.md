# Pronunciation in a car assistant

**Can the driver understand the whole reply and act on it?** Compare spoken output, locate a problem in the audio and turn the findings into specific training examples.

**[Open the interactive demo](https://aelshen.github.io/pronunciation-eval/)** · [Customer PDF](https://aelshen.github.io/pronunciation-eval/output/pdf/pronunciation-report.pdf) · [Dataset spec](https://aelshen.github.io/pronunciation-eval/reports/demo/report.html#spec) · [Sample ZIP](https://aelshen.github.io/pronunciation-eval/output/pronunciation-sample.zip)

[Rubric](https://aelshen.github.io/pronunciation-eval/reports/demo/annotation.html#judgment) · [Results and methods](https://aelshen.github.io/pronunciation-eval/reports/demo/report.html#method) · [Reviewer QA](https://aelshen.github.io/pronunciation-eval/reports/qa/report.html) · [Validation and limitations](VALIDATION.md)

**Already have a new model’s recordings?** Use the [recording list](data/prompts.jsonl) and [one-command evaluation](#run-locally). For a customer walkthrough, use the PDF or open the report offline.

## Open the demo

Start with **Report** in the [live demo](https://aelshen.github.io/pronunciation-eval/). Switch to **Annotation** to try a full reply or **Rubric** to see the decision rules. The speech is machine-generated. No installation, account or model downloads are needed.

For offline use, [download the repository](https://github.com/aelshen/pronunciation-eval/archive/refs/heads/main.zip), extract it and open **reports/demo/annotation.html** in a browser. Keep the folder together so the report and sample download work.

- **Compare voices.** Expand **Play whole replies from all six categories** in Findings. Switch between the noun and verb readings of “resume” or compare Houston in Manhattan and Texas. The examples are separate from the pilot.
- **Hear the issue.** In the report, choose **Timing**. The same navigation instruction passed the word check twice. Its longest internal pause changed from 290 ms to 60 ms. Listen for how the final phrase connects to the turn. Whether this matters to drivers remains a testable question.
- **Inspect the data.** In **Training**, compare the original and revised number readings. In **Dataset**, select a written value and download the 48 training labels. Open **Dataset spec** for the labeling rules, sample files and split checks. Use **Methods and results** in the footer to see how to run a new voice.
- **Rate a few replies.** Open [Annotation](https://aelshen.github.io/pronunciation-eval/reports/demo/annotation.html#annotation). The header shows 12 available replies and tracks completed or unfinished work. Each task covers a whole reply. Replay freely, mark one or more spans, drag either edge, attach words and add a reason. The question marks and **Rubric** open the decision criteria. A [single practice task](https://aelshen.github.io/pronunciation-eval/reports/turns/review-one.html) is separate.
- **See your judgments.** Completed replies appear in **Report → Human review**. Enter a reviewer code and choose **Download completed** before closing the tab. Use **Add reviews** to reopen a download or include more reviewers. **Print / Save PDF** captures the aggregate results. The browser keeps imports in memory and never uploads them. See [the review guide](TURN_EVAL.md) for details.
- **Check reviewer consistency.** The [optional calibration exercise](https://aelshen.github.io/pronunciation-eval/reports/qa/annotation.html) has 10 replies with known edits and repeats. Its results appear separately under Human review and never affect model scores. [Reviewer QA](qa/README.md) also shows simulated strategies that can fool individual checks.

## What the comparison means

The setting is a speech-to-speech assistant. With no driver recordings, we isolate the output side by asking two neural text-to-speech models to deliver the same 415 English replies. We cannot infer what the driver said or whether the assistant understood it.

| Evidence | What it covers | What we learned |
|---|---|---|
| [Human or audio judge](rubric/README.md) | Context, valid sounds, stress, speech clarity, effort, coherence, ambiguity and actionability | The shared demo starts with no personal ratings. Effort is human-only and diagnostic. No LLM judge was run. |
| [Whole-reply measurements](reports/demo/programmatic.jsonl) | Gaps, uninterrupted speech and estimated sounds from start to finish | All 830 replies were timed. Sound comparison was available for 829. Automatic measurements never fill in ratings. |
| [Target-word screen](reports/demo/report.md) | One challenging expression per script, using a draft pronunciation guide | Kokoro flagged 169/415 and Supertonic 3 flagged 251/415. Thresholds were tuned on Kokoro controls. These counts cannot rank driver comprehension. |
| [Learning experiment](data/reading_study/DESIGN.md) | A trained text reader chooses how a written value should be spoken | Complete number pairs rose from 0/16 to [13/16 on Kokoro](reports/learning/kokoro.md) and [12/16 on Supertonic 3](reports/learning/supertonic-3.md). Only 4 original scripts changed. The neural voices stayed fixed. |

## Run locally

### Score a folder of WAVs

The [recording list](data/prompts.jsonl) contains 415 complete reply scripts. Render **text** only, plus the provided region if the system supports context. Save each output with the exact **file** name. Keep filenames and reference keys away from the model because some names describe the intended meaning. Keep the input directory separate from generated files. A free-form assistant reply needs its own intended wording and references before this comparison is meaningful.

**One-time setup** on a machine with Python 3.11, uv and FFmpeg on the path. The WAV-only environment leaves out the two voice generators. Install the [phone recognizer](https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft) in the default Hugging Face cache if it is absent. Review model terms before downloading. The following commands assume the repository root.

~~~bash
uv venv --python 3.11
uv pip install -r requirements-audio.txt
.venv/bin/hf download facebook/wav2vec2-lv-60-espeak-cv-ft config.json preprocessor_config.json vocab.json pytorch_model.bin --revision ae45363bf3413b374fecd9dc8bc1df0e24c3b7f4
~~~

**One command per new voice.** Replace the system name and input directory. Choose a fresh lowercase name for each model version. Once installed, the evaluation runs offline without paid services.

~~~bash
HF_HUB_OFFLINE=1 .venv/bin/python -m preval evaluate --system my-voice --audio-dir /path/to/replies
~~~

Open **reports/turns/report.html**. Use **Print / Save PDF** for the customer. The optional `--out reports/turns/my-voice` keeps each run’s report separate. The bundled demo lives in reports/demo.

| Stage | What happens |
|---|---|
| Automated | Rebuild the script bank, require a WAV for every ID, estimate sounds from audio, check a focal reading, measure whole-reply gaps and sound edits, select 12 complete replies for review and build the report. |
| Generated files | report.html contains findings and audio. annotation.html contains the review queue and rubric. report.md, programmatic.jsonl, ledger.jsonl and summary.json support inspection. |
| Requires people | Review whole replies in annotation.html. Download completed ratings and use **Add reviews** in the report. The initial report makes no human judgments. Reviewers can separately complete the optional calibration exercise. |
| Separate studies | The controlled pause test and the reader experiment require new recordings under changed conditions. An imported voice gets its own measurements. The bundled dataset is an example for future training. |

To regenerate a private report from a matching review download without rerunning the recognizer, use the same system name.

~~~bash
HF_HUB_OFFLINE=1 .venv/bin/python -m preval turns --system my-voice --reviews /path/to/reviews.jsonl --out reports/private/my-voice
~~~

### Verify the data without voice weights

~~~bash
export HF_HUB_OFFLINE=1
.venv/bin/python tools/check_dataset.py
.venv/bin/python -m unittest discover -s tests
.venv/bin/python rubric/build.py --check
~~~

The [dataset checker](tools/check_dataset.py) verifies the split, refits the text reader from the training export and checks the sample recordings. The [dataset brief](data/DATASET.md) explains labeling and what to collect next. See [the run guide](TURN_EVAL.md) for review imports, timing controls and training experiments.

### Optional voice generation

To regenerate the original two voices, use the full package list tested on Apple silicon and the same recognizer as above. Skip any snapshots already installed. The optional review sample uses a different Kokoro voice, am_michael. It is already bundled.

~~~bash
uv pip install --no-deps -r requirements.txt
.venv/bin/hf download hexgrad/Kokoro-82M config.json kokoro-v1_0.pth voices/af_heart.pt --revision f3ff3571791e39611d31c381e3a41a3af07b4987 --local-dir models/kokoro
.venv/bin/hf download Supertone/supertonic-3 LICENSE config.json voice_styles/F1.json onnx/tts.json onnx/unicode_indexer.json onnx/duration_predictor.onnx onnx/text_encoder.onnx onnx/vector_estimator.onnx onnx/vocoder.onnx --revision 3cadd1ee6394adea1bd021217a0e650ede09a323 --local-dir models/supertonic-3
HF_HUB_OFFLINE=1 .venv/bin/python -m preval evaluate --system kokoro,supertonic-3
~~~

Results are cached per system and matched to the input audio. Use `--refresh` after changing a built-in voice. A local synthesis executable can also be registered in [systems.py](preval/systems.py). On a shared Mac, prefix long commands with `taskpolicy -c utility env`. Keep model weights and personal exports outside version control.

## Share the public demo

The [hosted demo](https://aelshen.github.io/pronunciation-eval/) runs from a separate **gh-pages** branch. To create a fresh copy for static hosting, run `.venv/bin/python tools/build_site.py output/site` with an empty destination. Publish only its contents. The export checks that the report agrees with the public summary and has no saved ratings or presenter notes. Review the PDF and sample ZIP before publishing a replacement. Keep reports/private, reviews and model files on your machine.

## Sources

The demo uses [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) with af_heart and [Supertonic 3](https://huggingface.co/Supertone/supertonic-3) with F1 via the [Supertonic SDK](https://pypi.org/project/supertonic/). Supertonic 3 uses the [BigScience Open RAIL-M license](https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE). The script sources include draft pronunciations, alternatives and simulated context. See the [CMUdict notice](notices/CMUdict.txt) and [wordfreq](https://github.com/rspeer/wordfreq).
