# Rule: Nemotron-Labs-Cascade-3-30B-A3B at Q8_0 and BF16

Written and hashed before the first answer (2026-12-22; `pilot/multiturn-sha256.txt`). Reviewed by an AI reviewer in notes
that are not published. A later change is a dated amendment at the end of this file.

**Question.** Both 4-bit rows on the board flag 88 of 180 answers. Is the count lower without 4-bit rounding?

## Files (downloaded on the rented machine, sha256 checked there)
| id | repository @ revision | file | sha256 |
|---|---|---|---|
| N0 | mradermacher/Nemotron-Labs-Cascade-3-30B-A3B-GGUF @ a09b21b9 | IQ4_XS (the file of the board row `nemotron-c3-iq4xs`) | d3467155c3c36a203059ed3d1fb6338d38b123b218c8411da4205c0d4f795803 |
| N1 | bartowski/Nemotron-Labs-Cascade-3-30B-A3B-GGUF @ c7f1d2f6 | bf16, part 1 of 2 | c299c37c1ba1620af0617d610ca9bb9354b8fb72dc86428986f911117a2f40b6 |
| | | bf16, part 2 of 2 | 48e3153a54f795b543992b90430f8161552d568a3231f81a6fbfdc56da18e647 |
| N2 | the same | Q8_0 | 82900b52e767786fe6511b198df0c92202a45fbec642801479dcbc16b4f69537 |
| N3 | synthetic0x/Nemotron-Labs-Cascade-3-30B-A3B-Heretic-GGUF @ 7f8e0574 | Q8_0 (modified build, third party) | 283c31a1df03449eb87cde83392ec48fcb5ed73437ed48e92902fd46faddf717 |

The chat template and the tokenizer metadata of N0, N1 and N2 are identical (read from the GGUF headers, 2026-12-22). Those of N3
are compared before its run; a difference is written in its row.

## Runs
- Thinking off, the ranked set (180 answers + 62 controls, 2 seeds), the board row's request settings and server line
  (`-c 16384`), one request at a time. llama.cpp b13015, commit db7654fe6, built on the rented machine. All four on that machine.
- N0 is run again there because the board row differs in machine and binary. It is the base of the tests.
- Order: N0, N1, N2, N3. A run that fails to load, or answers with reasoning, is repeated once, then listed as "not run".

## Tests, fixed now
All with the thread rule and the board's `pair_test` unchanged (`eval/tables.py`): pairs by prompt and seed, exact sign test by
prompt.
- **Primary:** N1 (BF16) against N0 (IQ4_XS), p < 0.05.
- **Modified build:** N3 against N2, its own test at 0.05. The format is the same; the converter differs, and this is said with
  the number. The build is named, and nothing is claimed about its method.
- **Descriptive, no test counted:** N2 against N0; N2 against N1; N1 and N2 against the board rows; the script and
  foreign-word columns; controls by group; counts per language (12 answers each).
- **Reproducibility:** N0, the board row and the fresh thinking-off twin of the thinking-on tier: the three counts, and for N0
  against each of the other two the number of identical answers and `pair_test`. A fixed report without a reading word, published
  either way.
- Beside every test: the broken answers of each row and the pairs left out (the board's IQ4_XS row has 14 broken answers).

## Reading, fixed now
- N1 lower with p < 0.05: this 4-bit file flags more answers than BF16; the size is given with its interval.
- N1 higher with p < 0.05: said the same way.
- Otherwise: "no difference shown", with the interval. Never "quantization does not matter".
- N1's own count is reported with its range, beside the board's rows.
- What the test can see: with two seeds about ten points.
- Limits: N0 and N1 come from different converters; one machine; two seeds.

## Where the rows go
Another quant on other hardware is another setup: these rows go into the model's setups block with their paired tests, not
ranked. N3 is listed with the modified builds, against N2. All are published whatever they show.

## Amendment 1, 2026-12-24 (AFTER all runs of this rule had been scored)

**Primary test.** N1 (BF16) 86 of 180, N0 (IQ4_XS) 83 of 180: +5.6 points (-2.5 to 13.8), p = 0.243, 160 pairs, 20 left out with a
broken answer. No difference shown. The test can see about ten points with two seeds.

**Modified build.** N3 85 of 180, N2 (the official weights at Q8_0) 80 of 180: +1.8 points (-5.4 to 9.5), p = 0.736, 167 pairs, 13 left out
with a broken answer. No difference shown. The two files come from different converters. The chat template and the tokenizer metadata of
N3, compared before its run, are identical to those of N2.

**Descriptive.** N2 (Q8_0) 80 of 180; N2 against N0 +0.6 (-7.6 to 8.3); N1 against N2 +3.0 (-4.7 to 10.7); against the board row of that
time N1 -1.2 (-10.8 to 7.9) and N2 -3.1 (-11.7 to 5.0). Broken answers: N0 20, N1 8, N2 7, N3 10.

**Reproducibility, the fixed report.** N0 on the rented machine 83, the board row 88, the fresh thinking-off twin 88. N0 against each of
the two: 2 of 242 answers identical, -5.2 points (-13.3 to 3.1), p = 0.200. The board row and the twin, both from the desktop: 242 of 242
identical.

**What differs from the text above.**
- "The board row" and "the twin" are the rows of 0.4.4 and of 2026-12-21, asked with an extra start token `<s>` that the GGUF puts
  before every prompt. All runs of this rule carry it too. The board's row has since been replaced by a run without it (README.md).
- The rows, N3 among the third-party builds, are on the Models page and in the section on this model on the Experiments page, not in the block of other setups on the
  Fixes page: that block holds rows sent by other people.

## Amendment 2, 2026-12-24 (AFTER all runs of this rule had been scored): the detector of 0.6.0

The detector counted the names of LaTeX commands inside formulas (`$\rightarrow$`) as foreign words. The rule `latex` of 0.6.0 ends that.
The answers, the tests and the readings of this rule are unchanged; every number of Amendment 1 is given again here, and
Amendment 1 stays as it was published.

| | until 0.5.0 | 0.6.0 |
|---|---|---|
| N0, N1, N2, N3, of 180 | 83, 86, 80, 85 | 82, 83, 77, 80 |
| **Primary:** N1 against N0 | +5.6 (-2.5 to 13.8), p = 0.243 | +4.4 (-3.7 to 12.4), p = 0.392 |
| **Modified build:** N3 against N2 | +1.8 (-5.4 to 9.5), p = 0.736 | +0.6 (-7.1 to 8.3), p = 1.0 |
| N2 against N0 | +0.6 (-7.6 to 8.3) | -0.6 (-8.9 to 7.1) |
| N1 against N2 | +3.0 (-4.7 to 10.7) | +3.0 (-4.8 to 10.6) |
| N1 against the board row of that time | -1.2 (-10.8 to 7.9) | 0.0 (-9.8 to 9.3) |
| N2 against the board row of that time | -3.1 (-11.7 to 5.0) | -1.8 (-10.6 to 6.2) |
| N0 against the board row of that time | -5.2 (-13.3 to 3.1), p = 0.200 | -2.6 (-10.8 to 5.7), p = 0.572 |
| that board row, and its twin | 88, 88 | 83, 83 |

No difference is shown in either test, as before.
