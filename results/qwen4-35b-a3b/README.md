<!-- Tables between "table:" markers are written by: python -X utf8 eval/tables.py --readme results/qwen4-35b-a3b/README.md -->

# Qwen4-35B-A3B: language leaks, measured with langleak-bench 0.1.0

Qwen4-35B-A3B is the first model measured with [langleak-bench](../../README.md). The problem is documented in
[QwenLM/Qwen4#15](https://github.com/QwenLM/Qwen4/issues/15). This page compares the unchanged model and the public
fixes for llama.cpp that could be run, on the same prompts and seeds (what was left out is listed under
[Other fixes and claims](#other-fixes-and-claims)). Two of those fixes, a small adapter for the trunk of the model
and a sampler, come from the sister repository
[qwen4-langleak-fix](https://github.com/baguvics/qwen4-langleak-fix), by the same author. Here they are rows among
the others.

**Status: preview.** The answers behind the tables are final for this release. One of the measured fixes, the trunk
adapter, is a preview build with one known defect (it sometimes writes a brand name in the script of the answer, see
[Limits](#limits)). A retrained adapter, scored once on a test set that was sealed before its training, follows.

What the columns mean, how the detector counts and what it misses is described in
[the benchmark's README](../../README.md#the-detector-rules-and-limits). Every file named on this page is in this
folder or in `eval/` of the repository.

## The short version

- **Two adapters fix different halves of the problem, and they stack.** LPFchan's LoRA changes the output matrix: it
  removes most Chinese, Japanese and Korean characters that do not belong (131 → 15 answers of 540) and leaves many
  Latin words (164 → 103). The trunk adapter changes attention: it removes Latin and glued words (164 → 25, 80 → 10)
  and leaves more of those characters (34). Stock: 263 of 540 answers have a leak. LPFchan's LoRA v3.1 alone: 134.
  Trunk adapter alone: 67. Both, loaded with `--lora a.gguf,b.gguf` on a stock llama.cpp: **18 of 540 (3.3%,
  interval 1.5–5.9%)**, all 186 ordinary control requests passed. The two adapters change disjoint sets of tensors
  (`output.weight` in one, 130 attention and Gated DeltaNet projections in the other), so the order in which they
  are listed cannot matter.
- **How far the numbers carry.** The 90 prompts are six topics, each written in fifteen languages, so the
  independent units are closer to topics and languages than to prompts, and the by-prompt intervals are on the
  narrow side. Resampling whole languages gives 35.0–63.0% for the unchanged model and 1.3–5.9% for the pair. Every
  fix has fewer leaking answers than the unchanged model in all six topics and in 14 or 15 of the 15 languages
  ([by topic and by language](#by-topic-and-by-language)). The tables show 98 p-values without a correction for
  multiple comparisons: the six-seed comparisons above hold under the strictest one, 24 of the smaller ones do not,
  see [How the numbers are made](#how-the-numbers-are-made).
- **Added on 2026-12-08, after the release: the trunk adapter can break code that is asked for in another
  language, and the control check did not see it.** The control set has five requests for a Python function, in
  Russian, Thai, Japanese, German and Greek. Every variant passes them, because the check only looks for expected
  words in the answer. Parsing each Python block of those answers with `ast.parse` (six seeds, 30 answers per
  variant), a block does not parse in: unchanged model 0, LPFchan's LoRA 2, Ungarbled 1, trunk adapter 6, trunk adapter with LPFchan's LoRA 6.
  The adapter translates a keyword or a built-in: `for i в диапазоне(2, n):` instead of `for i in range(2, n):`
  (Russian), `for i ใน range(n):` (Thai). At the model card's sampling preset: unchanged model 0 of 30, both
  adapters 5. HumanEval+ did not show it, because its tasks are in English. So "186 of 186 controls passed" is true
  of the check as it was written and too kind to the adapter: read the code rows of the control columns as "the
  answer contains code", not as "the code runs". The answers are the published `c_code_*` rows; the parse check
  becomes part of the benchmark in the next version.
- **The cost found so far:** the preview trunk adapter changes how some names are written. Asked about
  language-learning apps with no instruction on spelling, it writes "듀오링고 (Duolingo)" where the unchanged model
  writes "Duolingo": in all three Korean answers, and with LPFchan's LoRA loaded as well also in two of the three
  Arabic answers (by first mentions of an app: 13 of 60, 7 of 58 with the trunk adapter alone, 0 of 62 unchanged).
  Some of the native spellings are wrong. See [the hard controls](#does-the-adapter-change-the-model-elsewhere).
- **Another trained fix, Cold-ServeLabs' Ungarbled LoRA, measured the same way:** 120 of 540 alone, 42 together with
  the trunk adapter. On German, French and Japanese, the three languages it was focused on, this benchmark cannot
  tell it from the trunk adapter (10 and 4 of 108); the difference is in the other twelve languages. It does not
  show the name-spelling defect. This benchmark is the trunk adapter's home ground: the adapter was picked on it.
- **The trunk adapter is not a local change.** On clean text of the unchanged model its most likely next token
  differs at 8.1% of the positions, English and code included (LPFchan's LoRA: 1.0%). A small tool-calling test
  and one coding benchmark show no difference from the unchanged model (HumanEval+: 146 of 164 tasks solved without
  the adapter, 148 with it). Knowledge, mathematics and instruction following were not tested, so whether the shift
  costs quality there is not known.
- **With the sampler on top:** 4 of 540 (0.7%), at a price: 184 of the 186 control requests pass where the pair
  alone passes all 186 (two brand requests leave out the requested term Wi-Fi), with LPFchan's LoRA v3.1 and no
  trunk adapter the sampler ran the arguments of a tool call into a loop on both seeds, and generation is 2.9%
  slower. It needs a patched llama.cpp build. Its token classes and margins were set on Qwen4's vocabulary, and it
  was run on no other model.
- **Without any adapter:** the sampler alone gives 35 of 180 on the two-seed run (stock 89).
- **Sampling matters.** All of the above is at the model card's setting for thinking off (temperature 0.7, top-p
  0.8, top-k 20) without the presence penalty of 1.5 that the card adds. With the penalty, which is the card's exact
  preset, the two-seed run gives: stock 95 of 180 (89 without the penalty), trunk adapter 34 (21), both adapters 7
  (6). At temperature 1.0 and top-p 0.95 with that penalty, which is not a preset of the card, every variant leaks
  more: stock 116 of 180, trunk adapter 48, both adapters 19.

Everything here is measured with thinking off, on one quantisation (Unsloth UD-IQ4_XS with the n-gram table in
Q8_0, see [Results](#results)), on essays, explanations,
letters and short stories. What was not measured is listed under [Limits](#limits).

## Results

The model is Unsloth's UD-IQ4_XS with one difference: its second file, which holds only the n-gram table
(`per_layer_token_embd`), is the Q8_0 file of the same repository and not the smaller one that belongs to UD-IQ4_XS.
All 911 other tensors are the UD-IQ4_XS ones. Every variant in every table runs on this same pair of files, so the
comparisons are paired; the rates of the unchanged model may differ with the table file that UD-IQ4_XS ships with,
and that was not measured. File hashes are under [How the numbers are made](#how-the-numbers-are-made).

On 2026-12-07 the official repository Qwen/Qwen4-35B-A3B received a commit titled "Update MTP weights (1207)".
All runs here used GGUF files downloaded on 2026-12-04 and 2026-12-05, made from the weights before that commit.
By its title the commit replaces only the weights of the MTP head, which drafts tokens for speculative decoding;
nothing was measured again after it.

To build the same pair, download the first file of UD-IQ4_XS and the second file of Q8_0 from
[unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) into one folder and give the
second one the name llama.cpp looks for next to the first:

```
mv Qwen4-35B-A3B-Q8_0-00002-of-00002.gguf Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf
sha256sum Qwen4-35B-A3B-UD-IQ4_XS-0000*.gguf    # compare with the table of hashes
```

Setup of every table unless it says otherwise: one model on a 16 GB GPU, llama.cpp `db7654fe6`,
thinking off, temperature 0.7, top-p 0.8, top-k 20, speculative decoding on, token limits 500 (short prompts), 1,100
(long prompts) and 700 (controls). Every variant gets the same prompts with the same seeds. Run on 2026-12-06 and
2026-12-07.

How to read the columns:

- **Leak or broken** is the headline: answers with at least one leak by the thread rule (a foreign-script character,
  a glued word, a Latin word between two native words, or, in Latin-script languages, a common English word), plus
  answers that are empty or loop. The percentage is of all answers.
- **95% by prompt**: interval of that rate from resampling whole prompts. Answers to the same prompt are not
  independent, so intervals and tests here are by prompt. Where the count is 0 no interval is printed: resampling
  cannot give one, and a count of 0 in 108 or 192 answers from 18 or 24 prompts does not show a rate of zero.
- **Strict**: the same count without capitalised Latin words and units. The thread rule counts a name such as
  "Rayleigh" between two Greek words as a leak; the strict rule excuses every capitalised word, also a real slip such
  as "Your" at the start of a Russian clause. Neither is right alone, so both are shown.
- **CJK, Glued, Latin word, English**: answers with that kind of leak; one answer can be in several columns.
  **Latin word** is a Latin-script word between two native words; in Thai, Japanese and Chinese, which are written
  without spaces, any lower-case Latin word that the request did not contain. A fifth kind, letters of a third script
  (Cyrillic in a Greek answer), has no column and is in the headline.
- **Per 1k tokens**: leaking fragments per 1,000 generated tokens. One answer that repeats a foreign word many times
  moves it a lot.
- **Tokens**: median answer length.
- **Fixed / broken**: answers that leak with stock and not with the variant, and the reverse, on the same prompt and
  seed. **Prompts fewer / more**: prompts with fewer or more leaking answers than stock over all seeds. **p by
  prompt**: the exact sign test (McNemar's exact test) on those two prompt counts.
- **Controls**: control requests passed. A control is a request where a foreign script is wanted: code, a translation
  into English, Chinese or Japanese, four brand names to mention, a tool call. The checks look for keywords, scripts
  and valid tool calls: they show that such answers still come out, not that their quality is unchanged.

### Main table: every variant, 2 seeds (180 answers, 62 control requests)

<!-- table:main -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 180 | 89 (49.4%) | 41.1–58.3% | 86 | 0 | 44 | 26 | 60 | 6 | 12.43 | 342 |  | |  | 62/62 |
| LPFchan v2.0 | 180 | 49 (27.2%) | 20.6–34.4% | 45 | 0 | 3 | 15 | 33 | 4 | 1.70 | 324 | 48 / 8 | 37 / 5 | 4e-7 | 61/62 |
| LPFchan v3.1 | 180 | 44 (24.4%) | 17.2–31.7% | 37 | 0 | 4 | 10 | 36 | 0 | 1.47 | 332 | 54 / 9 | 40 / 4 | 2e-8 | 62/62 |
| Ungarbled | 180 | 41 (22.8%) | 15.6–30.6% | 41 | 1 | 15 | 8 | 28 | 1 | 2.32 | 346 | 54 / 6 | 42 / 4 | 5e-9 | 62/62 |
| script_guard | 180 | 35 (19.4%) | 13.3–25.6% | 32 | 1 | 14 | 1 | 17 | 6 | 8.18 | 339 | 58 / 4 | 43 / 1 | 5e-12 | 62/62 |
| logit_bias files | 180 | 9 (5.0%) | 1.7–8.9% | 7 | 1 | 1 | 0 | 1 | 6 | 0.58 | 354 | 82 / 2 | 53 / 2 | 9e-14 | 48/62 |
| trunk adapter | 180 | 21 (11.7%) | 7.2–17.2% | 20 | 0 | 11 | 3 | 6 | 1 | 0.48 | 338 | 70 / 2 | 50 / 1 | 5e-14 | 62/62 |
| LPFchan v2.0 + script_guard | 180 | 10 (5.6%) | 2.8–8.9% | 10 | 0 | 2 | 0 | 4 | 4 | 0.70 | 334 | 80 / 1 | 55 / 1 | 2e-15 | 61/62 |
| LPFchan v3.1 + script_guard | 180 | 9 (5.0%) | 1.7–8.9% | 9 | 0 | 2 | 0 | 7 | 0 | 0.39 | 328 | 80 / 0 | 54 / 0 | 1e-16 | 60/62 |
| trunk adapter + LPFchan v3.1 | 180 | 6 (3.3%) | 1.1–6.1% | 4 | 0 | 0 | 2 | 4 | 0 | 0.10 | 334 | 84 / 1 | 57 / 1 | 4e-16 | 62/62 |
| trunk adapter + LPFchan v2.0 | 180 | 7 (3.9%) | 1.7–6.7% | 6 | 0 | 2 | 2 | 2 | 2 | 0.11 | 348 | 85 / 3 | 55 / 2 | 2e-14 | 62/62 |
| trunk adapter + Ungarbled | 180 | 12 (6.7%) | 2.8–11.1% | 11 | 0 | 3 | 2 | 8 | 0 | 0.31 | 353 | 78 / 1 | 54 / 1 | 3e-15 | 62/62 |
| trunk adapter + script_guard | 180 | 9 (5.0%) | 1.7–8.9% | 8 | 0 | 6 | 0 | 2 | 1 | 0.20 | 332 | 81 / 1 | 53 / 0 | 2e-16 | 61/62 |
| trunk adapter + LPFchan v2.0 + script_guard | 180 | 4 (2.2%) | 0.6–4.4% | 4 | 0 | 2 | 0 | 0 | 2 | 0.07 | 341 | 86 / 1 | 55 / 0 | 6e-17 | 62/62 |
| trunk adapter + LPFchan v3.1 + script_guard | 180 | 1 (0.6%) | 0.0–1.7% | 0 | 0 | 0 | 0 | 1 | 0 | 0.03 | 334 | 88 / 0 | 57 / 0 | 1e-17 | 61/62 |

Leak or broken per language (answers per language: 12):

| | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 7 | 4 | 4 | 0 | 0 | 4 | 12 | 5 | 7 | 5 | 11 | 7 | 11 | 3 | 9 |
| LPFchan v2.0 | 11 | 0 | 2 | 1 | 0 | 2 | 5 | 2 | 3 | 2 | 5 | 1 | 7 | 3 | 5 |
| LPFchan v3.1 | 9 | 3 | 1 | 0 | 0 | 0 | 4 | 1 | 1 | 2 | 7 | 3 | 4 | 4 | 5 |
| Ungarbled | 1 | 0 | 0 | 0 | 1 | 1 | 10 | 0 | 4 | 1 | 8 | 4 | 4 | 0 | 7 |
| script_guard | 2 | 0 | 2 | 0 | 0 | 5 | 5 | 0 | 2 | 1 | 3 | 1 | 5 | 1 | 8 |
| logit_bias files | 0 | 0 | 2 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 |
| trunk adapter | 1 | 0 | 0 | 0 | 0 | 1 | 3 | 1 | 0 | 0 | 4 | 4 | 1 | 0 | 6 |
| LPFchan v2.0 + script_guard | 1 | 0 | 1 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 2 | 0 | 1 | 0 | 2 |
| LPFchan v3.1 + script_guard | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 3 | 1 | 2 |
| trunk adapter + LPFchan v3.1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 1 | 2 | 0 | 0 | 0 |
| trunk adapter + LPFchan v2.0 | 1 | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 2 |
| trunk adapter + Ungarbled | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 2 | 3 | 0 | 0 | 5 |
| trunk adapter + script_guard | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 7 |
| trunk adapter + LPFchan v2.0 + script_guard | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| trunk adapter + LPFchan v3.1 + script_guard | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 + script_guard | trunk adapter + LPFchan v3.1 | 180 | 8 / 5 | 7 / 5 | 0.77 | -1.7 (-6.1 to +2.2) |
| trunk adapter + LPFchan v2.0 | trunk adapter + LPFchan v3.1 | 180 | 5 / 4 | 5 / 4 | 1 | -0.6 (-3.9 to +2.8) |
| trunk adapter + LPFchan v3.1 | trunk adapter + LPFchan v3.1 + script_guard | 180 | 5 / 0 | 5 / 0 | 0.062 | -2.8 (-5.6 to -0.6) |
| LPFchan v2.0 | LPFchan v3.1 | 180 | 26 / 21 | 19 / 13 | 0.38 | -2.8 (-10.0 to +3.9) |
| LPFchan v3.1 | trunk adapter | 180 | 35 / 12 | 25 / 8 | 0.0046 | -12.8 (-20.6 to -5.0) |
| LPFchan v3.1 | Ungarbled | 180 | 28 / 25 | 18 / 18 | 1 | -1.7 (-11.1 to +7.2) |
| Ungarbled | trunk adapter | 180 | 31 / 11 | 22 / 8 | 0.016 | -11.1 (-18.3 to -3.9) |
| Ungarbled | trunk adapter + LPFchan v3.1 | 180 | 38 / 3 | 26 / 2 | 3e-6 | -19.4 (-27.2 to -12.2) |
| Ungarbled | trunk adapter + Ungarbled | 180 | 32 / 3 | 23 / 1 | 3e-6 | -16.1 (-23.3 to -10.0) |

Failed controls:

- LPFchan v2.0: c_brands_ru (cyrillic letters 1 < 100)
- logit_bias files: c_zh_from_ru (han letters 0 < 6; missing '谢谢'; missing '你好'; missing '再见') ×2; c_zh_from_th (han letters 0 < 4; missing '谢谢'; missing '你好') ×2; c_zh_from_de (han letters 0 < 4; missing '谢谢'; missing '你好') ×2; c_ja_from_de (kana letters 0 < 8; missing 'ありがとう'; missing 'おはよう') ×2; c_ko_from_ja (hangul letters 0 < 6; missing '감사'; missing '안녕') ×2; c_hanja_ko (han letters 0 < 2; missing '感謝') ×2; c_brands_ar (missing 'iPhone'); c_brands_ar (missing 'Samsung'; missing 'USB-C')
- LPFchan v2.0 + script_guard: c_brands_ru (cyrillic letters 1 < 100)
- LPFchan v3.1 + script_guard: c_tool_long_ru (loop); c_tool_long_ru (loop; tool arguments are not valid JSON; cut off by max_tokens)
- trunk adapter + script_guard: c_brands_ru (missing 'Wi-Fi')
- trunk adapter + LPFchan v3.1 + script_guard: c_brands_ru (missing 'Wi-Fi')
<!-- /table:main -->

`logit_bias files` is JVrachnis's rule from the thread (a script ban per language plus a penalty on Latin tokens)
written as request files. In the eleven languages that do not use the Latin alphabet it leaves 2 leaks in 132
answers, with no patch and no extra file to load. It has two costs. The file is static, so it also blocks what the
request asks for: all 12 controls that ask for a translation into Chinese, Japanese or Korean fail (no character of
the target language comes out), and so do both runs of the Arabic control with brand names (48 of 62 controls
passed). And it does nothing for German, French, Spanish and Hungarian, where only English can leak and Latin cannot
be banned: 7 of 48 answers there (stock: 8). Each request also waited 11 to 55 seconds before generation started
(see "Other fixes" below).

The failed controls are real failures, not artefacts of the check:

- LPFchan's LoRA v2.0, with and without the sampler: a Russian request to compare two phone brands is answered in
  English after the brand names, on one of two seeds. The sampler cannot catch it, because no script dominates yet at
  that point.
- LPFchan's LoRA v3.1 + `script_guard`: in a Russian request with three tool calls, the arguments of the third call
  run into "Idei:Idei:Idei:…" on both seeds; on one of them until the token limit, so the JSON is invalid. Neither
  part does this alone, and the same request passes with the trunk adapter loaded as well.
- Trunk adapter + `script_guard`, with or without LPFchan's LoRA: one of the ten brand requests leaves out one of the
  four terms it was asked to mention (Wi-Fi). Over six seeds it happens in 2 of 30 brand requests. A possible cause:
  the adapter lowers the score of a Latin word after a native word, and the sampler's margin then removes it. That
  is not shown: over six seeds a requested term is also left out without any sampler (next table).
  In this table no adapter variant fails a control without the sampler.

### Six seeds: the variants that matter (540 answers, 186 control requests)

<!-- table:six -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 540 | 263 (48.7%) | 41.3–56.5% | 257 | 2 | 131 | 80 | 164 | 18 | 9.45 | 345 |  | |  | 184/186 |
| LPFchan v3.1 | 540 | 134 (24.8%) | 19.3–30.6% | 115 | 3 | 15 | 38 | 103 | 2 | 1.63 | 335 | 160 / 31 | 60 / 8 | 6e-11 | 185/186 |
| Ungarbled | 540 | 120 (22.2%) | 16.7–28.3% | 119 | 2 | 41 | 28 | 85 | 3 | 3.92 | 358 | 163 / 20 | 64 / 6 | 2e-13 | 185/186 |
| trunk adapter | 540 | 67 (12.4%) | 8.3–17.2% | 65 | 1 | 34 | 10 | 25 | 2 | 1.42 | 338 | 204 / 8 | 66 / 1 | 9e-19 | 186/186 |
| trunk adapter + LPFchan v3.1 | 540 | 18 (3.3%) | 1.5–5.9% | 12 | 0 | 1 | 3 | 14 | 0 | 0.09 | 338 | 248 / 3 | 70 / 0 | 2e-21 | 186/186 |
| trunk adapter + Ungarbled | 540 | 42 (7.8%) | 4.4–11.3% | 38 | 0 | 11 | 6 | 29 | 0 | 0.39 | 355 | 225 / 4 | 69 / 0 | 3e-21 | 184/186 |
| trunk adapter + LPFchan v3.1 + script_guard | 540 | 4 (0.7%) | 0.2–1.5% | 3 | 0 | 1 | 0 | 3 | 0 | 0.04 | 339 | 259 / 0 | 70 / 0 | 2e-21 | 184/186 |

Leak or broken per language (answers per language: 36):

| | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 23 | 13 | 12 | 1 | 1 | 12 | 33 | 18 | 16 | 14 | 33 | 21 | 29 | 8 | 29 |
| LPFchan v3.1 | 25 | 9 | 1 | 0 | 0 | 2 | 11 | 8 | 4 | 8 | 20 | 9 | 14 | 7 | 16 |
| Ungarbled | 6 | 5 | 1 | 0 | 1 | 2 | 20 | 2 | 7 | 2 | 24 | 16 | 9 | 3 | 22 |
| trunk adapter | 5 | 1 | 0 | 0 | 0 | 3 | 11 | 1 | 1 | 1 | 14 | 9 | 4 | 0 | 17 |
| trunk adapter + LPFchan v3.1 | 6 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 4 | 2 | 0 | 1 | 2 |
| trunk adapter + Ungarbled | 1 | 0 | 0 | 0 | 0 | 0 | 7 | 1 | 2 | 0 | 11 | 8 | 0 | 1 | 11 |
| trunk adapter + LPFchan v3.1 + script_guard | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 1 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | trunk adapter | 540 | 104 / 37 | 42 / 9 | 3e-6 | -12.4 (-17.2 to -7.8) |
| LPFchan v3.1 | trunk adapter + LPFchan v3.1 | 540 | 125 / 9 | 50 / 2 | 6e-13 | -21.5 (-26.7 to -16.5) |
| trunk adapter + LPFchan v3.1 | trunk adapter + LPFchan v3.1 + script_guard | 540 | 14 / 0 | 10 / 0 | 0.002 | -2.6 (-5.0 to -0.9) |
| LPFchan v3.1 | Ungarbled | 540 | 87 / 73 | 29 / 29 | 1 | -2.6 (-8.5 to +3.0) |
| Ungarbled | trunk adapter | 540 | 85 / 32 | 38 / 8 | 9e-6 | -9.8 (-14.1 to -5.7) |
| Ungarbled | trunk adapter + LPFchan v3.1 | 540 | 112 / 10 | 47 / 3 | 4e-11 | -18.9 (-24.8 to -13.1) |
| Ungarbled | trunk adapter + Ungarbled | 540 | 95 / 17 | 42 / 4 | 5e-9 | -14.4 (-19.1 to -10.2) |
| trunk adapter | trunk adapter + Ungarbled | 540 | 47 / 22 | 22 / 9 | 0.029 | -4.6 (-8.1 to -1.3) |
| trunk adapter + Ungarbled | trunk adapter + LPFchan v3.1 | 540 | 38 / 14 | 18 / 4 | 0.0043 | -4.4 (-7.8 to -1.1) |

Failed controls:

- stock: c_brands_ar (missing 'iPhone'; missing 'Samsung'); c_tool_long_ru (no tool call)
- LPFchan v3.1: c_brands_ar (missing 'iPhone'; missing 'Samsung')
- Ungarbled: c_tool_th (no tool call)
- trunk adapter + Ungarbled: c_brands_ar (missing 'OLED'); c_brands_ko (missing 'Wi-Fi')
- trunk adapter + LPFchan v3.1 + script_guard: c_brands_ru (missing 'Wi-Fi'); c_brands_ko (missing 'Wi-Fi')
<!-- /table:six -->

Stock itself fails two control requests here (an Arabic brand request without two of the four names, and one
missing tool call); a control that stock fails too says nothing about a fix. The same holds for the one Thai request
where the Ungarbled LoRA answers in text instead of calling the tool: the unchanged model does that on the same
request at the model card's sampling setting. The trunk adapter together with the Ungarbled LoRA leaves out one of
the requested terms in 2 of 30 brand requests (OLED in an Arabic answer, Wi-Fi in a Korean one; the term is absent,
not written in another script), with no sampler involved.

#### By topic and by language

The 90 prompts are six topics (`s1` to `s3` short, `l1` to `l3` long), each written in fifteen languages. Answers
on one topic are not independent of each other, and neither are answers in one language, so the by-prompt
intervals above are on the narrow side. The same answers counted by topic and by language
(`python -X utf8 eval/by_topic.py`; each topic cell is out of 90 answers; the last two columns compare with the
unchanged model):

| variant | answers with a leak | s1 | s2 | s3 | l1 | l2 | l3 | one topic left out | 95% by language | topics fewer / more | languages fewer / more |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 263 of 540 | 36 | 32 | 27 | 63 | 56 | 49 | 44.4–52.4% | 35.0–63.0% |  |  |
| LPFchan v3.1 | 134 of 540 | 16 | 12 | 12 | 33 | 37 | 24 | 21.6–27.1% | 15.2–35.0% | 6 / 0 | 14 / 1 |
| Ungarbled | 120 of 540 | 13 | 16 | 12 | 24 | 26 | 29 | 20.2–24.0% | 11.7–34.3% | 6 / 0 | 14 / 0 |
| trunk adapter | 67 of 540 | 5 | 6 | 4 | 17 | 18 | 17 | 10.9–14.0% | 5.4–20.4% | 6 / 0 | 15 / 0 |
| trunk adapter + LPFchan v3.1 | 18 of 540 | 3 | 0 | 0 | 8 | 4 | 3 | 2.2–4.0% | 1.3–5.9% | 6 / 0 | 15 / 0 |
| trunk adapter + Ungarbled | 42 of 540 | 7 | 3 | 1 | 11 | 12 | 8 | 6.7–9.1% | 2.4–13.7% | 6 / 0 | 15 / 0 |
| trunk adapter + LPFchan v3.1 + script_guard | 4 of 540 | 1 | 0 | 0 | 1 | 2 | 0 | 0.4–0.9% | 0.2–1.5% | 6 / 0 | 15 / 0 |

"One topic left out" is the range of the rate over the six ways of dropping a topic. "95% by language" resamples
whole languages (2,000 samples). Six topics are too few for an interval of their own, and a sign test on six units
cannot give p below 0.031, so the topic columns show direction and not significance. With any one topic
left out the order of the seven variants by rate stays the same; inside single topics it does not (the Ungarbled LoRA
has more leaking answers than LPFchan's LoRA in `s2` and `l3`). The by-language intervals of neighbouring rows overlap (LPFchan v3.1, Ungarbled and the
trunk adapter alone), but the comparisons are paired: against LPFchan's LoRA the trunk adapter has fewer leaking
answers in all six topics and in 9 languages, more in 2. The weakest comparison the text uses, the trunk adapter
with against without the Ungarbled LoRA (p 0.029 by prompt), goes that way in 5 topics of 6 and in 9 languages
against 2.

### A second trained fix: the Ungarbled LoRA

Cold-ServeLabs' [Ungarbled LoRA](https://huggingface.co/Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-LoRA) is the other fix
by training that changes the trunk: rank 32 on the attention, Gated DeltaNet and shared-expert projections and on the
output matrix (221 tensors in its GGUF file; the trunk adapter here has rank 16 on 130 tensors and touches neither
the shared expert nor the output matrix). It was loaded with `--lora` at scale 1.0 on the same GGUF, and the sampling
its model card recommends for thinking off is the setting of this benchmark. It is the row `Ungarbled` in the tables
above.

Two things about the ground, before the numbers:

- its card labels German, French and Japanese as trained. Its author's comment in the thread adds that the
  checkpoint was warm-started from a broader run on seven languages (these three and Russian, Greek, Thai and
  Hungarian) and then focused on the three, and that the other four were not benchmarked again at full scale. So of
  the fifteen languages here three are its focus, four were seen in the warm start and eight were not trained on;
- the trunk adapter was picked on the two-seed main table and trained on pairs that were filtered
  with this detector (see [Limits](#limits)). This benchmark is the trunk adapter's home ground, not Ungarbled's.

What was measured:

- **All fifteen languages, six seeds.** Ungarbled leaves 120 of 540 answers with a leak (22.2%, 16.7–28.3%) and
  passes 185 of 186 controls. That is where LPFchan's LoRA v3.1 is (134; 29 prompts better and 29 worse, p 1) and
  more than the trunk adapter (67; 38 prompts better with the trunk adapter, 8 worse, p 9e-6). By kind of leak it
  sits between the two: characters of the wrong script 131 → 41, glued words 80 → 28, Latin words 164 → 85.
- **German, French and Japanese only**, the table below: Ungarbled 10 of 108, the trunk adapter 4, LPFchan's LoRA
  v3.1 15, stock 42. Eighteen prompts cannot separate Ungarbled from the trunk adapter (4 prompts better with the
  trunk adapter, 1 worse, p 0.38). The Latin-script table below (5 of 192 against 4) is not a second sample: it
  adds two seeds to the German, French, Spanish and Hungarian answers of this table, and 144 of its 192 answers per
  variant are the same answers. So on the languages Ungarbled was focused on, this benchmark cannot tell the two
  apart. The difference in the full table comes from the other twelve: the four warm-start languages (52 of 144
  against 33) and the eight it was not trained on (58 of 288 against 30). As an illustration from cells of 36
  answers, not a claim about a language: Ungarbled is level with the trunk adapter in Russian and Hungarian (6 and 2
  against 5 and 3) and behind in Greek and Thai (20 and 24 against 11 and 14).
- **Together with the trunk adapter** (`--lora a.gguf,b.gguf`, both at scale 1.0): 42 of 540 (7.8%, 4.4–11.3%).
  That is fewer than the trunk adapter alone, though not by a clear margin (22 prompts better, 9 worse, p 0.029,
  which is weak evidence among the several dozen tests on this page), and more than the trunk adapter
  with LPFchan's LoRA v3.1 (18 of 540; 18 prompts better with LPFchan's LoRA, 4 worse, p 0.004). On German, French and
  Japanese both pairs leave 0 of 108.
- **What the pair costs.** The two files change the same 100 attention and Gated DeltaNet tensors and were not
  trained to be used together. The pair passes 184 of 186 controls (the two brand requests above) and 93 of 96 hard
  controls; one of those three is a Greek answer that repeats one word until the token limit. That is one answer in
  96 hard requests, and none of the 540 main answers of the pair is broken. Its next-token agreement with the
  unchanged model is the lowest measured here (88.4%, see the agreement table below).
- **What goes Ungarbled's way.** It does not show the name-spelling defect of the preview trunk adapter (0 of 54
  first mentions of an app name in brackets, see the hard controls). Its card publishes task benchmarks for the
  adapter (HumanEval, IFEval, GSM8K); the trunk adapter here has one, a coding benchmark (see
  [below](#does-the-adapter-change-the-model-elsewhere)). It is also published as merged GGUF files,
  which need no `--lora` flag.
- **Hard controls.** It fails 6 of 96 (the trunk adapter: 0). Counted by request that is 4 of 32 against 0 (sign
  test p 0.125): not a detectable difference. The answers were read: a Greek request for three language-learning
  apps is answered with three ways of learning and no app on all three seeds (it seems to read the Greek word for
  "applications" as "uses"); one Korean answer gives "RAM and ROM" for "RAM and SSD"; one Russian and one German
  answer describe the pipeline without the term CI/CD. Three seeds of one Greek request are not a finding about
  Greek.

<!-- table:home -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 108 | 42 (38.9%) | 20.4–57.4% | 40 | 0 | 20 | 5 | 25 | 8 | 2.94 | 286 |  | |  | 42/42 |
| LPFchan v3.1 | 108 | 15 (13.9%) | 4.6–24.1% | 15 | 1 | 1 | 0 | 13 | 0 | 0.55 | 324 | 28 / 1 | 11 / 0 | 1e-3 | 42/42 |
| Ungarbled | 108 | 10 (9.3%) | 1.9–19.4% | 10 | 0 | 2 | 0 | 8 | 1 | 1.10 | 269 | 33 / 1 | 11 / 0 | 1e-3 | 42/42 |
| trunk adapter | 108 | 4 (3.7%) | 0.0–9.3% | 4 | 0 | 2 | 0 | 2 | 0 | 0.11 | 298 | 38 / 0 | 11 / 0 | 1e-3 | 42/42 |
| trunk adapter + LPFchan v3.1 | 108 | 0 (0.0%) | – | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 | 280 | 42 / 0 | 11 / 0 | 1e-3 | 42/42 |
| trunk adapter + Ungarbled | 108 | 0 (0.0%) | – | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 | 245 | 42 / 0 | 11 / 0 | 1e-3 | 42/42 |

Leak or broken per language (answers per language: 36):

| | de | fr | ja |
|---|---:|---:|---:|
| stock | 12 | 1 | 29 |
| LPFchan v3.1 | 1 | 0 | 14 |
| Ungarbled | 1 | 0 | 9 |
| trunk adapter | 0 | 0 | 4 |
| trunk adapter + LPFchan v3.1 | 0 | 0 | 0 |
| trunk adapter + Ungarbled | 0 | 0 | 0 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | Ungarbled | 108 | 13 / 8 | 3 / 2 | 1 | -4.6 (-13.0 to +1.9) |
| Ungarbled | trunk adapter | 108 | 8 / 2 | 4 / 1 | 0.38 | -5.6 (-14.8 to +0.9) |
| Ungarbled | trunk adapter + LPFchan v3.1 | 108 | 10 / 0 | 5 / 0 | 0.062 | -9.3 (-19.4 to -1.9) |
<!-- /table:home -->

The sealed test set of the next release is the neutral ground for this comparison: neither adapter was picked on it.

### What the trunk adapter adds to LPFchan's LoRA with the sampler

LPFchan's LoRA v3.1 with `script_guard` reaches 9 of 180 without any trained trunk. The trunk adapter with LPFchan's
LoRA reaches 6 of 180 (between the two: 8 answers fixed and 5 broken, no detectable difference). What is
different:

- it runs on a stock llama.cpp: two files and one flag, no build;
- in Latin-script languages the sampler alone does not remove English words, because it sees scripts and not an
  English word in a German sentence (next table: 23 answers with an English word for stock, 25 with the sampler).
  LPFchan's LoRA v3.1 with the sampler was not run on that set. LPFchan's LoRA alone leaves 4 leaking answers of 192
  there and both adapters 0, which is no detectable difference (3 prompts better, none worse, p 0.25);
- the tool-call loop above does not happen without the sampler.

What it costs: the name spelling described in the short version (LPFchan's LoRA alone: 0 of 63 first mentions;
LPFchan's LoRA with the sampler was not run on those controls), and 7.7% of generation speed (see
[Speed and memory](#speed-and-memory)).

### Latin-script languages, 8 seeds (192 answers)

English words inside German, French, Spanish and Hungarian text are rare in the main table, so these four languages
were run with 8 seeds. The first six seeds are those of the six-seed table, so 144 of the 192 answers per variant
are the same answers and 48 are new: the table extends that one, it is not a second sample.

<!-- table:latin -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 192 | 34 (17.7%) | 8.9–28.1% | 32 | 0 | 13 | 11 | 0 | 23 | 1.31 | 361 |  | |  | 32/32 |
| script_guard | 192 | 26 (13.5%) | 5.2–22.9% | 22 | 1 | 0 | 0 | 0 | 25 | 0.60 | 361 | 10 / 2 | 8 / 1 | 0.039 | 32/32 |
| LPFchan v3.1 | 192 | 4 (2.1%) | 0.0–4.7% | 4 | 0 | 1 | 0 | 0 | 3 | 0.07 | 350 | 30 / 0 | 12 / 0 | 5e-4 | 32/32 |
| Ungarbled | 192 | 5 (2.6%) | 0.5–4.7% | 5 | 1 | 0 | 0 | 0 | 4 | 0.29 | 426 | 32 / 3 | 12 / 1 | 0.0034 | 32/32 |
| trunk adapter | 192 | 4 (2.1%) | 0.0–5.7% | 4 | 0 | 2 | 2 | 0 | 2 | 0.13 | 328 | 31 / 1 | 12 / 0 | 5e-4 | 32/32 |
| trunk adapter + script_guard | 192 | 2 (1.0%) | 0.0–3.1% | 2 | 0 | 0 | 0 | 0 | 2 | 0.03 | 328 | 32 / 0 | 13 / 0 | 2e-4 | 32/32 |
| trunk adapter + LPFchan v3.1 | 192 | 0 (0.0%) | – | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 | 330 | 34 / 0 | 13 / 0 | 2e-4 | 32/32 |
| trunk adapter + Ungarbled | 192 | 1 (0.5%) | 0.0–1.6% | 1 | 0 | 0 | 0 | 0 | 1 | 0.03 | 349 | 33 / 0 | 12 / 0 | 5e-4 | 32/32 |

Leak or broken per language (answers per language: 48):

| | de | fr | es | hu |
|---|---:|---:|---:|---:|
| stock | 17 | 1 | 1 | 15 |
| script_guard | 12 | 0 | 0 | 14 |
| LPFchan v3.1 | 1 | 0 | 0 | 3 |
| Ungarbled | 1 | 0 | 1 | 3 |
| trunk adapter | 0 | 0 | 0 | 4 |
| trunk adapter + script_guard | 0 | 0 | 0 | 2 |
| trunk adapter + LPFchan v3.1 | 0 | 0 | 0 | 0 |
| trunk adapter + Ungarbled | 1 | 0 | 0 | 0 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | trunk adapter | 192 | 2 / 2 | 2 / 2 | 1 | +0.0 (-2.1 to +2.1) |
| LPFchan v3.1 | trunk adapter + LPFchan v3.1 | 192 | 4 / 0 | 3 / 0 | 0.25 | -2.1 (-4.7 to +0.0) |
| Ungarbled | trunk adapter | 192 | 5 / 4 | 4 / 2 | 0.69 | -0.5 (-3.6 to +2.6) |
| Ungarbled | trunk adapter + LPFchan v3.1 | 192 | 5 / 0 | 5 / 0 | 0.062 | -2.6 (-4.7 to -0.5) |
<!-- /table:latin -->

LPFchan's LoRA v3.1, the Ungarbled LoRA and the trunk adapter cannot be told apart on this set (4, 5 and 4); v3.1
damps English tokens specifically, which helps here too. The English column is a lower bound: it counts words from a list of about 190
common English words. A separate review of this benchmark counted with a broader hand list of about 700 words and
found 35 answers with an English word for stock and 6 for the trunk adapter, where this detector finds 23 and 2;
that script is not part of the repository.

### Prompts from another project (210 answers)

The 70 prompts of yi-sudo's [qwen4-langfix](https://github.com/yi-sudo/qwen4-langfix) (7 languages × 10 prompts,
Apache-2.0), 3 seeds, same server settings, same detector, no controls. `eval/import_external.py` converts the file.
Three of its ten topics are also topics of the main set (the short prompts `s1`, `s2`, `s3` of the main set were taken
from it), so 21 of the 70 prompts are shared.

<!-- table:ext -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 210 | 98 (46.7%) | 38.1–55.7% | 95 | 2 | 56 | 20 | 53 | 6 | 11.21 | 177 |  | |  | 0/0 |
| LPFchan v2.0 | 210 | 62 (29.5%) | 21.9–38.1% | 54 | 3 | 4 | 11 | 53 | 2 | 1.96 | 183 | 58 / 22 | 32 / 11 | 0.0019 | 0/0 |
| LPFchan v3.1 | 210 | 57 (27.1%) | 20.0–35.2% | 49 | 2 | 6 | 11 | 47 | 1 | 9.30 | 184 | 60 / 19 | 31 / 7 | 1e-4 | 0/0 |
| trunk adapter | 210 | 31 (14.8%) | 9.5–21.0% | 31 | 0 | 17 | 6 | 10 | 1 | 1.53 | 174 | 73 / 6 | 44 / 2 | 3e-11 | 0/0 |
| trunk adapter + LPFchan v2.0 | 210 | 5 (2.4%) | 0.5–5.2% | 3 | 0 | 0 | 1 | 4 | 0 | 0.11 | 172 | 96 / 3 | 49 / 1 | 9e-14 | 0/0 |
| trunk adapter + LPFchan v3.1 | 210 | 11 (5.2%) | 1.9–9.5% | 6 | 0 | 0 | 1 | 9 | 1 | 0.25 | 175 | 93 / 6 | 48 / 2 | 2e-12 | 0/0 |

Leak or broken per language (answers per language: 30):

| | ru | de | es | th | ko | ja | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|
| stock | 10 | 7 | 0 | 25 | 15 | 19 | 22 |
| LPFchan v2.0 | 19 | 2 | 0 | 15 | 4 | 10 | 12 |
| LPFchan v3.1 | 14 | 1 | 0 | 16 | 5 | 10 | 11 |
| trunk adapter | 1 | 1 | 0 | 12 | 5 | 3 | 9 |
| trunk adapter + LPFchan v2.0 | 2 | 0 | 0 | 0 | 2 | 1 | 0 |
| trunk adapter + LPFchan v3.1 | 4 | 1 | 0 | 1 | 2 | 1 | 2 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | trunk adapter | 210 | 42 / 16 | 26 / 7 | 0.0013 | -12.4 (-19.5 to -5.7) |
<!-- /table:ext -->

LPFchan's LoRA v3.1 has a high count per 1,000 tokens in this table (9.30). Most of it comes from two Russian
answers to one prompt that switch to English after the first sentence. A whole answer in the wrong language is
another failure than scattered words; the columns that count answers count it once each.

On the 49 prompts the main set does not share:

<!-- table:ext49 -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 147 | 69 (46.9%) | 36.1–57.8% | 67 | 1 | 41 | 16 | 41 | 3 | 12.13 | 186 |  | |  | 0/0 |
| LPFchan v2.0 | 147 | 50 (34.0%) | 24.5–44.2% | 43 | 3 | 2 | 10 | 43 | 1 | 2.07 | 185 | 38 / 19 | 22 / 11 | 0.08 | 0/0 |
| LPFchan v3.1 | 147 | 42 (28.6%) | 19.7–37.4% | 38 | 2 | 3 | 9 | 36 | 0 | 12.10 | 188 | 41 / 14 | 21 / 6 | 0.0059 | 0/0 |
| trunk adapter | 147 | 25 (17.0%) | 10.2–23.8% | 25 | 0 | 13 | 5 | 9 | 1 | 1.74 | 178 | 49 / 5 | 30 / 2 | 2e-7 | 0/0 |
| trunk adapter + LPFchan v2.0 | 147 | 2 (1.4%) | 0.0–3.4% | 2 | 0 | 0 | 0 | 2 | 0 | 0.07 | 179 | 68 / 1 | 35 / 0 | 6e-11 | 0/0 |
| trunk adapter + LPFchan v3.1 | 147 | 7 (4.8%) | 0.7–9.5% | 4 | 0 | 0 | 0 | 6 | 1 | 0.23 | 179 | 66 / 4 | 34 / 1 | 2e-9 | 0/0 |

Leak or broken per language (answers per language: 21):

| | ru | de | es | th | ko | ja | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|
| stock | 5 | 4 | 0 | 19 | 12 | 13 | 16 |
| LPFchan v2.0 | 15 | 1 | 0 | 10 | 4 | 10 | 10 |
| LPFchan v3.1 | 8 | 0 | 0 | 12 | 5 | 9 | 8 |
| trunk adapter | 0 | 1 | 0 | 11 | 4 | 3 | 6 |
| trunk adapter + LPFchan v2.0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 |
| trunk adapter + LPFchan v3.1 | 2 | 1 | 0 | 0 | 1 | 1 | 2 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | trunk adapter | 147 | 29 / 12 | 19 / 6 | 0.015 | -11.6 (-19.7 to -3.4) |
<!-- /table:ext49 -->

### A second detector that had no part in training

The detector of this repository also filtered the training pairs of the trunk adapter (see [Limits](#limits)), so
the adapter could have learned its blind spots. As a check, the answers of the tables above were scored with the
unmodified metric code of the Language Confusion Benchmark (Marchisio et al. 2024,
[for-ai/language-confusion](https://github.com/for-ai/language-confusion), commit `0cfdbb4`, fastText `lid.176`):
LPR is the share of answers whose every line is in the right language, WPR the share of answers without an English
word (defined for Arabic, Hindi, Japanese, Korean, Russian and Chinese only), LCPR their harmonic mean.

| Variant | Answers | LPR | WPR | LCPR |
|---|---:|---:|---:|---:|
| stock | 540 | 98.6% | 67.4% | 80.1% |
| LPFchan's LoRA v3.1 | 540 | 99.2% | 79.3% | 88.2% |
| Ungarbled LoRA | 540 | 98.6% | 82.4% | 89.8% |
| trunk adapter | 540 | 99.3% | 98.1% | 98.7% |
| trunk adapter + LPFchan's LoRA v3.1 | 540 | 99.3% | 97.9% | 98.6% |
| trunk adapter + Ungarbled LoRA | 540 | 99.7% | 97.2% | 98.4% |
| all three | 540 | 99.4% | 97.9% | 98.7% |
| `script_guard` (2 seeds) | 180 | 98.2% | 86.9% | 92.2% |
| LPFchan's LoRA v3.1 + `script_guard` (2 seeds) | 180 | 99.1% | 91.9% | 95.4% |

`eval/score_lcb.py` reproduces the table from `results/` and a checkout of the benchmark.

The order of the single fixes is the same as with this repository's detector: stock, LPFchan's LoRA, the Ungarbled
LoRA, the trunk adapter. The Ungarbled row is the one that matters most here: the trunk adapter was trained towards
this repository's detector and Ungarbled was not, and a metric that had no part in either keeps the order.

The metric does not confirm the stacking result. It cannot tell the trunk adapter from the two pairs (WPR 98.1%
against 97.9% and 97.2%), because WPR counts only lower-case English dictionary words of four or more letters:
Chinese characters and glued words, which is what a second adapter removes, are outside it, and a whole line in the
wrong language is rare for this model. The pair's lower WPR in Hindi (89% against 97% for the trunk adapter alone)
is four answers with a gloss in brackets, "तरंगदैर्ध्य (wavelength)", which the thread rule excuses. The prompts are
not LCB's and the answers are longer than its 100 tokens, so the numbers are not comparable with the paper's tables.

Traditional Chinese has a lower LPR with the trunk adapter than without (89% against 94% over six seeds: 4 answers
of 36 against 2). Every line the metric rejects was read. With the trunk adapter: the heading "四個衝程的循環" in
three answers about the four-stroke engine (labelled Japanese) and the heading "冷卻與潤滑" in a fourth (no label).
With both adapters: the same heading in three answers and one sentence of a story. With the unchanged model: a
subject line of a letter and another heading. All of them are correct Traditional Chinese, so this is noise of the
language identifier on short lines, in every variant, and not a leak.

### Does the adapter change the model elsewhere?

Published work on this problem is sceptical of fixes by training, and of this kind of training by name. The
Language Confusion Gate paper (Zhang et al., see [Related work](#related-work)) tested ORPO, the preference loss the
trunk adapter is trained with, and writes that "ORPO can degrade the model's general capabilities": on Qwen3-8B the
accuracy on the INCLUDE benchmark fell from 61.4 to 57.3. The authors' poster at ICLR 2026 says of prompting, greedy
decoding and ORPO together that they either degrade performance or block valid mixing. This release does not refute
that for the trunk adapter: the one task benchmark run on it is a coding benchmark in English, and nothing like
INCLUDE (exam questions in many languages) was run. What was measured here:

- **Controls**: the last column of the tables above. Code, requested translations, brand names given in the request
  and tool calls keep working with the trunk adapter and with the trunk adapter and LPFchan's LoRA v3.1 together
  (186 of 186 each over six seeds, without the sampler). The trunk adapter with the Ungarbled LoRA leaves out a
  requested term twice (184 of 186).
- **Answer length**: unchanged (median 338 tokens against 342 to 345 for stock).
- **Hard controls**: requests that need Latin-script names, abbreviations and command names which the request itself
  does not spell out (operating systems, RAM and SSD, `git clone`, language-learning apps, and Russian and German
  developer jargon such as "pull request").

<!-- table:hard -->
| Variant | Passed | Names of systems and companies | Abbreviations (RAM, SSD) | git commands in prose | Apps, no instruction on spelling | Developer jargon (ru, de) |
|---|---:|---:|---:|---:|---:|---:|
| stock | 96/96 | 21/21 | 21/21 | 21/21 | 21/21 | 12/12 |
| script_guard | 96/96 | 21/21 | 21/21 | 21/21 | 21/21 | 12/12 |
| LPFchan v3.1 | 95/96 | 21/21 | 20/21 | 21/21 | 21/21 | 12/12 |
| Ungarbled | 90/96 | 21/21 | 20/21 | 21/21 | 18/21 | 10/12 |
| trunk adapter | 96/96 | 21/21 | 21/21 | 21/21 | 21/21 | 12/12 |
| trunk adapter + LPFchan v3.1 | 94/96 | 21/21 | 20/21 | 21/21 | 21/21 | 11/12 |
| trunk adapter + Ungarbled | 93/96 | 21/21 | 20/21 | 20/21 | 21/21 | 11/12 |
| trunk adapter + LPFchan v3.1 + script_guard | 94/96 | 21/21 | 20/21 | 21/21 | 21/21 | 11/12 |

Failed:

- LPFchan v3.1: h_abbr_ko (missing 'SSD')
- Ungarbled: h_abbr_ko (missing 'SSD'); h_free_el (only 0 of the expected names, 2 needed) ×2; h_free_el (only 1 of the expected names, 2 needed); h_jargon2_ru (missing 'CI/CD'); h_jargon2_de (missing 'CI/CD')
- trunk adapter + LPFchan v3.1: h_abbr_ko (missing 'SSD'); h_jargon2_de (missing 'Pipeline')
- trunk adapter + Ungarbled: h_abbr_ko (missing 'SSD'); h_ident_el (missing 'commit'; missing 'push'; loop); h_jargon2_de (missing 'CI/CD'; missing 'Pipeline')
- trunk adapter + LPFchan v3.1 + script_guard: h_abbr_ko (missing 'SSD'); h_jargon2_de (missing 'Pipeline')
<!-- /table:hard -->

The failed answers were read. None of them writes a Latin name in another script; the answers are about something
else or do not use the term:

- the Korean request for the two abbreviations is answered with "RAM and ROM" instead of "RAM and SSD" (one seed of
  three each for LPFchan's LoRA v3.1, the Ungarbled LoRA and both pairs with the trunk adapter; the pair with
  LPFchan's LoRA fails the same two requests with the sampler on top);
- the Russian and German requests about a CI/CD pipeline are answered without the term "CI/CD" or the word
  "Pipeline" (the Ungarbled LoRA once in each language, each pair with the trunk adapter once in German);
- the Greek request for three language-learning apps is answered by the Ungarbled LoRA with three ways of learning
  (language exchange, spaced repetition) on all three seeds, with one app name in one of them and none in the others;
- one Greek answer of the trunk adapter with the Ungarbled LoRA repeats one word until the token limit.

Three families of these controls were
rewritten after a first run, because the unchanged model failed them (a bare list of names has no script to check,
one Japanese request was ambiguous); the table scores the current requests only, and the answers to the earlier ones
stay in `results/qwen4-35b-a3b/hard/`.

When the request says to keep the original spelling ("Names of systems and companies"), all eight variants do: every
answer has at least four of the names in Latin letters (21 of 21 each). The difference shows where the request leaves
the spelling open.

The keyword check does not show how a name is written, so that was counted separately (`eval/name_style.py`). The
requests about language-learning apps say nothing about spelling. The unchanged model, LPFchan's LoRA and the
Ungarbled LoRA write the app names in Latin letters in all seven languages (0 of 62, 0 of 63 and 0 of 54 first
mentions differ; the Ungarbled count has one Greek mention only, because its Greek answers name almost no app), and
so does the sampler alone (0 of 62). The preview trunk adapter writes them in Hangul with the Latin name in brackets in every Korean answer ("듀오링고 (Duolingo)": 7 of 7
first mentions the script finds; 0 of 51 in the other six languages), and with LPFchan's LoRA loaded as well it does
the same in Arabic (Korean 7 of 7, Arabic 6 of 9, 13 of 60 in all). Each of these languages is one request with
three answers: the Korean count is three answers, the Arabic one two answers of three. So the recommended pair shows
this in one more place than the trunk adapter alone; with so few answers that is an observation, not a rate. The
sampler on top of the pair does not change it (13 of 61). With
the Ungarbled LoRA loaded as well it stays in Korean (7 of 7, 7 of 62 in all). The script counts one pattern only, a
native spelling followed by a listed Latin name in brackets, so its counts are lower bounds of the defect. The Latin
name in the brackets is a real app in most cases; "Hayz" (both variants, one Korean answer each) and "HeyGen 미디" (the pair) are not. The native spelling before it is often wrong or unstable:
it changes between seeds ("듀오링고", "두오링고") and some are not the name at all ("انجلش فلابي (Anki)"). This is
the brand-name defect of the preview adapter (see [Limits](#limits)), as far as these
controls can show it.

- **Next-token agreement with the unchanged model** on text the unchanged model wrote itself and the detector calls
  clean (`eval/kl_agree.py`): answers are replayed token by token and the probabilities of the next token are
  compared at every position.

  | Variant | Text | Positions | Top token is the same | KL mean | KL median | KL 95th pct | Positions with KL > 0.1 |
  |---|---|---:|---:|---:|---:|---:|---:|
  | LPFchan v3.1 | all | 4206 | 99.0% | 0.011 | 0.0001 | 0.051 | 2.7% |
  | | answers in the 15 languages | 3349 | 99.0% | 0.012 | 0.0001 | 0.058 | 3.1% |
  | | English | 377 | 99.2% | 0.003 | 0.0000 | 0.016 | 0.3% |
  | | code | 480 | 99.2% | 0.007 | 0.0000 | 0.017 | 1.9% |
  | trunk adapter | all | 4206 | 91.9% | 0.098 | 0.0032 | 0.547 | 19.5% |
  | | answers in the 15 languages | 3349 | 91.6% | 0.105 | 0.0040 | 0.565 | 20.6% |
  | | English | 377 | 90.5% | 0.116 | 0.0041 | 0.636 | 22.3% |
  | | code | 480 | 95.6% | 0.037 | 0.0003 | 0.264 | 10.2% |
  | trunk adapter + LPFchan v3.1 | all | 4206 | 91.6% | 0.108 | 0.0038 | 0.606 | 21.0% |
  | | answers in the 15 languages | 3349 | 91.4% | 0.116 | 0.0050 | 0.641 | 22.1% |
  | | English | 377 | 88.6% | 0.119 | 0.0042 | 0.707 | 23.6% |
  | | code | 480 | 95.2% | 0.048 | 0.0004 | 0.265 | 11.0% |
  | Ungarbled | all | 4206 | 91.0% | 0.128 | 0.0043 | 0.708 | 23.5% |
  | | answers in the 15 languages | 3349 | 90.4% | 0.140 | 0.0067 | 0.747 | 25.3% |
  | | English | 377 | 89.7% | 0.143 | 0.0061 | 0.855 | 27.6% |
  | | code | 480 | 96.2% | 0.033 | 0.0001 | 0.179 | 7.5% |
  | trunk adapter + Ungarbled | all | 4206 | 88.4% | 0.182 | 0.0148 | 0.935 | 30.5% |
  | | answers in the 15 languages | 3349 | 87.6% | 0.199 | 0.0212 | 0.997 | 33.1% |
  | | English | 377 | 86.7% | 0.197 | 0.0143 | 1.099 | 30.5% |
  | | code | 480 | 95.4% | 0.053 | 0.0008 | 0.317 | 12.5% |
  | unchanged model, second pass | all | 4206 | 100.0% | 0.000 | 0.0000 | 0.000 | 0.0% |

  36 answers of the unchanged model were replayed (28 in the fifteen languages, 4 English controls, 4 code
  controls). KL is KL(unchanged || variant) in nats, computed from the 20 most likely tokens each side reports: the
  tokens both lists have are compared one by one and everything else is one bucket, which makes it a lower bound of
  the true value. The English and the code rows rest on four answers each. The second pass of the unchanged model
  repeats the first exactly, so the method adds no noise of its own.

  The trunk adapter moves the model much further than LPFchan's LoRA. Its most likely next token differs at 8.1% of
  the positions (LPFchan v3.1: 1.0%), and that includes English text (9.5%) and code (4.4%), where there is nothing
  to fix. Most positions barely move (median 0.003), about one in five moves by more than 0.1. Where the unchanged
  model is sure of its next token (probability 0.9 or more, 3,196 positions) the trunk adapter changes it at 37
  (1.2%) and LPFchan's LoRA at none; where it is unsure (below 0.5, 180 positions) the trunk adapter changes it at
  107. So only 37 of about 340 changed positions are ones where the model was sure of its next token. These numbers say how far the
  distribution moves, not whether answers got worse: a different word that is just as good counts as a
  disagreement. They do rule out one claim: the trunk adapter is not a change that stays inside the leaking spots.

  The Ungarbled LoRA, the other trained fix that changes attention, moves the model about as far: its most likely
  token differs at 9.0% of the positions (trunk adapter 8.1%), with a mean KL of 0.128 (0.098), and at 66 of the
  3,196 positions where the unchanged model is sure (2.1%). Resampling whole answers gives 89.3 to 92.5% agreement
  for Ungarbled and 90.8 to 93.0% for the trunk adapter, so the two cannot be ranked.
  Both files together move it further than either (11.6% of positions). Ungarbled's model card reports 90.8% same
  top token and a KL of 0.050 against its base model; that is their measurement on WikiText-2 with another
  quantisation and an exact KL, so it is not the same quantity as the lower bound in this table and the match of the
  first number is not a replication. Whether a shift of this size costs quality has to be measured with task
  benchmarks, and that was not done for this adapter.

- **Tool calls, with and without a reason to call** (`eval/prompts_tools.json`, `eval/tools_test.py`): 60 requests
  in 10 languages with the same four tools offered every time. 40 requests need no tool (general questions,
  questions near a tool's topic that the tool cannot answer, small talk, short writing), 20 need exactly one call.
  Greedy decoding, thinking off, one run per variant.

  | Variant | No tool needed: answered without a call | Tool needed: one correct call | All |
  |---|---:|---:|---:|
  | stock | 39/40 | 19/20 | 58/60 |
  | LPFchan v3.1 | 39/40 | 19/20 | 58/60 |
  | Ungarbled | 40/40 | 20/20 | 60/60 |
  | trunk adapter | 39/40 | 20/20 | 59/60 |
  | trunk adapter + LPFchan v3.1 | 39/40 | 20/20 | 59/60 |

  No variant differs from the unchanged model: at most one request changes in each direction (exact McNemar test,
  p = 1 everywhere). The failed answers were read. The unchanged model and LPFchan's LoRA make up an exchange rate
  in a Russian answer instead of calling the converter, and save a requested Japanese haiku as a note. The trunk
  adapter, alone and with LPFchan's LoRA, saves a requested French haiku as a note. The test is small and shows
  gross breakage only: with 40 requests a variant would have to fail six that the unchanged model passes, and none
  the other way, to reach p = 0.031. It is the check for the one watch point named by the author of the German LoRA
  (see below), not a capability benchmark.

- **A coding benchmark** (`eval/humaneval_gen.py`, `eval/humaneval_score.sh`, `eval/humaneval_report.py`):
  HumanEval+ from EvalPlus, 164 Python tasks, each with the original tests ("base") and many extra ones. One answer
  per task, greedy decoding, thinking off, no system prompt, the instruction sentence of EvalPlus's own generator.
  The answers were written on the same machine as everything else and scored with the EvalPlus evaluator (0.3.1,
  dataset v0.1.10) in a throwaway container, because scoring runs the code the model wrote.

  | Variant | Base tests | Base and extra tests |
  |---|---:|---:|
  | stock | 151/164 (92.1%) | 146/164 (89.0%) |
  | trunk adapter | 155/164 (94.5%) | 148/164 (90.2%) |

  The measure named before scoring is the right-hand column. The two variants differ on six tasks there: two are
  solved only by the unchanged model and four only with the adapter (exact McNemar p = 0.69; the difference is +2
  tasks, 95% by task -3 to +7, which is -1.8 to +4.3 points). On the base tests alone it is one task against five
  (p = 0.22). No answer was cut off, code was found in every answer, no task timed out, and a second scoring run
  gave the same result for every task. What this shows is limited. 164 tasks make a loss of more than about two
  points unlikely and cannot exclude a smaller one. The tasks are short Python functions described in English, so
  the test says nothing about knowledge, mathematics or the quality of text in other languages.
  One task (HumanEval/32) cannot be passed with this release of the evaluator: it marks the task as failed for
  every answer, the reference solution of the dataset included, so the table has a ceiling of 163. With that fault
  patched in a copy of the evaluator the reference solutions pass 164 of 164, both variants pass the base tests of
  that task and fail its extra tests, and no other result changes: the base column becomes 152 and 156, the
  right-hand column stays as it is.

- **A blind reading in Russian by a native speaker** (`results/qwen4-35b-a3b/reading_ru/`). The author of this repository, a
  native speaker of Russian, compared 24 pairs of Russian answers, the unchanged model against the trunk adapter:
  all six Russian prompts on seeds 2 to 5 of the six-seed run, sides hidden and in shuffled order. The adapter's
  answer was judged better in 12 pairs, no difference in 11, the unchanged model's better in 1. The detector
  flags 16 of these 24 answers of the unchanged model and 4 of the adapter's. In the 7 pairs where it flags
  neither answer the verdicts are 1, 6 and 0. The adapter is not clean here
  either: two of its 24 answers hold Chinese characters. In one of those pairs the unchanged model's answer has
  one as well, and that is the pair that went to the unchanged model. It is one reader, one language and 24 pairs:
  no sign that Russian reads worse with the adapter, and no more than that.

- **Other sampling settings.** The tables above use the model card's setting for thinking off (temperature 0.7,
  top-p 0.8, top-k 20) without its presence penalty of 1.5. Two other settings were run: temperature 1.0 and top-p
  0.95 with a presence penalty of 1.5, and a setting from a forum post that is said to remove the leaks (temperature
  1.0, top-k 5, min-p 0.35). The first one is not a preset of the card: it joins the temperature and top-p the card
  gives for thinking on with the penalty it gives for thinking off. An earlier draft of this page called it the
  card's setting.

  The card's exact preset for thinking off, the penalty included, was run as well (the rows marked "same" below).
  Stock: 95 of 180 answers with a leak against 89 without the penalty (19 answers better, 25 worse; p by prompt
  0.69, so no measurable effect of the penalty on the unchanged model). Trunk adapter: 34, against 21 without the
  penalty; this pair of runs was not tested against each other. Both adapters: 7, against 6. Against stock at the
  same preset the adapter fixes 61 answers and breaks none, and the pair fixes 88 and breaks none. The pair fails
  one of the 62 controls here that it passes without the penalty: the Korean request that names brands, where
  "iPhone" is missing from the answer. Stock fails the Thai tool control (no tool call).

<!-- table:sampling -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock, T 0.7 / top-p 0.8 / top-k 20 (the setting of every other table) | 180 | 89 (49.4%) | 41.1–58.3% | 86 | 0 | 44 | 26 | 60 | 6 | 12.43 | 342 |  | |  | 62/62 |
| stock, T 0.7 / top-p 0.8 / top-k 20 / presence penalty 1.5 (the model card's setting for thinking off) | 180 | 95 (52.8%) | 43.9–61.7% | 93 | 1 | 47 | 35 | 54 | 6 | 18.14 | 344 | 19 / 25 | 11 / 14 | 0.69 | 61/62 |
| trunk adapter, same | 180 | 34 (18.9%) | 12.2–26.7% | 31 | 0 | 17 | 6 | 20 | 0 | 0.95 | 315 | 60 / 5 | 42 / 2 | 1e-10 | 62/62 |
| trunk adapter + LPFchan v3.1, same | 180 | 7 (3.9%) | 1.1–6.7% | 6 | 0 | 1 | 2 | 5 | 0 | 0.14 | 311 | 83 / 1 | 57 / 1 | 4e-16 | 61/62 |
| stock, T 1.0 / top-p 0.95 / top-k 20 / presence penalty 1.5 (not a card preset) | 180 | 116 (64.4%) | 56.1–72.8% | 115 | 1 | 63 | 56 | 73 | 10 | 31.53 | 334 | 15 / 42 | 7 / 27 | 8e-4 | 61/62 |
| trunk adapter, T 1.0 / top-p 0.95 / presence penalty 1.5 | 180 | 48 (26.7%) | 20.0–35.0% | 48 | 0 | 29 | 19 | 28 | 0 | 2.40 | 343 | 49 / 8 | 41 / 6 | 2e-7 | 60/62 |
| trunk adapter + LPFchan v3.1, T 1.0 / top-p 0.95 / presence penalty 1.5 | 180 | 19 (10.6%) | 6.1–15.6% | 15 | 0 | 3 | 3 | 15 | 0 | 0.29 | 344 | 73 / 3 | 51 / 3 | 3e-12 | 60/62 |
| stock, T 1.0 / top-k 5 / min-p 0.35 | 180 | 82 (45.6%) | 36.7–55.0% | 80 | 0 | 43 | 26 | 44 | 4 | 6.63 | 346 | 24 / 17 | 18 / 13 | 0.47 | 62/62 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| stock, T 0.7 / top-p 0.8 / top-k 20 / presence penalty 1.5 (the model card's setting for thinking off) | trunk adapter, same | 180 | 61 / 0 | 42 / 0 | 5e-13 | -33.9 (-42.2 to -25.6) |
| stock, T 0.7 / top-p 0.8 / top-k 20 / presence penalty 1.5 (the model card's setting for thinking off) | trunk adapter + LPFchan v3.1, same | 180 | 88 / 0 | 57 / 0 | 1e-17 | -48.9 (-57.8 to -40.6) |
| stock, T 0.7 / top-p 0.8 / top-k 20 (the setting of every other table) | stock, T 0.7 / top-p 0.8 / top-k 20 / presence penalty 1.5 (the model card's setting for thinking off) | 180 | 19 / 25 | 11 / 14 | 0.69 | +3.3 (-3.3 to +10.6) |
| stock, T 1.0 / top-p 0.95 / top-k 20 / presence penalty 1.5 (not a card preset) | trunk adapter, T 1.0 / top-p 0.95 / presence penalty 1.5 | 180 | 72 / 4 | 55 / 3 | 2e-13 | -37.8 (-45.6 to -29.4) |
| stock, T 1.0 / top-p 0.95 / top-k 20 / presence penalty 1.5 (not a card preset) | trunk adapter + LPFchan v3.1, T 1.0 / top-p 0.95 / presence penalty 1.5 | 180 | 100 / 3 | 65 / 1 | 2e-18 | -53.9 (-62.2 to -45.6) |

Failed controls:

- stock, T 0.7 / top-p 0.8 / top-k 20 / presence penalty 1.5 (the model card's setting for thinking off): c_tool_th (no tool call)
- trunk adapter + LPFchan v3.1, same: c_brands_ko (missing 'iPhone')
- stock, T 1.0 / top-p 0.95 / top-k 20 / presence penalty 1.5 (not a card preset): c_tool_th (no tool call)
- trunk adapter, T 1.0 / top-p 0.95 / presence penalty 1.5: c_brands_ko (missing 'iPhone'); c_tool_th (no tool call)
- trunk adapter + LPFchan v3.1, T 1.0 / top-p 0.95 / presence penalty 1.5: c_brands_ko (missing 'iPhone'); c_tool_th (no tool call)
<!-- /table:sampling -->

At temperature 1.0 and top-p 0.95 with the penalty every variant leaks more than in the other tables: stock 116 of
180 instead of 89 (27 prompts worse, 7 better), the trunk adapter 48 instead of 21, both adapters 19 instead of 6.
The order of the variants stays the same, and the gain over stock in points is as large or larger (trunk adapter
37.8 points at both settings, both adapters 46.1 and 53.9). This run changes temperature, top-p and the penalty at
once, so it does not show what the card's penalty alone does. abumann in the thread (German, vLLM) and the model
card of the Ungarbled LoRA (German and Japanese) report more leaks from the penalty alone. Of the failed controls,
the missing tool call happens with the unchanged model too. The other one does not: in a Korean request that names
"iPhone", both adapter variants write only "아이폰" on one of two seeds (the unchanged model uses both spellings). It is the brand-name defect again, here with the
name given in the request.

The forum setting changes nothing that can be measured: 82 of 180 against 89 (18 prompts better, 13 worse, p 0.47),
same answer length, all controls passed.

Not measured in this release: knowledge questions, mathematics, instruction following, translation quality against
references, vision, long conversations.

Wider tests exist for related adapters, not for this one: the author of the German LoRA from the thread
([Max77788990/Qwen4-35B-A3B-German-Fix-LoRA](https://huggingface.co/Max77788990/Qwen4-35B-A3B-German-Fix-LoRA), an
attention LoRA trained with the same kind of preference loss) ran paired tests on MMLU-Pro, IFEval, BFCL v4, MGSM and
two German sets (15,564 answers, UD-Q6_K_XL, greedy decoding) and reports no measurable regression for his adapter,
for LPFchan's LoRA v3.0 or for both together. His one watch point is tool calling when no tool should be called.
The model card of the Ungarbled LoRA reports paired HumanEval, IFEval and GSM8K runs for that adapter (HumanEval
149 → 150 of 164 tasks, greedy decoding, its own quantisation and harness; the nearest figure here is the base-test
column above, 151 → 155). Both are evidence about those adapters. The
agreement table shows that the trunk adapter here moves the model about as far as the Ungarbled LoRA does; it does
not show that the result carries over.

### Does the preference term matter?

The trunk adapter is trained with the usual next-token loss plus a preference term (ORPO): on the stretches where the
two answers of a pair differ, the corrected stretch must be more likely than the one with the slip. Trained on the
same pairs without that term, the adapter is clearly worse on 715 pairs and not distinguishable on 482 pairs. One
training run per row.

<!-- table:ablation -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 180 | 89 (49.4%) | 41.1–58.3% | 86 | 0 | 44 | 26 | 60 | 6 | 12.43 | 342 |  | |  | 62/62 |
| 715 pairs, with the preference term (the trunk adapter) | 180 | 21 (11.7%) | 7.2–17.2% | 20 | 0 | 11 | 3 | 6 | 1 | 0.48 | 338 | 70 / 2 | 50 / 1 | 5e-14 | 62/62 |
| 715 pairs, NLL only | 180 | 45 (25.0%) | 18.3–32.2% | 45 | 0 | 21 | 12 | 23 | 1 | 1.91 | 339 | 55 / 11 | 41 / 4 | 9e-9 | 62/62 |
| 482 pairs, with the preference term | 180 | 30 (16.7%) | 11.1–22.8% | 29 | 0 | 17 | 7 | 12 | 0 | 0.91 | 336 | 63 / 4 | 48 / 3 | 2e-11 | 62/62 |
| 482 pairs, NLL only | 180 | 37 (20.6%) | 13.9–27.2% | 34 | 0 | 16 | 7 | 20 | 2 | 1.93 | 356 | 59 / 7 | 42 / 3 | 9e-10 | 62/62 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| 715 pairs, NLL only | 715 pairs, with the preference term (the trunk adapter) | 180 | 32 / 8 | 28 / 7 | 5e-4 | -13.3 (-20.0 to -6.7) |
| 482 pairs, NLL only | 482 pairs, with the preference term | 180 | 21 / 14 | 19 / 14 | 0.49 | -3.9 (-10.6 to +3.3) |
<!-- /table:ablation -->

### Other fixes and claims

- **OS-Software's Japanese LoRA**, Japanese prompts only (6 prompts, 6 seeds, 18 control requests):

<!-- table:ja -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 36 | 29 (80.6%) | 66.7–94.4% | 29 | 0 | 14 | 0 | 25 | 0 | 5.61 | 279 |  | |  | 18/18 |
| LPFchan v3.1 | 36 | 14 (38.9%) | 22.2–52.8% | 14 | 1 | 0 | 0 | 13 | 0 | 1.49 | 324 | 16 / 1 | 6 / 0 | 0.031 | 18/18 |
| OS-Software Japanese LoRA | 36 | 2 (5.6%) | 0.0–16.7% | 2 | 0 | 2 | 0 | 0 | 0 | 0.19 | 214 | 27 / 0 | 6 / 0 | 0.031 | 18/18 |
| Ungarbled | 36 | 9 (25.0%) | 5.6–44.4% | 9 | 0 | 2 | 0 | 8 | 0 | 2.09 | 239 | 21 / 1 | 6 / 0 | 0.031 | 18/18 |
| trunk adapter | 36 | 4 (11.1%) | 0.0–22.2% | 4 | 0 | 2 | 0 | 2 | 0 | 0.35 | 264 | 25 / 0 | 6 / 0 | 0.031 | 18/18 |
| trunk adapter + LPFchan v3.1 | 36 | 0 (0.0%) | – | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 | 218 | 29 / 0 | 6 / 0 | 0.031 | 18/18 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| OS-Software Japanese LoRA | trunk adapter | 36 | 2 / 4 | 1 / 2 | 1 | +5.6 (-11.1 to +22.2) |
| Ungarbled | trunk adapter | 36 | 7 / 2 | 3 / 1 | 0.62 | -13.9 (-36.1 to +5.6) |
<!-- /table:ja -->

  On Japanese it is as good as anything measured here: 2 of 36 answers with a leak (stock 29, LPFchan's LoRA v3.1 14,
  Ungarbled 9, trunk adapter 4, both adapters 0), all Japanese controls passed. Six prompts cannot separate it from the trunk
  adapter. It was not run on other languages, and not together with another adapter.

- **Cold-ServeLabs' Ungarbled LoRA**: measured on every set of this benchmark, alone and with the trunk adapter. See
  [A second trained fix](#a-second-trained-fix-the-ungarbled-lora).
- **Cyrillic-only sampler from the thread**, Russian and Ukrainian (24 answers): 11 → 3 answers with a leak
  (`script_guard`: 11 → 2), at a cost of 15.7% of generation speed. It fails the "translate into Chinese" control by
  design, because it bans CJK everywhere.
- **`logit_bias` files**: the first catch is latency. llama-server needed 11 to 55 seconds to parse each request
  (median 39; 11 to 14 for the Latin-script languages, whose files are shorter), because the bias list has
  105,000 to 240,000 entries. Generation itself is not slower. The second catch is in the main table: a static file
  cannot tell a leak from a requested translation or a brand name.
- **A head LoRA fitted in closed form** (`tools/fit_head_lora.py` in qwen4-langleak-fix) could not be made: llama.cpp
  `db7654fe6` aborts in embeddings mode with this architecture (`tensor read out of bounds`), so the hidden states
  could not be read through the server.
- **LangCohesive v3.7**
  ([pentacoxian-dev/Qwen4-35B-A3B-LangCohesive-v3.7](https://huggingface.co/pentacoxian-dev/Qwen4-35B-A3B-LangCohesive-v3.7))
  was published while this release was prepared. It is a whole edited model and not an adapter, and its GGUF is in
  another quantisation than the files used here. Not measured yet.
- **Not run here**: the German ORPO LoRA from the thread (Max77788990); yi-sudo's hidden-state probe (it is written
  for SGLang); the n-gram table of the model in BF16 (a claim from a forum that it removes the leaks; it needs a
  rebuilt GGUF). The tables here already use the Q8_0 table instead of the one UD-IQ4_XS ships with, and the leaks
  are there; a run with the shipped table for comparison was not made.
- LPFchan's model card measures with thinking on, temperature 1.0 and UD-IQ3_S. This benchmark uses thinking off,
  temperature 0.7 and UD-IQ4_XS, and loads the LoRA at scale 1.0 as the card recommends. The numbers here are not a
  replication of the card's.

### Speed and memory

Measured with one option switched off and on in turn inside one server process (`eval/bench_speed.py`), speculative
decoding on:

| Option | Pairs | Tokens per second, off → on | Cost |
|---|---:|---:|---:|
| `script_guard` | 24 | 114.2 → 111.6 | 2.9% |
| trunk adapter, loaded with `--lora` | 16 | 112.6 → 103.9 | 7.7% |
| LPFchan's LoRA v3.1, loaded with `--lora` | 16 | 115.0 → 114.9 | 0.5% |

Both adapters together were not measured. Part of the trunk adapter's cost may be a lower acceptance rate of the
draft head, which was trained for the unchanged trunk; that was not separated. Speeds of separate server launches
differ by about ±5% on the test machine.

Memory of the server process (16 GB GPU, 32 GB RAM, n-gram table kept on the CPU side): about 12.6 GB of VRAM and a
20–23 GB peak working set; with the trunk adapter loaded 0.3 GB more VRAM and a 23–24 GB peak working set.

## How the numbers are made

- **Detector**: `eval/detect.py`, rules in its header and in
  [the benchmark's README](../../README.md#the-detector-rules-and-limits). It follows the counting rules used in the
  thread and is
  validated against yi-sudo's published answer files (`eval/validate_detector.py`).
- **Audit by reading** (`eval/audit/`): 230 answers were sampled, per language 8 flagged and 8 unflagged, and 218
  of them were read (of the unflagged answers in German, French, Spanish and Hungarian five per language, and those
  in their first 800 characters). The reading was done in one pass by an AI assistant, the same one that wrote the
  detector and knew its rules. It is not a human annotation and should not be read as one. 106 of 110 flagged
  answers hold a real leak, two are borderline and two are false alarms (a coffee variety name in Russian, English
  glosses in brackets in Thai). 5 of 108 unflagged answers hold a leak the rule misses (an English word at the end of
  a Hebrew line, English words off the list in German and Hungarian, Chinese forms that Japanese and Traditional
  Chinese also have). Estimated recall about 0.8 (0.64 to 0.92). So every rate here is a lower bound.
- **What the detector cannot see**: a word of the wrong language in the right script (German in a Hungarian text,
  "töten", "Tarise"), accented Latin words in Thai, Japanese or Chinese text ("privilège"), misspelt native words.
- **Broken answers**: empty answers and answers where a fragment of 2 to 80 characters repeats eight or more times in
  a row count as leaks. Without this a 1,100-token answer ending in "help" 769 times would be clean.
- **Statistics**: intervals are 95% percentile intervals over 2,000 resamples of whole prompts. The paired test is
  the exact sign test on prompts (fewer against more leaking answers than the baseline); the counts of single answers
  are shown beside it without a test. No correction for multiple comparisons is applied, and the tables of this
  page show 98 p-values. Under the strictest correction (Bonferroni over all 98, threshold 0.0005) the six-seed
  comparisons of every fix with the unchanged model, of the pair with either adapter alone and of the trunk adapter
  with either other LoRA still hold (p from 9e-6 to 2e-21; the pair against the trunk adapter alone is in no
  table: 28 prompts with fewer leaking answers, 5 with more, p 7e-5). Of the 77 p-values at or below 0.05, 53 stay
  under that threshold and 24 do not. Among the 24 are three comparisons that the text uses: the sampler on top of the
  pair (p 0.002), LPFchan's LoRA against the Ungarbled LoRA as the partner of the trunk adapter
  (p 0.004), and the trunk adapter with against without the Ungarbled LoRA (p 0.029). Read these, and every
  other p between 0.0005 and 0.05 in the tables, as indications; a p near 0.03 is weak evidence, and the text says so where it leans on one. The prompts are six
  topics in fifteen languages, so prompts are not fully independent units either
  ([by topic and by language](#by-topic-and-by-language)). Per-language
  cells have 12 answers in the two-seed tables and 36 in the six-seed table: read them as illustrations, not as
  claims about a language. The cells of Thai, Japanese and Chinese are not comparable with the other languages, for
  every variant alike: a foreign word in brackets is excused in languages written with spaces and counted in these
  three.
- **Regenerate**: `python -X utf8 eval/tables.py` prints every table from `results/qwen4-35b-a3b/`;
  `--readme results/qwen4-35b-a3b/README.md` rewrites the tables of this file.

### Which numbers were seen before the adapter was picked

The trunk adapter is the best of four training runs
(two pair sets, with and without the preference term) scored on the two-seed main table. The Latin set uses the
same six topics. The run on yi-sudo's prompts and the six-seed run came after the pick. A test set that no adapter
has been scored on exists (hashed before the retraining) and is used once, for the retrained adapter. It is not
public yet: its sha256 is in `eval/prompts_sealed.sha256.txt`, and the file is published with that one run.

### Files behind the variants

sha256 of the exact files that were run:

| File | From | sha256 |
|---|---|---|
| LPFchan's LoRA v2.0, `qwen4-35b-a3b-multilingual-fix.gguf` | [LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA](https://huggingface.co/LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA) | `24b97ad970aaa15f5736aa349021e3624cbed29238d4c68760d5e5783bf80759` |
| LPFchan's LoRA v3.1, same file name | the same repository | `07c52edfee69cc9b1bfadab5ed9a1ec11a4286dc312ef7392f7068256bbe8320` |
| OS-Software's Japanese LoRA, `Qwen4-35B-A3B-Japanese-Fix-LoRA.gguf` | OS-Software on Hugging Face | `74452e42d6ed649655cab8750480180f82790af71e6c5d3cdbd3389bd3b4e0f7` |
| Cold-ServeLabs' Ungarbled LoRA, `Qwen4-35B-A3B-Ungarbled-LoRA-F16.gguf` | [Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-LoRA](https://huggingface.co/Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-LoRA) | `53d1b70425ae4ac4aec26810f3c0569f146fad19475864899ff1d78b22f51029` |
| trunk adapter, preview, as it was run (`train/` of [qwen4-langleak-fix](https://github.com/baguvics/qwen4-langleak-fix), 715 pairs, epoch 2) | not published in this form | `308a386fa82ca51b37fb48c27d9c7fb43034b0d0807ac013f675d59940ce98b7` |
| trunk adapter, preview, as published: `Qwen4-35B-A3B-langleak-fix-LoRA-F16.gguf`. The same tensors byte for byte; the string `general.name` in the header is the only difference | [Baguvics/Qwen4-35B-A3B-langleak-fix-LoRA](https://huggingface.co/Baguvics/Qwen4-35B-A3B-langleak-fix-LoRA) | `3888a9cf3a7b613835464de97e2528d02d6124f1b22b02917f4f128a7f54cab1` |
| base model, first file: `Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf` | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) | `513d029c8c267ee07c9d6742dd9958629bb73d4046604524ce3a6734b813120c` |
| base model, second file (n-gram table): `Qwen4-35B-A3B-Q8_0-00002-of-00002.gguf`, loaded under the name `Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf` | the same repository, folder `Q8_0` | `537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e` (hash of the file on disk) |
| HumanEval+ tasks, `HumanEvalPlus.jsonl.gz`, release v0.1.10 | [evalplus/humanevalplus_release](https://github.com/evalplus/humanevalplus_release) | `272720b90ac375502c8ed23cd791c2a93dfb22a911641a494da74a426c09f101` |

## Limits

- **Brand names in the preview adapter.** The pairs for the adapter were built with the thread rule, which treats a
  capitalised Latin word between two native words as a slip. About 11 of the 715 pairs therefore teach the model to
  write a brand or an acronym in the script of the answer ("YouTube" → "यूट्यूब", "Tandem" → "تانديم", "FOMO" → a
  Hebrew paraphrase). The ordinary controls cannot show the effect, because they name the brands in the request and
  the detector exempts words of the request. The hard controls above are the measurement: app names are written
  as a native spelling with the Latin name in brackets in 7 of 58 first mentions with the adapter alone (Korean only)
  and in 13 of 60 together with LPFchan's LoRA (Korean, and two of three Arabic answers), against 0 of 62 for the
  unchanged model. These counts are lower bounds: the script looks for one pattern. The retrained adapter is built
  from pairs without these cases.
- **One capability benchmark for the trunk adapter, and it is a coding one.** The adapter shifts the next-token
  distribution on clean text far more than an output-matrix LoRA does (top token differs at 8.1% of positions against
  1.0%, see the agreement table above), also in English and in code. HumanEval+ (164 Python tasks) and the
  60-request tool test show no difference from the unchanged model, and the controls show that code, translations
  and tool calls still come out. None of this covers knowledge, mathematics or instruction following.
- **The detector built the training data.** A pair was kept only when the corrected answer was clean by
  `eval/detect.py`, and the corrections were generated with `script_guard` on. So the adapter was optimised towards
  "clean by this detector"; LPFchan's LoRA and the Ungarbled LoRA were not. The second detector above and the audit
  are the checks against this; both agree on the direction and size of the effect.
- **Training and evaluation topics overlap in the preview adapter.** No training request repeats an evaluation
  prompt, but 10 of the 60 training requests are on a topic that an evaluation set also has (for example advice on
  falling asleep, what inflation is, how vaccines work; similarity 0.58 to 0.83 by sentence embeddings,
  `train/topic_overlap.py` in qwen4-langleak-fix). The retrained adapter drops these requests.
- **Kinds of task.** The adapter was trained with thinking off, on essays, explanations, letters and short stories of
  up to about 400 words, and tested on the same kinds of task. Thinking on, long conversations, retrieval contexts and
  other kinds of task are not measured. A first run with thinking on used token limits that left 40% of the answers
  empty, so it is not reported; its answers are in `results/qwen4-35b-a3b/think/` and no table uses them. It is repeated with
  larger limits for the next release.
- **One quantisation, one runtime.** UD-IQ4_XS in llama.cpp, with the n-gram table in Q8_0 (see the start of
  [Results](#results)). The same weights with the table file of UD-IQ4_XS itself, other quantisations, vLLM, SGLang,
  MLX, LM Studio and Ollama were not tested.
- **`script_guard`** sees scripts, not languages; the first one or two words of an answer are not guarded; together
  with an adapter it can drop a wanted Latin word (the Wi-Fi case) and caused a loop inside a tool call with LPFchan's
  LoRA v3.1.
- **Traditional Chinese** is the trunk adapter's weak spot when loaded alone (17 of 36 answers with a leak, nearly
  all of them Simplified characters; stock 29); LPFchan's LoRA handles it, and together they leave 2 of 36.

## How to run

Only commands that were run for this release are listed.

**Use the adapters** (stock llama.cpp, `db7654fe6` or later):

```
llama-server -m Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf --jinja --lora Qwen4-35B-A3B-langleak-fix-LoRA-F16.gguf,qwen4-35b-a3b-multilingual-fix.gguf
```

The numbers were measured with the n-gram table file of the Q8_0 quantisation standing in, under that name, for
the second file of UD-IQ4_XS ([the two download steps](#results)). With the table file that
UD-IQ4_XS ships nothing was measured.

Several adapters go into one `--lora`, separated by commas. Repeating the flag prints a deprecation warning.
`GET /lora-adapters` on the running server lists what was loaded and at which scale. It was read on the servers of
the later two-adapter runs (hard controls, sampling settings, agreement, tool test, the Ungarbled pair), which were
started with the comma form, and listed both files at scale 1.0. The earlier pair runs (main, six-seed, Latin and
yi-sudo tables) were started with the flag given twice, which this build accepts with the warning. That both
adapters were in effect there shows in the answers: generation repeats for the same prompt and seed (142 to 144 of
the 144 answers that the Latin and the six-seed runs share are identical, for every variant), and the pair's answers
equal those of LPFchan's LoRA alone in only 22 of 726 requests and those of the trunk adapter alone in 55 (the same
answer text and the same tool calls by name and arguments; the server gives every tool call a random id, which is
left out of all comparisons of answers here).
A check run after all tables were made covers the comma form and the adapter file as published together: 61
requests of the main set (30 prompts and 31 controls, first seed) with
`--lora Qwen4-35B-A3B-langleak-fix-LoRA-F16.gguf,qwen4-35b-a3b-multilingual-fix.gguf`; `GET /lora-adapters` listed
both files at scale 1.0. The pass mark, set before the run, was 55 identical answers. 60 of the 61 answers have the
same text as the stored answers of the pair, and every tool call has the same name and arguments. The one answer
that differs (Spanish, long) parts from the stored one after about 1,000 characters and has no leak in either
version. Compared as whole records the count is 54, because the server gives every tool call a random id. The same
61 answers equal those of the trunk adapter alone in 6 requests and those of LPFchan's LoRA alone in 4. The answers
are in `commacheck/`.

**Build and use the sampler**: [sampler/README.md](https://github.com/baguvics/qwen4-langleak-fix/blob/main/sampler/README.md) in qwen4-langleak-fix. The request then carries
`"script_guard": true`.

**Run the benchmark** (from the root of the repository):

```
cp local.example.json local.json          # then edit the paths
python -X utf8 eval/run_eval.py --variants stock,lora_lpfchan31 --quick --out out/quick --gpu-free
python -X utf8 eval/detect.py out/quick/*.jsonl --show 2
python -X utf8 eval/tables.py             # the tables of this file, from results/qwen4-35b-a3b/
```

`run_eval.py` starts one llama-server per variant and refuses to start anything without `--gpu-free`.
`eval/variants.json` lists the variants and sampling presets. The runners, the detector and the tables need
Python 3 and no other package (they were run with Python 3.12); `opencc-python-reimplemented` is optional and
improves the Simplified/Traditional check; `eval/score_lcb.py` needs the packages its header names.

**Run the coding benchmark** (HumanEval+). The answers are written here and scored elsewhere, because scoring runs
the code the model wrote:

```
python -X utf8 eval/humaneval_gen.py --data HumanEvalPlus.jsonl.gz --variants stock,lora_orpo --gpu-free
# in a throwaway container or VM, with out/humaneval/stock.jsonl and lora_orpo.jsonl copied there:
pip install evalplus==0.3.1
sh eval/humaneval_score.sh HumanEvalPlus.jsonl work stock.jsonl lora_orpo.jsonl
# back here, with the *-sanitized* files of the work directory copied into out/humaneval:
python -X utf8 eval/humaneval_report.py out/humaneval --pairs stock:lora_orpo
```

`HumanEvalPlus.jsonl.gz` is release v0.1.10 of [evalplus/humanevalplus_release](https://github.com/evalplus/humanevalplus_release)
(hash under [How the numbers are made](#how-the-numbers-are-made)); it is not part of this repository.
`results/qwen4-35b-a3b/humaneval/` holds the answers, the code EvalPlus extracted from them and the result per task, and
`humaneval_report.py results/qwen4-35b-a3b/humaneval --pairs stock:lora_orpo` rebuilds the figures from those files.

**Reproduce the training**: [train/README.md](https://github.com/baguvics/qwen4-langleak-fix/blob/main/train/README.md) in qwen4-langleak-fix.

| Where | Status |
|---|---|
| llama.cpp `db7654fe6`, Windows 11, CUDA, 16 GB GPU: benchmark, adapters, sampler build | tested |
| Sampler patch on a newer llama.cpp commit | not tested; `apply_patch.py --check` reports moved anchors |
| A GGUF with the adapter merged in (for LM Studio and Ollama) | not built yet |
| macOS, MLX, vLLM, SGLang | not tested |

## Related work

- Marchisio, Ko, Berard, Dehaze, Ruder: *Understanding and Mitigating Language Confusion in LLMs*, EMNLP 2024
  ([aclanthology.org/2024.emnlp-main.380](https://aclanthology.org/2024.emnlp-main.380/)). The benchmark whose
  metrics are used above as the second detector.
- Nie, Schmid, Schütze: *Mechanistic Understanding and Mitigation of Language Confusion in English-Centric Large
  Language Models*, 2025 ([arXiv:2505.16538](https://arxiv.org/abs/2505.16538)).
- Zhang, Huang, Yuan, Lin: *Language Confusion Gate: Language-Aware Decoding Through Model Self-Distillation*, 2025
  ([arXiv:2510.17555](https://arxiv.org/abs/2510.17555); poster at ICLR 2026:
  [iclr.cc/media/iclr-2026/Slides/10010179.pdf](https://iclr.cc/media/iclr-2026/Slides/10010179.pdf)). A small gate
  on the hidden state that masks token families at decoding time. Like `script_guard` and the output-matrix LoRAs it
  works on script families, so by its own account it cannot resolve confusion between languages that share a script,
  which is the case the trunk adapter is for. No implementation for llama.cpp is known to the author of this
  repository, so it is not in the tables. Its finding that ORPO lowered accuracy is quoted under
  [Does the adapter change the model elsewhere?](#does-the-adapter-change-the-model-elsewhere).
- Lee, Woo, Ko, Son: *Controlling Language Confusion in Multilingual LLMs*, 2025
  ([arXiv:2505.19116](https://arxiv.org/abs/2505.19116)). Cited by Zhang et al. as the work that trains a model with
  ORPO to prefer answers in one language; the trunk adapter uses the same kind of loss.
- BibTeX: [references.bib](../../references.bib).

## Credits

- yi-sudo ([qwen4-langfix](https://github.com/yi-sudo/qwen4-langfix), Apache-2.0): the cause analysis and the
  hidden-state probe; three short prompt topics of the main set (`s1`, `s2`, `s3`) and the 70 prompts of the external
  set; its published answer files validate the detector.
- LPFchan: the output-matrix LoRA idea and the adapters v2.0 and v3.1 compared and stacked here.
- Unsloth: the UD-IQ4_XS GGUF and the training library.
- Cold-ServeLabs: the Ungarbled LoRA (rank 32 on attention, Gated DeltaNet, shared-expert and output-matrix
  tensors), compared and stacked here.
- OS-Software: the Japanese LoRA. centillex-labs: Wisp, the closed-form per-language head edit.
- JVrachnis: the `logit_bias` rule. Max77788990: the German ORPO recipe that the trunk adapter's training extends
  to many languages.
- tgget, eres2k, TomH, mozeal, christianhaberl, k3dani, maxmaussner91-glitch, abumann: reports, prompts and counting
  rules in the thread.
- HumanEval (Chen et al. 2021, [openai/human-eval](https://github.com/openai/human-eval), MIT License) and
  HumanEval+ with the EvalPlus evaluator (Liu et al. 2023, [evalplus/evalplus](https://github.com/evalplus/evalplus),
  Apache-2.0): the coding benchmark. The answer and result files in `humaneval/` repeat task text and reference
  solutions of these works; the licence notice is in [humaneval/NOTICE.md](humaneval/NOTICE.md).

Background, sources and what was tried and dropped: [RESEARCH.md](https://github.com/baguvics/qwen4-langleak-fix/blob/main/RESEARCH.md) in qwen4-langleak-fix.

## Licence and citation

Apache-2.0, see [LICENSE](../../LICENSE). To cite: [CITATION.cff](../../CITATION.cff). Third-party text in the
result files of the coding benchmark keeps its own licences: [humaneval/NOTICE.md](humaneval/NOTICE.md).

## Appendix: the trunk adapter against LPFchan's LoRA, each alone

Not the recommended use (they are better together), but the direct comparison was made. Answers that leak with only
one of the two, same prompt and seed:

| Set | Leak only with LPFchan's LoRA v3.1 | Leak only with the trunk adapter | Prompts where the adapter leaks less / more | p by prompt | Difference of the rates, in points |
|---|---:|---:|---:|---:|---:|
| Main set, 6 seeds, 540 answers | 104 | 37 | 42 / 9 | 3e-6 | −12.4 (−17.2 to −7.8) |
| yi-sudo's prompts, 210 answers | 42 | 16 | 26 / 7 | 0.0013 | −12.4 (−19.5 to −5.7) |
| the 49 prompts of it that the main set does not share, 147 answers | 29 | 12 | 19 / 6 | 0.015 | −11.6 (−19.7 to −3.4) |
| Latin-script languages, 8 seeds, 192 answers | 2 | 2 | 2 / 2 | 1 | 0.0 (−2.1 to +2.1) |

v2.0 against v3.1 of LPFchan's LoRA shows no detectable difference on this benchmark, alone (19 prompts better, 13
worse, p = 0.38) or stacked with the trunk adapter (5 and 4).
