# Pronunciation in an in-car speech assistant

Evaluation framework · Draft 3 · 2026-12-29 · US English · [Interactive rubric](rubric/index.html)

**Can a driver make out the full reply on first hearing and understand what it means?** Each pronunciation should fit the person, place and meaning. Use this standard to compare model versions and decide which errors warrant new training data.

## One complete assistant turn

The driver speaks to the car. We have the assistant’s audio and any context available up to that turn. We have no recording of the driver.

A turn ends when the assistant yields the floor or an interruption stops it. Voice activity detection can suggest boundaries. Keep pauses within a reply.

Before review, record the available conversation history, location and any independently known facts. Never reconstruct the driver’s request from the reply.

**Review the full reply.** In this task the transcript and guide are visible. Replay freely and mark problem areas on the waveform. Judge the audio even when the written words seem clear. Report these ratings separately from a blind listening study.

Both parts of the rubric cover the complete reply. A highlighted word or time span locates evidence within that reply. Report the two sets of results separately.

## Human or LLM judgment

A person or an audio-capable model reviews the full reply in context. Give one answer per question and mark every affected word or span. Only a human listener can report their own effort.

| Rule | What the reviewer decides |
|---|---|
| 1 · Pronunciation accuracy | Do the pronunciations fit the context? Are the sounds and stress correct throughout? |
| 2 · Intelligibility | Could the listener make out every word? How much concentration did it take? |
| 3 · Clarity of meaning | Does the reply make sense and leave the driver with a clear interpretation and next action? |

Keep human ratings and model predictions identifiable by source. A single sound can affect several answers. Count the reply once.

### Rule 1 · Pronunciation accuracy

Qualified reviewers check the entire turn against documented pronunciations. Accept dialect and regional variants. Use a personal preference only when documented.

| Check | Question |
|---|---|
| 1.1 Contextual reading | For every word or name that can be pronounced more than one way, did the assistant choose a pronunciation that fits the context? |
| 1.2 Sound accuracy | Is each word pronounced in a valid way, regardless of whether that pronunciation fits the context? |
| 1.3 Word stress | Did the assistant stress the right syllable in each word? |

Using the Texas reading of Houston for Houston Street in Manhattan fails 1.1. Count a separate sound error only if that reading was also mispronounced.

### Rule 2 · Intelligibility

**2.1 Speech clarity.** Could you make out every word the first time you listened?

An unfamiliar drug name can be clear enough to repeat by sound. A pharmacy reviewer can check its pronunciation.

**2.2 Listening effort.** How hard did you have to concentrate to follow the reply?

| Rating | Listener’s experience |
|---|---|
| Low | I could follow it effortlessly. |
| Moderate | I had to concentrate on parts of it. |
| High | I had to concentrate hard to follow it. |

Ask every listener, including those who understood every word. Report the distribution separately. Effort does not change the verdict.

### Rule 3 · Clarity of meaning

| Check | Question |
|---|---|
| 3.1 Coherence | Does the whole reply make sense in this situation? |
| 3.2 Ambiguity | Is it clear which meaning the assistant intended? |
| 3.3 Actionability | If the assistant gave instructions, was it clear what the driver should do? |

A listener could hear every word of “Take 314 Boulevard” and still be unsure what 314 refers to. If the driver’s context leaves competing readings, flag ambiguity. If the reviewer lacks the context that would settle it, choose **Can’t tell**.

Judge actionability by whether the driver can tell what to do next. A factual update with no instruction skips this check.

A clear instruction can still give the wrong destination. Check factual correctness separately when independent evidence exists. Escalate possible harm even if the wording is clear.

### How a turn counts

Score pronunciation accuracy, speech clarity and clarity of meaning. Use **Does not apply** for checks outside the scenario. For **Can’t tell**, name the missing evidence.

Count each turn once. Mark **Fail** if any required check fails. Mark **Pass** if all required checks pass. Otherwise the turn remains unresolved.

We do not rate naturalness separately. A pause or change in tone matters here when it affects pronunciation, understanding or listening effort.

Report **turns passed ÷ turns graded** alongside **turns graded ÷ all turns**. Graded turns have a pass or fail. Show exclusions by reason and compare versions on matched cases.

### How much an error matters

Set each scenario’s risk in advance. Rate each observed error by its worst credible consequence. A high-risk scenario can still have a minor error.

| Severity | Consequence for the driver |
|---|---|
| Minor | Notices the error but understands the message. |
| Moderate | Needs a repeat or correction. |
| Major | Could take the wrong action. |
| Critical | Could take an action that puts someone at risk of harm. |

Record every error and its location. Show diagnostic labels only when needed. Select all that fit, such as a missing sound, substitution, insertion or distortion. Allow an unknown cause. Experts may mark waveform spans and transcribe sounds using the International Phonetic Alphabet.

Report the highest severity per turn. Review each potential critical error individually, especially medication mix-ups and time-sensitive directions.

### What the checks missed

After saving the ratings, offer one optional question on every turn, including passes.

> Was there anything else about how the assistant spoke that stood out to you?

Keep the listener’s words. Investigate recurring patterns before adding a scored check in a new version. The comment leaves the current score unchanged.

## Programmatic checks

Run these checks on the complete recording. Each returns measurements for one reply. They can run without a human rating or a new LLM request. Keep results separate from the reviewer's answers and sample replies independently of these measurements.

| Check | What it measures | What to keep |
|---|---|---|
| Internal pauses | Where does the audio go quiet between spoken parts? | Start, end and duration of each qualifying gap. Exclude padding at either end. |
| Speech without a pause | How long does the assistant continue without a qualifying gap? | Longest uninterrupted stretch and total speech window. A short reply may need no pause. |
| Pronunciation across the reply | How closely does the estimated sound sequence match the complete script? | Estimated IPA, reference, sound differences and reference length. Record missing evidence when comparison is unreliable. |

These measurements describe the recording. A long pause can clarify a direction. A sound difference can reflect an accent, a limited reference or a recognizer error.

### Contextual pronunciation

A possible automated check could use a language model to compare the full transcript, available context and estimated IPA. In “Your resume is attached to the message,” the words “your” and “is attached” point to a document. An estimate of /ɹɪzuːm/ would suggest the verb. The check should identify the conflicting evidence and flag uncertainty if the pronunciation or context is unclear.

This is a proposal. A text model using estimated sounds cannot verify the audio. Keep this signal distinct from the judgment a reviewer makes under 1.1.

## Did the correction help?

For turns with a known intended message, decide in advance which details a listener should recover. Randomly assign each listener either the original or corrected recording of each turn. Hide version labels. Ask what they understood on first hearing. Compare the share who recovered the intended details and the effort ratings across versions.

## Limits on the conclusions

Measure independent human agreement on passes and failures for each check. Then test an audio-capable language model against agreed human labels on held-out cases, using the same evidence. Keep automated flags and disputes about the reference separate from listener judgments.

The current text-to-speech runs screen individual targets in quiet. They cannot establish a full turn verdict. Attributing a failure to dialect recognition requires a separate test with matched spoken requests.
