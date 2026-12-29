# Can drivers follow the complete reply?

We screened scripted text-to-speech replies in quiet. These runs test the output side of a car assistant. They cannot show what it understood from a driver’s speech.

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
| eSpeak NG | 415/415 | 4 | 411 | 1856 ms | 1846 ms |

**Internal gaps.** Measure the whole waveform in 10 ms frames. List each stretch of quiet at least 200 ms long below -40 dB relative to the loudest frame. Ignore padding at both ends. The duration threshold is descriptive. Pauses can help comprehension.

**Uninterrupted speech.** Record the longest stretch without a gap of that length and the time between the first and last active frames. A short reply can naturally have no pause.

| Voice | Complete comparisons | Unavailable | Median edits per reference sound |
|---|---:|---:|---:|
| Kokoro | 415/415 | 0 | 0.143 |
| eSpeak NG | 386/415 | 29 | 0.286 |

**Sound comparison.** Compare the estimated sequence for the entire reply with the closest full script reference. Count insertions, deletions and substitutions after mapping to a shared sound inventory without stress. Each reply contributes one distance. The reference includes the surrounding sentence and known alternatives for the benchmark word. Dialect, word reductions, incomplete references and recognition errors can all change the distance. An unmapped sound or stale estimate makes the comparison unavailable.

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

## [Human and audio-judge rubric](<../../rubric/index.html>)

Each reviewer evaluates every word and the meaning of the whole reply. Selected words and time spans locate problems within that one review. An audio judge can answer the same questions except for personal listening effort. A text judge with estimated IPA can suggest a contextual mismatch but cannot report hearing the audio.

The [summary](summary.json) and [turn records](ledger.jsonl) contain analyst information. Share only the annotation page with reviewers.
