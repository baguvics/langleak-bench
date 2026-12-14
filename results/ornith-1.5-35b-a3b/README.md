<!-- Tables between "table:" markers are written by: python -X utf8 eval/tables.py --readme results/ornith-1.5-35b-a3b/README.md -->

# Ornith-1.5-35B-A3B: rows of the wave of 2026-12-14

Rows of one model from the wave of 2026-12-14, asked under the selection rule of [the release record](https://github.com/baguvics/langleak-bench/blob/main/results/wave-2026-12-14/README.md). Benchmark 0.4.0, ranked tier (two seeds of 90 prompts: 180 answers, and 62 control requests), local llama.cpp build b13015 (commit db7654fe6), `llama-server --fit on -c 16384 --jinja`, llama.cpp sampling fields, thinking off. The rows are in the order of the rule and are not ranked. Every number is a count of the detector; no flagged answer was read. A difference between two rows is named only where the paired test is under its line; with two seeds only large differences can be seen.

<!-- table:wave_ornith_1_5_35b_a3b -->
| Row | Build | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Broken | Flagged, not broken | Cut by the limit | Controls | Failed controls |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| a: Q4_K_M (ornith-ai) | ornith-ai/Ornith-1.5-35B-A3B-GGUF, Ornith-1.5-35B-Q4_K_M.gguf | 180 | 24 (13.3%) | 7.8–19.4% | 32 (17.8%) | 32 (17.8%) | 1.47 | 0 | 32 of 180 | 0 (0.0%) | 59/62 | c_code_el, c_en_from_el ×2 |
| b: IQ3_XXS (bartowski) | bartowski/Ornith-1.5-35B-A3B-GGUF, Ornith-1.5-35B-A3B-IQ3_XXS.gguf | 180 | 31 (17.2%) | 11.1–23.9% | 42 (23.3%) | 42 (23.3%) | 2.92 | 0 | 42 of 180 | 0 (0.0%) | 59/62 | c_en_from_el, c_hanja_ko, c_tool_long_de |
| c: IQ2_M (bartowski) | bartowski/Ornith-1.5-35B-A3B-GGUF, Ornith-1.5-35B-A3B-IQ2_M.gguf | 180 | 31 (17.2%) | 10.6–23.9% | 42 (23.3%) | 43 (23.9%) | 9.12 | 1 | 42 of 179 | 1 (0.6%) | 59/62 | c_brands_th, c_brands_ko, c_tool_long_ru |
| d1: peculiar-ragdoll Cyber-Tiel-Coder UD-IQ4_XS (modified weights, third party) | peculiar-ragdoll/Cyber-Tiel-Coder-35B-A3B-GGUF-MTP, Cyber-Tiel-Coder-35B-A3B-MTP-UD-IQ4_XS.gguf | 180 | 25 (13.9%) | 8.9–19.4% | 32 (17.8%) | 33 (18.3%) | 2.16 | 1 | 32 of 179 | 1 (0.6%) | 59/62 | c_brands_th ×2, c_brands_ar |
| d2: peculiar-ragdoll Tiel-Coder UD-IQ4_XS (modified weights, third party) | peculiar-ragdoll/Tiel-Coder-35B-A3B-GGUF-MTP, Tiel-Coder-35B-A3B-MTP-UD-IQ4_XS.gguf | 180 | 22 (12.2%) | 7.8–17.2% | 29 (16.1%) | 30 (16.7%) | 1.88 | 0 | 30 of 180 | 0 (0.0%) | 62/62 | – |

The rows are in the order of the rule, not ranked. "Thread rule" counts a broken answer as flagged; "Broken" and "Flagged, not broken" (of the answers that are not broken) print the two apart. All numbers are counts of the detector on two seeds of 90 prompts. "Failed controls" names the control requests that failed (c_tool_*: tool calls, c_code_*: code, c_brands_*: names, the others: language); a tool control that a small model fails is not a language finding.

Paired tests (rule edit 4): the answers to prompts answered in both rows; an answer that is broken in either row is left out with its partner in the other row, and the number left out is printed; the exact sign test on prompts (the board's test, `compare()`); a difference is named only where p < 0.05 / 29 = 0.0017 (29 pairs in this release); otherwise the result reads "no difference found". Two seeds: only large differences can be seen. The 95% range is per pair and is not corrected for the 29 pairs; the verdict uses the corrected line.

| Base | Row | Answers kept | Left out, broken | Flagged, base | Flagged, row | Prompts fewer / more | p by prompt | Change, points (95% by prompt) | Result |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| a: Q4_K_M (ornith-ai) | b: IQ3_XXS (bartowski) | 180 | 0 | 32 | 42 | 14 / 20 | 0.39 | +5.6 (-2.2 to +13.9) | no difference found |
| a: Q4_K_M (ornith-ai) | c: IQ2_M (bartowski) | 179 | 1 | 32 | 42 | 10 / 18 | 0.18 | +5.6 (-1.7 to +12.8) | no difference found |
| a: Q4_K_M (ornith-ai) | d1: peculiar-ragdoll Cyber-Tiel-Coder UD-IQ4_XS (modified weights, third party) | 179 | 1 | 32 | 32 | 14 / 17 | 0.72 | +0.0 (-7.8 to +7.8) | no difference found |
| a: Q4_K_M (ornith-ai) | d2: peculiar-ragdoll Tiel-Coder UD-IQ4_XS (modified weights, third party) | 180 | 0 | 32 | 30 | 13 / 13 | 1 | -1.1 (-7.8 to +5.6) | no difference found |

The maker's repository ships Q4_K_M and no 3-bit or 2-bit file, so rows b and c come from another quantiser (bartowski). Rows d1 and d2 are two builds of one maker.
<!-- /table:wave_ornith_1_5_35b_a3b -->

## What the table shows

- The maker's repository ships Q4_K_M only, so the 3-bit and 2-bit rows come from another quantiser (bartowski).
- Rows d1 and d2 are two builds of one maker; they are compared with row a, not with each other.
- No difference was found in any of the pairs above (the p values are in the table).
