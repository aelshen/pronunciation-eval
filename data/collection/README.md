# Pronunciation learning sample

Use **train/supervision.jsonl** to teach a text reader when to choose a particular reading. Treat **review_only/** as material to label. The sample archive contains no evaluation labels, benchmark audio, development examples from the reader study or driver data. In the source repository, the same files live under data/reading_study and data/collection respectively.

## Training text

There are 48 authored English sentences in 24 pairs. Each meaning has 12 examples. Each line is one complete reply.

- Use `script` as input. The learner sees the words around the written value.
- Supervise the choice with `interpretation` and the target expansion `spoken`. A text-to-text learner can use `expected_reply` as its full target. `contrast` is a valid reading in the other context.
- Keep `group` together. Never give the learner `id`, group, source, filenames, meaning labels or targets as input. IDs can reveal the answer.
- These are authored labels for the number experiment. They teach a choice of wording. They do not establish how people pronounce a name.

In “Your appointment is on 1/3 at noon.” the target is “january third”. In “In 1/3 of a mile you will reach the bridge.” the target is “one third”. Keep the two examples together when sampling. The separate study reserves 8 replies for development and 32 for a paired challenge. The original 415 scripts stay outside training.

## Recordings for review

The 16 English scenarios form eight pairs across names, places, medications, words with different meanings, borrowed words and abbreviated directions. Kokoro-82M (am_michael) rendered only the scripts. Andrea and Madrid each use the same recording in two contexts, giving 14 WAVs. Every row has `approved_for_training: false`. There are no verified personal preferences or clinical labels here.

1. Read one line of `examples.jsonl`. Resolve `audio_path` relative to the manifest. The file digest, sampling rate and duration identify the recording.
2. Listen to the whole reply. `script` is intended wording. `context` is authored. `focus` uses zero-based character offsets with an exclusive end. `intent`, `continuation` and `risk_to_check` describe the task. They make no claim about what a listener heard.
3. Ask the reviewer named by `verify_with` to document acceptable readings and the source of that decision. Keep unknowns unresolved. Collect independent answers, effort, affected words, time spans, a reason and the worst credible consequence. Adjudicate conflicts about identity and risk. A synthetic clip can be wrong.
4. To train a voice, obtain a cleared, verified positive recording of the full reply. Pair failures with a verified correction only after review. Never assume that a machine flag proves a negative or that a pass is a positive.
5. Keep both contexts of a pair together. The proposed split is 10 training and 6 development replies after verification. These recordings share one voice and cannot test speaker generalization. Before further tuning, reserve new identities, templates, locations, speakers and source recordings for a private test.

The full project includes the rubric, scripts and dataset checks. Run `HF_HUB_OFFLINE=1 .venv/bin/python tools/check_dataset.py` there to validate both samples.
