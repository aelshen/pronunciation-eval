# Does learning from context help Kokoro?

With the original script, both readings passed for **0 of 16** written values. After training a text reader, both passed for **13 of 16**. The paired change was +81.2 percentage points (95% interval +62.5 to +100.0).

The text reader selects a meaning from the surrounding words. A fixed English grammar writes out the number. The speech model and acoustic scorer stay fixed. All audio is machine-generated.

| Input | Exact choices | Replies passing the word check | Both readings passed | Gained replies | Lost replies | Mean edits per sound |
|---|---:|---:|---:|---:|---:|---:|
| Unchanged text | No rewrite | 6/32 | 0/16 | 0 | 0 | 0.2745 |
| Always date or code | 16 | 16/32 | 0/16 | 16 | 6 | 0.1884 |
| Shuffled labels | 19 | 18/32 | 5/16 | 15 | 3 | 0.1979 |
| Paired context labels | 31 | 29/32 | 13/16 | 23 | 0 | 0.0834 |

All conditions use the same 32 replies with complete sound estimates for the last column. Lower values indicate a closer match to the entire script. The sound measure ignores stress. The paired pass measure uses the specific number in each sentence.

## Check against the original scripts

Only 4 inputs qualified. The word check passed 246/415 before and 249/415 after. 3 gained and 0 regressed. The original set informed the design, so these changes are exploratory.

| Original input | Text sent after training | Before | After |
|---|---|---|---|
| In 3/4 of a mile, turn left. | In three quarters of a mile, turn left. | Flag | Pass |
| In 1/2 mile, keep right. | In one half mile, keep right. | Flag | Pass |
| The zip code is 94103. | The zip code is nine four one zero three. | Flag | Pass |
| The shop is closed on 12/25. | The shop is closed on december twenty fifth. | Pass | Pass |

## Method

Use 48 training sentences and set aside 8 for development and 32 for the paired challenge. Written values and sentence frames stay disjoint. Fit one ridge classifier per number family using the surrounding words, with penalty 1 and no intercept. The fixed reader and ties choose the date or code. The shuffled control uses one fixed permutation within families. Reuse identical audio across identical inputs. The paired interval resamples written values as groups 5,000 times.

This is a small authored challenge with familiar cue words. The Kokoro challenge was previously inspected. Testing the same text reader on a second voice checks transfer across voices. Independent listening remains necessary.

[Per-reply results](kokoro-pairs.jsonl) · [Data design](../../data/reading_study/DESIGN.md)
