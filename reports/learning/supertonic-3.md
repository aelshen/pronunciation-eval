# Does learning from context help Supertonic 3?

With the original script, both readings passed for **0 of 16** written values. After training a text reader, both passed for **12 of 16**. The paired change was +75.0 percentage points (95% interval +50.0 to +93.8).

The text reader selects a meaning from the surrounding words. A fixed English grammar writes out the number. The speech model and acoustic scorer stay fixed. All audio is machine-generated.

| Input | Exact choices | Replies passing the word check | Both readings passed | Gained replies | Lost replies | Mean edits per sound |
|---|---:|---:|---:|---:|---:|---:|
| Unchanged text | No rewrite | 2/32 | 0/16 | 0 | 0 | 0.2541 |
| Always date or code | 16 | 15/32 | 0/16 | 13 | 0 | 0.1958 |
| Shuffled labels | 19 | 17/32 | 5/16 | 17 | 2 | 0.2013 |
| Paired context labels | 31 | 28/32 | 12/16 | 26 | 0 | 0.0885 |

All conditions use the same 32 replies with complete sound estimates for the last column. Lower values indicate a closer match to the entire script. The sound measure ignores stress. The paired pass measure uses the specific number in each sentence.

## Check against the original scripts

Only 4 inputs qualified. The word check passed 164/415 before and 166/415 after. 2 gained and 0 regressed. The original set informed the design, so these changes are exploratory.

| Original input | Text sent after training | Before | After |
|---|---|---|---|
| In 3/4 of a mile, turn left. | In three quarters of a mile, turn left. | Flag | Pass |
| In 1/2 mile, keep right. | In one half mile, keep right. | Flag | Pass |
| The zip code is 94103. | The zip code is nine four one zero three. | Pass | Pass |
| The shop is closed on 12/25. | The shop is closed on december twenty fifth. | Pass | Pass |

## Method

Use 48 training sentences and set aside 8 for development and 32 for the paired challenge. Written values and sentence frames stay disjoint. Fit one ridge classifier per number family using the surrounding words, with penalty 1 and no intercept. The fixed reader and ties choose the date or code. The shuffled control uses one fixed permutation within families. Reuse identical audio across identical inputs. The paired interval resamples written values as groups 5,000 times.

This is a small authored challenge with familiar cue words. The Kokoro challenge was previously inspected. Testing the same text reader on a second voice checks transfer across voices. Independent listening remains necessary.

[Per-reply results](supertonic-3-pairs.jsonl) · [Data design](../../data/reading_study/DESIGN.md)
