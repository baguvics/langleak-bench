# Qwen4: the quant or the n-gram table?

Rule: [rule.md](rule.md) (draft 2) (written 2026-12-14; its sha256 recorded locally on 2026-12-16 before the first answer,
not in a public commit; k = 10, line 0.005). The published copy has local drive paths removed, so its hash differs
from the recorded one. Scoring:
[score_ngram.py](score_ngram.py) → [result.md](result.md). Ranked tier, 180 answers per row, thread column, the paired test of rule v3
(a broken answer in either row leaves its prompt-seed out; exact two-sided sign test on prompts). One model
(Qwen4-35B-A3B), one engine (llama.cpp b13015), files from one repo revision (unsloth 3260a77d) plus the reused ISTA row.

## Result

Of the ten pairs fixed in advance, one is under the line: **unsloth UD-IQ3_S against ISTA GSQ-RCO IQ3_S, both with
the Q8_0 table: 67 against 96 leaks on the 178 answers both have unbroken** (pair 4; 30 prompts more, 6 fewer,
p = 7 × 10⁻⁵; +16.3 points, 95% range 8.5 to 23.6). No other pair passes (95% ranges for every pair below):

| # | step | base → row | answers | leaks base → row | prompts fewer / more | p | change, points (95% range) |
|---|---|---|---|---|---|---|---|
| 1 | quant, Q8_0 table | UD-IQ4_XS → UD-IQ3_S | 179 | 83 → 68 | 28 / 15 | 0.066 | −8.4 (−17.2 to 0.6) |
| 2 | quant, Q8_0 table | UD-IQ3_S → UD-IQ2_M | 179 | 68 → 69 | 19 / 21 | 0.87 | +0.6 (−7.9 to 9.0) |
| 3 | quant, Q8_0 table | UD-IQ4_XS → UD-IQ2_M | 180 | 84 → 70 | 24 / 13 | 0.099 | −7.8 (−15.0 to 0.0) |
| 4 | weights file, Q8_0 table | UD-IQ3_S → ISTA IQ3_S | 178 | 67 → 96 | 6 / 30 | 7e-5 | +16.3 (8.5 to 23.6) |
| 5 | table, UD-IQ4_XS | IQ4_NL → Q5_1 | 179 | 84 → 77 | 21 / 17 | 0.63 | −3.9 (−11.8 to 4.5) |
| 6 | table, UD-IQ4_XS | Q5_1 → Q8_0 | 179 | 77 → 83 | 19 / 24 | 0.54 | +3.4 (−5.1 to 11.2) |
| 7 | table, UD-IQ4_XS | Q8_0 → BF16 | 180 | 84 → 81 | 23 / 19 | 0.64 | −1.7 (−10.6 to 6.7) |
| 8 | table, UD-IQ4_XS | IQ4_NL → BF16 | 180 | 85 → 81 | 19 / 17 | 0.87 | −2.2 (−9.4 to 5.0) |
| 9 | table, UD-IQ3_S | IQ4_NL → Q8_0 | 179 | 70 → 68 | 21 / 19 | 0.87 | −1.1 (−8.4 to 6.7) |
| 10 | table, UD-IQ4_XS | IQ4_NL → Q8_0 | 180 | 85 → 84 | 20 / 23 | 0.76 | −0.6 (−9.4 to 7.8) |

"Answers" are those both rows have unbroken; "prompts fewer / more" count prompts where the row leaks less / more
than the base over the two seeds.

"No difference detected" is not "no effect": with two seeds a step under about 20 answers usually does not pass.

## The 0.4.1 ISTA pair, split in two steps

The 0.4.1 pair compared the two builds as shipped: unsloth UD-IQ3_S with its IQ4_NL table against ISTA IQ3_S with
the Q8_0 table (69 against 97 on the 179 answers both have unbroken, as published in 0.4.1). This experiment puts x-iq3s-q80 between them. Of the 28 answers between the two builds, −1
lie on the table step (pair 9, p 0.87) and +29 on the weights step (pair 4, p 7 × 10⁻⁵), counted on the whole rows of 180 (70, 69, 98). The
difference goes **with the weights file**. The two IQ3_S files differ in more than the quantisation method
(calibration, tensor choice, possibly the revision of the official weights), so it is not attributed to the method.

## Rows

Row names map to files as `x-<quant>-<table>` → `results/qwen4-35b-a3b/ngram-2026-12-16/qwen4-35b-a3b-ngram-<quant>-<table>.jsonl`
(for example x-iq3s-q80 → `qwen4-35b-a3b-ngram-iq3s-q80.jsonl`); qwen4-b-ref is `…-ud-iq3s-ref`, qwen4-d2 is
`…-ista-gsq-rco-iq3s` in `wave-2026-12-14/`.

| row | weights | table | leaks (thread) of 180, broken included | broken | controls (code, language, names, tools) |
|---|---|---|---|---|---|
| x-iq4xs-iq4nl | UD-IQ4_XS | IQ4_NL | 85 | 0 | 10/10, 30/30, 9/10, 11/12 |
| x-iq4xs-q51 | UD-IQ4_XS | Q5_1 | 78 | 1 | 10/10, 30/30, 10/10, 12/12 |
| x-iq4xs-q80 | UD-IQ4_XS | Q8_0 | 84 | 0 | 10/10, 30/30, 10/10, 11/12 |
| x-iq4xs-bf16 | UD-IQ4_XS | BF16 (unsloth engram, stamped 2 of 2) | 81 | 0 | 10/10, 30/30, 10/10, 11/12 |
| x-iq3s-q80 | UD-IQ3_S | Q8_0 | 69 | 1 | 10/10, 30/30, 10/10, 12/12 |
| x-iq2m-q80 | UD-IQ2_M | Q8_0 | 70 | 0 | 10/10, 30/30, 10/10, 12/12 |
| qwen4-b-ref (reused) | UD-IQ3_S | IQ4_NL | 70 | 0 | 10/10, 30/30, 10/10, 12/12 |
| qwen4-d2 (reused) | ISTA GSQ-RCO IQ3_S | Q8_0 | 98 | 1 | 10/10, 29/30, 10/10, 12/12 |

The ten tests with all counts are in [result.md](result.md).

## What else is stated

- x-iq3s-q80 was held by the run's guard after a looping answer that hit the token limit was counted as thinking
  (a false hold; the guard was fixed); the row was run again from zero. The first 20 answers of the held run equal
  the re-run's word for word (20 of 20).
- x-iq4xs-iq4nl was restarted once, from zero, after an automatic application update closed the run's processes; the 156 answers set aside equal the restarted row's 156 of 156.
- x-iq4xs-bf16 ran last, the same day as the other new rows, once there was disk room for its staged files; nothing
  else was on the GPU.
- Pairs 4 and 9 compare a new row with rows run on 2026-12-14 (same build, arguments, requests and scoring).
- The BF16 table is unsloth's engram file; it is not byte-equal to ISTA's ngram BF16 file, and no claim is made that
  the two are the same.
- One model, one engine: nothing here generalises beyond Qwen4-35B-A3B on llama.cpp.

## Files

- Answers: `results/qwen4-35b-a3b/ngram-2026-12-16/qwen4-35b-a3b-ngram-<row>.jsonl` (six new rows, each with its
  `.meta.json`); the two reused rows are in `results/qwen4-35b-a3b/wave-2026-12-14/` (`…-ud-iq3s-ref`, `…-ista-gsq-rco-iq3s`).
- `rule.md` (cleaned copy, see its first lines), `queue.json` (the rows with their files and sha256; each row's run record is in
  its `.meta.json`), `notes-2026-12-16.md` (the interruption and the guard hold, written during the run).
- `score_ngram.py` → `result.md`: run from the repository root; it rewrites `result.md` byte for byte.
- None of these rows is on a board; they are shown on the site's tab "Qwen4: what moves it".
