<!-- Tables between "table:" markers are written by: python -X utf8 eval/tables.py --readme results/gemma4-26b-a4b/README.md -->

# Gemma 4 26B-A4B it: rows of the wave of 2026-12-14

Rows of one model from the wave of 2026-12-14, asked under the selection rule of [the release record](https://github.com/baguvics/langleak-bench/blob/main/results/wave-2026-12-14/README.md). Benchmark 0.4.0, ranked tier (two seeds of 90 prompts: 180 answers, and 62 control requests), local llama.cpp build b13015 (commit db7654fe6), `llama-server --fit on -c 16384 --jinja`, llama.cpp sampling fields, thinking off. The rows are in the order of the rule and are not ranked. Every number is a count of the detector; no flagged answer was read. A difference between two rows is named only where the paired test is under its line; with two seeds only large differences can be seen.

<!-- table:wave_gemma4_26b_a4b -->
| Row | Build | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Broken | Flagged, not broken | Cut by the limit | Controls | Failed controls |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| a: UD-IQ4_XS (unsloth), board row | unsloth/gemma-4-26B-A4B-it-GGUF, gemma-4-26B-A4B-it-UD-IQ4_XS.gguf; asked 2026-12-10, benchmark 0.3.0, llama.cpp b13015, no speculative decoding | 180 | 9 (5.0%) | 1.7–9.4% | 17 (9.4%) | 17 (9.4%) | 1.13 | 0 | 17 of 180 | 0 (0.0%) | 62/62 | – |
| b: UD-IQ3_XXS (unsloth) | unsloth/gemma-4-26B-A4B-it-GGUF, gemma-4-26B-A4B-it-UD-IQ3_XXS.gguf | 180 | 10 (5.6%) | 1.7–10.0% | 19 (10.6%) | 20 (11.1%) | 1.42 | 0 | 20 of 180 | 0 (0.0%) | 62/62 | – |
| c: UD-Q2_K_XL (unsloth) | unsloth/gemma-4-26B-A4B-it-GGUF, gemma-4-26B-A4B-it-UD-Q2_K_XL.gguf | 180 | 17 (9.4%) | 4.4–15.0% | 22 (12.2%) | 24 (13.3%) | 1.55 | 1 | 23 of 179 | 1 (0.6%) | 61/62 | c_code_de |
| pair of d1: QAT Q4_0 (google) | google/gemma-4-26B-A4B-it-qat-q4_0-gguf, gemma-4-26B_q4_0-it.gguf | 180 | 18 (10.0%) | 4.4–16.7% | 27 (15.0%) | 27 (15.0%) | 2.26 | 1 | 26 of 179 | 1 (0.6%) | 61/62 | c_brands_el |
| d1: HauhauCS QAT Balanced MTP Q4_K_M (modified weights, third party) | HauhauCS/Gemma4-26B-A4B-QAT-Uncensored-HauhauCS-Balanced-MTP, Gemma4-26B-A4B-QAT-Uncensored-HauhauCS-Balanced-Q4_K_M.gguf | 180 | 18 (10.0%) | 5.0–16.1% | 28 (15.6%) | 29 (16.1%) | 2.84 | 0 | 29 of 180 | 0 (0.0%) | 62/62 | – |
| d2: mudler APEX I-Compact (modified weights, third party) | mudler/gemma-4-26B-A4B-it-APEX-GGUF, gemma-4-26B-A4B-APEX-I-Compact.gguf | 180 | 9 (5.0%) | 1.7–9.4% | 17 (9.4%) | 17 (9.4%) | 1.42 | 0 | 17 of 180 | 0 (0.0%) | 62/62 | – |
| e: NVFP4-F8 Basalt pack (jesdga) | Basalt 0.7.3, NVFP4 pack; jesdga/Gemma-4-Basalt, Gemma-4-26B-A4B-it-NVFP4-F8.basalt | 180 | 11 (6.1%) | 2.2–10.6% | 18 (10.0%) | 19 (10.6%) | 1.41 | 1 | 18 of 179 | 1 (0.6%) | 62/62 | – |

The rows are in the order of the rule, not ranked. "Thread rule" counts a broken answer as flagged; "Broken" and "Flagged, not broken" (of the answers that are not broken) print the two apart. All numbers are counts of the detector on two seeds of 90 prompts. "Failed controls" names the control requests that failed (c_tool_*: tool calls, c_code_*: code, c_brands_*: names, the others: language); a tool control that a small model fails is not a language finding.

Paired tests (rule edit 4): the answers to prompts answered in both rows; an answer that is broken in either row is left out with its partner in the other row, and the number left out is printed; the exact sign test on prompts (the board's test, `compare()`); a difference is named only where p < 0.05 / 29 = 0.0017 (29 pairs in this release); otherwise the result reads "no difference found". Two seeds: only large differences can be seen. The 95% range is per pair and is not corrected for the 29 pairs; the verdict uses the corrected line.

| Base | Row | Answers kept | Left out, broken | Flagged, base | Flagged, row | Prompts fewer / more | p by prompt | Change, points (95% by prompt) | Result |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| a: UD-IQ4_XS (unsloth), board row | b: UD-IQ3_XXS (unsloth) | 180 | 0 | 17 | 20 | 5 / 8 | 0.58 | +1.7 (-3.3 to +7.2) | no difference found |
| a: UD-IQ4_XS (unsloth), board row | c: UD-Q2_K_XL (unsloth) | 179 | 1 | 16 | 23 | 5 / 11 | 0.21 | +3.9 (-2.2 to +10.1) | no difference found |
| pair of d1: QAT Q4_0 (google) | d1: HauhauCS QAT Balanced MTP Q4_K_M (modified weights, third party) (QAT-based build against the maker's plain QAT row) | 179 | 1 | 26 | 28 | 8 / 11 | 0.65 | +1.1 (-5.0 to +7.3) | no difference found |
| a: UD-IQ4_XS (unsloth), board row | d2: mudler APEX I-Compact (modified weights, third party) | 180 | 0 | 17 | 17 | 7 / 6 | 1 | +0.0 (-5.0 to +5.0) | no difference found |

Rows marked "board row" or "row of 2026-12-10" were asked on 2026-12-10 with benchmark 0.3.0 (stamp 1; the board's code finds the requests the same as those of 0.4.0) in another session; their run records name the same llama.cpp build as the rows of this wave (b13015, commit db7654fe6; benchmark 0.4.0, stamp 2), and are scored again here with the detector of 0.4.0. Row d1 is built on QAT weights: its pair is the maker's plain QAT Q4_0 row, not row a. Row e ran on Basalt with --kv fp8 (the pack refuses int8; the other Basalt rows ran with int8); no test is made against a llama.cpp row and no sentence attributes a difference to the engine.
<!-- /table:wave_gemma4_26b_a4b -->

## What the table shows

- The HauhauCS build is built on QAT weights, so it is compared with the maker's plain QAT Q4_0 row (added for that pair), not with row a.
- The Basalt row ran with `--kv fp8`; the first attempt with int8 did not start (the pack refuses int8). It stands in the table with its engine and format; no test is made against a llama.cpp row.
- No difference was found in any of the pairs above (the p values are in the table).
