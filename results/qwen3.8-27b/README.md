<!-- Tables between "table:" markers are written by: python -X utf8 eval/tables.py --readme results/qwen3.8-27b/README.md -->

# Qwen3.8-27B: rows of the wave of 2026-12-14

Rows of one model from the wave of 2026-12-14, asked under the selection rule of [the release record](https://github.com/baguvics/langleak-bench/blob/main/results/wave-2026-12-14/README.md). Benchmark 0.4.0, ranked tier (two seeds of 90 prompts: 180 answers, and 62 control requests), local llama.cpp build b13015 (commit db7654fe6), `llama-server --fit on -c 16384 --jinja`, llama.cpp sampling fields, thinking off. The rows are in the order of the rule and are not ranked. Every number is a count of the detector; no flagged answer was read. A difference between two rows is named only where the paired test is under its line; with two seeds only large differences can be seen.

<!-- table:wave_qwen3_8_27b -->
| Row | Build | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Broken | Flagged, not broken | Cut by the limit | Controls | Failed controls |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| a: UD-IQ4_XS (unsloth), board row | unsloth/Qwen3.8-27B-GGUF, Qwen3.8-27B-UD-IQ4_XS.gguf; asked 2026-12-10, benchmark 0.3.0, llama.cpp b13015, no speculative decoding | 180 | 9 (5.0%) | 2.2–8.3% | 11 (6.1%) | 12 (6.7%) | 0.37 | 0 | 12 of 180 | 0 (0.0%) | 61/62 | c_zh_simplified |
| b: UD-IQ3_XXS (unsloth) | unsloth/Qwen3.8-27B-GGUF, Qwen3.8-27B-UD-IQ3_XXS.gguf | 180 | 7 (3.9%) | 1.7–6.7% | 9 (5.0%) | 9 (5.0%) | 0.47 | 0 | 9 of 180 | 0 (0.0%) | 59/62 | c_zh_simplified, c_brands_ar, c_tool_th |
| c: UD-Q2_K_XL (unsloth) | unsloth/Qwen3.8-27B-GGUF, Qwen3.8-27B-UD-Q2_K_XL.gguf | 180 | 19 (10.6%) | 6.1–15.6% | 21 (11.7%) | 23 (12.8%) | 0.75 | 0 | 23 of 180 | 0 (0.0%) | 59/62 | c_zh_simplified ×2, c_brands_ar |
| d2: byteshape IQ4_XS-3.84bpw (modified weights, third party) | byteshape/Qwen3.8-27B-GGUF, Qwen3.8-27B-IQ4_XS-3.84bpw.gguf | 180 | 10 (5.6%) | 2.2–8.9% | 12 (6.7%) | 14 (7.8%) | 0.46 | 0 | 14 of 180 | 0 (0.0%) | 59/62 | c_zh_simplified ×2, c_brands_ar |

The rows are in the order of the rule, not ranked. "Thread rule" counts a broken answer as flagged; "Broken" and "Flagged, not broken" (of the answers that are not broken) print the two apart. All numbers are counts of the detector on two seeds of 90 prompts. "Failed controls" names the control requests that failed (c_tool_*: tool calls, c_code_*: code, c_brands_*: names, the others: language); a tool control that a small model fails is not a language finding.

Paired tests (rule edit 4): the answers to prompts answered in both rows; an answer that is broken in either row is left out with its partner in the other row, and the number left out is printed; the exact sign test on prompts (the board's test, `compare()`); a difference is named only where p < 0.05 / 29 = 0.0017 (29 pairs in this release); otherwise the result reads "no difference found". Two seeds: only large differences can be seen. The 95% range is per pair and is not corrected for the 29 pairs; the verdict uses the corrected line.

| Base | Row | Answers kept | Left out, broken | Flagged, base | Flagged, row | Prompts fewer / more | p by prompt | Change, points (95% by prompt) | Result |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| a: UD-IQ4_XS (unsloth), board row | b: UD-IQ3_XXS (unsloth) | 180 | 0 | 12 | 9 | 9 / 7 | 0.8 | -1.7 (-6.1 to +2.8) | no difference found |
| a: UD-IQ4_XS (unsloth), board row | c: UD-Q2_K_XL (unsloth) | 180 | 0 | 12 | 23 | 6 / 15 | 0.078 | +6.1 (+0.6 to +11.7) | no difference found |
| a: UD-IQ4_XS (unsloth), board row | d2: byteshape IQ4_XS-3.84bpw (modified weights, third party) | 180 | 0 | 12 | 14 | 5 / 7 | 0.77 | +1.1 (-2.8 to +5.0) | no difference found |

Rows marked "board row" or "row of 2026-12-10" were asked on 2026-12-10 with benchmark 0.3.0 (stamp 1; the board's code finds the requests the same as those of 0.4.0) in another session; their run records name the same llama.cpp build as the rows of this wave (b13015, commit db7654fe6; benchmark 0.4.0, stamp 2), and are scored again here with the detector of 0.4.0. Rows d1 (23.9 tokens/s, under the floor of 25) and e (the Basalt pack needs 16 GiB of weights on a 16 GB GPU) were not run.
<!-- /table:wave_qwen3_8_27b -->

## What the table shows

- Row b has 9 of 180 flagged answers, near the line of 5% under which flagged answers are read; they were not read here.
- No difference was found in any of the pairs above (the p values are in the table).
