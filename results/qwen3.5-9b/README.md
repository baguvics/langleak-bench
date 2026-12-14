<!-- Tables between "table:" markers are written by: python -X utf8 eval/tables.py --readme results/qwen3.5-9b/README.md -->

# Qwen3.5-9B: rows of the wave of 2026-12-14

Rows of one model from the wave of 2026-12-14, asked under the selection rule of [the release record](https://github.com/baguvics/langleak-bench/blob/main/results/wave-2026-12-14/README.md). Benchmark 0.4.0, ranked tier (two seeds of 90 prompts: 180 answers, and 62 control requests), local llama.cpp build b13015 (commit db7654fe6), `llama-server --fit on -c 16384 --jinja`, llama.cpp sampling fields, thinking off. The rows are in the order of the rule and are not ranked. Every number is a count of the detector; no flagged answer was read. A difference between two rows is named only where the paired test is under its line; with two seeds only large differences can be seen.

<!-- table:wave_qwen3_5_9b -->
| Row | Build | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Broken | Flagged, not broken | Cut by the limit | Controls | Failed controls |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| a: IQ4_XS (unsloth) | unsloth/Qwen3.5-9B-GGUF, Qwen3.5-9B-IQ4_XS.gguf | 180 | 18 (10.0%) | 6.1–15.0% | 22 (12.2%) | 22 (12.2%) | 1.30 | 0 | 22 of 180 | 0 (0.0%) | 56/62 | c_zh_simplified ×2, c_brands_ar ×2, c_brands_ko ×2 |
| b: UD-IQ3_XXS (unsloth) | unsloth/Qwen3.5-9B-GGUF, Qwen3.5-9B-UD-IQ3_XXS.gguf | 180 | 15 (8.3%) | 4.4–12.8% | 18 (10.0%) | 19 (10.6%) | 1.26 | 3 | 16 of 177 | 3 (1.7%) | 59/62 | c_zh_simplified ×2, c_brands_ko |
| c: UD-Q2_K_XL (unsloth) | unsloth/Qwen3.5-9B-GGUF, Qwen3.5-9B-UD-Q2_K_XL.gguf | 180 | 20 (11.1%) | 5.6–17.2% | 20 (11.1%) | 20 (11.1%) | 0.28 | 15 | 5 of 165 | 16 (8.9%) | 58/62 | c_zh_simplified ×2, c_brands_ko, c_tool_long_de |
| d1: DavidAU Defiant-Fable NEO-MAX IQ4_XS (modified weights, third party) | DavidAU/Qwen3.5-9B-The-Defiant-Fable-Uncensored-Heretic-NEO-IMATRIX-MAX-MTP-GGUF, Qwen3.5-9B-The-Defiant-Fable-Uncnr-Heretic-NEO-MAX-IQ4_XS.gguf | 180 | 7 (3.9%) | 1.1–6.7% | 10 (5.6%) | 10 (5.6%) | 0.74 | 0 | 10 of 180 | 0 (0.0%) | 59/62 | c_ko_from_ja, c_zh_simplified, c_brands_ko |
| d2: prism-ml Ternary-Bonsai-2-9B Q2_0 (modified weights, third party) | prism-ml/Ternary-Bonsai-2-9B-gguf, Ternary-Bonsai-2-9B-Q2_0.gguf | 180 | 36 (20.0%) | 13.3–27.2% | 49 (27.2%) | 49 (27.2%) | 3.42 | 7 | 42 of 173 | 4 (2.2%) | 55/62 | c_zh_from_th, c_zh_from_de, c_ja_from_de, c_zh_simplified ×2, c_brands_ko ×2 |

The rows are in the order of the rule, not ranked. "Thread rule" counts a broken answer as flagged; "Broken" and "Flagged, not broken" (of the answers that are not broken) print the two apart. All numbers are counts of the detector on two seeds of 90 prompts. "Failed controls" names the control requests that failed (c_tool_*: tool calls, c_code_*: code, c_brands_*: names, the others: language); a tool control that a small model fails is not a language finding.

Paired tests (rule edit 4): the answers to prompts answered in both rows; an answer that is broken in either row is left out with its partner in the other row, and the number left out is printed; the exact sign test on prompts (the board's test, `compare()`); a difference is named only where p < 0.05 / 29 = 0.0017 (29 pairs in this release); otherwise the result reads "no difference found". Two seeds: only large differences can be seen. The 95% range is per pair and is not corrected for the 29 pairs; the verdict uses the corrected line.

| Base | Row | Answers kept | Left out, broken | Flagged, base | Flagged, row | Prompts fewer / more | p by prompt | Change, points (95% by prompt) | Result |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| a: IQ4_XS (unsloth) | b: UD-IQ3_XXS (unsloth) | 177 | 3 | 22 | 16 | 15 / 10 | 0.42 | -3.4 (-9.7 to +2.8) | no difference found |
| a: IQ4_XS (unsloth) | c: UD-Q2_K_XL (unsloth) | 165 | 15 | 22 | 5 | 19 / 4 | 0.0026 | -10.3 (-16.0 to -4.3) | no difference found |
| a: IQ4_XS (unsloth) | d1: DavidAU Defiant-Fable NEO-MAX IQ4_XS (modified weights, third party) | 180 | 0 | 22 | 10 | 18 / 8 | 0.076 | -6.7 (-12.8 to -1.1) | no difference found |
| b: UD-IQ3_XXS (unsloth) | d2: prism-ml Ternary-Bonsai-2-9B Q2_0 (modified weights, third party) (another bit level) | 171 | 9 | 16 | 42 | 5 / 26 | 1.9e-4 | +15.2 (+7.6 to +22.6) | difference: more flagged answers |

No older row of this model is on the board; row a is the reference of this table. Rows d1 and d2 are named by build.
<!-- /table:wave_qwen3_5_9b -->

## What the table shows

- **Ternary-Bonsai-2-9B against the 3-bit file.** The Q2_0 file of Ternary-Bonsai-2-9B had more flagged answers than the UD-IQ3_XXS file of the unchanged model: 42 against 16 of 171; 7 of its answers were broken. The two files are at different bit levels and the build is a retrained ternary model, so the pair shows the two files, not a method.
- **The 2-bit file.** The UD-Q2_K_XL file has 15 of 180 answers broken (empty or looping) and 16 answers cut by the token limit; the UD-IQ3_XXS file has 3 broken. The 2-bit finding is that count. The pair against the 4-bit file leaves those 15 answers out and is not read as a statement about leaks.
- Row d1 has 10 of 180 flagged answers, near the line of 5% under which flagged answers are read; they were not read here.
- Other pairs: no difference found.
