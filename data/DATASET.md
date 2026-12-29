# Which examples should we collect?

Start with **two different problems**. A written value can need a different spoken form in a different context. A spoken instruction can also break in the wrong place even when every word is correct. A list of words with one pronunciation per word cannot teach either distinction.

## What exists today

| Material | Contents | Permitted use |
|---|---|---|
| [Training sample](reading_study/supervision.jsonl) | 48 authored English replies in 24 pairs. Each has a sentence, written value, intended meaning, expansion, competing reading and full spoken text. | Train the text reader. No driver data or recordings. |
| [Development](reading_study/dev.tsv) | 8 additional replies | Check implementation and tune on future iterations. |
| [Paired challenge](reading_study/challenge.tsv) | 32 replies about 16 other values | Evaluate a frozen reader. These public prompts have been inspected. Retire them from any claim of a new blind test. |
| [Collection requests](collection/requests.psv) | 16 proposed scripts in 8 pairs across all six categories. Brackets identify the contrast. | Guide new recording and verification. None is a verified pronunciation or an additional training example. |
| [Original challenge](items.jsonl) | 415 scripts with draft keys | Compare systems and find hypotheses. Exclude these words, recordings and close rewrites from training. |

The [paired study](reading_study/DESIGN.md) already trained a small component of the speech pipeline. With unchanged voice weights, both readings passed the word check for [13/16 values on Kokoro](../reports/learning/kokoro.md) and [12/16 on Supertonic 3](../reports/learning/supertonic-3.md), up from 0/16 for both. The fixed reader also passed 0/16. Shuffling the labels gave 5/16 for each voice. This is evidence that paired labels can change this measurement. It leaves open whether listeners benefit.

## What earns the next recording budget?

| Evidence in the [run](../reports/demo/report.md) | Collect and label | What would justify keeping the change? |
|---|---|---|
| Dates, fractions, codes and quantities improved on the paired test. The reader touched only 4 of the original 415 scripts. | Add unseen values with cues before and after the value, ambiguous cases needing clarification, mixed numbers, ordinals and examples where rewriting would hurt. | Require both contexts to work. Check intended expansions, full replies, actions recovered and regressions on unaffected scripts. |
| Removing an internal period shortened the longest gap in 13/13 controlled pairs with the reference reading. Both versions passed the word check. | First test whether drivers lose the location or timing cue. For each new road, collect the instruction with the abbreviation mid-sentence, at the end and written out. Mark whether the instruction continues and where a natural boundary is allowed. | Keep a timing change only if more listeners recover the qualifier or effort falls without harm to detail recovery. Keep legitimate pauses in the comparison. |
| The two systems each flagged 39/68 medications, with 26 in common. Only 10 have a competing key. | Have a pharmacy reviewer verify identity, plausible confusions and accepted variants. Include discordant examples and controls that passed both screens. Use inert notification scripts. | Check whether listeners identify the intended item. Escalate every credible substitution separately. Never infer clinical harm from a sound mismatch. |
| Place and contact readings can depend on locale or a known preference. | Pair the same spelling across places. Record owner preferences with consent and include cases lacking any such evidence. Group variants, aliases and shared identities together. | Fewer wrong selections on unseen places and people while retaining legitimate dialect and personal variants. Abstain when evidence is missing. |
| The sound comparison discards stress. Borrowed words can allow several readings. | Record meaning contrasts with the cue on either side of the word. Ask local and source-language speakers to label acceptable forms and genuine near misses. | Fewer contextual or stress errors on full replies, with no increase in rejected valid variants. |

## What one production record needs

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
- The current checker rejects shared written values and duplicate masked frames in the number study. It also checks the proposed pairs against existing targets, scripts and frames. It cannot certify semantic similarity, consent, name preferences or local expertise.

~~~bash
export HF_HUB_OFFLINE=1
.venv/bin/python tools/check_dataset.py
~~~

Use the tool's --write option to regenerate the training-only export. All three source files in reading_study use the pipe character as the delimiter. Each line holds one written value and two sentence/reading pairs.
