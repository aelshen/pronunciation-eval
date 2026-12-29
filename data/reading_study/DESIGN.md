# Can context labels teach a voice when to change readings?

This study tests how a text reader chooses between meanings. The original bank and its screening results had already been inspected. The additional scripts are authored challenge items, not customer logs. Their readings are draft labels.

## Claim

Learning from paired contexts should increase the number of *pairs* for which Kokoro passes the automatic screen in both contexts. A string-only rule cannot do this reliably. The voice and the scorer stay fixed. No test pronunciations are given to the voice.

## Intervention

Train a small text classifier on words around each string. For a slash between numbers, choose a calendar date or a fraction. For five digits, choose a code or a quantity. Use a fixed English number grammar to write out that choice. Learn the selection, not the grammar. The recognizer never sees training labels.

Each pair uses the same string in two sentences requiring different readings. Keep the pair together. Disjoint written values and sentence frames across train, development, and challenge. Keep all values separate from the original evaluation. Check both directions, including regressions. Keep dates valid and fractions proper in the challenge. Score only one model run per condition.

## Comparisons

Compare the original model with a fixed reading per shape, the same classifier with shuffled training labels, and the supervised classifier. Reuse identical outputs so synthesis variation cannot explain differences between identical requests. The primary outcome is complete pairs. Report separate word results, counts of gains and losses, and a paired bootstrap interval resampling whole pairs. Count every abstention as unresolved. Check text choices independently from the audio measurement.

Also run on the full original bank, leaving unsupported text unchanged. This is exploratory because that bank informed the design. No added examples may contain its target strings as training targets. A result does not establish human benefit, a change to voice weights, or transfer to names, abbreviations or cabin noise.

## Replication across voices

Use the same fitted text reader with Kokoro and Supertonic 3. The paired challenge was previously explored with Kokoro. The second voice is a transfer check. Keep the grammar, labels, data splits, ridge penalty, tie break and scoring settings fixed.

The main outcome is passing both readings of a value. As a secondary measure, compare mean edits per reference sound on the same whole replies with estimates in every condition. Report coverage separately. Changes in automated measures require independent human confirmation.
