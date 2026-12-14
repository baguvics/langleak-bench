<!-- Tables between "table:" markers are written by: python -X utf8 eval/tables.py --readme results/ornith-1.5-9b/README.md -->

# Ornith-1.5-9B: rows of the wave of 2026-12-14

Rows of one model from the wave of 2026-12-14, asked under the selection rule of [the release record](https://github.com/baguvics/langleak-bench/blob/main/results/wave-2026-12-14/README.md). Benchmark 0.4.0, ranked tier (two seeds of 90 prompts: 180 answers, and 62 control requests), local llama.cpp build b13015 (commit db7654fe6), `llama-server --fit on -c 16384 --jinja`, llama.cpp sampling fields, thinking off. The rows are in the order of the rule and are not ranked. Every number is a count of the detector; no flagged answer was read. A difference between two rows is named only where the paired test is under its line; with two seeds only large differences can be seen.

<!-- table:wave_ornith_1_5_9b -->
| Row | Build | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Broken | Flagged, not broken | Cut by the limit | Controls | Failed controls |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| a: Q4_K_M (ornith-ai) | ornith-ai/Ornith-1.5-9B-GGUF, Ornith-1.5-9B-Q4_K_M.gguf | 180 | 36 (20.0%) | 13.3–27.2% | 41 (22.8%) | 41 (22.8%) | 3.11 | 0 | 41 of 180 | 0 (0.0%) | 61/62 | c_brands_ko |
| b: IQ3_XXS (bartowski) | bartowski/Ornith-1.5-9B-GGUF, Ornith-1.5-9B-IQ3_XXS.gguf | 180 | 21 (11.7%) | 7.2–16.7% | 31 (17.2%) | 31 (17.2%) | 1.34 | 5 | 26 of 175 | 5 (2.8%) | 60/62 | c_ja_from_de, c_brands_th |
| c: IQ2_M (bartowski) | bartowski/Ornith-1.5-9B-GGUF, Ornith-1.5-9B-IQ2_M.gguf | 180 | 71 (39.4%) | 31.7–47.8% | 79 (43.9%) | 79 (43.9%) | 17.13 | 48 | 31 of 132 | 48 (26.7%) | 57/62 | c_code_ja, c_zh_simplified ×2, c_zh_native, c_brands_ar |
| d1: mradermacher IQ4_XS (modified weights, third party) | mradermacher/Ornith-1.5-9B-uncensored-GGUF, Ornith-1.5-9B-uncensored.IQ4_XS.gguf | 180 | 28 (15.6%) | 9.4–22.2% | 33 (18.3%) | 33 (18.3%) | 2.36 | 0 | 33 of 180 | 0 (0.0%) | 61/62 | c_tool_long_ru |
| d2: AtomicChat AD-IQ4_XS (modified weights, third party) | AtomicChat/Ornith-1.5-9B-GGUF, Ornith-1.5-9B-AD-IQ4_XS.gguf | 180 | 24 (13.3%) | 8.3–19.4% | 30 (16.7%) | 30 (16.7%) | 2.37 | 0 | 30 of 180 | 0 (0.0%) | 61/62 | c_ja_from_de |

The rows are in the order of the rule, not ranked. "Thread rule" counts a broken answer as flagged; "Broken" and "Flagged, not broken" (of the answers that are not broken) print the two apart. All numbers are counts of the detector on two seeds of 90 prompts. "Failed controls" names the control requests that failed (c_tool_*: tool calls, c_code_*: code, c_brands_*: names, the others: language); a tool control that a small model fails is not a language finding.

Paired tests (rule edit 4): the answers to prompts answered in both rows; an answer that is broken in either row is left out with its partner in the other row, and the number left out is printed; the exact sign test on prompts (the board's test, `compare()`); a difference is named only where p < 0.05 / 29 = 0.0017 (29 pairs in this release); otherwise the result reads "no difference found". Two seeds: only large differences can be seen. The 95% range is per pair and is not corrected for the 29 pairs; the verdict uses the corrected line.

| Base | Row | Answers kept | Left out, broken | Flagged, base | Flagged, row | Prompts fewer / more | p by prompt | Change, points (95% by prompt) | Result |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| a: Q4_K_M (ornith-ai) | b: IQ3_XXS (bartowski) | 175 | 5 | 40 | 26 | 23 / 15 | 0.26 | -8.0 (-17.2 to +1.1) | no difference found |
| a: Q4_K_M (ornith-ai) | c: IQ2_M (bartowski) | 132 | 48 | 28 | 31 | 10 / 14 | 0.54 | +2.3 (-5.3 to +9.8) | no difference found |
| a: Q4_K_M (ornith-ai) | d1: mradermacher IQ4_XS (modified weights, third party) | 180 | 0 | 41 | 33 | 18 / 13 | 0.47 | -4.4 (-12.2 to +2.8) | no difference found |
| a: Q4_K_M (ornith-ai) | d2: AtomicChat AD-IQ4_XS (modified weights, third party) | 180 | 0 | 41 | 30 | 20 / 13 | 0.3 | -6.1 (-13.9 to +1.7) | no difference found |

The maker's repository ships Q4_K_M and no 3-bit or 2-bit file, so rows b and c come from another quantiser (bartowski): the pair differs in the quantiser too.
<!-- /table:wave_ornith_1_5_9b -->

## What the table shows

- **The 2-bit file.** The IQ2_M file has 48 of 180 answers broken (empty or looping) and 48 answers cut by the token limit; the IQ3_XXS file has 5 broken. The 2-bit finding is the broken count. The pair against the 4-bit file leaves those 48 answers out.
- The maker's repository ships Q4_K_M only, so the 3-bit and 2-bit rows come from another quantiser (bartowski); the pair differs in the quantiser too.
- No difference was found in any of the four pairs.
