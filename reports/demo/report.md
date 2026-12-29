# Can drivers follow the complete reply?

We screened scripted text-to-speech replies in quiet. These runs test the output side of a car assistant. They cannot show what it understood from a driver’s speech.

[Open the interactive report and add reviews](report.html) · [Annotate replies](annotation.html)

## Where to investigate

Check medication identities and time-sensitive directions first. Use a qualified reviewer to distinguish an unfamiliar but valid pronunciation from a different drug, destination or instruction. A flag by itself establishes neither a mix-up nor its consequence.

The table counts **target-word flags** on the same scripts for each system. The separate whole-reply checks below include every spoken word and the timing between them.

| Challenge | Kokoro | Supertonic 3 |
|---|---:|---:|
| Meaning in context | 18/100 | 32/100 |
| Numbers & short forms | 37/68 | 46/68 |
| People’s names | 25/55 | 40/55 |
| Place names | 41/78 | 63/78 |
| Drug names | 39/68 | 39/68 |
| Borrowed words | 9/46 | 31/46 |
| **All scripts** | **169/415** | **251/415** |

The word check compares the fit of a draft pronunciation with the recognizer’s best path. It flags a mean penalty above 0.85, an individual sound penalty above 5, or a better fitting listed rival. These settings were selected on Kokoro controls. A flag can reflect a bad key or a recognizer error. This challenge set cannot establish a model ranking for drivers.

On identical scripts, 36 passed the word check only for Supertonic 3 and 118 only for Kokoro. The paired change in passes from Kokoro to Supertonic 3 was -19.8 percentage points (95% interval -25.2 to -14.4, resampling 349 written forms together). The interval covers the mix of scripts. It excludes voice and reference uncertainty.

**Medication review.** The two screens flagged 26 of the same names, with 13 more for Kokoro alone and 13 for Supertonic 3 alone. Only 10/68 scripts include an explicit alternative pronunciation to test. Ask a pharmacy reviewer to confirm identities and alternatives, including a sample that passed both. Use local speakers to verify time-sensitive directions.

On 414 scripts with complete full-reply estimates for both voices, the median edits per reference sound were 0.143 for Kokoro and 0.167 for Supertonic 3. Lower values mean a closer match to the supplied script.

## Human judgments

**No human ratings have been submitted for this version.**

We set aside related practice examples, previously reviewed words and the abbreviation study.

The annotation pilot includes **12 replies** sampled by category and voice, independently of automatic signals. Use it to evaluate the rubric. Its sampling mix cannot estimate the error rate in traffic.

[Annotate the full replies](annotation.html) · [Open the rubric](annotation.html#judgment)

Reviewers see the transcript and can replay the recording. Interpret their clarity and effort ratings as assisted judgments. A separate blind study would be needed to measure what drivers recover unaided.

## Programmatic checks across the whole reply

Every available reply is measured independently of reviewer assignments. None of these observations supplies an answer to a rubric question. Timing uses the waveform alone. The sound comparison reuses stored recognizer output.

| Voice | Timed | With a gap | No gap that long | Median speech window | Median longest stretch between gaps |
|---|---:|---:|---:|---:|---:|
| Kokoro | 415/415 | 17 | 398 | 1770 ms | 1730 ms |
| Supertonic 3 | 415/415 | 0 | 415 | 1670 ms | 1670 ms |

**Internal gaps.** Measure the whole waveform in 10 ms frames. List each stretch of quiet at least 200 ms long below -40 dB relative to the loudest frame. Ignore padding at both ends. The duration threshold is descriptive. Pauses can help comprehension.

**Uninterrupted speech.** Record the longest stretch without a gap of that length and the time between the first and last active frames. A short reply can naturally have no pause.

| Voice | Complete comparisons | Unavailable | Median edits per reference sound |
|---|---:|---:|---:|
| Kokoro | 415/415 | 0 | 0.143 |
| Supertonic 3 | 414/415 | 1 | 0.167 |

**Sound comparison.** Compare the estimated sequence for the entire reply with the closest full script reference. Count the fewest sound additions, removals or replacements after mapping to a shared sound inventory without stress. Divide by the number of reference sounds. The median is the middle score across replies. The reference includes the surrounding sentence and known alternatives for the benchmark word. Dialect, word reductions, incomplete references and recognition errors can all change the distance. An unmapped sound or stale estimate makes the comparison unavailable.

For context-dependent words, the script and prior context help establish what the assistant meant. A distance alone cannot establish that it chose the wrong reading. [Full measurements and timestamps](programmatic.jsonl)

## Separate experiments using the earlier word benchmark

These experiments test what the earlier word checker might overlook. They do not assign whole-reply verdicts.

### Can a word pass with a break in the middle?

We inserted 350 ms of silence inside each of 120 targets that originally passed. The word check flagged 36 edits. The gap check flagged 120 edited replies and 2 original replies. The controls measure whether the checks detect this particular edit. Driver comprehension needs a listening test.

## A period can change the spacing even when the target word passes

**[Play the paired replies and compare their waveforms](timing.html)**

Kokoro kept an internal period in 13 of 18 mid-sentence abbreviations. For each one, we generated the complete reply with and without that marker. We repeated the test with a reference pronunciation supplied. Each pair shares the same sound sequence, voice, style vector, speed and seed.

| Pronunciation plan | Targets passed with period | Passed without | Shorter gap without | Median change |
|---|---:|---:|---:|---:|
| Model choice | 1/13 | 1/13 | 12/13 | -200 ms |
| Reference supplied | 13/13 | 13/13 | 13/13 | -190 ms |

With the reference supplied, **13 of 13 pairs that passed the word check both ways** had a shorter gap without the period. The median change across all reference pairs was -200 ms at −35 dB and -200 ms at −45 dB.

**Turn left on Sunset Blvd. at the light.**
Both clips use the reference for “Boulevard”. [With period · 290 ms](timing.html) · [Without period · 60 ms](timing.html)

This test measures the longest internal quiet interval anywhere in the reply. The interval may move. Some pauses help comprehension. These exploratory re-renders establish a timing change only.

**What to test next**
Give each listener one randomly assigned version. Ask where and when to turn before revealing the script. Compare first-hearing detail recovery, effort and actionability. If listeners lose the qualifier, collect new directions with the same abbreviation inside and at the end of a sentence. Label both the expansion and where the instruction continues. Keep related roads and sentence patterns in one split.

## Can a model learn which number reading fits?

A text reader is a small program that rewrites numbers before the speech model sees a sentence. It learns from labeled sentences when 5/8 should mean “May eighth” or “five eighths” and when five digits represent a code or a quantity. Fixed English rules write out the selected reading. The voice stays fixed. The primary outcome requires the number to pass in **both** contexts for each held-out value.

### Kokoro

48 training replies, 8 development replies and 32 challenge replies. No shared written values or sentence frames.

| Input | Both readings passed | Word checks passed | Mean full-reply edits per sound |
|---|---:|---:|---:|
| Original text | 0/16 | 6/32 | 0.2745 |
| Always date or code | 0/16 | 16/32 | 0.1884 |
| Shuffled labels | 5/16 | 18/32 | 0.1979 |
| Trained on context | 13/16 | 29/32 | 0.0834 |

The reader chose the intended written words in 31/32 sentences. The audio then passed 29/32 word checks. Full-reply distances use 32 comparable replies. On the original bank, the reader changed 4 inputs. The word check gained 3 and lost 0 passes. That comparison is exploratory.

### Supertonic 3

48 training replies, 8 development replies and 32 challenge replies. No shared written values or sentence frames.

| Input | Both readings passed | Word checks passed | Mean full-reply edits per sound |
|---|---:|---:|---:|
| Original text | 0/16 | 2/32 | 0.2541 |
| Always date or code | 0/16 | 15/32 | 0.1958 |
| Shuffled labels | 5/16 | 17/32 | 0.2013 |
| Trained on context | 12/16 | 28/32 | 0.0885 |

The reader chose the intended written words in 31/32 sentences. The audio then passed 28/32 word checks. Full-reply distances use 32 comparable replies. On the original bank, the reader changed 4 inputs. The word check gained 2 and lost 0 passes. That comparison is exploratory.

Training changed the text reader. The voice weights stayed fixed. The test measures a narrow intervention on authored scripts with familiar cues. Confirm listener benefit on new recordings before expanding it.

## What data should we collect?

[Explore the sample and download the reader labels](report.html#dataset) · [Dataset design, splits and verification](<../../data/DATASET.md>)

Only paired number sentences have approved text targets for learning. The separate synthetic recordings cover all six categories and await review. Keep the evaluation replies, reviewer examples and their close variants outside training.

## [Human and audio-judge rubric](<../../rubric/index.html>)

Each reviewer evaluates every word and the meaning of the whole reply. Selected words and time spans locate problems within that one review. An audio judge can answer the same questions except for personal listening effort. A text judge with estimated IPA can suggest a contextual mismatch but cannot report hearing the audio.

The [summary](summary.json) and [turn records](ledger.jsonl) contain analyst information. Share only the annotation page with reviewers.
