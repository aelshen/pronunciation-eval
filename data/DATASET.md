# What should the model learn from?

[Download the sample](https://aelshen.github.io/pronunciation-eval/output/pronunciation-sample.zip) · [Browse the pairs in the report](https://aelshen.github.io/pronunciation-eval/reports/demo/report.html#dataset) · [Field guide](collection/README.md)

Start with **two different problems**. A written value can need a different spoken form in a different context. A spoken instruction can also break in the wrong place even when every word is correct. A list of words with one pronunciation per word cannot teach either distinction.

## What exists today

| Material | Contents | Permitted use |
|---|---|---|
| [Training sample](reading_study/supervision.jsonl) | 48 authored English replies in 24 pairs. Each has a sentence, written value, intended meaning, expansion, competing reading and full spoken text. | Train the text reader. No driver data or recordings. |
| [Development](reading_study/dev.tsv) | 8 additional replies | Check implementation and tune on future iterations. |
| [Paired challenge](reading_study/challenge.tsv) | 32 replies about 16 other values | Evaluate a frozen reader. These public prompts have been inspected. Retire them from any claim of a new blind test. |
| [Review sample](collection/examples.jsonl) · [Recordings](collection/audio) | 16 authored contexts in 8 pairs across all six categories. Kokoro produced 14 distinct WAVs. | Review only. The planned split is 10 training and 6 development replies after verification. One synthetic speaker cannot demonstrate generalization to other speakers. |
| [Original challenge](items.jsonl) | 415 scripts with draft keys | Compare systems and find hypotheses. Exclude these words, recordings and close rewrites from training. |

The [paired study](reading_study/DESIGN.md) already trained a small component of the speech pipeline. With unchanged voice weights, both readings passed the word check for [13/16 values on Kokoro](../reports/learning/kokoro.md) and [12/16 on Supertonic 3](../reports/learning/supertonic-3.md), up from 0/16 for both. The fixed reader also passed 0/16. Shuffling the labels gave 5/16 for each voice. This is evidence that paired labels can change this measurement. It leaves open whether listeners benefit.

## How to use the sample

**Train the number reader.** Each group has two complete replies with the same spelling. For example, “Your appointment is on 1/3 at noon.” takes “january third”. “In 1/3 of a mile you will reach the bridge.” takes “one third”. Use only the script at prediction time. The learner uses the spoken label at training time to learn which nearby words favor each choice. The IDs, contrasts, group names and file paths are for auditing. The reader sees none of them.

**Collect the next labels.** The [collection plan](collection/requests.psv) marks each contrast in brackets. The [manifest](collection/examples.jsonl) links the full recording to the script, character offsets, intended meaning, available context, risk to investigate and required reviewer. The speaker received just the script. For Andrea and Madrid the two contexts deliberately reuse identical audio. Neither context demonstrates that the speaker used a preference or location.

**Decide what can enter training.** Require a verified target, permission to use the recording and agreement on the intended meaning. Have independent reviewers mark problem spans in the whole utterance. Resolve disputed names and credible substitutions with the qualified reviewer. Retain a corrected full reply as the positive label and the original failure as a contrast only if the diagnosis is confirmed. Keep uncertain cases in the review queue. The current synthetic examples have no human verdicts. Their proposed allocations do not add to the 48 training labels.

## From findings to the next delivery

**First delivery.** Verify medicine names and navigation cues, including replies that passed. For each confirmed gap, deliver a group of new full replies with the intended meaning, accepted audio, a close alternative and a control that should stay unchanged. Include a correction only for independently confirmed errors.

Word checks cover a single expression. Pilot judgments cover the whole reply. Agreement on a flag does not tell us whether both checks found the same problem.

| Evidence to investigate | New data and labels | What should improve on unseen replies? |
|---|---|---|
| **Medication identity** | Collect fictional notifications for new drug names, plausible confusions and ordinary controls. Audit passes as well as flags. Have a pharmacist verify identity, acceptable variants and genuine alternatives. | More listeners identify the intended item without a written hint. Review each credible substitution separately, even if the average improves. |
| **Timing in directions** | Record the same road name abbreviated before a timing cue, at the end and written out. Mark valid phrase breaks, the turn and the cue. Include helpful pauses. | Play one version per listener. Collect corrections only if listeners miss when or where to turn, or effort rises at equal accuracy. |
| **Local destinations** | Collect [regional names and aliases](#local-names-aliases-and-abbreviations) with the intended map ID, local recordings, sign wording and a nearby alternative. Include a case where location is missing. | More correct destinations and locally accepted readings. Clarify ambiguous requests instead of guessing. Score those three outcomes separately. |
| **Units and short forms** | Pair a new distance written in full and abbreviated. Change only the unit in another reply. Label the value, unit, maneuver, and which short forms should be read as letters. | On first hearing, listeners recover both the value and unit and choose the intended maneuver. Check unchanged initialisms. The date reader does not handle this case. |
| **Number readings** | Add new date and fraction pairs with weak, distant and conflicting clues. Label the expansion and when to clarify. Separately review recordings flagged after a correct rewrite. | Both meanings pass for each value. Check intended text, spoken output and first-hearing recovery separately. Retain controls where no rewrite is needed. |
| **Borrowed words** | Pair an everyday request with an explicit source-language request for the same term. Collect [acceptable variants by language and intent](#where-to-draw-the-line-on-borrowed-words), plus a different item that sounds similar. | Accept more valid variants while still detecting a change of item or a missed language request. |
| **Personal names** | Collect consented preference recordings and several legitimate variants for the same spelling. Withhold the preference in matched controls. | Follow a known preference, accept plausible variants without one and avoid selecting the wrong contact. |
| **Meaning and stress** | Record new noun and verb pairs with the clue before or after the word. Mark the intended sense, stressed syllable and acceptable sound variants separately. | Both senses work. A listener can identify the intended meaning even when the sound comparison cannot distinguish stress. |

**Release decision.** See [what each delivered record includes](#what-one-production-record-needs). Start with a verification batch. Report the share of reviewed groups that need a voice correction, a reference correction or more evidence. Expand only the confirmed gaps. Recheck on new speakers and routes with the same evaluation before and after the change. [Driver speech](#driver-speech-is-a-separate-evaluation) requires a separate collection.

## Local names, aliases and abbreviations

**Three different problems can sound like one bad place name.** First establish the destination, then the wording, then the sound. Keep the original evaluation cases as evidence. Source new streets and landmarks for training.

| Case | What we need to distinguish | How to label it |
|---|---|---|
| **Mackinac Bridge, Michigan** · evaluated | The map entity can be correct even when its name is unfamiliar. The [local guide](https://www.mackinacisland.org/blog/post/how-do-you-say-mackinac-island/) gives the ending as “aw.” | Record the bridge identifier, accepted regional readings and audio from local speakers. Ask listeners to identify the landmark. Mark a pronunciation issue separately from a wrong destination. |
| **Houston Street vs. Houston, Texas** · evaluated | The same spelling has different readings. The [Manhattan street](https://web-docs.stern.nyu.edu/admissions/asw-pre-view-housing-handout.pdf#page=9) starts like “how” and the Texas city like “hew.” | Pair locations with the same spelling and different map IDs. Give both the assistant and reviewer only the location context actually available. When several places remain plausible, label clarification as appropriate. |
| **The Ave, Seattle** · proposed | The [University of Washington](https://admit.washington.edu/student-life/seattle/) identifies “The Ave” as University Way NE in the U District. Two names can refer to the same street. | Link both names to one map ID. Accept a clear confirmation using either name when location is established. For a sign-dependent turn, check whether the listener can connect the response to the posted name. |
| **Ave. as an abbreviation** · evaluated separately | The bank contains “Continue on Fifth Ave. for two miles.” In this script the intended expansion is “Avenue.” A rule that always expands the letters can lose the Seattle nickname. | Include ordinary abbreviations as controls alongside nicknames. Label the role of the name and its allowed wording before judging pronunciation. The Seattle hypothesis needs its own test. |

**How to find the long tail.** Ask residents and local drivers for the names they actually use. Match them against municipal maps and transit signage. Seek aliases, names that cross language boundaries, nearby sound-alikes and names shared by different places. Sample everyday routes separately from rare or disputed names. Track region, evidence source and date, local reviewer agreement and the circumstances in which each form works.

**Split rule.** Group all examples derived from the same location, alias, confusable set, route pattern or recording. Reserve entire neighborhoods or regions to test transfer. Report familiar-area and new-area results separately. A local preference by itself does not make an official name wrong.

## Where to draw the line on borrowed words

**Decide what the driver asked for first.** Record the interaction language, requested pronunciation language if any, intended item and whether the term is an ordinary word, a name or a quoted phrase. A word’s origin alone cannot decide the correct reading.

| Situation | Give credit for | Send for review when |
|---|---|---|
| Ordinary conversation in English | An established English reading or a documented source-language variant that preserves the intended item and remains understandable in this setting. | A form points to another item, or there is no reliable evidence for it. Unfamiliar speech alone is insufficient. |
| Explicit request for a source-language example | A form verified for the requested language and region. Score the language request separately from identifying the item. | An English adaptation preserves the item but misses the explicit instruction. Keep that failure distinct from an unintelligible word. |
| A person, business or local place | A documented personal preference or a verified local name when the assistant has the relevant context. | The preference is unknown or the reference guide conflicts with local usage. Record uncertainty and request evidence. |

**Worked pair from the review sample.** The two ramen replies contrast an English menu with a request for Japanese pronunciation. Use English and Japanese reviewers to define acceptable readings for each context. The recording model received the script alone. These pending clips demonstrate the labeling task and cannot show whether a system followed a language request.

**How to adjudicate.** Ask a local listener to identify the item before showing the answer. Have a qualified speaker of the requested language verify the variant. Preserve multiple accepted forms with their contexts, along with unresolved disagreements. Test both rejected valid readings and accepted wrong identities. A system that accepts every variant should fail on the latter.

## Driver speech is a separate evaluation

**Proposed extension · no driver audio in this run.** We controlled the assistant’s wording and measured the reply. We cannot tell whether an in-car system heard the correct words, followed the intended speaker or inferred the correct request. A fluent reply can act on the wrong request.

| Condition | Matched material to collect | What to measure |
|---|---|---|
| Cabin noise and distance | Capture a consented request on a close microphone and the cabin microphone. Retain a clean version and matched versions with road noise, fans, music or open windows. Log seat, microphone, noise level and signal-to-noise ratio. | Did the destination, contact, number or timing cue survive? Compare the same request across conditions. Check clipped word beginnings and endings before assigning blame. |
| Crosstalk and multiple speakers | Record the driver alone, a passenger taking a separate turn, and simultaneous speech with a competing name or direction. Mark speaker roles, who addressed the assistant, overlap times and which request should control the action. | Track passenger commands acted on by mistake, missed driver requests and appropriate requests for clarification. Distinguish speaker selection from word recognition. |
| Speech varieties, including African American Vernacular English (AAVE) | Invite speakers to use their own speech across regions and settings. Match tasks and cabin conditions. Keep natural forms and community-reviewed wording. Never infer dialect from race or assign an accent for a speaker to imitate. | Compare intent, person or place, action and unnecessary repeats across groups and conditions. Show speaker counts and uncertainty. Check whether noise widens a gap. |

**A concrete meaning check.** In “Ask Shirley to pick up milk,” [“ask” can be pronounced /æks/](https://www.ahdictionary.com/word/search.html?q=ax). This pronunciation alone tells us neither the speaker’s identity nor their intent. The message to Shirley should stay the same. Record the intended action, recipient and message content separately. Treat a change in any of them as an understanding problem to investigate. A spelling difference alone need not change the score.

**How to locate the failure.** Compare the full spoken interaction with the same system given a verified request or intent, when that interface exists. Keep the context fixed. If the error disappears, inspect pickup, turn boundaries, speaker selection and recognition. If the intended content is right but the spoken version is wrong, apply the output rubric. With joint failures, keep separate input and output judgments for the same turn. Without intermediate evidence report an end-to-end mismatch and leave its cause open.

**Proposed delivery.** Supply complete request recordings, aligned speaker turns, a verified intent and acceptable actions, the system reply and separate labels for request understanding and spoken output. Preserve an explicit “unclear, ask again” option.

**Study design.** Collect consent from everyone recorded. Keep all versions of a conversation, speaker and recording session in one split. Reserve fresh speakers, vehicle conditions and routes. Use first-hearing comprehension before showing the script. Report these outcomes separately from the existing assisted review.

**Why investigate.** [Koenecke and colleagues](https://pubmed.ncbi.nlm.nih.gov/32205437/) found disparities in the speech recognizers they studied. [AISHELL-5](https://www.isca-archive.org/interspeech_2025/dai25c_interspeech.html) illustrates multi-speaker recording in a car using Mandarin speech. Both inform the proposed study. Neither establishes a result for this assistant.

## What one production record needs

**What the customer receives.** Each group includes matched full replies, the context available at the time, accepted readings with sources, consented reference audio and independent judgments. Confirmed failures include a marked span and a corrected reply. Each group ships with usage rights, a split ID and the review decision. Keep disputed examples in a separate queue. Deliver a sealed evaluation set of new groups to a separate evaluator.

1. **Input and context.** A random scenario ID, language, coarse location if relevant, prior context actually available to the assistant, intended reply and the action or fact to preserve. Distinguish authored context from observed conversation. Never invent a transcript of a driver recording.
2. **Reference.** Keep all acceptable readings, their context, the evidence and reviewer status. Store a spoken expansion for numbers, stress or broad IPA when helpful, optional reference audio, allowable phrase boundaries and plausible confusions. For personal names, record whether there is an actual preference.
3. **Output.** The whole recording with digest, model and voice revision, locale, sound conditions and any verified wording. Store reference text separately from recognizer estimates. A script is the intended wording, and the model can deviate from it.
4. **Independent judgments.** Keep reviewer type and rubric version, each answer, effort, word offsets, waveform spans, reason, highest credible consequence and guide disputes. Record scenario risk before rendering. Review disagreements about identity, critical risks and unacceptable variants before training. Preserve unknowns. Keep automated signals in a separate record.
5. **Targets for learning.** Give a reader only its permitted inputs and approved spoken targets. For a speech model, collect consented full positive recordings and matched negative outputs with a verified correction. Mark offsets for diagnosis. Preserve ordinary speech and several acceptable realizations. Never promote a machine flag directly to a negative label.

## Keeping the evaluation independent

- Create groups before splitting. Link connected examples by written form, entity, alias, confusable pair, normalized template, route and source recording. Keep all versions, speakers, edits and close paraphrases together. Review nearest text and sound matches across proposed splits. Resolve conflicts by moving the entire group or dropping it.
- Freeze a separate customer holdout with new speakers, groups, route templates and device conditions before model work. Keep its labels inaccessible to training and threshold selection. Maintain a representative traffic sample for rates and a separate set of rare, high-consequence contrasts. Report the two separately.
- Use training data to fit and development data to select the model. Lock the model, judge, reference version, unit of resampling and stopping rule before testing. A challenge examined during debugging becomes development evidence. Replace it for the next confirmatory run.
- Share only synthetic scripts and cleared examples. For future driver recordings, require permission, minimize location and contact information, track retention and access, and keep raw identifiers out of exports.
- The checker rejects shared written values and duplicate sentence patterns after removing the target in the number study. It compares the new pairs against existing targets, scripts and patterns. It verifies the audio digests against the bundled benchmark, reader study and calibration records and rejects recordings shared across unrelated pairs. A second pass without punctuation finds one near match, the training value `1/5` and the original decimal `1.5`. Omitting that training pair leaves all 32 challenge predictions unchanged. This check cannot certify semantic similarity, consent, personal preferences or local expertise.

## How to iterate

Choose the next error family on development data. Collect new contexts and verified labels, then compare the current and revised systems on the same development prompts. Count a contrast as solved only when both meanings work. Track changes in whole-reply clarity, effort, action and high-consequence errors alongside the automatic checks. Include unaffected replies and examples from accepted variants. Review regressions individually. Freeze the selected version before a single evaluation on the private holdout.

~~~bash
export HF_HUB_OFFLINE=1
.venv/bin/python tools/check_dataset.py --sample-zip output/pronunciation-sample.zip
~~~

The command fits the reader from the download, verifies that it matches the original fit, checks the splits and packages the sample. It needs no voice weights. The ZIP contains the training labels and review-only material in separate directories. It excludes development and challenge labels, evaluation recordings and reviewer exports.

Use `--write` to regenerate the training export and the evaluation recording list. The three reader source tables use a pipe delimiter. Each line holds one written value and two sentence/reading pairs. To regenerate the review recordings separately, install Kokoro including `voices/am_michael.pt` and run `HF_HUB_OFFLINE=1 .venv/bin/python tools/render_collection.py`. This optional step needs no driver recordings.
