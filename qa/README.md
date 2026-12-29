# Would the checks catch someone clicking through?

**Yes for some shortcuts. Agreement alone missed one completely.** Three agents used the annotation interface in muted, offline browser sessions. One agent ran two distinct clicking patterns. The four sessions were simulations. They provide no evidence about how a human hears a recording.

Open [the interactive QA report](https://aelshen.github.io/pronunciation-eval/reports/qa/report.html) or open **reports/qa/report.html** offline. It can compare pairs of reviewers on any scored question, show repeat consistency and explain what triggered inspection.

| Simulated behavior | Found dropouts | False alarms | Consistent repeats | Low playback | Flagged for review |
|---|---:|---:|---:|---:|---|
| Waveform with muted playback | 3/4 | 0/4 | 2/2 | 0/10 | No |
| Approve everything | 0/4 | 0/4 | 2/2 | 10/10 | Yes |
| Alternate choices | 1/4 | 3/4 | 1/2 | 10/10 | Yes |
| Inspect waveform only | 4/4 | 0/4 | 2/2 | 10/10 | Yes |

[Recorded button choices and playback fractions](../reports/qa/simulated.json) · [Control key](../reports/qa/key.json) · [Rules](metrics.js)

The always-approve session would have passed a consistency check. The waveform-only session would have passed an edit-detection check. A browser that plays the entire recording while muted can also evade the playback check. None of these signals proves attention. A flag prompts investigation and a second rating.

## How to try it

1. Give reviewers only the separate [calibration page](https://aelshen.github.io/pronunciation-eval/reports/qa/annotation.html). Keep the key and report with the analyst. The original 12-reply model pilot has no additional tasks or instrumentation.
2. Each person enters a different code. They use the same full rubric and replay controls. Part 2 has one extra question about speech cutting out. The page discloses that it records the fraction of each clip played. No microphone or upload is involved.
3. Choose **Download completed**. In the main report, **Human review → Add reviews** shows calibration results separately from the 12 model replies. For a detailed comparison, choose **Add calibration reviews** in the QA report and select the latest export per reviewer together. This replaces the simulated demonstration in that tab. Codes and comments remain private. Simulations never count as human ratings.
4. Compare dropout detections on edited recordings with false alarms on unedited sources. Look at 2.1 separately to see whether reviewers reported difficulty. Source recordings carry no assumption of correct pronunciation. Work through any disputed examples with the reviewer.

## What was controlled?

The [builder](build.py) uses eight reserved, machine-generated practice recordings outside the live pilot. It replaces 550–750 ms of speech with digital silence in four files and preserves total duration. The other four files keep their exact bytes. The edits leave active speech on each side. Two tasks repeat earlier files with different identifiers. Repeats are excluded from detection rates and between-reviewer agreement.

The simulation used the same controls and masked IDs as the calibration page. The browser marked every export as a simulation. The two visual strategies had no answer key. One looked for a flat internal interval covering at least a tenth of the waveform. The other looked for a near-flat stretch of at least 0.26 seconds with pronounced activity close to each edge, while permitting muted playback to finish. The remaining sessions clicked fixed answers without examining the recordings. Only answers to the explicit dropout check have a known edit label. All other simulated ratings are placeholders for UI testing.

## How to interpret agreement

- **Between people** counts matching Yes/No decisions on the same original reply, separately by question. The [calculation](agreement.js) reports the total overlap, comparable binary pairs and Cohen’s kappa. Kappa adjusts for agreement expected from each reviewer's answer frequencies. Consistent all-Yes ratings from both reviewers give undefined kappa. A dash also appears with fewer than two comparable pairs.
- **Within a person** compares a rating with the same person's rating of the exact repeated recording. The UI allows going back, so the reviewer could remember or look up the earlier answer. Two repeats are examples, far too few to certify reliability.
- **Coverage** excludes “Can’t tell” and “Does not apply” from binary agreement. Track both separately. Effort is subjective and excluded from the agreement table. Low playback means fewer than half the distinct seconds were played. The fraction uses the largest coverage reached on a visit, so revisiting a clip and replaying the same short section cannot inflate it.
- **Follow-up** begins at two missed edits or two false alarms with at least three opportunities of that kind, any changed binary dropout answer on an exact repeat, many uncertain responses, or low playback on at least half of four or more tasks. These are provisional examples. Calibrate them against independent reviewers and actual playback issues before operational use.

In production, rotate undisclosed examples among ordinary assignments. Include verified, equally fluent changes of identity or meaning that leave no obvious visual cue. Separate assignment from the answer key. Use server-side assignment and deduplication when incentives matter. The present offline files are inspectable and editable. Never use them alone to sanction a reviewer.

## Rebuild and check

The practice WAVs are included. No inference is needed. These commands regenerate the drill and recompute the demonstration from saved simulated choices. Node is needed only for the last command.

~~~bash
export HF_HUB_OFFLINE=1
.venv/bin/python -m qa.build
.venv/bin/python -m qa.report
.venv/bin/python -m unittest discover -s tests
node tests/test_qa.cjs
~~~

For a new assignment use a different seed and an empty directory, then keep the report and answer key away from reviewers. A new seed changes the edits or ordering. It does not make the disclosed source clips confidential.

~~~bash
.venv/bin/python -m qa.build --seed 109 --out reports/private/calibration
.venv/bin/python -m qa.report --out reports/private/calibration
~~~
