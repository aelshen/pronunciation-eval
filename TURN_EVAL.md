# Reviewing one spoken reply

Each task is a complete assistant reply, including pauses. The written script represents the assistant's intended words. We have no recording or verified transcript of the driver's request. Only use prior context when supplied.

## See a review in the report

Open [Model evaluation](https://aelshen.github.io/pronunciation-eval/reports/demo/annotation.html) or open **reports/demo/annotation.html** offline. Complete all three parts of any reply, then switch to **Report → Human review** to see it immediately. The completion count tells you how many of the 12 model replies are ready. The optional 10-reply calibration exercise is scored separately.

Before closing the tab, choose **Download completed**. To reopen ratings in [the report](https://aelshen.github.io/pronunciation-eval/reports/demo/report.html#reviews), select **Add reviews**. Select one current download per reviewer for each group you want to replace. You can load model and calibration files together or separately. Identical files selected together count once. Stale replies, conflicting duplicates and simulations are rejected without changing the displayed results. **Remove imported reviews** returns to the ratings from the current tab or saved report.

Use **Print / Save PDF** to preserve a copy. Turn off the browser's headers and footers to keep the local file path out of a shared PDF. The interactive report can replay the original recording and highlight linked spans. It hides reviewer codes and free text. Keep reports with personal ratings, the summary and raw downloads private. Closing the page clears temporary imports. The practice page cannot contribute to the pilot.

**How to read the comparison.** The table replays each review rule on the same rated replies. The first count is how many would have gone to a person, including unresolved cases. The second is how many of that reviewer’s failed replies the rule would have included. Several marked issues on one recording count once. Agreement compares the word flag to the whole-reply grade on resolved replies only. The two checks can flag different things. Test the proposed rule on fresh material before using it to allocate work.

## Collect a pilot

1. After [running a voice](README.md#run-locally), use the generated annotation page. To regenerate it from cached results, use the first command below and specify the same voice names. The builder checks script identities, audio digests, recognizer version and word scoring settings.
2. Give each reviewer the generated annotation.html and a unique pseudonymous code. The Report tab also needs the adjacent report.html and related files. Keep a copy without prior ratings for reviewers. The code identifies the reviewer across exports. Use the numbered header to see which replies are available, in progress or complete. The reply dropdown lists the scripts. The file includes the source script and a draft pronunciation guide. Review the whole reply, even when the guide explains one word.
3. Use Pronunciation accuracy, Intelligibility and Clarity of meaning in order. Replay freely. Rate clarity and effort based on the first impression. The transcript is visible throughout, so this is an assisted judgment.
4. For a problem, select the words, mark one or more spans and explain what changed. Flag a disputed guide separately. A possible medication mix-up or unsafe direction warrants individual review. Record unexpected patterns even on otherwise clear replies.
5. Download completed replies before closing the tab. The browser can preserve progress on a reload within one tab. Keep only the latest download from each reviewer. The single-reply practice page is separate.

~~~bash
export HF_HUB_OFFLINE=1
.venv/bin/python -m preval turns --system kokoro,supertonic-3
.venv/bin/python -m preval turns --system kokoro,supertonic-3 --reviews reviews/turns.jsonl --out reports/private
~~~

For a persistent private report, use the second command after collecting reviews. For several reviewers, concatenate one current JSONL download per person into reviews/turns.jsonl. Use the same voices and runs that produced the packet. A different recording, script, rubric or region can change the reply identifier. Duplicate submissions, stale identifiers and invalid span links are rejected. Keep the report containing free text and reviewer codes private.

## Read the results

The pilot balances categories and voices without using automatic scores. It excludes practice groups and the abbreviation study. It is a check on the instructions and a way to surface issues. A representative estimate needs a separate sample.

| File | What it contains |
|---|---|
| [report.html](https://aelshen.github.io/pronunciation-eval/reports/demo/report.html) | Interactive findings, audio pairs, private import and print view |
| [report.md](reports/demo/report.md) | Assisted review coverage and separate programmatic measurements |
| [programmatic.jsonl](reports/demo/programmatic.jsonl) | One record per output with internal gap times, longest uninterrupted stretch and full-script sound comparison |
| [ledger.jsonl](reports/demo/ledger.jsonl) | One record per output, including availability, sample membership and any imported reviews |
| [summary.json](reports/demo/summary.json) | Per-voice coverage and answer counts. No automatic vote or consensus rule |

A gap is at least 200 ms below −40 dB relative to the strongest 10 ms frame, between active frames. Padding is excluded. Compare sound estimates against the closest full-script reference after converting both to a shared inventory without stress. Count insertions, deletions and substitutions per reference sound. Missing or unmapped evidence is reported separately. Accent, reduction and recognizer mistakes can change the distance. A contextual language-model check is proposed in the framework. The harness makes no language-model judge calls.

## Reproduce the timing check

After the Kokoro run, use the following commands.

~~~bash
export HF_HUB_OFFLINE=1
.venv/bin/python tools/known_answer.py
.venv/bin/python tools/gap_probe.py
.venv/bin/python -m preval turns
~~~

The controlled edits pair each inserted pause with its exact source. The separate [timing demo](https://aelshen.github.io/pronunciation-eval/reports/demo/timing.html) uses mid-sentence abbreviations where Kokoro retained an internal period. It varies the reading and the period independently. Each pair has the same voice, style vector, speed and seed. The reference condition supplies the first listed expansion.

The largest internal gap can move. The experiment measures its duration. To test the effect on a driver, randomly assign a single version to each listener and ask which action they understood before showing a script. Use new directions for confirmation.

## Reproduce the learning experiment

After evaluating both voices locally, run the paired study and rebuild the report. Each voice reuses its own waveforms for identical text. The training program rejects overlap in written values or masked sentence frames. It learns only from the training file.

~~~bash
export HF_HUB_OFFLINE=1
.venv/bin/python tools/check_dataset.py
.venv/bin/python -m preval experiment --system kokoro
.venv/bin/python -m preval experiment --system supertonic-3
.venv/bin/python -m preval turns --system kokoro,supertonic-3
~~~

The final command rebuilds the report from completed runs and any matching studies. Raw human evidence remains local in the private ledger. For a new pair of systems, pass both names to turns with the same order used to create the annotation queue. The demo keeps the two original model runs and all public outputs separate from reports/turns.

## Interpret one person's results

A clear **No** on any required check fails that reply once. A **Can’t tell** leaves it unresolved unless another check failed. The scripts here all contain spoken words and a message, so **Does not apply** on sound accuracy, speech clarity, coherence or ambiguity needs review. Context-dependent readings, multisyllabic stress and actionability can genuinely be inapplicable. Effort is a separate description. Each person's pass fraction uses graded replies and shows coverage. A safety note causes follow-up even on a pass. Neither a machine estimate nor a second reviewer overrides the first person's answers.

## Compare overlapping reviews

When at least two people submit ratings, the HTML and Markdown reports show their overlap per scored question, the number of matching binary decisions, shared negative judgments and Cohen’s kappa where defined. The denominator excludes uncertainty and inapplicable answers. Inspect the counts first, especially in a short pilot. For a check on the same person's consistency, use the separate [reviewer calibration exercise](qa/README.md). Its calibration and simulated records cannot be imported into the model pilot.
