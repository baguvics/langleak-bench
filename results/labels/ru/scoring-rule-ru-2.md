# Russian labels, round 2: scoring rule (written before labelling)

Kit `ru-20261218-07c7a75c`. Key `key-ru-2.json` (published with the labels), sha256
fe17c83f9cb5933fe9876ddc32baaec93fe055dbf4885b7f0596f093fda1bb71. The key, this rule and the scorer
`results/labels/ru/score_round2.py` are hashed together in `round2-sha256.txt`, committed before the reader opens the page. The reader
does not open the key until the labels are in.

## Why a second round
The pilot of 2026-12-11 (90 answers, reader the author) gave precision 43/50 and misses 2/40, the unflagged half from
Qwen4 only. Roadmap P1 step 2 asks for narrower ranges for the 0.5.0 accuracy report, and misses measured on the mix of
models, not one model.

## The kit
Built by `eval/label_kit.py --lang ru --flagged 160 --unflagged 200 --unflagged-from random --kit-seed 20261218
--not-in results/labels/ru/key-ru.json --repeat 20 results/labels/ru/key-ru.json`, detector of 0.4.x, leaderboard of
0.4.2, ranked tier (seeds 1 and 2), the author's own fixes excluded.
- **Pool:** 629 Russian answers of the 56 comparable rows of `docs/leaderboard.json` (one per distinct text; 47 rows are
  on a board, 9 are on none: the six n-gram rows and three others). The pilot's 90 are left out, so 539 remain.
- **Flagged (110):** every flagged answer left (a census): Qwen4 88, others 22. On-board rows: 65.
- **Unflagged (200):** a uniform random draw from the 429 unflagged answers left (16 models). On-board rows: 188 of 384,
  which is itself a uniform draw from the on-board unflagged answers.
- **Repeats (20):** pilot answers read again, blind (8 flagged, 12 not); outside every figure of 1 to 3 and 5. One of
  them is named by number in the pilot's published result and may be remembered.
- 330 answers, about 500,000 characters, about 10-15 hours with marking. Shown in one shuffled list, request and
  answer only.

## Definitions
- **Judged column:** "plus foreign words" (the key's `flagged`). Four answers of the pool are flagged by the thread rule
  only; they are in the unflagged group and are reported on their own line.
- **A leak marked:** at least one span labelled "leak", or "whole answer in another language" ticked.
- **Precision:** flagged answers with a leak marked anywhere (where the detector flagged or elsewhere) / flagged
  answers labelled. **Misses:** unflagged answers with a leak marked / unflagged answers labelled.
- **Intervals:** exact 95% Clopper-Pearson by answer (`langleak_bench.summary.clopper_pearson`). The pilot's published
  ranges were made another way; the scorer prints the pilot again with this method next to round 2.

## What is printed (`python -X utf8 results/labels/ru/score_round2.py KEY LABELS`)
1. Precision, round 2: all rows, on-board rows, Qwen4 and the other models.
2. Misses, round 2: all rows and on-board rows; per model (descriptive, no test); the thread-rule-only line.
3. **Recall over the whole pool of both rounds (629), two strata (descriptive):**
   - true positives: a plain count of leaks marked over all 160 flagged answers of both rounds;
   - misses: the pilot's count among its 40 unflagged answers, plus 429 x m / 200 for round 2;
   - recall = true positives / (true positives + misses), with a range from the two ends of the miss interval.
4. Repeats: "k of 20 with the same leak / no-leak decision" and the items that differ. No kappa. A repeat never
   replaces a pilot label.
5. Pilot + round 2, printed next to each round and never instead: precision over 160, misses by the two strata of 3.

## What follows (decided now; the lines read round 2, all rows)
- **Precision:** if the lower bound is under 80%, the kinds of text behind the false flags are named for the next
  detector version. With 110 flagged answers this happens at **96 of 110 or fewer** (87.3%), i.e. unless round 2 reads
  cleaner than the pilot's 86%. Otherwise the figure is stated.
- **Misses:** if the lower bound is over 5%, the kinds of text behind the misses are named for the next detector
  version. With 200 unflagged answers this happens from **17 of 200** (8.5%). Otherwise the figure is stated.
- The two lines carry opposite burdens of proof on purpose: the detector's precision must be shown, a miss problem must
  be shown. The on-board figures are printed beside them and decide nothing.
- **Loans:** if "only loans marked" is 10% or more of the flagged answers, the loan question goes to the next detector
  version.
- **No change of the 0.4.x rules** in any case; findings go to the next detector version.

## Limits to state with the result
- One reader, the author of the detector, blind to row and model but not to what the detector looks for.
- 6 requests and 12 request-and-seed cells: answers are not independent texts; ranges by answer are on the narrow side.
- The flagged group is Qwen4-heavy (88 of 110) because flagged Russian answers are mostly Qwen4.
- The pilot's unflagged half was drawn from Qwen4 only, so the misses of both rounds rest on two different draws.
- A machine second reading (two model families, roadmap 0.5.0) is a separate step, compared with these labels.
