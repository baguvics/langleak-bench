<!-- Tables between "table:" markers are written by: python -X utf8 eval/tables.py --readme results/gemma-4-e2b-it/README.md -->

# Gemma 4 E2B it: rows of the wave of 2026-12-14

Rows of one model from the wave of 2026-12-14, asked under the selection rule of [the release record](https://github.com/baguvics/langleak-bench/blob/main/results/wave-2026-12-14/README.md). Benchmark 0.4.0, ranked tier (two seeds of 90 prompts: 180 answers, and 62 control requests), local llama.cpp build b13015 (commit db7654fe6), `llama-server --fit on -c 16384 --jinja`, llama.cpp sampling fields, thinking off. The rows are in the order of the rule and are not ranked. Every number is a count of the detector; no flagged answer was read. A difference between two rows is named only where the paired test is under its line; with two seeds only large differences can be seen.

<!-- table:wave_gemma_4_e2b_it -->
| Row | Build | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Broken | Flagged, not broken | Cut by the limit | Controls | Failed controls |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| a: IQ4_XS (unsloth) | unsloth/gemma-4-E2B-it-GGUF, gemma-4-E2B-it-IQ4_XS.gguf | 180 | 13 (7.2%) | 2.8–12.8% | 14 (7.8%) | 14 (7.8%) | 1.62 | 0 | 14 of 180 | 0 (0.0%) | 58/62 | c_zh_simplified ×2, c_brands_ar, c_brands_ko |
| b: UD-IQ3_XXS (unsloth) | unsloth/gemma-4-E2B-it-GGUF, gemma-4-E2B-it-UD-IQ3_XXS.gguf | 180 | 22 (12.2%) | 6.7–18.9% | 30 (16.7%) | 30 (16.7%) | 3.44 | 2 | 28 of 178 | 1 (0.6%) | 60/62 | c_zh_simplified ×2 |
| c: UD-Q2_K_XL (unsloth) | unsloth/gemma-4-E2B-it-GGUF, gemma-4-E2B-it-UD-Q2_K_XL.gguf | 180 | 36 (20.0%) | 13.3–27.8% | 48 (26.7%) | 48 (26.7%) | 16.77 | 2 | 46 of 178 | 1 (0.6%) | 61/62 | c_zh_simplified |
| d1: HauhauCS Aggressive Q4_K_P (modified weights, third party) | HauhauCS/Gemma-4-E2B-Uncensored-HauhauCS-Aggressive, Gemma-4-E2B-Uncensored-HauhauCS-Aggressive-Q4_K_P.gguf | 180 | 17 (9.4%) | 4.4–15.0% | 25 (13.9%) | 25 (13.9%) | 2.27 | 1 | 24 of 179 | 1 (0.6%) | 62/62 | – |
| d2: turintech Artemis IQ3_XXS (modified weights, third party) | turintech/gemma-4-E2B-it-Artemis-GGUF, gemma-4-E2B-it-Artemis-IQ3_XXS.gguf | 180 | 14 (7.8%) | 3.3–12.8% | 27 (15.0%) | 27 (15.0%) | 2.48 | 1 | 26 of 179 | 1 (0.6%) | 60/62 | c_ru_from_en, c_brands_ar |

The rows are in the order of the rule, not ranked. "Thread rule" counts a broken answer as flagged; "Broken" and "Flagged, not broken" (of the answers that are not broken) print the two apart. All numbers are counts of the detector on two seeds of 90 prompts. "Failed controls" names the control requests that failed (c_tool_*: tool calls, c_code_*: code, c_brands_*: names, the others: language); a tool control that a small model fails is not a language finding.

Paired tests (rule edit 4): the answers to prompts answered in both rows; an answer that is broken in either row is left out with its partner in the other row, and the number left out is printed; the exact sign test on prompts (the board's test, `compare()`); a difference is named only where p < 0.05 / 29 = 0.0017 (29 pairs in this release); otherwise the result reads "no difference found". Two seeds: only large differences can be seen. The 95% range is per pair and is not corrected for the 29 pairs; the verdict uses the corrected line.

| Base | Row | Answers kept | Left out, broken | Flagged, base | Flagged, row | Prompts fewer / more | p by prompt | Change, points (95% by prompt) | Result |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| a: IQ4_XS (unsloth) | b: UD-IQ3_XXS (unsloth) | 178 | 2 | 14 | 28 | 2 / 14 | 0.0042 | +7.9 (+2.2 to +13.3) | no difference found |
| a: IQ4_XS (unsloth) | c: UD-Q2_K_XL (unsloth) | 178 | 2 | 14 | 46 | 1 / 26 | 4.2e-7 | +18.0 (+11.1 to +25.1) | difference: more flagged answers |
| a: IQ4_XS (unsloth) | d1: HauhauCS Aggressive Q4_K_P (modified weights, third party) (another quant type, same bit level) | 179 | 1 | 14 | 24 | 3 / 14 | 0.013 | +5.6 (+0.0 to +11.2) | no difference found |
| b: UD-IQ3_XXS (unsloth) | d2: turintech Artemis IQ3_XXS (modified weights, third party) (built from the QAT checkpoint; build and QAT base together) | 177 | 3 | 27 | 26 | 9 / 6 | 0.61 | -0.6 (-5.1 to +5.1) | no difference found |

Row a is the plain IQ4_XS file (the repository has no UD-IQ4_XS). Row d1 ships a Q4_K_P file: the same bit level as row a with another quant type. Row d2 has no 4-bit file and pairs with row b; it was built from the maker's QAT checkpoint. This model replaced Inkling-2-Mini in the wave (see the release record).
<!-- /table:wave_gemma_4_e2b_it -->

## What the table shows

- **UD-Q2_K_XL against IQ4_XS, one repository.** The UD-Q2_K_XL file had more flagged answers than the IQ4_XS file: 46 against 14 of 178 (2 answers left out as broken). The other 4-bit against 2-bit pairs of this wave show no difference, so this is not read as a statement about 2-bit files in general.
- Row d1 (Q4_K_P) is the same bit level as row a with another quant type. Row d2 has no 4-bit file and pairs with row b; it was built from the maker's QAT checkpoint, so the pair shows the build and its base together.
- Other pairs: no difference found.
