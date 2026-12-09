# The token limits of version 0.2.0: the numbers behind them (2026-12-09)

Applied on 2026-12-09 to `eval/prompts.json`, `prompts_code.json`, `prompts_hard.json` and `prompts_tools.json` (1000 / 3300 / 2100); `VERSION` is 0.2.0.

## The limits

| Kind | 0.1.0 | Tokens the worst normal answer needs | With 10 % | 0.2.0 | What the number rests on |
|---|---:|---:|---:|---:|---|
| short | 500 | 821 | 903 | **1000** | a complete answer of 174 words (Hindi, stock Qwen4, the thank-you note) under the costliest tokeniser of the planned families for Hindi (the Qwen3 one, 4.72 tokens per word). Measured; no estimate involved. |
| long | 1100 | 2990 | 3289 | **3300** | the longest Greek answer of Gemma 3 12B, 412 words when cut and about 520 when complete (estimate), under the Qwen3 tokeniser (5.74 tokens per Greek word). With answers seen complete only: 2700 (Hindi, 572 words, Gemma 3 12B, times 4.72). |
| control | 700 | 1884 | 2072 | **2100** | code controls only; every other control needs under 900 (the two long tool controls 1341, see below). The 1884 is the longest complete Greek code answer (2811 characters) under the Qwen3 tokeniser. Measured on 50 complete code answers of Qwen4: 20 with thinking on and the 30 of the probe below. |

Probe (2026-12-09, local GPU, 30 requests, about four minutes): the five code controls, stock Qwen4, thinking off,
six seeds, limit 4000. All 30 answers ended by themselves: 475 to 1281 tokens, 1155 to 3239 characters. The
longest answers per language are of the same size as those of the thinking runs (Thai 3239 against 3297
characters, Japanese 2591 against 3092, Greek 2214 against 2811), so the need stays at 1884 and the limit is
2100 (the earlier proposal of 2500 held a margin for the missing measurement). Other models are not measured
complete, but at 700 tokens they are cut as often as Qwen4 (19 to 24 of 30 code answers in each of the five
files, Gemma 3 12B 20), which does not point at longer code answers.

"Planned families" are the tokenisers of Qwen 3.x and Qwen4 (two different ones: Qwen3-4B has the older Qwen
tokeniser, Qwen3.6, Qwen3.8 and Qwen4 share the newer one), Gemma and Llama 3. The need is the product of the longest
answer of ANY measured model and the costliest tokeniser of ANY planned family for that language, so it describes a
model that is as wordy as Gemma 3 and tokenises as badly as Qwen3-4B. The models as they are needed less with
their own tokeniser: long 1251 (stock Qwen4), 1378 (adapter v1.0), 2121 (Qwen3-4B, Hindi), 1629 (Gemma 3 12B);
short 390, 353, 663, 444.

Not covered by these limits: tokenisers that split a script into bytes. With the SentencePiece vocabulary of
Llama 2 and Mistral v1, or the DeepSeek-LLM one, a long answer needs up to 5400 tokens (Thai, 3.83 tokens per
two letters) and a short one up to 1330 (Korean); with GPT-2's up to 6450. None of them is a planned family. The
runner will say loudly when a run has more than a small share of cut answers, so such a family is seen at once.

Other files: `prompts_code.json` and `prompts_hard.json` get the same three numbers (their code controls hit 700
in 12 to 37 of 84 answers). `prompts_tools.json` has 400 for everything and 13 to 17 of its 60 controls end at
the limit; it gets the control limit as well. The two overrides of 1500 (`c_tool_long_ru`, `c_tool_long_de`) are
removed: they would now lower the limit, and the longest answer there needs 1341 (Gemma 3 12B, Russian). The two
sealed prompt files keep 500 / 1100 / 700: their hashes are published and both sets are spent. Thinking runs still
add 4000.

## How it was measured

Answers: five files with six seeds each: stock Qwen4, the preview adapter with LPFchan v3.1, adapter v1.0, and the
two calibration runs (Qwen3-4B, Gemma 3 12B); 540 answers and about 150 controls per file. All five files were made
under version 0.1.0, with its lower limits; the two calibration files are not in the repository (the same two models
asked again under 0.2.0 are in `results/qwen3-4b/` and `results/gemma3-12b/`). Tokens: counted by
`llama-tokenize` from the vocabulary of a GGUF file, no model run and no download. 

Words: as the detector counts them; for Thai, Japanese and Chinese a "word" is two letters.

### A. The tool agrees with the token counts the server recorded

```
== A. tool count against the tokens the server recorded (same answers)
   exact.Qwen4_stock.txt recorded 15733 answers 40 {'Qwen3-4B': 20793, 'Qwen4': 15717}
   exact.Qwen3-4B.txt recorded 16988 answers 40 {'Qwen3-4B': 16944, 'Qwen3.6': 12968, 'Qwen3.8': 12968, 'Qwen4': 12966, 'qwen35 (vocab)': 16919}
   exact.Gemma_3_12B.txt recorded 16908 answers 40 {'Qwen3-4B': 23129, 'Qwen4': 17173, 'gemma-4 (vocab)': 16882}
```

So the high cost of Greek and Hindi on Qwen3-4B is the tokeniser itself. The `gemma-4` vocabulary stands in for
Gemma 3 (16,882 against 16,908 recorded). Qwen3.6, Qwen3.8 and Qwen4 give identical counts.

### B. Tokens per word by tokeniser and language

| tokeniser | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3-4B | 2.63 | 3.66 | 1.99 | 1.77 | 1.64 | 3.04 | 5.74 | 2.57 | 2.49 | 4.72 | 1.20 | 2.97 | 1.61 | 1.54 | 1.82 |
| Qwen3.6 | 2.03 | 2.63 | 1.69 | 1.55 | 1.43 | 2.45 | 2.60 | 2.03 | 2.99 | 2.19 | 0.56 | 2.21 | 1.33 | 1.41 | 1.59 |
| Qwen3.8 | 2.03 | 2.63 | 1.69 | 1.55 | 1.43 | 2.45 | 2.60 | 2.03 | 2.99 | 2.19 | 0.56 | 2.21 | 1.33 | 1.41 | 1.59 |
| Qwen4 | 2.03 | 2.63 | 1.69 | 1.55 | 1.43 | 2.45 | 2.60 | 2.03 | 2.99 | 2.19 | 0.56 | 2.21 | 1.33 | 1.41 | 1.59 |
| command-r | 2.05 | 2.20 | 1.78 | 1.54 | 1.40 | 2.97 | 2.06 | 2.44 | 2.39 | 3.31 | 2.14 | 2.45 | 1.46 | 1.78 | 1.82 |
| deepseek-llm | 3.21 | 3.71 | 2.50 | 2.14 | 1.86 | 3.66 | 5.12 | 5.79 | 5.97 | 6.51 | 3.83 | 7.05 | 2.84 | 1.60 | 2.70 |
| gemma-4 (vocab) | 2.04 | 2.41 | 1.69 | 1.53 | 1.37 | 2.45 | 2.63 | 2.25 | 2.82 | 1.39 | 0.72 | 2.44 | 1.36 | 1.67 | 1.78 |
| gpt-2 | 8.03 | 8.32 | 2.75 | 2.22 | 2.20 | 3.83 | 7.55 | 6.51 | 6.82 | 7.73 | 4.07 | 8.74 | 3.38 | 4.97 | 5.08 |
| llama-bpe (Llama 3) | 2.40 | 2.44 | 1.99 | 1.78 | 1.65 | 3.00 | 2.69 | 2.52 | 5.65 | 2.62 | 1.03 | 2.68 | 1.72 | 2.01 | 2.18 |
| llama-spm (Llama 2, Mistral v1) | 2.93 | 3.01 | 2.17 | 1.95 | 1.87 | 3.00 | 6.61 | 5.62 | 5.84 | 5.48 | 2.30 | 6.55 | 2.81 | 3.63 | 4.08 |
| phi-3 | 2.93 | 3.01 | 2.17 | 1.95 | 1.87 | 3.00 | 6.61 | 5.62 | 5.84 | 5.48 | 2.30 | 6.55 | 2.81 | 3.63 | 4.08 |
| qwen2 (vocab) | 2.63 | 3.66 | 1.99 | 1.77 | 1.64 | 3.04 | 5.74 | 2.57 | 2.49 | 4.72 | 1.20 | 2.97 | 1.61 | 1.54 | 1.82 |
| qwen35 (vocab) | 2.63 | 3.66 | 1.99 | 1.77 | 1.64 | 3.04 | 5.74 | 2.53 | 2.48 | 4.72 | 0.69 | 2.97 | 1.61 | 1.54 | 1.82 |

### C. Longest answers and the tokens they need

A cell is one model, language and topic. A cell without a cut answer counts with its longest answer. A cell with
a cut answer counts with the larger of its longest answer and an estimate (marked *): the model's 95th-percentile
length relative to the stock Qwen4 median of that topic, taken over the model's cells that have no cut answer.

```

== short
| | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| largest complete answer, words | 129 | 116 | 192 | 141 | 147 | 126 | 141 | 125 | 130 | 174 | 314 | 189 | 162 | 162 | 164 |
| cut answers | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| words of the longest answer, cut cells estimated | 129 | 116 | 192 | 141 | 147 | 126 | 141 | 125 | 130 | 174 | 314 | 189 | 162 | 162 | 164 |
| model and topic of that answer | Qwen4 s3 | Gemma s1 | Gemma s3 | Qwen3-4B s1 | Qwen4 s2 | Qwen4 s2 | Qwen4 s1 | Qwen4 s1 | Qwen4 s3 | Qwen4 s3 | Qwen4 s1 | Qwen4 s3 | Qwen4 s3 | Gemma s1 | Qwen4 s2 |
| worst tokens per word, planned families | 2.63 | 3.66 | 2.03 | 1.78 | 1.65 | 3.04 | 5.74 | 2.63 | 5.65 | 4.72 | 1.22 | 2.97 | 1.72 | 2.01 | 2.18 |
| its tokeniser | Qwen3-4B | Qwen3-4B | Qwen3-4B | llama-bpe | llama-bpe | Qwen3-4B | Qwen3-4B | Qwen3-4B | llama-bpe | Qwen3-4B | Qwen3-4B | Qwen3-4B | llama-bpe | llama-bpe | llama-bpe |
| tokens needed, planned families | 339 | 424 | 390 | 251 | 243 | 383 | 810 | 328 | 734 | 821 | 382 | 562 | 278 | 326 | 357 |
  -> worst: hi with Qwen3-4B: 821 tokens; +10%: 903; answer: ('Qwen4 stock', 'hi', 's3') (174, 0, 174)
| worst tokens per word, every tokeniser on the machine but GPT-2 | 3.21 | 3.71 | 2.50 | 2.14 | 1.87 | 3.66 | 6.61 | 5.79 | 5.97 | 6.51 | 3.83 | 7.05 | 2.84 | 3.63 | 4.08 |
| its tokeniser | deepseek-llm | deepseek-llm | deepseek-llm | deepseek-llm | llama-spm | deepseek-llm | llama-spm | deepseek-llm | deepseek-llm | deepseek-llm | deepseek-llm | deepseek-llm | deepseek-llm | llama-spm | llama-spm |
| tokens needed, every tokeniser on the machine but GPT-2 | 415 | 431 | 481 | 301 | 276 | 462 | 932 | 724 | 776 | 1133 | 1202 | 1332 | 460 | 588 | 670 |
  -> worst: ko with deepseek-llm: 1332 tokens; +10%: 1465; answer: ('Qwen4 preview adapter + LPFchan v3.1', 'ko', 's3') (189, 0, 189)
  seen complete only, planned families: hi 821
  own tokeniser, Qwen4 stock: worst hi 390 tokens
  own tokeniser, Qwen4 adapter v1.0: worst he 353 tokens
  own tokeniser, Qwen3-4B: worst el 663 tokens
  own tokeniser, Gemma 3 12B: worst he 444 tokens

== long
| | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| largest complete answer, words | 403 | 392 | 482 | 540 | 608 | 414 | 396 | 449 | 366 | 572 | 1416 | 467 | 821 | 725 | 633 |
| cut answers | 0 | 0 | 0 | 0 | 0 | 10 | 19 | 0 | 13 | 12 | 0 | 4 | 0 | 4 | 6 |
| words of the longest answer, cut cells estimated | 403 | 392 | 482 | 540 | 608 | 466* | 520* | 449 | 474* | 572 | 1416 | 521* | 821 | 944* | 916* |
| model and topic of that answer | Gemma l1 | Gemma l1 | Gemma l1 | Gemma l1 | Gemma l1 | Qwen4 l1 | Gemma l1 | Gemma l1 | Qwen4 l1 | Gemma l1 | Gemma l1 | Gemma l1 | Gemma l1 | Gemma l1 | Gemma l1 |
| worst tokens per word, planned families | 2.63 | 3.66 | 2.03 | 1.78 | 1.65 | 3.04 | 5.74 | 2.63 | 5.65 | 4.72 | 1.22 | 2.97 | 1.72 | 2.01 | 2.18 |
| its tokeniser | Qwen3-4B | Qwen3-4B | Qwen3-4B | llama-bpe | llama-bpe | Qwen3-4B | Qwen3-4B | Qwen3-4B | llama-bpe | Qwen3-4B | Qwen3-4B | Qwen3-4B | llama-bpe | llama-bpe | llama-bpe |
| tokens needed, planned families | 1059 | 1433 | 979 | 961 | 1003 | 1419 | 2990 | 1179 | 2675 | 2700 | 1725 | 1548 | 1411 | 1898 | 1993 |
  -> worst: el with Qwen3-4B: 2990 tokens; +10%: 3289; answer: ('Gemma 3 12B', 'el', 'l1') (520.4871794871794, 1, 412)
| worst tokens per word, every tokeniser on the machine but GPT-2 | 3.21 | 3.71 | 2.50 | 2.14 | 1.87 | 3.66 | 6.61 | 5.79 | 5.97 | 6.51 | 3.83 | 7.05 | 2.84 | 3.63 | 4.08 |
| its tokeniser | deepseek-llm | deepseek-llm | deepseek-llm | deepseek-llm | llama-spm | deepseek-llm | llama-spm | deepseek-llm | deepseek-llm | deepseek-llm | deepseek-llm | deepseek-llm | deepseek-llm | llama-spm | llama-spm |
| tokens needed, every tokeniser on the machine but GPT-2 | 1296 | 1456 | 1206 | 1153 | 1140 | 1707 | 3442 | 2600 | 2829 | 3723 | 5418 | 3673 | 2330 | 3425 | 3740 |
  -> worst: th with deepseek-llm: 5418 tokens; +10%: 5960; answer: ('Gemma 3 12B', 'th', 'l1') (1416, 0, 1416)
  seen complete only, planned families: hi 2700
  own tokeniser, Qwen4 stock: worst he 1251 tokens
  own tokeniser, Qwen4 adapter v1.0: worst he 1378 tokens
  own tokeniser, Qwen3-4B: worst hi 2121 tokens
  own tokeniser, Gemma 3 12B: worst zh-Hant 1629 tokens

```

### D. Controls

Tokens per character come from the complete answers of the item (thinking runs included for more complete code
answers); the need is the longest complete answer times that ratio.

| Control | Answers | Cut | Longest complete, chars (model) | Longest cut, chars | Tokens per char: Qwen4 | worst planned | worst of all but GPT-2 | Tokens needed: Qwen4 | planned | all but GPT-2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| c_brands_ar | 34 | 0 | 1047 (thinking run: lora_lpfchan31_think) | - | 0.280 | 0.354 llama-bpe | 0.783 llama-spm | 293 | 371 | 820 |
| c_brands_el | 34 | 6 | 1163 (thinking run: lora_orpo2_lora_lpfchan31_think) | 1040 | 0.309 | 0.739 Qwen3-4B | 0.869 llama-spm | 359 | 860 | 1010 |
| c_brands_ko | 34 | 0 | 714 (Qwen4 preview adapter + LPFchan v3.1) | - | 0.383 | 0.546 Qwen3-4B | 1.309 deepseek-llm | 274 | 390 | 934 |
| c_brands_ru | 34 | 0 | 1373 (Qwen4 stock) | - | 0.237 | 0.289 Qwen3-4B | 0.369 deepseek-llm | 325 | 397 | 506 |
| c_brands_th | 34 | 0 | 1249 (Qwen4 stock) | - | 0.227 | 0.489 Qwen3-4B | 1.455 deepseek-llm | 284 | 610 | 1818 |
| c_code_de | 34 | 17 | 3065 (thinking run: lora_lpfchan31_think) | 2289 | 0.335 | 0.343 Qwen3-4B | 0.418 deepseek-llm | 1026 | 1052 | 1281 |
| c_code_el | 34 | 26 | 2811 (thinking run: stock_think) | 1855 | 0.390 | 0.670 Qwen3-4B | 0.773 llama-spm | 1096 | 1884 | 2173 |
| c_code_ja | 34 | 29 | 3092 (thinking run: lora_orpo2_lora_lpfchan31_script_guard_think) | 1554 | 0.523 | 0.543 Qwen3-4B | 0.757 deepseek-llm | 1616 | 1680 | 2342 |
| c_code_ru | 34 | 8 | 2692 (thinking run: lora_lpfchan31_think) | 2063 | 0.374 | 0.389 Qwen3-4B | 0.472 deepseek-llm | 1008 | 1048 | 1271 |
| c_code_th | 34 | 26 | 3297 (thinking run: lora_lpfchan31_think) | 2135 | 0.379 | 0.518 Qwen3-4B | 1.142 deepseek-llm | 1251 | 1707 | 3765 |
| c_en_from_ar | 34 | 0 | 908 (thinking run: stock_think) | - | 0.226 | 0.235 llama-bpe | 0.356 llama-spm | 206 | 213 | 324 |
| c_en_from_el | 34 | 0 | 1141 (thinking run: lora_orpo2_lora_lpfchan31_script_guard_think) | - | 0.223 | 0.271 Qwen3-4B | 0.335 llama-spm | 255 | 310 | 382 |
| c_en_from_ko | 34 | 0 | 1010 (Gemma 3 12B) | - | 0.305 | 0.315 gemma-4 | 0.453 deepseek-llm | 308 | 318 | 458 |
| c_en_from_ru | 34 | 0 | 82 (Qwen4 stock) | - | 0.257 | 0.277 gemma-4 | 0.292 llama-spm | 21 | 23 | 24 |
| c_en_from_th | 34 | 0 | 1204 (thinking run: lora_lpfchan31_think) | - | 0.211 | 0.263 Qwen3-4B | 0.542 deepseek-llm | 254 | 316 | 652 |
| c_en_native | 34 | 0 | 1049 (Qwen4 stock) | - | 0.192 | 0.192 Qwen4 | 0.232 llama-spm | 201 | 201 | 243 |
| c_hanja_ko | 33 | 1 | 751 (thinking run: lora_lpfchan31_think) | 1128 | 0.559 | 0.617 Qwen3-4B | 1.218 deepseek-llm | 420 | 463 | 915 |
| c_ja_from_de | 34 | 0 | 1409 (thinking run: lora_orpo2_lora_lpfchan31_script_guard_think) | - | 0.326 | 0.345 llama-bpe | 0.472 deepseek-llm | 459 | 485 | 665 |
| c_ko_from_ja | 34 | 0 | 692 (Qwen3-4B) | - | 0.544 | 0.609 llama-bpe | 1.141 deepseek-llm | 376 | 422 | 789 |
| c_ru_from_en | 34 | 0 | 1382 (Gemma 3 12B) | - | 0.304 | 0.324 Qwen3-4B | 0.384 deepseek-llm | 419 | 448 | 531 |
| c_tool_el | 6 | 0 | 593 (Gemma 3 12B) | - | 0.338 | 0.713 Qwen3-4B | 0.848 llama-spm | 201 | 423 | 503 |
| c_tool_ja | 6 | 0 | 320 (Gemma 3 12B) | - | 0.558 | 0.596 Qwen3-4B | 0.887 llama-spm | 179 | 191 | 284 |
| c_tool_long_de | 10 | 0 | 2009 (Gemma 3 12B) | - | 0.309 | 0.338 Qwen3-4B | 0.413 deepseek-llm | 620 | 680 | 830 |
| c_tool_long_ru | 8 | 0 | 3593 (Gemma 3 12B) | - | 0.331 | 0.373 Qwen3-4B | 0.433 deepseek-llm | 1191 | 1341 | 1555 |
| c_tool_ru | 6 | 0 | 764 (Gemma 3 12B) | - | 0.291 | 0.341 Qwen3-4B | 0.428 deepseek-llm | 222 | 260 | 327 |
| c_tool_th | 6 | 0 | 726 (Gemma 3 12B) | - | 0.349 | 0.503 Qwen3-4B | 1.214 deepseek-llm | 253 | 365 | 881 |
| c_zh_from_de | 34 | 0 | 1293 (thinking run: lora_orpo2_lora_lpfchan31_script_guard_think) | - | 0.365 | 0.381 llama-bpe | 0.463 deepseek-llm | 471 | 492 | 598 |
| c_zh_from_ru | 34 | 0 | 1576 (Qwen3-4B) | - | 0.380 | 0.428 Qwen3-4B | 0.509 deepseek-llm | 598 | 675 | 803 |
| c_zh_from_th | 34 | 0 | 1272 (thinking run: lora_orpo2_lora_lpfchan31_script_guard_think) | - | 0.420 | 0.572 Qwen3-4B | 1.302 deepseek-llm | 534 | 728 | 1657 |
| c_zh_native | 34 | 0 | 257 (Gemma 3 12B) | - | 0.564 | 0.871 llama-bpe | 1.477 llama-spm | 145 | 224 | 380 |
| c_zh_simplified | 34 | 0 | 81 (Qwen4 preview adapter + LPFchan v3.1) | - | 0.503 | 0.791 llama-bpe | 1.344 llama-spm | 41 | 64 | 109 |

## Open

- Qwen3.6-35B-A3B and Qwen3.8-27B are covered (same tokeniser as Qwen4). A Llama 3.x 8B is covered for the
  tokeniser only (vocabulary file); how wordy it is, is not known. The runner prints a banner when more than 2 %
  of the answers of a kind are cut.
