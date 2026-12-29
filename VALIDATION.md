# What this evaluation can establish

**Ready to run** on complete scripted replies from a new voice. **Ready to pilot** the assisted rubric with overlapping reviewers. **Open question** whether the measured improvements change what a driver understands on first hearing.

We observe the assistant side of a speech-to-speech system. The controlled run uses two text-to-speech voices to hold content constant. It cannot diagnose whether the input model misunderstood a dialect, a driver’s preferred name or an earlier turn. In free-form speech, first establish the intended content independently of what the recognizer thinks it heard.

## Can someone score a new folder of WAVs?

We ran the [one-command workflow](README.md#run-locally) in clean source directories. Each folder held one WAV per [script](data/prompts.jsonl). Each import used a new system name and started without that voice’s synthesis cache, phone estimates or scores. Both used local FFmpeg and the installed recognizer. The Supertonic run used a fresh Python 3.11 environment with only the WAV-scoring requirements. Neither voice generator was installed in that environment.

| Source of the supplied WAVs | Word flags | Timed replies | Full sound comparisons | Queue |
|---|---:|---:|---:|---:|
| Kokoro | 169/415 | 415/415 | 415/415 | 12 |
| Supertonic 3 | 251/415 | 415/415 | 414/415 | 12 |

Joining by script ID reproduced every audio digest, word decision, timing record and sound comparison in the [reference run](reports/demo/ledger.jsonl), including the unmapped sound in `name-benoit`. Each command wrote an interactive HTML report, a review queue and machine-readable results with zero human ratings. This checks the import and reporting path. We reused existing audio and installed weights. We did not train or evaluate a third voice.

## Coverage audit

Counts come from [the script bank](data/items.jsonl) and [the paired run](reports/demo/report.md). Every pronunciation key is a draft. Categories describe how a script was selected. Reviewers can find problems anywhere in it.

| Challenge | Scripts | What the current set tests | Most important gap |
|---|---:|---|---|
| Names | 55 | 38 allow more than one form | No personal preference audio. Unknown preference cannot be judged as a mismatch. |
| Places | 78 | 75 distinct forms, including Houston Street in New York and Houston in Texas | Local speakers should confirm accepted forms and direction context. |
| Medications | 68 | 10 have an explicit rival pronunciation | Need independent identity review and additional plausible substitutions. A pronunciation flag is insufficient. |
| Meaning in context | 100 | 39 forms. 46 examples emphasize stress | The recognizer drops stress. Review contextual choice, sound validity and stress separately. |
| Borrowed words | 46 | 13 source languages, 37 terms with variants | Validate local and source-language usage. Avoid enforcing an unrelated accent. |
| Numbers and short forms | 68 | 21 abbreviations and only 1 date in the base set | The paired number study adds contexts. Expand dates, times and conflicting units in a new test. |

## A score can be right for the wrong reason

| Shortcut | Evidence or safeguard | Remaining limitation |
|---|---|---|
| Read each spelling the same way every time | The number challenge requires both contexts to pass. A fixed expansion got 0/16 complete pairs on both voices. | A model could memorize these public phrases. Use unseen entities, cue words and frames. |
| Say the benchmark word and lose the rest | Screen the complete sound sequence, review every word and check coherence and actionability. | Full-script sound distance ignores stress and can penalize valid reductions. The assisted verdict requires a reviewer. |
| Insert gaps while preserving the target | Of 120 deliberately inserted 350 ms gaps, the timing check found 120. It also fired on 2 unedited sources. The word check caught 36 edits. | A reported gap may be helpful. Never optimize for zero silence. |
| Delete, truncate or repeat speech | The word check flagged 120/120 omissions, 91/120 truncations and 84/120 repeated starts on edited Kokoro controls. | The controls reuse a voice and cutoff development material. These are edit detection counts, not listener judgments. |
| Treat an unfamiliar variant as an error | Accept documented variants, record guide disputes and review with qualified speakers. | The word screen flagged 10/415 requests for the reference reading and missed 9/319 requested alternatives. A synthesis request is not verified audio truth. |
| Skip hard cases or rely on a majority | Show unresolved coverage, reviewer-specific counts and all safety concerns. Reject duplicate exports and changed scripts. | No population estimate or consensus from a convenient pilot. |

## Can a reviewer get through without listening?

In the [separate QA exercise](qa/README.md), an automated reviewer approved everything. It matched both of its own repeated judgments but missed all four inserted dropouts. A waveform-only strategy found all four with no playback. The first triggered missed-edit and playback checks. The second triggered the playback check. A third strategy played every clip on mute, detected three dropouts and triggered no flags. The exercise exposes limits of each safeguard. None of the simulations supplies a listener judgment.

## How to establish listener relevance

1. Freeze an independent set of new directions, medication notifications, names and everyday controls. Draw from flagged and unflagged replies. Include matched target-pass pairs with a changed pause. Hold out the published examples and their families. Assign one version of each pair to a listener before showing any text.
2. Ask listeners which action, identity or qualifier they understood. Include plausible confusions and an unsure choice. Record effort and requests to repeat. Use simulated tasks in quiet and recorded cabin noise. The existing annotation page remains transcript-visible with unlimited replay for a different panel of reviewers.
3. Compare the complete-turn judgments and each programmatic measurement separately to first-hearing outcomes on the same audio. Report misses on misunderstood replies, false alarms on understood ones, denominators, exclusions and intervals grouped by scenario and listener. Compare with the target-word screen alone. Examine mistakes by locale, risk and voice.
4. For the timing hypothesis, compare recovery of the final qualifier and effort between randomized versions. A shorter gap without better recovery or effort is insufficient grounds to retrain. For medication or real-time route confusions, review individual cases before making a release decision.
5. Keep people, audio judges and automatic screens distinguishable. Calibrate any future audio judge against independent people on new recordings, then report disagreement by criterion and accent. A text judge with estimated phones can suggest a reading mismatch. It cannot report listening effort.

The current evidence establishes sensitivity to specific controlled edits and a narrow change after training. It has yet to establish listener agreement, real-world prevalence or safety. See the [recording plan and training sample](data/DATASET.md).
