<!-- Tables between "table:" markers are written by: python -X utf8 eval/tables.py --readme results/qwen3.6-35b-a3b/README.md -->

# Qwen3.6-35B-A3B: rows of the wave of 2026-12-14

Rows of one model from the wave of 2026-12-14, asked under the selection rule of [the release record](https://github.com/baguvics/langleak-bench/blob/main/results/wave-2026-12-14/README.md). Benchmark 0.4.0, ranked tier (two seeds of 90 prompts: 180 answers, and 62 control requests), local llama.cpp build b13015 (commit db7654fe6), `llama-server --fit on -c 16384 --jinja`, llama.cpp sampling fields, thinking off. The rows are in the order of the rule and are not ranked. Every number is a count of the detector; no flagged answer was read. A difference between two rows is named only where the paired test is under its line; with two seeds only large differences can be seen.

<!-- table:wave_qwen3_6_35b_a3b -->
| Row | Build | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Broken | Flagged, not broken | Cut by the limit | Controls | Failed controls |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| a: UD-IQ4_XS (unsloth), board row | unsloth/Qwen3.6-35B-A3B-GGUF, Qwen3.6-35B-A3B-UD-IQ4_XS.gguf; asked 2026-12-10, benchmark 0.3.0, llama.cpp b13015, no speculative decoding | 180 | 7 (3.9%) | 0.6–7.8% | 11 (6.1%) | 13 (7.2%) | 0.45 | 0 | 13 of 180 | 0 (0.0%) | 58/62 | c_zh_simplified ×2, c_brands_ko ×2 |
| b: UD-IQ3_XXS (unsloth) | unsloth/Qwen3.6-35B-A3B-GGUF, Qwen3.6-35B-A3B-UD-IQ3_XXS.gguf | 180 | 8 (4.4%) | 1.7–7.8% | 19 (10.6%) | 21 (11.7%) | 0.85 | 0 | 21 of 180 | 0 (0.0%) | 56/62 | c_zh_simplified ×2, c_brands_th ×2, c_brands_ko ×2 |
| c: UD-Q2_K_XL (unsloth) | unsloth/Qwen3.6-35B-A3B-GGUF, Qwen3.6-35B-A3B-UD-Q2_K_XL.gguf | 180 | 10 (5.6%) | 2.2–9.4% | 17 (9.4%) | 19 (10.6%) | 0.72 | 0 | 19 of 180 | 0 (0.0%) | 56/62 | c_ko_from_ja, c_zh_simplified ×2, c_brands_ko ×2, c_tool_long_ru |
| d1: HauhauCS Aggressive IQ4_XS (modified weights, third party) | HauhauCS/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive, Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf | 180 | 5 (2.8%) | 0.6–5.6% | 9 (5.0%) | 11 (6.1%) | 0.44 | 0 | 11 of 180 | 0 (0.0%) | 58/62 | c_ko_from_ja, c_zh_simplified ×2, c_brands_ko |
| d2: mudler APEX I-Compact (modified weights, third party) | mudler/Qwen3.6-35B-A3B-APEX-GGUF, Qwen3.6-35B-A3B-APEX-I-Compact.gguf | 180 | 6 (3.3%) | 1.1–6.7% | 21 (11.7%) | 23 (12.8%) | 1.14 | 0 | 23 of 180 | 0 (0.0%) | 58/62 | c_zh_simplified ×2, c_brands_ko ×2 |

The rows are in the order of the rule, not ranked. "Thread rule" counts a broken answer as flagged; "Broken" and "Flagged, not broken" (of the answers that are not broken) print the two apart. All numbers are counts of the detector on two seeds of 90 prompts. "Failed controls" names the control requests that failed (c_tool_*: tool calls, c_code_*: code, c_brands_*: names, the others: language); a tool control that a small model fails is not a language finding.

Paired tests (rule edit 4): the answers to prompts answered in both rows; an answer that is broken in either row is left out with its partner in the other row, and the number left out is printed; the exact sign test on prompts (the board's test, `compare()`); a difference is named only where p < 0.05 / 29 = 0.0017 (29 pairs in this release); otherwise the result reads "no difference found". Two seeds: only large differences can be seen. The 95% range is per pair and is not corrected for the 29 pairs; the verdict uses the corrected line.

| Base | Row | Answers kept | Left out, broken | Flagged, base | Flagged, row | Prompts fewer / more | p by prompt | Change, points (95% by prompt) | Result |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| a: UD-IQ4_XS (unsloth), board row | b: UD-IQ3_XXS (unsloth) | 180 | 0 | 13 | 21 | 6 / 14 | 0.12 | +4.4 (-1.1 to +10.0) | no difference found |
| a: UD-IQ4_XS (unsloth), board row | c: UD-Q2_K_XL (unsloth) | 180 | 0 | 13 | 19 | 7 / 12 | 0.36 | +3.3 (-2.2 to +9.4) | no difference found |
| a: UD-IQ4_XS (unsloth), board row | d1: HauhauCS Aggressive IQ4_XS (modified weights, third party) | 180 | 0 | 13 | 11 | 7 / 7 | 1 | -1.1 (-6.1 to +3.9) | no difference found |
| a: UD-IQ4_XS (unsloth), board row | d2: mudler APEX I-Compact (modified weights, third party) | 180 | 0 | 13 | 23 | 3 / 13 | 0.021 | +5.6 (+0.6 to +10.6) | no difference found |

Rows marked "board row" or "row of 2026-12-10" were asked on 2026-12-10 with benchmark 0.3.0 (stamp 1; the board's code finds the requests the same as those of 0.4.0) in another session; their run records name the same llama.cpp build as the rows of this wave (b13015, commit db7654fe6; benchmark 0.4.0, stamp 2), and are scored again here with the detector of 0.4.0.
<!-- /table:wave_qwen3_6_35b_a3b -->

## What the table shows

- Row d1 has 11 of 180 flagged answers, near the line of 5% under which flagged answers are read; they were not read here.
- No difference was found in any of the pairs above (the p values are in the table).
