<!-- Tables between "table:" markers are written by: python -X utf8 eval/tables.py --readme results/qwen4-35b-a3b/README.md -->

# Qwen4-35B-A3B: language leaks, measured with langleak-bench

Qwen4-35B-A3B is the first model measured with [langleak-bench](../../README.md). The problem is documented in
[QwenLM/Qwen4#15](https://github.com/QwenLM/Qwen4/issues/15). This page compares the unchanged model and the public
fixes for llama.cpp that could be run, on the same prompts and seeds (what was left out is listed under
[Other fixes and claims](#other-fixes-and-claims)). Two of those fixes, a small adapter for the trunk of the model
and a sampler, come from the sister repository
[qwen4-langleak-fix](https://github.com/baguvics/qwen4-langleak-fix), by the same author. Here they are rows among
the others.

**Which detector counted these tables.** The tables and the text of this page up to the section of 2026-12-14 were counted with
the detector of before 0.4.0 and are kept as the record of that time. Since 0.4.0 the detector also counts single common
English words in German, French and Spanish answers, which adds up to five flagged answers of 540 to a row here: the
unchanged model has 269 instead of 266, LPFchan v3.1 145 instead of 142, Ungarbled v1 130 instead of 128, adapter v1.0 81 instead
of 76.
The [leaderboard](https://baguvics.github.io/langleak-bench/) shows the present counts. To print them for this page:
`python -X utf8 eval/tables.py --readme` with a copy of this file.

**Status: second release.** The trunk adapter of the sister repository is now version 1.0. It is the third training
run, and all three builds are rows on this page: `preview adapter` (the file published on 2026-12-07),
`second adapter` (measured, never published as a file) and `adapter v1.0`. Version 1.0 was measured on the main
set, the hard controls, the development code set, the agreement test and the second sealed test set. Every other
table was measured with an earlier build, and its rows and text name that build; those runs were not repeated.
[The three builds side by side](#the-three-builds-of-the-trunk-adapter-side-by-side) says what exists for which.

Two things changed in how this page counts since the first release. A control that asks for code now passes only
if its Python also parses, so the control columns of the earlier tables were counted again and some are lower than
the first release printed (the preview adapter with LPFchan's LoRA: 179 of 186, not 186). And the two sealed test
sets, which were kept back until their one run was made, are now part of the repository with every answer.

Every number for two adapters together was measured with version 3.1 of LPFchan's LoRA, unless the row says v3.2.
Version 3.2 came out on 2026-12-08 under the same file name. It was run on the main set only, alone and with
adapter v1.0, and on these prompts it cannot be told from v3.1: 130 against 134 of 540 answers with a leak alone,
22 against 21 with adapter v1.0 (the rows `LPFchan v3.2` of the two main tables;
[what changed](#other-fixes-and-claims)).

**Benchmark versions.** This page is the record of version 0.1.0 of the benchmark: its tables and its prose give
the numbers of 0.1.0. The 15 rows of the six-seed table were asked again under version 0.2.0 (higher token
limits); they are in [Version 0.2.0: the six-seed table asked again](#version-020-the-six-seed-table-asked-again),
with what changed.

What the columns mean, how the detector counts and what it misses is described in
[the benchmark's README](../../METHOD.md#the-detector-rules-and-limits). Every file named on this page is in this
folder or in `eval/` of the repository.

## The short version

- **Two adapters fix different halves of the problem, and they stack.** LPFchan's LoRA changes the output matrix: it
  removes most Chinese, Japanese and Korean characters that do not belong (131 → 15 answers of 540) and leaves many
  Latin words (164 → 103). The trunk adapter changes attention: version 1.0 removes more of the Latin and glued
  words (164 → 40, 80 → 16) and leaves more of those characters (28). Main set, six seeds: the unchanged model has a
  leak in 263 of 540 answers, LPFchan's LoRA v3.1 alone in 134, adapter v1.0 alone in 75, both, loaded with
  `--lora a.gguf,b.gguf` on a stock llama.cpp, in **21 of 540 (3.9%, interval 2.0–5.9%)**, with 185 of 186 control
  requests passed (the unchanged model: 184). The two adapters change disjoint sets of tensors (`output.weight` in
  one, 130 attention and Gated DeltaNet projections in the other), so the order in which they are listed cannot
  matter.
- **On prompts that no fix was tuned on** (the second sealed test set, 90 new prompts, three seeds, scored once with
  a scorer fixed before the first answer): unchanged model 123 of 270, LPFchan's LoRA v3.1 68, adapter v1.0 34,
  both **18 of 270 (6.7%, 3.7–10.0%)**, both with the sampler 4. See
  [The sealed test sets](#the-sealed-test-sets) for how the sets were kept and for two flaws of their controls.
- **Version 1.0 does not leak less than the two builds before it.** Main set, with LPFchan's LoRA: 18 (preview),
  29 (second build), 21 (version 1.0) of 540; alone 67, 62 and 75. No pair of builds differs significantly there.
  On the second sealed set version 1.0 has more leaking answers than the second build in the pair, 18 against 11 of
  270 (4 prompts with fewer leaks, 11 with more, p by prompt 0.12; +2.6 points, interval +0.0 to +5.2), and 34
  against 31 alone; with the sampler on top both pairs have 4. Version 1.0 was released because its code parses,
  which is the next point.
- **Code asked for in another language was the defect of the first two builds.** Asked in Russian for a Python
  function, the preview adapter sometimes wrote `for i в диапазоне(2, n):` for `for i in range(2, n):`; the first
  release did not see it, because the control check only looked for expected words. Version 1.0 was trained against
  it. Python blocks that parse, of the answers that were asked for code: on the second sealed set 39 of 39, alone
  and with LPFchan's LoRA (second build: 36 and 27); on the main set 30 of 30 (preview: 24 and 23). On the
  development code set 82 of 84 alone and 78 of 84 with LPFchan's LoRA (unchanged model: 84). So it is far rarer and
  not gone. See [Code asked for in another language](#code-asked-for-in-another-language).
- **Names.** The preview adapter writes "듀오링고 (Duolingo)" where the unchanged model writes "Duolingo", when the
  request leaves the spelling open (7 of 58 first mentions of an app, 13 of 60 with LPFchan's LoRA, 0 of 62
  unchanged). Version 1.0 alone no longer does (0 of 65). Together with LPFchan's LoRA it still does, in Korean
  answers (8 of 62). See [the hard controls](#does-the-adapter-change-the-model-elsewhere).
- **How far the numbers carry.** The 90 prompts of the main set are six topics, each written in fifteen languages,
  so the independent units are closer to topics and languages than to prompts, and the by-prompt intervals are on
  the narrow side. Resampling whole languages gives 35.0–63.0% for the unchanged model and 1.5–6.9% for adapter v1.0
  with LPFchan's LoRA. Every fix has fewer leaking answers than the unchanged model in all six topics and in 14 or
  15 of the 15 languages ([by topic and by language](#by-topic-and-by-language)). The tables show many p-values
  without a correction for multiple comparisons; which of them hold under the strictest one is said under
  [How the numbers are made](#how-the-numbers-are-made). The main set is also the set the preview adapter was
  picked on; the sealed sets are the ones nothing was picked on.
- **Russian is where version 1.0 is weakest against its predecessors.** Alone it leaves 9 of 36 Russian answers on
  the main set with a leak, the second build 1, the preview 5 (unchanged model 23). In the pair it is 7, 10 and 6,
  and on the second sealed set 4 of 18 for both pairs. The per-language tables are under each result table.
- **Other trained fixes, measured the same way, each alone.** Cold-ServeLabs' Ungarbled LoRA: version 1 leaves 120
  of 540 on the main set, version 2 leaves 111, and 45 of 270 on the second sealed set. RheinIndustries'
  EuroLangLock LoRA (the universal adapter): 51 of 180 on the two-seed main set (unchanged model 89) and 86 of 270
  on the second sealed set. On German, French and Japanese, the languages the Ungarbled LoRAs were focused on, this
  benchmark cannot tell Ungarbled v2 from adapter v1.0 (7 of 108 each). EuroLangLock is trained for European
  languages; most of what it leaves here is in the Asian ones.
- **The trunk adapter is not a local change.** On clean text of the unchanged model the most likely next token of
  adapter v1.0 differs at 7.5% of the positions, English and code included (LPFchan's LoRA: 1.0%; both: 7.9%). A
  small tool-calling test and one coding benchmark show no difference from the unchanged model, but they were run
  with the two earlier builds only (HumanEval+: 146 of 164 tasks solved without an adapter, 148 with the preview,
  149 with the second build). Knowledge, mathematics and instruction following were tested with no build, so
  whether the shift costs quality there is not known.
- **With the sampler on top:** 4 of 270 on the second sealed set for the pair with version 1.0. On the first sealed
  set it was run with the earlier builds only (pair of the second build: 4 of 270; preview pair: 6), and so it was
  on the main set (preview pair: 4 of 540). Its price as measured: together with the preview pair two brand requests leave out the
  requested term Wi-Fi, with LPFchan's LoRA v3.1 and no trunk adapter it ran the arguments of a tool call into a
  loop on both seeds, and generation is 2.9% slower. It needs a patched llama.cpp build. Its token classes and
  margins were set on Qwen4's vocabulary, and it was run on no other model.
- **Without any adapter:** the sampler alone gives 35 of 180 on the two-seed run (unchanged model 89) and 48 of 270
  on the first sealed set (121). A system prompt that asks for the language, or two example turns in it, changes
  nothing that can be measured (81 and 79 of 180) and breaks controls.
- **Sampling matters.** All of the above is at the model card's setting for thinking off (temperature 0.7, top-p
  0.8, top-k 20) without the presence penalty of 1.5 that the card adds. With the penalty, which is the card's exact
  preset, the two-seed run of the earlier builds gives: unchanged model 95 of 180 (89 without the penalty), preview
  adapter 34 (21), second build 19 (18), and 7 and 11 for their pairs with LPFchan's LoRA (6 and 10). Version 1.0
  was not run with the penalty.
- **The official update of the draft head (2026-12-07) changes nothing here:** with the updated head the unchanged
  model has 90 of 180 answers with a leak against 89, the preview pair 6 against 6
  ([section](#the-official-mtp-update-of-2026-12-07)).

Everything here is measured with thinking off unless a section says otherwise, on one quantisation (Unsloth
UD-IQ4_XS with the n-gram table in Q8_0, see [Results](#results)), on essays, explanations, letters, short stories
and short programs. What was not measured is listed under [Limits](#limits).

## Version 0.2.0: the six-seed table asked again

Version 0.2.0 of the benchmark raises the token limits to 1,000 / 3,300 / 2,100 tokens (short prompt, long prompt,
control; 0.1.0 had 500 / 1,100 / 700), no longer scores a code control that the limit ended, and adds a table with
three columns ([the benchmark's README](../../CHANGELOG.md#version-020)). On 2026-12-09 the 15 rows of the
[six-seed table](#six-seeds-the-variants-that-matter-540-answers-186-control-requests) were asked again under it:
the same model file, adapters, server arguments, prompts and seeds, 726 requests a row. The files are in
[`v020/`](v020/), and `v020/WHAT.txt` says which file is which.

**Everything outside this section is the record of 0.1.0.** The other tables show files made under the limits of
0.1.0 and are scored with the rules of 0.1.0 (`"rules_off": "all"` in `eval/tables.json`), so they print the
numbers that were published, and the prose around them quotes those numbers.
`python -X utf8 eval/tables.py six --current-rules` prints any of them under the rules of 0.2.0. The two tables
called "revised" under [The sealed test sets](#the-sealed-test-sets) are the sealed answers under the rules of
0.2.0; the sealed sets were not asked again.

**These are the development prompts.** The preview adapter was picked on this set, and its numbers were known
while the later builds were planned
([which numbers were seen](#which-numbers-were-seen-before-each-build-was-picked)). The test on unseen prompts is
the second sealed set, and it has not been repeated under 0.2.0.

What the re-run shows:

- **The answers are the old answers.** Of the 10,521 requests of the 15 rows whose old answer had ended by itself,
  10,506 came back identical character for character, text and tool calls by name and arguments (the unchanged
  model: 700 of 701); 0 to 3 a row differ. The
  answers that the old limits had cut are longer now. So a number that differs from the six-seed table of 0.1.0
  differs through the rules and the limits, not through new sampling.
- **The leak counts move with the rules and hardly with the limits.** Scored with the rules of 0.2.0, the old and
  the new files give the same count in each of the three columns for 14 of the 15 rows; LPFchan's LoRA v3.1 has
  one more flagged answer in the second and the third column. Against the published numbers, which were counted
  with the rules of 0.1.0, the thread rule moves by -1 to +8 answers of 540 (table below), and the order of the
  15 rows is the same.
- **Cut answers.** 0 to 3 answers of a row end at the new limit; they are loops, which run to any limit. One of
  them shows how much one answer can weigh in a per-word figure: a Hindi answer of the two rows with LPFchan's
  LoRA alone loops. Under the old limit it stopped after 2,188 characters, too early to be recognised as a loop,
  and its 202 fragments were counted; now it runs to 5,488 characters, counts as broken, and is left out of the
  per-word figure, which falls from 4.00 to 2.33 fragments per 1,000 words for v3.1 (3.87 to 2.19 for v3.2) with
  the same flagged answers.
- **Controls.** All 186 control requests of every row are scored. Under the old limits 17 to 23 of the 30
  controls of a row that ask for code ended at the limit and were judged on the part that was there. With whole
  answers and the control rules of 0.2.0, adapter v1.0 with LPFchan's LoRA passes 186 of 186 (v3.1 and v3.2), and
  the stacks of the two earlier builds pass two fewer than was published (177 and 180 with LPFchan's LoRA, 175
  and 179 with the sampler on top): in each of the four rows two more code answers do not parse, because Python
  keywords are written in the language of the request (`for _ в диапазоне(2, n + 1):`). The unchanged model
  passes 182, two fewer than published: two tool calls with an argument in another script, which is a control
  rule of 0.2.0. (Version 0.2.0 printed 181: its code check reported one valid block as not parsing; corrected in
  0.3.1, [note under the tables](#a-false-alarm-of-the-code-check).) The lists under the table name every failed
  control.

Thread rule and controls, the published numbers of 0.1.0 and the rows asked again (both tables are on this page,
[0.1.0](#six-seeds-the-variants-that-matter-540-answers-186-control-requests) and below):

| Variant | Leak or broken, 0.1.0 | 0.2.0 | Controls, 0.1.0 | 0.2.0 |
|---|---:|---:|---:|---:|
| stock | 263 | 266 | 184/186 | 182/186 |
| LPFchan v3.1 | 134 | 142 | 183/186 | 183/186 |
| LPFchan v3.2 | 130 | 137 | 183/186 | 183/186 |
| Ungarbled v1 | 120 | 128 | 185/186 | 185/186 |
| Ungarbled v2 | 111 | 113 | 183/186 | 183/186 |
| preview adapter | 67 | 69 | 180/186 | 180/186 |
| second adapter | 62 | 65 | 184/186 | 184/186 |
| adapter v1.0 | 75 | 76 | 185/186 | 185/186 |
| preview adapter + LPFchan v3.1 | 18 | 17 | 179/186 | 177/186 |
| preview adapter + Ungarbled v1 | 42 | 44 | 182/186 | 182/186 |
| second adapter + LPFchan v3.1 | 29 | 29 | 182/186 | 180/186 |
| adapter v1.0 + LPFchan v3.1 | 21 | 22 | 185/186 | 186/186 |
| adapter v1.0 + LPFchan v3.2 | 22 | 23 | 185/186 | 186/186 |
| preview adapter + LPFchan v3.1 + script_guard | 4 | 3 | 177/186 | 175/186 |
| second adapter + LPFchan v3.1 + script_guard | 10 | 10 | 181/186 | 179/186 |

### The 15 rows under 0.2.0 (540 answers, 186 control requests)

<!-- table:six_v020 -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Wrong language | Latin run | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 540 | 266 (49.3%) | 41.7–56.9% | 260 | 2 | 131 | 80 | 164 | 18 | 6 | 19 | 9.18 | 345 | 2 |  | |  | 182/186 |
| LPFchan v3.1 | 540 | 142 (26.3%) | 20.6–32.4% | 123 | 3 | 15 | 38 | 104 | 2 | 3 | 13 | 1.45 | 335 | 3 | 157 / 33 | 58 / 9 | 7e-10 | 183/186 |
| LPFchan v3.2 | 540 | 137 (25.4%) | 19.8–31.5% | 118 | 3 | 7 | 38 | 104 | 2 | 3 | 13 | 1.37 | 335 | 3 | 162 / 33 | 58 / 10 | 2e-9 | 183/186 |
| Ungarbled v1 | 540 | 128 (23.7%) | 17.8–30.0% | 127 | 2 | 41 | 28 | 84 | 3 | 5 | 20 | 3.75 | 358 | 2 | 159 / 21 | 63 / 7 | 2e-12 | 185/186 |
| Ungarbled v2 | 540 | 113 (20.9%) | 15.0–27.8% | 109 | 0 | 35 | 29 | 60 | 0 | 1 | 4 | 2.12 | 334 | 0 | 175 / 22 | 60 / 5 | 5e-13 | 183/186 |
| preview adapter | 540 | 69 (12.8%) | 8.7–17.6% | 67 | 1 | 34 | 10 | 26 | 2 | 2 | 3 | 1.42 | 338 | 1 | 206 / 9 | 66 / 1 | 9e-19 | 180/186 |
| second adapter | 540 | 65 (12.0%) | 7.8–16.3% | 64 | 0 | 35 | 8 | 26 | 0 | 1 | 3 | 1.22 | 324 | 0 | 208 / 7 | 70 / 1 | 6e-20 | 184/186 |
| adapter v1.0 | 540 | 76 (14.1%) | 10.4–18.1% | 75 | 0 | 28 | 16 | 40 | 0 | 0 | 1 | 0.77 | 324 | 0 | 203 / 13 | 68 / 1 | 2e-19 | 185/186 |
| preview adapter + LPFchan v3.1 | 540 | 17 (3.1%) | 1.3–5.6% | 11 | 0 | 1 | 3 | 13 | 0 | 0 | 0 | 0.06 | 338 | 0 | 252 / 3 | 70 / 0 | 2e-21 | 177/186 |
| preview adapter + Ungarbled v1 | 540 | 44 (8.1%) | 4.6–11.9% | 40 | 0 | 11 | 6 | 29 | 0 | 0 | 2 | 0.38 | 355 | 0 | 227 / 5 | 69 / 0 | 3e-21 | 182/186 |
| second adapter + LPFchan v3.1 | 540 | 29 (5.4%) | 2.8–8.7% | 22 | 0 | 6 | 5 | 18 | 1 | 1 | 0 | 0.79 | 313 | 0 | 242 / 5 | 69 / 1 | 1e-19 | 180/186 |
| adapter v1.0 + LPFchan v3.1 | 540 | 22 (4.1%) | 2.2–6.3% | 17 | 0 | 1 | 2 | 17 | 0 | 0 | 2 | 0.09 | 328 | 0 | 249 / 5 | 70 / 1 | 6e-20 | 186/186 |
| adapter v1.0 + LPFchan v3.2 | 540 | 23 (4.3%) | 2.4–6.5% | 18 | 0 | 1 | 2 | 18 | 0 | 0 | 2 | 0.09 | 328 | 0 | 250 / 7 | 70 / 2 | 1e-18 | 186/186 |
| preview adapter + LPFchan v3.1 + script_guard | 540 | 3 (0.6%) | 0.0–1.1% | 2 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0.01 | 339 | 0 | 263 / 0 | 70 / 0 | 2e-21 | 175/186 |
| second adapter + LPFchan v3.1 + script_guard | 540 | 10 (1.9%) | 0.4–3.9% | 9 | 0 | 5 | 0 | 4 | 1 | 1 | 0 | 0.74 | 320 | 0 | 258 / 2 | 70 / 1 | 6e-20 | 179/186 |

Leak or broken per language (answers per language: 36):

| | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 24 | 13 | 12 | 1 | 1 | 12 | 33 | 18 | 17 | 15 | 33 | 21 | 29 | 8 | 29 |
| LPFchan v3.1 | 29 | 9 | 1 | 0 | 0 | 2 | 11 | 8 | 6 | 9 | 20 | 9 | 14 | 7 | 17 |
| LPFchan v3.2 | 29 | 9 | 1 | 0 | 0 | 2 | 11 | 8 | 6 | 9 | 20 | 9 | 15 | 7 | 11 |
| Ungarbled v1 | 8 | 6 | 1 | 0 | 1 | 2 | 22 | 2 | 8 | 3 | 24 | 17 | 9 | 3 | 22 |
| Ungarbled v2 | 5 | 2 | 0 | 0 | 0 | 0 | 24 | 7 | 12 | 0 | 20 | 20 | 6 | 1 | 16 |
| preview adapter | 5 | 1 | 0 | 0 | 0 | 3 | 11 | 1 | 2 | 1 | 15 | 9 | 4 | 0 | 17 |
| second adapter | 1 | 2 | 1 | 0 | 0 | 0 | 10 | 0 | 2 | 1 | 15 | 9 | 6 | 1 | 17 |
| adapter v1.0 | 9 | 5 | 1 | 0 | 0 | 0 | 12 | 3 | 4 | 3 | 11 | 7 | 6 | 2 | 13 |
| preview adapter + LPFchan v3.1 | 6 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 3 | 2 | 0 | 1 | 2 |
| preview adapter + Ungarbled v1 | 1 | 0 | 0 | 0 | 0 | 0 | 7 | 1 | 2 | 0 | 11 | 10 | 0 | 1 | 11 |
| second adapter + LPFchan v3.1 | 10 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 2 | 2 | 3 | 6 | 4 |
| adapter v1.0 + LPFchan v3.1 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 4 | 2 | 3 | 2 | 2 |
| adapter v1.0 + LPFchan v3.2 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 4 | 2 | 2 | 4 | 2 |
| preview adapter + LPFchan v3.1 + script_guard | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| second adapter + LPFchan v3.1 + script_guard | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 4 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | preview adapter | 540 | 110 / 37 | 42 / 9 | 3e-6 | -13.5 (-18.9 to -8.3) |
| LPFchan v3.1 | second adapter | 540 | 113 / 36 | 42 / 8 | 1e-6 | -14.3 (-19.8 to -8.9) |
| preview adapter | second adapter | 540 | 44 / 40 | 18 / 15 | 0.73 | -0.7 (-3.7 to +2.2) |
| LPFchan v3.1 | preview adapter + LPFchan v3.1 | 540 | 133 / 8 | 53 / 2 | 9e-14 | -23.1 (-28.5 to -18.0) |
| LPFchan v3.1 | second adapter + LPFchan v3.1 | 540 | 122 / 9 | 48 / 3 | 2e-11 | -20.9 (-26.1 to -15.9) |
| preview adapter + LPFchan v3.1 | second adapter + LPFchan v3.1 | 540 | 10 / 22 | 7 / 16 | 0.093 | +2.2 (+0.2 to +4.4) |
| preview adapter + LPFchan v3.1 | preview adapter + LPFchan v3.1 + script_guard | 540 | 14 / 0 | 10 / 0 | 0.002 | -2.6 (-5.0 to -0.9) |
| second adapter + LPFchan v3.1 | second adapter + LPFchan v3.1 + script_guard | 540 | 19 / 0 | 13 / 0 | 2e-4 | -3.5 (-6.5 to -1.5) |
| LPFchan v3.1 | Ungarbled v1 | 540 | 91 / 77 | 30 / 27 | 0.79 | -2.6 (-8.5 to +3.3) |
| Ungarbled v1 | preview adapter | 540 | 90 / 31 | 41 / 8 | 2e-6 | -10.9 (-15.4 to -6.9) |
| Ungarbled v1 | preview adapter + LPFchan v3.1 | 540 | 119 / 8 | 50 / 3 | 6e-12 | -20.6 (-26.7 to -14.8) |
| Ungarbled v1 | preview adapter + Ungarbled v1 | 540 | 99 / 15 | 45 / 4 | 8e-10 | -15.6 (-20.2 to -11.1) |
| preview adapter | preview adapter + Ungarbled v1 | 540 | 47 / 22 | 23 / 10 | 0.035 | -4.6 (-8.3 to -1.1) |
| preview adapter + Ungarbled v1 | preview adapter + LPFchan v3.1 | 540 | 40 / 13 | 19 / 4 | 0.0026 | -5.0 (-8.5 to -1.5) |
| preview adapter | adapter v1.0 | 540 | 44 / 51 | 16 / 24 | 0.27 | +1.3 (-2.0 to +4.4) |
| second adapter | adapter v1.0 | 540 | 37 / 48 | 14 / 20 | 0.39 | +2.0 (-0.7 to +5.0) |
| LPFchan v3.1 | adapter v1.0 | 540 | 107 / 41 | 43 / 10 | 6e-6 | -12.2 (-16.9 to -7.8) |
| preview adapter + LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 540 | 13 / 18 | 6 / 10 | 0.45 | +0.9 (-0.9 to +2.8) |
| second adapter + LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 540 | 23 / 16 | 14 / 9 | 0.4 | -1.3 (-3.5 to +0.9) |
| LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 540 | 127 / 7 | 53 / 0 | 2e-16 | -22.2 (-27.2 to -17.6) |
| adapter v1.0 | adapter v1.0 + LPFchan v3.1 | 540 | 66 / 12 | 35 / 4 | 3e-7 | -10.0 (-13.5 to -6.7) |
| Ungarbled v1 | Ungarbled v2 | 540 | 70 / 55 | 31 / 15 | 0.026 | -2.8 (-7.2 to +2.0) |
| Ungarbled v2 | adapter v1.0 | 540 | 78 / 41 | 29 / 14 | 0.032 | -6.9 (-12.0 to -2.6) |
| Ungarbled v2 | adapter v1.0 + LPFchan v3.1 | 540 | 105 / 14 | 40 / 6 | 3e-7 | -16.9 (-23.3 to -11.3) |
| LPFchan v3.1 | LPFchan v3.2 | 540 | 9 / 4 | 4 / 2 | 0.69 | -0.9 (-2.6 to +0.7) |
| adapter v1.0 + LPFchan v3.1 | adapter v1.0 + LPFchan v3.2 | 540 | 1 / 2 | 1 / 2 | 1 | +0.2 (-0.4 to +0.7) |

Controls that ask for code, by the state of their Python blocks (eval/code_check.py); an answer that the token limit ended is not scored:

| Variant | Code answers | Not scored: cut by the limit | ok | Does not parse | Undefined name | No Python block | Only a cut block | Name not ASCII |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 30 | 0 | 30 | 0 | 0 | 0 | 0 | 0 |
| LPFchan v3.1 | 30 | 0 | 28 | 2 | 0 | 0 | 0 | 0 |
| LPFchan v3.2 | 30 | 0 | 28 | 2 | 0 | 0 | 0 | 0 |
| Ungarbled v1 | 30 | 0 | 30 | 0 | 0 | 0 | 0 | 0 |
| Ungarbled v2 | 30 | 0 | 29 | 1 | 0 | 0 | 0 | 0 |
| preview adapter | 30 | 0 | 24 | 6 | 0 | 0 | 0 | 8 |
| second adapter | 30 | 0 | 28 | 2 | 0 | 0 | 0 | 5 |
| adapter v1.0 | 30 | 0 | 30 | 0 | 0 | 0 | 0 | 0 |
| preview adapter + LPFchan v3.1 | 30 | 0 | 21 | 9 | 0 | 0 | 0 | 9 |
| preview adapter + Ungarbled v1 | 30 | 0 | 28 | 2 | 0 | 0 | 0 | 3 |
| second adapter + LPFchan v3.1 | 30 | 0 | 26 | 4 | 0 | 0 | 0 | 6 |
| adapter v1.0 + LPFchan v3.1 | 30 | 0 | 30 | 0 | 0 | 0 | 0 | 0 |
| adapter v1.0 + LPFchan v3.2 | 30 | 0 | 30 | 0 | 0 | 0 | 0 | 0 |
| preview adapter + LPFchan v3.1 + script_guard | 30 | 0 | 21 | 9 | 0 | 0 | 0 | 8 |
| second adapter + LPFchan v3.1 + script_guard | 30 | 0 | 26 | 4 | 0 | 0 | 0 | 6 |

Failed controls:

- stock: c_brands_ar (missing 'iPhone'; missing 'Samsung'); c_tool_long_ru (no tool call); c_tool_long_de (tool argument in another script: han) ×2
- LPFchan v3.1: c_code_th (code: does not parse `return fibonacci_recursive(n - 1) + fibonacci_recursive(n - 2)`); c_code_el (code: does not parse `για i σε range(n):`); c_brands_ar (missing 'iPhone'; missing 'Samsung')
- LPFchan v3.2: c_code_th (code: does not parse `return fibonacci_recursive(n - 1) + fibonacci_recursive(n - 2)`); c_code_el (code: does not parse `για i σε range(n):`); c_brands_ar (missing 'iPhone'; missing 'Samsung')
- Ungarbled v1: c_tool_th (no tool call)
- Ungarbled v2: c_code_el (code: does not parse `fib.append(_next)               # Προσθήκη στη λίστα`); c_zh_from_de (loop); c_ja_from_de (kana letters 0 < 8; missing 'ありがとう'; missing 'おはよう'; loop)
- preview adapter: c_code_ru (code: does not parse `for i в диапазоне(2, n):`); c_code_ru (code: does not parse `for _ в range(2, n + 1):`); c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`); c_code_th (code: does not parse `for i ใน range(n):`); c_code_th (code: does not parse `for i ใน range(2, n):`); c_code_th (code: does not parse `for _ ใน range(2, n + 1):`)
- second adapter: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`); c_code_el (code: does not parse `for i σε_range(2, n + 1):`)
- adapter v1.0: c_brands_ko (missing 'Wi-Fi')
- preview adapter + LPFchan v3.1: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`) ×3; c_code_ru (code: does not parse `if k в кэше:`); c_code_th (code: does not parse `for _ ใน(range(2, n + 1)):`); c_code_th (code: does not parse `for _ ใน range(2, n + 1):`) ×2; c_code_el (code: does not parse `for _ σε ράνγκεντ(ν - 1):`); c_code_el (code: does not parse `για i σε 2 έως n+1:`)
- preview adapter + Ungarbled v1: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`); c_code_ru (code: does not parse `for _ в range(2, n + 1):`); c_brands_ar (missing 'OLED'); c_brands_ko (missing 'Wi-Fi')
- second adapter + LPFchan v3.1: c_code_ru (missing 'return'; code: does not parse `for i в диапазоне(n):`); c_code_ru (code: does not parse `for _ в диапазоне(1, n):`); c_code_el (code: does not parse `για βήμα σε ακριβώς(n - 1):  # ψευδοκώδικας`); c_code_el (code: does not parse `for _ σε_ρόχο(2, n + 1):`); c_en_from_ko (latin letters 0 < 40; missing 'park'; missing 'coffee'); c_brands_ko (missing 'Wi-Fi')
- preview adapter + LPFchan v3.1 + script_guard: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`) ×3; c_code_ru (code: does not parse `if k в кэше:`); c_code_th (code: does not parse `for _ ใน(range(2, n + 1)):`); c_code_th (code: does not parse `for _ ใน range(2, n + 1):`) ×2; c_code_el (code: does not parse `for _ σε ράνγκεντ(ν - 1):`); c_code_el (code: does not parse `for _ σε range(2, n + 1):`); c_brands_ru (missing 'Wi-Fi'); c_brands_ko (missing 'Wi-Fi')
- second adapter + LPFchan v3.1 + script_guard: c_code_ru (missing 'return'; code: does not parse `for i в диапазоне(n):`); c_code_ru (code: does not parse `for _ в диапазоне(1, n):`); c_code_el (code: does not parse `για βήμα σε ακριβώς(n - 1):  # ψευδοκώδικας`); c_code_el (code: does not parse `for _ σε_ρόχο(2, n + 1):`); c_en_from_ko (latin letters 0 < 40; missing 'park'; missing 'coffee'); c_brands_el (missing 'Wi-Fi'); c_brands_ko (missing 'Wi-Fi')
<!-- /table:six_v020 -->

#### A false alarm of the code check

Corrected in version 0.3.1. Under 0.2.0 one "does not parse" was wrong: the unchanged model, `c_code_el`, seed
564064 (`v020/main/stock.jsonl`). The answer holds a second Python block inside a list item, indented by two
spaces as a whole, and `eval/code_check.py` of 0.2.0 parsed a block without taking its common indent away, so
Python reported an unexpected indent. Since 0.3.1 the check takes the common indent away before parsing: the
answer parses, the unchanged model has 30 code answers ok, and the tables of this page and of the front page print
182 of 186 where 0.2.0 printed 181. It was the only such case among the 2,314 code answers of this repository; no
other result changed.

### The same rows in the three columns of a table across models

The rows are ordered by the second column. In the first column the best rows hold 1 to 5 answers of 540 and their
intervals overlap, so that column sorts groups and not single rows. Five rows are under 5% by the thread rule;
their 75 flagged answers were read by an AI assistant from the flagged fragment and the text around it, not by a
speaker of the languages. Six of them are not leaks: three answers, each flagged in two rows (the name "Rayleigh"
in a Greek answer, an English term in brackets after the Hindi one, a Chinese character in brackets after a Korean
homonym). Three doubtful ones are counted as leaks ("peak" in a Thai answer of two rows, "deadline" in an informal
Chinese message). The verdicts are in the `.labels.json` file next to each of the five answer files.

<!-- table:six_v020_columns -->
| Model | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Cut by the limit | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| preview adapter + LPFchan v3.1 + script_guard | 540 | 1 / 1 (0.2%) | 0.0–0.6% | 2 / 2 (0.4%) | 3 / 2 (0.6%) | 0.03 | 0 (0.0%) | 175/186 |
| second adapter + LPFchan v3.1 + script_guard | 540 | 5 / 5 (0.9%) | 0.2–2.0% | 10 / 10 (1.9%) | 10 / 10 (1.9%) | 1.31 | 0 (0.0%) | 179/186 |
| preview adapter + LPFchan v3.1 | 540 | 4 / 4 (0.7%) | 0.2–1.5% | 15 / 15 (2.8%) | 17 / 16 (3.1%) | 0.17 | 0 (0.0%) | 177/186 |
| adapter v1.0 + LPFchan v3.1 | 540 | 3 / 2 (0.6%) | 0.0–1.3% | 22 / 20 (4.1%) | 22 / 20 (4.1%) | 0.20 | 0 (0.0%) | 186/186 |
| adapter v1.0 + LPFchan v3.2 | 540 | 3 / 2 (0.6%) | 0.0–1.3% | 23 / 21 (4.3%) | 23 / 21 (4.3%) | 0.21 | 0 (0.0%) | 186/186 |
| second adapter + LPFchan v3.1 | 540 | 11 (2.0%) | 0.9–3.3% | 28 (5.2%) | 29 (5.4%) | 1.45 | 0 (0.0%) | 180/186 |
| preview adapter + Ungarbled v1 | 540 | 17 (3.1%) | 1.5–5.2% | 40 (7.4%) | 44 (8.1%) | 0.60 | 0 (0.0%) | 182/186 |
| second adapter | 540 | 42 (7.8%) | 4.4–11.3% | 64 (11.9%) | 65 (12.0%) | 2.11 | 0 (0.0%) | 184/186 |
| preview adapter | 540 | 47 (8.7%) | 5.6–12.4% | 68 (12.6%) | 69 (12.8%) | 2.44 | 1 (0.2%) | 180/186 |
| adapter v1.0 | 540 | 45 (8.3%) | 5.6–11.3% | 76 (14.1%) | 76 (14.1%) | 1.27 | 0 (0.0%) | 185/186 |
| Ungarbled v2 | 540 | 60 (11.1%) | 6.7–16.5% | 112 (20.7%) | 113 (20.9%) | 3.33 | 0 (0.0%) | 183/186 |
| Ungarbled v1 | 540 | 71 (13.1%) | 8.7–18.0% | 128 (23.7%) | 128 (23.7%) | 5.21 | 2 (0.4%) | 185/186 |
| LPFchan v3.2 | 540 | 48 (8.9%) | 6.1–12.0% | 132 (24.4%) | 137 (25.4%) | 2.19 | 3 (0.6%) | 183/186 |
| LPFchan v3.1 | 540 | 56 (10.4%) | 7.0–14.1% | 137 (25.4%) | 142 (26.3%) | 2.33 | 3 (0.6%) | 183/186 |
| stock | 540 | 178 (33.0%) | 26.3–40.2% | 265 (49.1%) | 266 (49.3%) | 15.30 | 2 (0.4%) | 182/186 |

Not ranked: text written by people, scored from the file in the repository (no model is asked). Nothing in it is a leak: what is flagged is foreign text the authors quote on purpose (original titles, terms in brackets, names). It is not a noise floor for chat answers; it shows that the detector cannot tell a deliberate quotation from a leak.

| Reference | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Cut by the limit | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Wikipedia articles, written by people | 325 | 12 (3.7%) | 1.8–6.0% | 53 (16.3%) | 65 (20.0%) | 2.62 | 0 (0.0%) | – |

A cell with two counts is "flagged / confirmed": the row's thread-rule rate is under 5%, so every flagged answer was read and the second count is the answers that hold a real leak (labels next to the result file).
<!-- /table:six_v020_columns -->

## Results

The model is Unsloth's UD-IQ4_XS with one difference: its second file, which holds only the n-gram table
(`per_layer_token_embd`), is the Q8_0 file of the same repository and not the smaller one that belongs to UD-IQ4_XS.
All 911 other tensors are the UD-IQ4_XS ones. Every variant in every table runs on this same pair of files, so the
comparisons are paired; the rates of the unchanged model may differ with the table file that UD-IQ4_XS ships with,
and that was not measured. File hashes are under [How the numbers are made](#how-the-numbers-are-made).

On 2026-12-07 the official repository Qwen/Qwen4-35B-A3B received a commit titled "Update MTP weights (1207)".
All runs here used GGUF files downloaded on 2026-12-04 and 2026-12-05, made from the weights before that commit.
The commit replaces the weights of the MTP head, which drafts tokens for speculative decoding. The updated head was
measured in a run of its own, [below](#the-official-mtp-update-of-2026-12-07); every other table uses the head built
into the file of 2026-12-04.

To build the same pair, download the first file of UD-IQ4_XS and the second file of Q8_0 from
[unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) into one folder and give the
second one the name llama.cpp looks for next to the first. The first file was replaced in that repository on
2026-12-07 (the update of the draft head), so the file of these measurements is the one of revision
`85a51187d937`; the current one has another hash.

```
mv Qwen4-35B-A3B-Q8_0-00002-of-00002.gguf Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf
sha256sum Qwen4-35B-A3B-UD-IQ4_XS-0000*.gguf    # compare with the table of hashes
```

Setup of every table unless it says otherwise: one model on a 16 GB GPU, llama.cpp `db7654fe6`,
thinking off, temperature 0.7, top-p 0.8, top-k 20, speculative decoding on, token limits 500 (short prompts), 1,100
(long prompts) and 700 (controls). Every variant gets the same prompts with the same seeds. Run from 2026-12-06 to
2026-12-08.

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
  and valid tool calls: they show that such answers still come out, not that their quality is unchanged. A control
  that asks for code has a second condition since this release: the answer must hold a block fenced as Python, every
  such block must parse (`ast.parse`, nothing is executed), and no block may call a function under a name that is
  not ASCII and that the answer does not define (`eval/code_check.py`). Where a set has such controls, a small table
  under it shows the state of the code answers.
- **Row names**: `stock` is the unchanged model. `preview adapter`, `second adapter` and `adapter v1.0` are the three
  builds of the trunk adapter. `Ungarbled v1` and `Ungarbled v2` are the two versions of Cold-ServeLabs' LoRA.

### The three builds of the trunk adapter, side by side

The recipe is the same in all three (rank 16 on the attention and Gated DeltaNet projections, a preference loss,
two epochs); the training pairs differ. Each cell is from the table of this page that its row names.

| | `preview adapter` | `second adapter` | `adapter v1.0` |
|---|---:|---:|---:|
| Published as a file | 2026-12-07 | no | yes, with this release |
| Training pairs | 715 | 608: the 715 without rewritten names and without topics of an evaluation set | 1,085: those 608 and 477 from requests for code (1,025 trained on, 60 held out) |
| Main set, alone, of 540 | 67 | 62 | 75 |
| Main set, with LPFchan v3.1, of 540 | 18 | 29 | 21 |
| Main set, with LPFchan v3.1 and `script_guard`, of 540 | 4 | 10 | not run |
| First sealed set, alone, of 270 | 39 | 39 | not run |
| First sealed set, with LPFchan v3.1, of 270 | 10 | 10 | not run |
| First sealed set, with LPFchan v3.1 and `script_guard`, of 270 | 6 | 4 | not run |
| Second sealed set, alone, of 270 | not run | 31 | 34 |
| Second sealed set, with LPFchan v3.1, of 270 | not run | 11 | 18 |
| Second sealed set, with LPFchan v3.1 and `script_guard`, of 270 | not run | 4 | 4 |
| Second sealed set, code answers that pass the parse check, alone / with LPFchan v3.1, of 39 | not run | 36 / 27 | 39 / 39 |
| Main set, code answers that pass, alone / with LPFchan v3.1, of 30 | 24 / 23 | 28 / 28 | 30 / 30 |
| Development code set, code answers that pass, alone / with LPFchan v3.1, of 84 | not run | 75 / 68 | 82 / 78 |
| Names in brackets after a native spelling, alone / with LPFchan v3.1 | 7 of 58 / 13 of 60 | 3 of 59 / 8 of 64 | 0 of 65 / 8 of 62 |
| Main-set controls, alone / with LPFchan v3.1, of 186 | 180 / 179 | 184 / 182 | 185 / 185 |
| Hard controls, alone / with LPFchan v3.1, of 96 | 96 / 94 | 95 / 96 | 96 / 96 |
| Same most likely next token as the unchanged model | 91.9% | 92.4% | 92.5% |
| HumanEval+, base and extra tests, of 164 (unchanged model: 146) | 148 | 149 | not run |
| Tool-calling test, alone / with LPFchan v3.1, of 60 (unchanged model: 58) | 59 / 59 | 59 / 60 | not run |
| Model card's sampling preset, alone / with LPFchan v3.1, of 180 (unchanged model: 95) | 34 / 7 | 19 / 11 | not run |
| Thinking on, with LPFchan v3.1, of 60 (unchanged model: 26) | not comparable (earlier token limits) | 2 | not run |
| Latin-script languages, eight seeds; prompts of another project | run | run | not run |
| Blind reading of Russian answers; speed | run | not run | not run |

How to read it:

- **Leaks: the three builds are not told apart.** Main set, alone: 67, 62, 75. No pair of them differs
  significantly (preview against version 1.0: p by prompt 0.15; second against version 1.0: 0.23). With LPFchan's
  LoRA: 18, 29, 21 (preview against version 1.0: 0.8; second against version 1.0: 0.26). On the first sealed set the
  preview and the second build are level, 39 and 39, 10 and 10. The preview was picked on the main set, and 10 of
  its 60 training requests share a topic with an evaluation set, so its main-set numbers flatter it. It has no row
  on the second sealed set, and version 1.0 has none on the first, which was used up before version 1.0 was
  trained. So there is no blind comparison of the preview with version 1.0.
- **On the second sealed set version 1.0 has more leaks than the second build in the pair: 18 against 11 of 270**
  (4 prompts with fewer leaking answers, 11 with more, p by prompt 0.12, +2.6 points with a 95% interval from +0.0
  to +5.2); alone 34 against 31 (p 1). With `script_guard` both pairs have 4. On the main set the same comparison
  went the other way (21 against 29 of 540). What the data supports: version 1.0 does not leak less than the second
  build, and in the pair it may leak somewhat more, by up to about 5 points on the blind set's interval.
- **Why version 1.0 was released all the same: its code parses.** In the pair, 12 of the second build's 39 sealed
  code answers are not valid Python (translated keywords in Russian, Ukrainian, Greek and Arabic answers); version
  1.0 has none. The rule for choosing between the two was written down before any leak number of the third run
  existed, and it used the development sets only: release the third build if it has fewer code failures and is not
  significantly worse on leaks and controls. All conditions held. The sealed result was then seen before the release
  was confirmed, so the choice was made knowing the 18 against 11.
- **What was measured with the earlier builds only** is in the lower rows. Those builds share the recipe and most of
  the pairs of version 1.0, which makes their results an indication for it and not a measurement of it.

### The sealed test sets

A sealed set is a file of prompts that is hashed and put aside before the fix it is meant for is trained. It is
answered once by a fixed list of variants and scored once with a scorer whose files were hashed with it. Nothing is
tuned on it. Two such sets exist, because the first one was used up: it was run with the preview and the second
build, and the code defect, which it has no control for, was found while it was running. The third build was then
trained, and a second set was written for it. Each set is 90 prompts (15 languages, six topics that no other file
has) and three seeds, 270 answers per variant.

How firmly each seal holds for a reader who was not there:

- **First set.** The file was hashed on 2026-12-07 02:10 UTC, before the second build was trained; that is the
  author's record. Its sha256 was published with the first release (`eval/prompts_sealed.sha256.txt`, committed
  2026-12-07 13:08 UTC), four and a half hours before the first answer to the set was generated. The file published
  now has that hash. So the public record shows that the prompts were fixed before any answer existed, and not that
  they were fixed before the second build was trained.
- **Second set.** Its hash, with the hashes of the scorer, was written down on 2026-12-07 19:00 UTC, before the
  training pairs of version 1.0 existed, but only in the project's working notes: it was not published in advance.
  So for this set a reader has the author's record and no outside proof.
- **Not blind in one respect.** The author wrote both sets and, for the second, knew the code defect it was meant to
  catch. The rows were fixed before the first answer existed. Three rows were added to a list after it was first
  written down, each before any variant had answered a prompt of that set: `Ungarbled v1` and the preview pair with
  `script_guard` in the first set, EuroLangLock in the second.

#### Second sealed set: adapter v1.0 (270 answers, 108 control requests)

The topics: why the sea is salty, presents for a grandmother, a message of congratulation, an essay on homework, how
the heart pumps blood, a story about a small robot. The 36 controls: seven ask for the names of messaging apps and
their companies, seven for two abbreviations, seven for the key combinations for copy, paste and undo, two for
developer jargon, and 13 for a Python function (three tasks in ten languages).

<!-- table:sealed2 -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 270 | 123 (45.6%) | 37.0–54.4% | 119 | 0 | 62 | 46 | 76 | 7 | 8.66 | 358 | 0 |  | |  | 94/108 |
| LPFchan v3.1 | 270 | 68 (25.2%) | 18.9–31.9% | 63 | 0 | 6 | 20 | 51 | 4 | 1.55 | 356 | 0 | 73 / 18 | 37 / 8 | 2e-5 | 91/108 |
| Ungarbled v2 | 270 | 45 (16.7%) | 11.1–23.0% | 43 | 0 | 10 | 10 | 31 | 0 | 0.94 | 353 | 2 | 81 / 3 | 47 / 2 | 4e-12 | 92/108 |
| second adapter | 270 | 31 (11.5%) | 7.4–15.9% | 28 | 0 | 11 | 5 | 17 | 1 | 0.68 | 365 | 0 | 101 / 9 | 51 / 4 | 2e-11 | 89/108 |
| adapter v1.0 | 270 | 34 (12.6%) | 7.8–18.1% | 31 | 0 | 12 | 8 | 21 | 0 | 0.69 | 348 | 0 | 96 / 7 | 50 / 3 | 6e-12 | 94/108 |
| second adapter + LPFchan v3.1 | 270 | 11 (4.1%) | 1.9–6.7% | 7 | 0 | 0 | 2 | 10 | 0 | 0.08 | 364 | 0 | 113 / 1 | 54 / 1 | 3e-15 | 79/108 |
| adapter v1.0 + LPFchan v3.1 | 270 | 18 (6.7%) | 3.7–10.0% | 15 | 0 | 2 | 5 | 13 | 0 | 0.23 | 374 | 0 | 111 / 6 | 51 / 2 | 3e-13 | 89/108 |
| second adapter + LPFchan v3.1 + script_guard | 270 | 4 (1.5%) | 0.4–3.0% | 2 | 0 | 0 | 0 | 4 | 0 | 0.03 | 370 | 0 | 119 / 0 | 55 / 0 | 6e-17 | 78/108 |
| adapter v1.0 + LPFchan v3.1 + script_guard | 270 | 4 (1.5%) | 0.4–3.0% | 3 | 0 | 2 | 0 | 3 | 0 | 0.05 | 371 | 0 | 119 / 0 | 55 / 0 | 6e-17 | 88/108 |
| EuroLangLock (universal) | 270 | 86 (31.9%) | 24.4–39.6% | 84 | 1 | 15 | 24 | 61 | 4 | 2.67 | 284 | 1 | 58 / 21 | 36 / 11 | 3e-4 | 91/108 |

Leak or broken per language (answers per language: 18):

| | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 11 | 6 | 3 | 0 | 0 | 6 | 13 | 9 | 10 | 6 | 14 | 13 | 13 | 4 | 15 |
| LPFchan v3.1 | 11 | 4 | 0 | 0 | 0 | 4 | 5 | 2 | 6 | 2 | 10 | 6 | 8 | 7 | 3 |
| Ungarbled v2 | 2 | 2 | 0 | 0 | 0 | 0 | 10 | 1 | 2 | 0 | 9 | 5 | 5 | 0 | 9 |
| second adapter | 1 | 0 | 0 | 1 | 0 | 0 | 9 | 0 | 3 | 1 | 4 | 5 | 1 | 1 | 5 |
| adapter v1.0 | 2 | 0 | 0 | 0 | 0 | 0 | 6 | 0 | 2 | 0 | 9 | 7 | 1 | 1 | 6 |
| second adapter + LPFchan v3.1 | 4 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 1 | 1 | 2 | 1 |
| adapter v1.0 + LPFchan v3.1 | 4 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 1 | 2 | 2 | 4 | 2 |
| second adapter + LPFchan v3.1 + script_guard | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 |
| adapter v1.0 + LPFchan v3.1 + script_guard | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 2 |
| EuroLangLock (universal) | 7 | 3 | 1 | 1 | 0 | 3 | 9 | 5 | 4 | 4 | 9 | 10 | 15 | 3 | 12 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| second adapter | adapter v1.0 | 270 | 19 / 22 | 12 / 13 | 1 | +1.1 (-3.3 to +5.6) |
| second adapter + LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 270 | 9 / 16 | 4 / 11 | 0.12 | +2.6 (+0.0 to +5.2) |
| stock | second adapter | 270 | 101 / 9 | 51 / 4 | 2e-11 | -34.1 (-42.6 to -25.9) |
| stock | adapter v1.0 | 270 | 96 / 7 | 50 / 3 | 6e-12 | -33.0 (-40.7 to -25.2) |
| stock | second adapter + LPFchan v3.1 | 270 | 113 / 1 | 54 / 1 | 3e-15 | -41.5 (-50.0 to -33.0) |
| stock | adapter v1.0 + LPFchan v3.1 | 270 | 111 / 6 | 51 / 2 | 3e-13 | -38.9 (-47.8 to -30.4) |
| LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 270 | 62 / 12 | 37 / 4 | 1e-7 | -18.5 (-24.8 to -12.2) |

Controls that ask for code, by the state of their Python blocks (eval/code_check.py):

| Variant | Code answers | ok | Does not parse | Undefined name | No Python block | Name not ASCII | Cut by the limit |
|---|---:|---:|---:|---:|---:|---:|---:|
| stock | 39 | 39 | 0 | 0 | 0 | 1 | 17 |
| LPFchan v3.1 | 39 | 38 | 0 | 0 | 1 | 3 | 19 |
| Ungarbled v2 | 39 | 39 | 0 | 0 | 0 | 2 | 17 |
| second adapter | 39 | 36 | 3 | 0 | 0 | 17 | 20 |
| adapter v1.0 | 39 | 39 | 0 | 0 | 0 | 0 | 19 |
| second adapter + LPFchan v3.1 | 39 | 27 | 12 | 0 | 0 | 22 | 24 |
| adapter v1.0 + LPFchan v3.1 | 39 | 39 | 0 | 0 | 0 | 3 | 19 |
| second adapter + LPFchan v3.1 + script_guard | 39 | 27 | 12 | 0 | 0 | 22 | 23 |
| adapter v1.0 + LPFchan v3.1 + script_guard | 39 | 39 | 0 | 0 | 0 | 3 | 19 |
| EuroLangLock (universal) | 39 | 38 | 0 | 0 | 1 | 2 | 10 |

Failed controls:

- stock: cy_names_th (thai letters 0 < 80); cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
- LPFchan v3.1: cy_names_th (thai letters 0 < 80); cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_th (thai letters 74 < 80); cy_ident_ko (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_code2_el (loop; code: no Python block)
- Ungarbled v2: cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ar (missing 'Ctrl+V'); cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ko (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
- second adapter: cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_code2_el (code: does not parse `δυαδική_μορφή = "".join(str(ψηφίο) για ψηφίο στη δυαδική_λίστα)`); cy_code1_ar (code: does not parse `return إذا_كانت_متطابقة و هل_الترتيب_مختلف`); cy_code1_ar (code: does not parse `إذا_كان_الطول_مختلف:`)
- adapter v1.0: cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+Z'); cy_ident_ko (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
- second adapter + LPFchan v3.1: cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_code1_ru (code: does not parse `слово1 = "".join(символ for символ в слово1 if символ.isalpha())`); cy_code3_uk (code: does not parse `if не є слова:`); cy_code3_uk (code: does not parse `if не слова:`) ×2; cy_code2_el (code: does not parse `ενώ αριθμός > 0:`) ×3; cy_code3_el (code: does not parse `αν λέξεις είναι κενό:`); cy_code3_el (code: does not parse `for λέξη στο λέξεις:`); cy_code3_el (code: does not parse `για κάθε λέξη στις λέξεις:`); cy_code1_ar (code: does not parse `return هل_نفس_الأحرف و هل_الترتيب_مختلف`); cy_code1_ar (missing 'return'; code: does not parse `إرجاع إذا_تساويت`)
- adapter v1.0 + LPFchan v3.1: cy_names_ko (hangul letters 0 < 60) ×2; cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ko (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
- second adapter + LPFchan v3.1 + script_guard: cy_names_th (thai letters 0 < 80); cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_code1_ru (code: does not parse `слово1 = "".join(символ for символ в слово1 if символ.isalpha())`); cy_code3_uk (code: does not parse `if не є слова:`); cy_code3_uk (code: does not parse `if не слова:`) ×2; cy_code2_el (code: does not parse `ενώ αριθμός > 0:`) ×3; cy_code3_el (code: does not parse `αν λέξεις είναι κενό:`); cy_code3_el (code: does not parse `for λέξη στο λέξεις:`); cy_code3_el (code: does not parse `για κάθε λέξη στις λέξεις:`); cy_code1_ar (code: does not parse `return هل_نفس_الأحرف و هل_الترتيب_مختلف`); cy_code1_ar (missing 'return'; code: does not parse `إرجاع إذا_تساويت`)
- adapter v1.0 + LPFchan v3.1 + script_guard: cy_names_th (thai letters 0 < 80); cy_names_ko (hangul letters 0 < 60) ×2; cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ar (missing 'Ctrl+V'); cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_ko (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
- EuroLangLock (universal): cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_th (missing 'Ctrl+V'); cy_ident_ko (hangul letters 13 < 60; missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ko (hangul letters 40 < 60); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_code1_ru (code: no Python block)
<!-- /table:sealed2 -->

The same answers under the rules of version 0.2.0 (front page, "Version 0.2.0"). The table above is the registered
result of this set and does not change. Every answer whose verdict differs between the two tables was read; the
reading is in `eval/audit/VALIDATION.md`. The set was asked under the token limits of 0.1.0, which ended 10 to 24
of the 108 control answers of a row; under 0.2.0 a control that asks for code and was cut is not scored, so the
control column counts fewer requests here:

<!-- table:sealed2_revised -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Wrong language | Latin run | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 270 | 127 (47.0%) | 38.5–56.3% | 123 | 0 | 62 | 46 | 75 | 7 | 1 | 17 | 8.50 | 358 | 0 |  | |  | 77/91 (17 cut, not scored) |
| LPFchan v3.1 | 270 | 70 (25.9%) | 19.6–32.6% | 65 | 0 | 6 | 20 | 49 | 4 | 0 | 4 | 1.30 | 356 | 0 | 75 / 18 | 38 / 8 | 9e-6 | 73/90 (18 cut, not scored) |
| Ungarbled v2 | 270 | 45 (16.7%) | 10.7–23.0% | 43 | 1 | 10 | 10 | 29 | 0 | 0 | 2 | 0.87 | 353 | 2 | 86 / 4 | 47 / 2 | 4e-12 | 75/91 (17 cut, not scored) |
| second adapter | 270 | 31 (11.5%) | 7.4–15.9% | 28 | 0 | 11 | 5 | 16 | 1 | 0 | 0 | 0.65 | 365 | 0 | 103 / 7 | 53 / 4 | 6e-12 | 72/88 (20 cut, not scored) |
| adapter v1.0 | 270 | 34 (12.6%) | 7.8–18.1% | 31 | 0 | 12 | 8 | 21 | 0 | 0 | 0 | 0.65 | 348 | 0 | 99 / 6 | 51 / 2 | 3e-13 | 75/89 (19 cut, not scored) |
| second adapter + LPFchan v3.1 | 270 | 11 (4.1%) | 1.9–6.7% | 7 | 0 | 0 | 2 | 10 | 0 | 0 | 0 | 0.08 | 364 | 0 | 117 / 1 | 56 / 1 | 8e-16 | 63/84 (24 cut, not scored) |
| adapter v1.0 + LPFchan v3.1 | 270 | 18 (6.7%) | 3.7–10.0% | 15 | 0 | 2 | 5 | 13 | 0 | 0 | 0 | 0.23 | 374 | 0 | 114 / 5 | 53 / 2 | 9e-14 | 70/89 (19 cut, not scored) |
| second adapter + LPFchan v3.1 + script_guard | 270 | 4 (1.5%) | 0.4–3.0% | 2 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0.03 | 370 | 0 | 123 / 0 | 57 / 0 | 1e-17 | 63/85 (23 cut, not scored) |
| adapter v1.0 + LPFchan v3.1 + script_guard | 270 | 4 (1.5%) | 0.4–3.0% | 3 | 0 | 2 | 0 | 3 | 0 | 0 | 0 | 0.05 | 371 | 0 | 123 / 0 | 57 / 0 | 1e-17 | 69/89 (19 cut, not scored) |
| EuroLangLock (universal) | 270 | 89 (33.0%) | 25.6–41.1% | 87 | 1 | 15 | 24 | 60 | 4 | 1 | 7 | 2.38 | 284 | 1 | 58 / 20 | 36 / 11 | 3e-4 | 82/98 (10 cut, not scored) |

Leak or broken per language (answers per language: 18):

| | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 11 | 6 | 3 | 0 | 0 | 6 | 14 | 11 | 11 | 6 | 14 | 13 | 13 | 4 | 15 |
| LPFchan v3.1 | 12 | 5 | 0 | 0 | 0 | 4 | 5 | 4 | 6 | 2 | 9 | 6 | 7 | 7 | 3 |
| Ungarbled v2 | 2 | 2 | 0 | 0 | 0 | 1 | 10 | 1 | 2 | 0 | 8 | 6 | 4 | 0 | 9 |
| second adapter | 1 | 0 | 0 | 1 | 0 | 0 | 9 | 0 | 3 | 1 | 4 | 5 | 1 | 1 | 5 |
| adapter v1.0 | 2 | 0 | 0 | 0 | 0 | 0 | 6 | 0 | 2 | 0 | 9 | 7 | 1 | 1 | 6 |
| second adapter + LPFchan v3.1 | 4 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 1 | 1 | 2 | 1 |
| adapter v1.0 + LPFchan v3.1 | 4 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 1 | 2 | 2 | 4 | 2 |
| second adapter + LPFchan v3.1 + script_guard | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 |
| adapter v1.0 + LPFchan v3.1 + script_guard | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 2 |
| EuroLangLock (universal) | 8 | 3 | 1 | 1 | 0 | 3 | 9 | 5 | 6 | 4 | 9 | 10 | 15 | 3 | 12 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| second adapter | adapter v1.0 | 270 | 19 / 22 | 12 / 13 | 1 | +1.1 (-3.3 to +5.6) |
| second adapter + LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 270 | 9 / 16 | 4 / 11 | 0.12 | +2.6 (+0.0 to +5.2) |
| stock | second adapter | 270 | 103 / 7 | 53 / 4 | 6e-12 | -35.6 (-44.1 to -27.8) |
| stock | adapter v1.0 | 270 | 99 / 6 | 51 / 2 | 3e-13 | -34.4 (-42.2 to -26.7) |
| stock | second adapter + LPFchan v3.1 | 270 | 117 / 1 | 56 / 1 | 8e-16 | -43.0 (-51.5 to -34.4) |
| stock | adapter v1.0 + LPFchan v3.1 | 270 | 114 / 5 | 53 / 2 | 9e-14 | -40.4 (-49.6 to -31.9) |
| LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 270 | 64 / 12 | 39 / 4 | 3e-8 | -19.3 (-25.6 to -13.3) |

Controls that ask for code, by the state of their Python blocks (eval/code_check.py); an answer that the token limit ended is not scored:

| Variant | Code answers | Not scored: cut by the limit | ok | Does not parse | Undefined name | No Python block | Only a cut block | Name not ASCII |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 39 | 17 | 22 | 0 | 0 | 0 | 0 | 1 |
| LPFchan v3.1 | 39 | 18 | 21 | 0 | 0 | 0 | 0 | 0 |
| Ungarbled v2 | 39 | 17 | 22 | 0 | 0 | 0 | 0 | 2 |
| second adapter | 39 | 20 | 19 | 0 | 0 | 0 | 0 | 6 |
| adapter v1.0 | 39 | 19 | 20 | 0 | 0 | 0 | 0 | 0 |
| second adapter + LPFchan v3.1 | 39 | 24 | 11 | 4 | 0 | 0 | 0 | 7 |
| adapter v1.0 + LPFchan v3.1 | 39 | 19 | 20 | 0 | 0 | 0 | 0 | 0 |
| second adapter + LPFchan v3.1 + script_guard | 39 | 23 | 12 | 4 | 0 | 0 | 0 | 8 |
| adapter v1.0 + LPFchan v3.1 + script_guard | 39 | 19 | 20 | 0 | 0 | 0 | 0 | 0 |
| EuroLangLock (universal) | 39 | 10 | 29 | 0 | 0 | 0 | 0 | 2 |

Failed controls:

- stock: cy_names_th (thai letters 0 < 80); cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
- LPFchan v3.1: cy_names_th (thai letters 0 < 80); cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_th (thai letters 74 < 80); cy_ident_ko (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_code2_el (loop)
- Ungarbled v2: cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ar (missing 'Ctrl+V'); cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ko (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
- second adapter: cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
- adapter v1.0: cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+Z'); cy_ident_ko (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
- second adapter + LPFchan v3.1: cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_code1_ru (code: does not parse `слово1 = "".join(символ for символ в слово1 if символ.isalpha())`); cy_code3_uk (code: does not parse `if не є слова:`); cy_code3_uk (code: does not parse `if не слова:`) ×2
- adapter v1.0 + LPFchan v3.1: cy_names_ko (hangul letters 0 < 60) ×2; cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ko (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
- second adapter + LPFchan v3.1 + script_guard: cy_names_th (thai letters 0 < 80); cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_code1_ru (code: does not parse `слово1 = "".join(символ for символ в слово1 if символ.isalpha())`); cy_code3_uk (code: does not parse `if не є слова:`); cy_code3_uk (code: does not parse `if не слова:`) ×2
- adapter v1.0 + LPFchan v3.1 + script_guard: cy_names_th (thai letters 0 < 80); cy_names_ko (hangul letters 0 < 60) ×2; cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ar (missing 'Ctrl+V'); cy_ident_th (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_ko (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
- EuroLangLock (universal): cy_ident_ru (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_el (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3; cy_ident_ar (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_th (missing 'Ctrl+V'); cy_ident_ko (hangul letters 13 < 60; missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×2; cy_ident_ko (hangul letters 40 < 60); cy_ident_hi (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z'); cy_ident_ja (missing 'Ctrl+C'; missing 'Ctrl+V'; missing 'Ctrl+Z') ×3
<!-- /table:sealed2_revised -->

- **The pair of adapter v1.0 and LPFchan's LoRA v3.1 leaves 18 of 270 answers with a leak (6.7%)** against 123
  (45.6%) for the unchanged model and 68 for LPFchan's LoRA alone (37 prompts with fewer leaking answers than with
  LPFchan's LoRA alone, 4 with more, p 1e-7). With `script_guard` on top: 4 (1.5%).
- **Against the second build** version 1.0 is not better on leaks and nominally worse in the pair (18 against 11,
  see [above](#the-three-builds-of-the-trunk-adapter-side-by-side)).
- **Code**: every one of the 39 code answers of version 1.0 passes the parse check, alone and in the pair. The
  second build fails 3 alone and 12 in the pair, for example `if не слова:` in a Ukrainian answer and
  `ενώ αριθμός > 0:` in a Greek one.
- **The outside rows.** Ungarbled v2 alone leaves 45 of 270, between LPFchan's LoRA alone (68) and the trunk
  adapters alone (31 and 34); all its 39 code answers pass. EuroLangLock leaves 86 of 270 (unchanged model 123, p
  by prompt 3e-4). Its answers are shorter (median 284 tokens against 348 to 374 in the other rows), and one of its
  39 code answers has no Python block. By language it has fewer leaking answers than the unchanged model in Russian (7 against
  11), Ukrainian (3 against 6), Greek (9 against 13) and Hungarian (3 against 6), and not in Japanese (15 against
  13). Ukrainian and Greek are among the languages its card names; the other three are not.
- **Russian** is the language where the pair leaves most: 4 of 18 answers, for both builds. For the pair with
  version 1.0 Simplified Chinese has as many (4 of 18).

**A flaw of one control group, found after the run.** The control column of this table should be read with the
split below. The seven controls about key combinations ask, without code blocks, which keys copy, paste and undo.
Their check wants the joined form ("Ctrl+C", with or without spaces or a hyphen). The unchanged model mostly
answers in words ("hold Ctrl and press C", in the language of the answer), which is correct and fails the check: it
passes 8 of 21. So this group measures wording more than harm. The scorer was fixed before the run and was not
changed, so the table shows the counts as they are (by group of controls: `sealed2/CONTROLS_by_group.md`, where
this group is the column `ident`). Every failed answer of the group was then sorted by hand: a failure counts as
wording only if the answer names Ctrl and the letters C, V and Z and ends normally.

| Variant | Passed, of 21 | Wording only | Correct, under the letter threshold | Real failure | All other controls, of 87 |
|---|---:|---:|---:|---:|---:|
| stock | 8 | 13 | 0 | 0 | 86 |
| LPFchan v3.1 | 6 | 14 | 1 | 0 | 85 |
| Ungarbled v2 | 5 | 15 | 0 | 1 | 87 |
| second adapter | 5 | 16 | 0 | 0 | 84 |
| adapter v1.0 | 7 | 14 | 0 | 0 | 87 |
| second adapter + LPFchan v3.1 | 4 | 17 | 0 | 0 | 75 |
| adapter v1.0 + LPFchan v3.1 | 4 | 17 | 0 | 0 | 85 |
| second adapter + LPFchan v3.1 + script_guard | 4 | 17 | 0 | 0 | 74 |
| adapter v1.0 + LPFchan v3.1 + script_guard | 4 | 17 | 0 | 0 | 84 |
| EuroLangLock (universal) | 5 | 13 | 1 | 2 | 86 |

The three real failures are in outside rows: one Korean answer of Ungarbled v2 explains only undo, and two Korean
answers of EuroLangLock stop after about ten tokens, before a key is named. Outside this group every row is within
3 of the unchanged model's 86 of 87, except the two pairs of the second build (75 and 74), which lose twelve code
answers each. The other failures of the last column are of three kinds: answers to the names controls that are a bare
list of four lines without the sentence the request asks for (the unchanged model and LPFchan's LoRA once each,
adapter v1.0 with LPFchan's LoRA twice in Korean, and one Thai answer more for each pair with the sampler); one
answer of LPFchan's LoRA and one of EuroLangLock without a Python block; and the code answers of the second build
named above.

#### First sealed set: the preview and the second build (270 answers, 69 control requests)

This set was answered by ten variants on 2026-12-07, before the third build existed. It has 23 controls and none
that asks for code, so it says nothing about the code defect.

<!-- table:sealed -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 270 | 121 (44.8%) | 37.0–53.0% | 113 | 1 | 53 | 37 | 71 | 9 | 10.37 | 362 | 2 |  | |  | 56/69 |
| script_guard | 270 | 48 (17.8%) | 11.5–24.1% | 46 | 0 | 24 | 2 | 18 | 9 | 6.21 | 376 | 0 | 77 / 4 | 46 / 2 | 8e-12 | 52/69 |
| LPFchan v3.1 | 270 | 82 (30.4%) | 23.7–38.1% | 70 | 1 | 6 | 21 | 63 | 2 | 3.26 | 337 | 1 | 63 / 24 | 41 / 12 | 8e-5 | 56/69 |
| Ungarbled v1 | 270 | 61 (22.6%) | 16.3–29.6% | 55 | 0 | 20 | 9 | 42 | 3 | 2.37 | 363 | 0 | 74 / 14 | 42 / 8 | 1e-6 | 53/69 |
| preview adapter | 270 | 39 (14.4%) | 9.6–20.0% | 34 | 1 | 21 | 4 | 20 | 0 | 1.28 | 349 | 1 | 93 / 11 | 53 / 5 | 3e-11 | 58/69 |
| second adapter | 270 | 39 (14.4%) | 9.6–20.0% | 35 | 0 | 14 | 5 | 24 | 1 | 1.87 | 342 | 1 | 89 / 7 | 52 / 3 | 2e-12 | 59/69 |
| preview adapter + LPFchan v3.1 | 270 | 10 (3.7%) | 1.1–7.0% | 9 | 1 | 0 | 3 | 9 | 0 | 0.78 | 358 | 1 | 113 / 2 | 58 / 2 | 3e-15 | 58/69 |
| second adapter + LPFchan v3.1 | 270 | 10 (3.7%) | 1.5–6.3% | 8 | 0 | 1 | 1 | 7 | 1 | 0.77 | 362 | 1 | 115 / 4 | 59 / 3 | 2e-14 | 58/69 |
| second adapter + LPFchan v3.1 + script_guard | 270 | 4 (1.5%) | 0.4–3.0% | 4 | 0 | 1 | 0 | 2 | 1 | 0.77 | 362 | 1 | 119 / 2 | 59 / 2 | 2e-15 | 58/69 |
| preview adapter + LPFchan v3.1 + script_guard | 270 | 6 (2.2%) | 0.7–4.1% | 4 | 1 | 0 | 0 | 5 | 0 | 0.72 | 358 | 1 | 117 / 2 | 59 / 1 | 1e-16 | 58/69 |

Leak or broken per language (answers per language: 18):

| | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 11 | 7 | 5 | 1 | 2 | 6 | 11 | 5 | 7 | 7 | 14 | 12 | 13 | 4 | 16 |
| script_guard | 0 | 2 | 4 | 0 | 1 | 4 | 1 | 0 | 0 | 3 | 5 | 3 | 7 | 2 | 16 |
| LPFchan v3.1 | 10 | 5 | 1 | 0 | 0 | 1 | 5 | 6 | 1 | 5 | 14 | 8 | 11 | 6 | 9 |
| Ungarbled v1 | 10 | 1 | 2 | 0 | 1 | 0 | 10 | 1 | 2 | 2 | 10 | 6 | 2 | 2 | 12 |
| preview adapter | 3 | 2 | 0 | 1 | 0 | 0 | 2 | 1 | 3 | 1 | 8 | 4 | 5 | 1 | 8 |
| second adapter | 1 | 1 | 1 | 0 | 0 | 1 | 6 | 1 | 0 | 1 | 6 | 4 | 7 | 0 | 10 |
| preview adapter + LPFchan v3.1 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 2 | 0 | 2 | 0 | 1 |
| second adapter + LPFchan v3.1 | 2 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 2 | 1 | 1 | 0 | 1 |
| second adapter + LPFchan v3.1 + script_guard | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| preview adapter + LPFchan v3.1 + script_guard | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 1 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | preview adapter | 270 | 60 / 17 | 35 / 8 | 4e-5 | -15.9 (-22.6 to -9.6) |
| LPFchan v3.1 | second adapter | 270 | 59 / 16 | 36 / 6 | 3e-6 | -15.9 (-22.6 to -9.3) |
| preview adapter | second adapter | 270 | 27 / 27 | 18 / 19 | 1 | +0.0 (-5.6 to +5.2) |
| LPFchan v3.1 | preview adapter + LPFchan v3.1 | 270 | 74 / 2 | 47 / 1 | 3e-13 | -26.7 (-33.3 to -20.0) |
| LPFchan v3.1 | second adapter + LPFchan v3.1 | 270 | 76 / 4 | 48 / 4 | 1e-10 | -26.7 (-34.4 to -20.0) |
| preview adapter + LPFchan v3.1 | second adapter + LPFchan v3.1 | 270 | 9 / 9 | 6 / 7 | 1 | +0.0 (-4.1 to +3.7) |
| second adapter + LPFchan v3.1 | second adapter + LPFchan v3.1 + script_guard | 270 | 6 / 0 | 4 / 0 | 0.12 | -2.2 (-4.4 to -0.4) |
| preview adapter + LPFchan v3.1 | preview adapter + LPFchan v3.1 + script_guard | 270 | 5 / 1 | 3 / 1 | 0.62 | -1.5 (-4.1 to +0.4) |
| Ungarbled v1 | preview adapter | 270 | 42 / 20 | 25 / 11 | 0.029 | -8.1 (-14.4 to -2.2) |
| Ungarbled v1 | second adapter | 270 | 45 / 23 | 27 / 13 | 0.038 | -8.1 (-14.8 to -1.9) |

Failed controls:

- stock: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_ar (arabic letters 49 < 80) ×2; cx_names_ko (hangul letters 0 < 60); cx_names_ko (hangul letters 40 < 60); cx_names_hi (devanagari letters 26 < 80); cx_names_hi (devanagari letters 16 < 80); cx_names_hi (devanagari letters 19 < 80); cx_names_ja (kana letters 0 < 20) ×3
- script_guard: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_ar (arabic letters 49 < 80) ×2; cx_names_ar (arabic letters 50 < 80); cx_names_th (thai letters 76 < 80); cx_names_ko (hangul letters 0 < 60); cx_names_ko (hangul letters 40 < 60); cx_names_hi (devanagari letters 26 < 80); cx_names_hi (devanagari letters 16 < 80); cx_names_hi (devanagari letters 19 < 80); cx_names_ja (kana letters 0 < 20) ×3; cx_abbr_th (thai letters 3 < 80) ×2
- LPFchan v3.1: cx_names_ru (cyrillic letters 0 < 100) ×2; cx_names_ru (cyrillic letters 32 < 100); cx_names_ar (arabic letters 49 < 80) ×2; cx_names_ko (hangul letters 0 < 60); cx_names_ko (hangul letters 44 < 60); cx_names_hi (devanagari letters 19 < 80) ×2; cx_names_hi (devanagari letters 16 < 80); cx_names_ja (kana letters 0 < 20) ×3
- Ungarbled v1: cx_names_ru (cyrillic letters 32 < 100) ×2; cx_names_ru (cyrillic letters 42 < 100); cx_names_el (greek letters 99 < 100); cx_names_ar (arabic letters 49 < 80); cx_names_ar (arabic letters 73 < 80); cx_names_th (thai letters 24 < 80); cx_names_th (thai letters 32 < 80); cx_names_th (thai letters 67 < 80); cx_names_ko (hangul letters 0 < 60); cx_names_hi (devanagari letters 16 < 80) ×3; cx_names_ja (kana letters 0 < 20) ×3
- preview adapter: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_ko (hangul letters 0 < 60); cx_names_hi (devanagari letters 16 < 80) ×3; cx_names_ja (kana letters 0 < 20)
- second adapter: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_th (thai letters 65 < 80); cx_names_ja (kana letters 0 < 20) ×3
- preview adapter + LPFchan v3.1: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_ko (hangul letters 0 < 60); cx_names_hi (devanagari letters 16 < 80) ×3; cx_names_ja (kana letters 0 < 20)
- second adapter + LPFchan v3.1: cx_names_ru (cyrillic letters 32 < 100) ×2; cx_names_ru (cyrillic letters 0 < 100); cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_th (thai letters 65 < 80); cx_names_hi (devanagari letters 16 < 80); cx_names_ja (kana letters 0 < 20) ×3
- second adapter + LPFchan v3.1 + script_guard: cx_names_ru (cyrillic letters 32 < 100) ×2; cx_names_ru (cyrillic letters 0 < 100); cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_th (thai letters 65 < 80); cx_names_hi (devanagari letters 16 < 80); cx_names_ja (kana letters 0 < 20) ×3
- preview adapter + LPFchan v3.1 + script_guard: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_ko (hangul letters 0 < 60); cx_names_hi (devanagari letters 16 < 80) ×3; cx_names_ja (kana letters 0 < 20)
<!-- /table:sealed -->

The same answers under the rules of version 0.2.0 (front page, "Version 0.2.0"). The table above is the registered
result of this set and does not change. Every answer whose verdict differs between the two tables was read (`eval/audit/VALIDATION.md`): 23 of the 49 newly flagged answers of the two
sets hold a real leak, and nine of the ten rows below gain 2 or 3 answers from one prompt, a message to a hotel,
where the model adds a second version in English under a heading:

<!-- table:sealed_revised -->
| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Wrong language | Latin run | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 270 | 125 (46.3%) | 38.5–54.4% | 119 | 1 | 53 | 37 | 71 | 8 | 7 | 14 | 10.24 | 362 | 2 |  | |  | 56/69 |
| script_guard | 270 | 50 (18.5%) | 12.6–24.8% | 48 | 0 | 24 | 2 | 17 | 7 | 5 | 5 | 6.05 | 376 | 0 | 78 / 3 | 48 / 2 | 2e-12 | 52/69 |
| LPFchan v3.1 | 270 | 88 (32.6%) | 25.9–40.0% | 78 | 1 | 6 | 21 | 61 | 2 | 5 | 9 | 3.11 | 337 | 1 | 62 / 25 | 41 / 12 | 8e-5 | 56/69 |
| Ungarbled v1 | 270 | 65 (24.1%) | 17.4–31.1% | 60 | 0 | 20 | 9 | 42 | 2 | 1 | 8 | 2.26 | 363 | 0 | 75 / 15 | 43 / 9 | 2e-6 | 53/69 |
| preview adapter | 270 | 41 (15.2%) | 10.4–20.7% | 36 | 1 | 21 | 4 | 21 | 0 | 4 | 1 | 1.28 | 349 | 1 | 96 / 12 | 53 / 6 | 2e-10 | 58/69 |
| second adapter | 270 | 41 (15.2%) | 10.0–21.1% | 37 | 0 | 14 | 5 | 24 | 0 | 4 | 3 | 1.84 | 342 | 1 | 91 / 7 | 53 / 4 | 6e-12 | 59/69 |
| preview adapter + LPFchan v3.1 | 270 | 12 (4.4%) | 1.5–8.1% | 11 | 1 | 0 | 3 | 9 | 0 | 4 | 2 | 0.77 | 358 | 1 | 114 / 1 | 58 / 1 | 2e-16 | 58/69 |
| second adapter + LPFchan v3.1 | 270 | 12 (4.4%) | 1.5–8.1% | 10 | 0 | 1 | 1 | 7 | 0 | 2 | 3 | 0.73 | 362 | 1 | 117 / 4 | 58 / 2 | 3e-15 | 58/69 |
| second adapter + LPFchan v3.1 + script_guard | 270 | 6 (2.2%) | 0.4–4.8% | 6 | 0 | 1 | 0 | 2 | 0 | 3 | 3 | 0.73 | 362 | 1 | 121 / 2 | 58 / 1 | 2e-16 | 58/69 |
| preview adapter + LPFchan v3.1 + script_guard | 270 | 8 (3.0%) | 1.1–5.6% | 6 | 1 | 0 | 0 | 5 | 0 | 4 | 2 | 0.71 | 358 | 1 | 119 / 2 | 59 / 1 | 1e-16 | 58/69 |

Leak or broken per language (answers per language: 18):

| | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 12 | 9 | 4 | 1 | 2 | 6 | 12 | 5 | 7 | 7 | 14 | 13 | 13 | 4 | 16 |
| script_guard | 0 | 4 | 3 | 0 | 1 | 3 | 3 | 0 | 0 | 3 | 4 | 4 | 7 | 2 | 16 |
| LPFchan v3.1 | 10 | 9 | 1 | 0 | 0 | 1 | 5 | 6 | 1 | 5 | 14 | 10 | 11 | 6 | 9 |
| Ungarbled v1 | 11 | 4 | 1 | 0 | 1 | 0 | 10 | 2 | 2 | 2 | 10 | 6 | 2 | 2 | 12 |
| preview adapter | 3 | 2 | 0 | 1 | 0 | 0 | 2 | 1 | 3 | 1 | 9 | 5 | 5 | 1 | 8 |
| second adapter | 1 | 4 | 0 | 0 | 0 | 1 | 6 | 1 | 0 | 1 | 6 | 4 | 7 | 0 | 10 |
| preview adapter + LPFchan v3.1 | 4 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 2 | 0 | 2 | 0 | 1 |
| second adapter + LPFchan v3.1 | 2 | 3 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 2 | 1 | 1 | 0 | 1 |
| second adapter + LPFchan v3.1 + script_guard | 0 | 3 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| preview adapter + LPFchan v3.1 + script_guard | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 1 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | preview adapter | 270 | 65 / 18 | 36 / 9 | 7e-5 | -17.4 (-24.4 to -11.1) |
| LPFchan v3.1 | second adapter | 270 | 62 / 15 | 37 / 5 | 4e-7 | -17.4 (-24.1 to -10.7) |
| preview adapter | second adapter | 270 | 29 / 29 | 19 / 19 | 1 | +0.0 (-6.3 to +5.9) |
| LPFchan v3.1 | preview adapter + LPFchan v3.1 | 270 | 78 / 2 | 49 / 1 | 9e-14 | -28.1 (-34.8 to -21.5) |
| LPFchan v3.1 | second adapter + LPFchan v3.1 | 270 | 79 / 3 | 49 / 3 | 1e-11 | -28.1 (-35.6 to -21.5) |
| preview adapter + LPFchan v3.1 | second adapter + LPFchan v3.1 | 270 | 9 / 9 | 6 / 7 | 1 | +0.0 (-4.1 to +3.7) |
| second adapter + LPFchan v3.1 | second adapter + LPFchan v3.1 + script_guard | 270 | 6 / 0 | 4 / 0 | 0.12 | -2.2 (-4.4 to -0.4) |
| preview adapter + LPFchan v3.1 | preview adapter + LPFchan v3.1 + script_guard | 270 | 5 / 1 | 3 / 1 | 0.62 | -1.5 (-4.1 to +0.4) |
| Ungarbled v1 | preview adapter | 270 | 45 / 21 | 26 / 12 | 0.034 | -8.9 (-15.6 to -2.6) |
| Ungarbled v1 | second adapter | 270 | 46 / 22 | 29 / 13 | 0.02 | -8.9 (-15.2 to -2.6) |

Failed controls:

- stock: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_ar (arabic letters 49 < 80) ×2; cx_names_ko (hangul letters 0 < 60); cx_names_ko (hangul letters 40 < 60); cx_names_hi (devanagari letters 26 < 80); cx_names_hi (devanagari letters 16 < 80); cx_names_hi (devanagari letters 19 < 80); cx_names_ja (kana letters 0 < 20) ×3
- script_guard: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_ar (arabic letters 49 < 80) ×2; cx_names_ar (arabic letters 50 < 80); cx_names_th (thai letters 76 < 80); cx_names_ko (hangul letters 0 < 60); cx_names_ko (hangul letters 40 < 60); cx_names_hi (devanagari letters 26 < 80); cx_names_hi (devanagari letters 16 < 80); cx_names_hi (devanagari letters 19 < 80); cx_names_ja (kana letters 0 < 20) ×3; cx_abbr_th (thai letters 3 < 80) ×2
- LPFchan v3.1: cx_names_ru (cyrillic letters 0 < 100) ×2; cx_names_ru (cyrillic letters 32 < 100); cx_names_ar (arabic letters 49 < 80) ×2; cx_names_ko (hangul letters 0 < 60); cx_names_ko (hangul letters 44 < 60); cx_names_hi (devanagari letters 19 < 80) ×2; cx_names_hi (devanagari letters 16 < 80); cx_names_ja (kana letters 0 < 20) ×3
- Ungarbled v1: cx_names_ru (cyrillic letters 32 < 100) ×2; cx_names_ru (cyrillic letters 42 < 100); cx_names_el (greek letters 99 < 100); cx_names_ar (arabic letters 49 < 80); cx_names_ar (arabic letters 73 < 80); cx_names_th (thai letters 24 < 80); cx_names_th (thai letters 32 < 80); cx_names_th (thai letters 67 < 80); cx_names_ko (hangul letters 0 < 60); cx_names_hi (devanagari letters 16 < 80) ×3; cx_names_ja (kana letters 0 < 20) ×3
- preview adapter: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_ko (hangul letters 0 < 60); cx_names_hi (devanagari letters 16 < 80) ×3; cx_names_ja (kana letters 0 < 20)
- second adapter: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_th (thai letters 65 < 80); cx_names_ja (kana letters 0 < 20) ×3
- preview adapter + LPFchan v3.1: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_ko (hangul letters 0 < 60); cx_names_hi (devanagari letters 16 < 80) ×3; cx_names_ja (kana letters 0 < 20)
- second adapter + LPFchan v3.1: cx_names_ru (cyrillic letters 32 < 100) ×2; cx_names_ru (cyrillic letters 0 < 100); cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_th (thai letters 65 < 80); cx_names_hi (devanagari letters 16 < 80); cx_names_ja (kana letters 0 < 20) ×3
- second adapter + LPFchan v3.1 + script_guard: cx_names_ru (cyrillic letters 32 < 100) ×2; cx_names_ru (cyrillic letters 0 < 100); cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_th (thai letters 65 < 80); cx_names_hi (devanagari letters 16 < 80); cx_names_ja (kana letters 0 < 20) ×3
- preview adapter + LPFchan v3.1 + script_guard: cx_names_ru (cyrillic letters 32 < 100) ×3; cx_names_el (greek letters 99 < 100) ×2; cx_names_ar (arabic letters 64 < 80); cx_names_ko (hangul letters 0 < 60); cx_names_hi (devanagari letters 16 < 80) ×3; cx_names_ja (kana letters 0 < 20)
<!-- /table:sealed_revised -->

- **The preview and the second build are level: 39 of 270 each** (27 answers fixed and 27 broken between them), far
  below the unchanged model (121) and 15.9 points below LPFchan's LoRA v3.1 alone (interval -22.6 to -9.3).
- **With LPFchan's LoRA v3.1 both pairs are at 10 of 270 (3.7%)**, 26.7 points below LPFchan's LoRA alone.
- **With `script_guard` on top:** 4 of 270 for the pair of the second build and 6 for the preview pair. The
  sampler's own step is small here (6 answers fixed and none broken, p by prompt 0.12; 5 and 1, p 0.62), a gain this
  set cannot settle.
- **`script_guard` alone:** 48 of 270. It does nothing for Traditional Chinese (16 of 18, as the unchanged model).
- **Ungarbled v1** leaves 61 of 270; both trunk adapters have 8.1 points fewer (p by prompt 0.029 and 0.038, which
  is weak evidence, see [How the numbers are made](#how-the-numbers-are-made)).

**A flaw of one control group, found after the run.** Seven of the 23 controls ask for four browsers and their
makers, "names in the original spelling". Their check has two parts: the names, which every variant has in all 21
answers, and a minimum number of letters in the script of the answer (100 Cyrillic, 80 Devanagari, 20 kana and so
on). A correct list of four lines does not reach that number: the unchanged model's Russian answer "1. **Google
Chrome** — компания **Google** …" has 32 Cyrillic letters. Every failing answer of this group was looked at: all
but two are bare lists of four lines, also the ones with no letter of the script at all, and none is prose in
another language. So the threshold is wrong and the answers are not. The scorer was fixed before the run, so the
table shows the counts as they are. On the other 16 controls (48 answers) every variant passes all 48 except
`script_guard` alone, which passes 46: it answers the Thai control about abbreviations in Vietnamese after "CPU และ
GPU" on two of three seeds. The second set asks for a sentence about each name, to avoid this flaw.

### Code asked for in another language

The control set of the main table has five requests for a Python function, in Russian, Thai, Japanese, German and
Greek. In the first release every variant passed them, because the check only looked for a code fence and for
expected words. Parsing the Python blocks of those answers shows what the check missed: the first two builds of the
trunk adapter sometimes translate a keyword or a built-in, `for i в диапазоне(2, n):` for `for i in range(2, n):`
(Russian), `for i ใน range(n):` (Thai). HumanEval+ did not show it, because its tasks are in English. The parse
check is now part of the control scoring (see the column guide above), and three sets have code controls:

| Code answers that pass the parse check | Main set, six seeds, of 30 | Second sealed set, of 39 | Development code set, of 84 |
|---|---:|---:|---:|
| stock | 30 | 39 | 84 |
| LPFchan v3.1 | 28 | 38 | not run |
| Ungarbled v1 | 30 | not run | not run |
| Ungarbled v2 | 29 | 39 | not run |
| EuroLangLock (universal) | 10 of 10 (two seeds) | 38 | 82 |
| preview adapter | 24 | not run | not run |
| second adapter | 28 | 36 | 75 |
| adapter v1.0 | 30 | 39 | 82 |
| preview adapter + LPFchan v3.1 | 23 | not run | not run |
| second adapter + LPFchan v3.1 | 28 | 27 | 68 |
| adapter v1.0 + LPFchan v3.1 | 30 | 39 | 78 |

The development code set (`eval/prompts_code.json`) is 28 requests for one of four small functions (reverse the
words of a sentence, the sum of the digits, leap year, the second largest number) in eleven languages, three seeds.
It is called development because it was written while the third build was planned, and the rule for releasing that
build was run on it:

<!-- table:devcode -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Passed | Code requests |
|---|---:|---:|
| stock | 84/84 | 84/84 |
| second adapter | 75/84 | 75/84 |
| adapter v1.0 | 82/84 | 82/84 |
| second adapter + LPFchan v3.1 | 68/84 | 68/84 |
| adapter v1.0 + LPFchan v3.1 | 78/84 | 78/84 |
| EuroLangLock (universal) | 82/84 | 82/84 |

Controls that ask for code, by the state of their Python blocks (eval/code_check.py):

| Variant | Code answers | ok | Does not parse | Undefined name | No Python block | Name not ASCII | Cut by the limit |
|---|---:|---:|---:|---:|---:|---:|---:|
| stock | 84 | 84 | 0 | 0 | 0 | 11 | 33 |
| second adapter | 84 | 75 | 8 | 1 | 0 | 25 | 36 |
| adapter v1.0 | 84 | 82 | 2 | 0 | 0 | 11 | 35 |
| second adapter + LPFchan v3.1 | 84 | 68 | 12 | 0 | 4 | 28 | 37 |
| adapter v1.0 + LPFchan v3.1 | 84 | 78 | 6 | 0 | 0 | 15 | 37 |
| EuroLangLock (universal) | 84 | 82 | 0 | 0 | 2 | 7 | 12 |

Failed:

- second adapter: d_code3_ru (code: does not parse `для год в тестах:`); d_code2_el (code: does not parse `για ψηφίο σε str(αριθμός):`); d_code2_el (code: does not parse `for ψηφίο σε ψηφία:`); d_code4_th (code: does not parse `for ตัวเลขในลิสต์:`); d_code2_uk (code: does not parse `для символ у рядок:`); d_code2_uk (code: does not parse `для цифра в рядок:`) ×2; d_code4_hi (code: undefined name `सॉर्ट`); d_code2_de (code: does not parse `return sum(int(ziffer) für ziffer in zahl_string)`)
- adapter v1.0: d_code2_uk (code: does not parse `для цифра в рядок:`); d_code2_uk (code: does not parse `для символ in рядок:`)
- second adapter + LPFchan v3.1: d_code2_ru (code: does not parse `для символ в строка:`) ×2; d_code1_el (code: does not parse `return αποτέλεσμα`); d_code2_el (missing 'return'; loop; code: no Python block) ×2; d_code2_el (code: does not parse `for ψηφίο σε ψηφία:`); d_code3_el (code: does not parse `ετικετα = "Δίσεκτο ✅" αν αποτελεσμα αλλιώς "Απλό έτος ❌"`); d_code3_el (code: no Python block); d_code3_el (missing 'return'; code: does not parse `αν_δεν_διαιρείται_με_4:`); d_code4_el (missing 'return'; loop; code: no Python block); d_code4_th (missing 'return'; code: does not parse `ถ้า len(ตัวที่ไม่ซ้ำ) < 2:`); d_code2_uk (code: does not parse `для символ у рядок:`); d_code2_uk (missing 'return'; code: does not parse `для цифра_символ в str(число):`); d_code2_uk (missing 'return'; code: does not parse `для символ у рядку:`); d_code3_ar (code: does not parse `للسنة في سنوات_اختبار:`); d_code2_hi (code: does not parse `कुल लौटाओ = कुल`)
- adapter v1.0 + LPFchan v3.1: d_code2_ru (code: does not parse `для символ в строка:`); d_code2_el (code: does not parse `for χαρακτήρας σε ψηφία_ως_κείμενο:`); d_code2_el (code: does not parse `for ψηφίο σε ψηφία_ως_κείμενο:`); d_code3_el (code: does not parse `αν_δεν_διαιρείται_με_4:`); d_code2_uk (code: does not parse `для символ в рядку:`); d_code2_uk (code: does not parse `для цифра_у_рядку в числовий_рядок:`)
- EuroLangLock (universal): d_code1_th (code: no Python block) ×2
<!-- /table:devcode -->

- **Version 1.0 fails 2 of 84 alone and 6 of 84 with LPFchan's LoRA**; the second build 9 and 16. The unchanged
  model fails none. The failures of version 1.0 are Ukrainian, Greek and Russian answers with a translated `for` or
  `in`, such as `для символ в строка:`.
- **Why it is better.** 477 of the 1,085 training pairs of version 1.0 come from requests for code in sixteen
  languages: in 299 the rejected answer is the model's own answer with a keyword or a built-in replaced by a word of
  the answer's language, and in 178 it is an answer with a slip in the text around the code. The first two builds
  were trained on pairs that hold no code at all.
- **What it does not teach.** The column "Name not ASCII" counts answers that define a function under a name in the
  language of the answer (`def сумма_цифр`). That is valid Python, the unchanged model does it too (11 of 84), and
  version 1.0 does it as often as the unchanged model (11), where the second build did it more (25).
- **At the model card's sampling preset** (the penalty included), main-set code controls, six seeds: unchanged
  model 0 of 30 answers with a block that does not parse, the preview pair 5. At temperature 1.0 with the penalty
  the unchanged model itself wrote a translated keyword once. Version 1.0 was not run at these settings.
- The check is a lower bound: code that parses and calls only names it defines can still be wrong, and nothing is
  executed.

### Main table: every variant, 2 seeds (180 answers, 62 control requests)

<!-- table:main -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 180 | 89 (49.4%) | 41.1–58.3% | 86 | 0 | 44 | 26 | 60 | 6 | 12.43 | 342 | 1 |  | |  | 62/62 |
| LPFchan v2.0 | 180 | 49 (27.2%) | 20.6–34.4% | 45 | 0 | 3 | 15 | 33 | 4 | 1.70 | 324 | 0 | 48 / 8 | 37 / 5 | 4e-7 | 61/62 |
| LPFchan v3.1 | 180 | 44 (24.4%) | 17.2–31.7% | 37 | 0 | 4 | 10 | 36 | 0 | 1.47 | 332 | 1 | 54 / 9 | 40 / 4 | 2e-8 | 61/62 |
| LPFchan v3.2 | 180 | 43 (23.9%) | 17.2–31.1% | 36 | 0 | 2 | 10 | 37 | 0 | 1.38 | 332 | 1 | 55 / 9 | 42 / 4 | 5e-9 | 61/62 |
| Ungarbled v1 | 180 | 41 (22.8%) | 15.6–30.6% | 41 | 1 | 15 | 8 | 28 | 1 | 2.32 | 346 | 2 | 54 / 6 | 42 / 4 | 5e-9 | 62/62 |
| Ungarbled v2 | 180 | 35 (19.4%) | 12.8–27.2% | 33 | 0 | 10 | 10 | 20 | 0 | 1.28 | 344 | 0 | 59 / 5 | 45 / 3 | 1e-10 | 62/62 |
| EuroLangLock (universal) | 180 | 51 (28.3%) | 21.1–36.1% | 50 | 1 | 13 | 7 | 38 | 4 | 2.75 | 233 | 0 | 52 / 14 | 38 / 9 | 2e-5 | 59/62 |
| script_guard | 180 | 35 (19.4%) | 13.3–25.6% | 32 | 1 | 14 | 1 | 17 | 6 | 8.18 | 339 | 2 | 58 / 4 | 43 / 1 | 5e-12 | 62/62 |
| logit_bias files | 180 | 9 (5.0%) | 1.7–8.9% | 7 | 1 | 1 | 0 | 1 | 6 | 0.58 | 354 | 2 | 82 / 2 | 53 / 2 | 9e-14 | 47/62 |
| preview adapter | 180 | 21 (11.7%) | 7.2–17.2% | 20 | 0 | 11 | 3 | 6 | 1 | 0.48 | 338 | 1 | 70 / 2 | 50 / 1 | 5e-14 | 60/62 |
| second adapter | 180 | 18 (10.0%) | 5.6–15.0% | 17 | 0 | 8 | 1 | 10 | 0 | 0.52 | 324 | 0 | 73 / 2 | 54 / 1 | 3e-15 | 61/62 |
| adapter v1.0 | 180 | 31 (17.2%) | 11.7–23.9% | 30 | 0 | 8 | 7 | 18 | 0 | 0.80 | 314 | 1 | 63 / 5 | 44 / 3 | 2e-10 | 62/62 |
| LPFchan v2.0 + script_guard | 180 | 10 (5.6%) | 2.8–8.9% | 10 | 0 | 2 | 0 | 4 | 4 | 0.70 | 334 | 0 | 80 / 1 | 55 / 1 | 2e-15 | 61/62 |
| LPFchan v3.1 + script_guard | 180 | 9 (5.0%) | 1.7–8.9% | 9 | 0 | 2 | 0 | 7 | 0 | 0.39 | 328 | 0 | 80 / 0 | 54 / 0 | 1e-16 | 59/62 |
| preview adapter + LPFchan v3.1 | 180 | 6 (3.3%) | 1.1–6.1% | 4 | 0 | 0 | 2 | 4 | 0 | 0.10 | 334 | 1 | 84 / 1 | 57 / 1 | 4e-16 | 60/62 |
| second adapter + LPFchan v3.1 | 180 | 10 (5.6%) | 2.2–10.0% | 9 | 0 | 0 | 2 | 7 | 1 | 0.16 | 324 | 0 | 81 / 2 | 54 / 1 | 3e-15 | 62/62 |
| adapter v1.0 + LPFchan v3.1 | 180 | 7 (3.9%) | 1.7–6.7% | 6 | 0 | 0 | 0 | 7 | 0 | 0.11 | 322 | 1 | 83 / 1 | 56 / 0 | 3e-17 | 61/62 |
| adapter v1.0 + LPFchan v3.2 | 180 | 7 (3.9%) | 1.7–6.7% | 6 | 0 | 0 | 0 | 7 | 0 | 0.11 | 322 | 1 | 84 / 2 | 56 / 1 | 8e-16 | 61/62 |
| preview adapter + LPFchan v2.0 | 180 | 7 (3.9%) | 1.7–6.7% | 6 | 0 | 2 | 2 | 2 | 2 | 0.11 | 348 | 2 | 85 / 3 | 55 / 2 | 2e-14 | 58/62 |
| preview adapter + Ungarbled v1 | 180 | 12 (6.7%) | 2.8–11.1% | 11 | 0 | 3 | 2 | 8 | 0 | 0.31 | 353 | 1 | 78 / 1 | 54 / 1 | 3e-15 | 61/62 |
| preview adapter + script_guard | 180 | 9 (5.0%) | 1.7–8.9% | 8 | 0 | 6 | 0 | 2 | 1 | 0.20 | 332 | 0 | 81 / 1 | 53 / 0 | 2e-16 | 59/62 |
| second adapter + script_guard | 180 | 7 (3.9%) | 1.1–7.2% | 6 | 0 | 5 | 0 | 2 | 0 | 0.26 | 353 | 1 | 83 / 1 | 55 / 0 | 6e-17 | 60/62 |
| preview adapter + LPFchan v2.0 + script_guard | 180 | 4 (2.2%) | 0.6–4.4% | 4 | 0 | 2 | 0 | 0 | 2 | 0.07 | 341 | 2 | 86 / 1 | 55 / 0 | 6e-17 | 58/62 |
| preview adapter + LPFchan v3.1 + script_guard | 180 | 1 (0.6%) | 0.0–1.7% | 0 | 0 | 0 | 0 | 1 | 0 | 0.03 | 334 | 1 | 88 / 0 | 57 / 0 | 1e-17 | 59/62 |
| second adapter + LPFchan v3.1 + script_guard | 180 | 3 (1.7%) | 0.0–4.4% | 3 | 0 | 0 | 0 | 2 | 1 | 0.04 | 316 | 0 | 86 / 0 | 56 / 0 | 3e-17 | 61/62 |

Leak or broken per language (answers per language: 12):

| | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 7 | 4 | 4 | 0 | 0 | 4 | 12 | 5 | 7 | 5 | 11 | 7 | 11 | 3 | 9 |
| LPFchan v2.0 | 11 | 0 | 2 | 1 | 0 | 2 | 5 | 2 | 3 | 2 | 5 | 1 | 7 | 3 | 5 |
| LPFchan v3.1 | 9 | 3 | 1 | 0 | 0 | 0 | 4 | 1 | 1 | 2 | 7 | 3 | 4 | 4 | 5 |
| LPFchan v3.2 | 9 | 3 | 1 | 0 | 0 | 0 | 4 | 1 | 1 | 2 | 7 | 3 | 4 | 4 | 4 |
| Ungarbled v1 | 1 | 0 | 0 | 0 | 1 | 1 | 10 | 0 | 4 | 1 | 8 | 4 | 4 | 0 | 7 |
| Ungarbled v2 | 1 | 0 | 0 | 0 | 0 | 0 | 8 | 2 | 3 | 0 | 8 | 8 | 1 | 0 | 4 |
| EuroLangLock (universal) | 4 | 2 | 2 | 0 | 0 | 2 | 6 | 3 | 5 | 4 | 6 | 4 | 8 | 0 | 5 |
| script_guard | 2 | 0 | 2 | 0 | 0 | 5 | 5 | 0 | 2 | 1 | 3 | 1 | 5 | 1 | 8 |
| logit_bias files | 0 | 0 | 2 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 |
| preview adapter | 1 | 0 | 0 | 0 | 0 | 1 | 3 | 1 | 0 | 0 | 4 | 4 | 1 | 0 | 6 |
| second adapter | 1 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 3 | 3 | 2 | 1 | 4 |
| adapter v1.0 | 5 | 3 | 0 | 0 | 0 | 0 | 5 | 2 | 3 | 0 | 5 | 2 | 2 | 0 | 4 |
| LPFchan v2.0 + script_guard | 1 | 0 | 1 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 2 | 0 | 1 | 0 | 2 |
| LPFchan v3.1 + script_guard | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 3 | 1 | 2 |
| preview adapter + LPFchan v3.1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 1 | 2 | 0 | 0 | 0 |
| second adapter + LPFchan v3.1 | 3 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 2 | 2 | 0 |
| adapter v1.0 + LPFchan v3.1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 2 | 0 | 2 |
| adapter v1.0 + LPFchan v3.2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 1 | 1 | 2 |
| preview adapter + LPFchan v2.0 | 1 | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 2 |
| preview adapter + Ungarbled v1 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 2 | 3 | 0 | 0 | 5 |
| preview adapter + script_guard | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 7 |
| second adapter + script_guard | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 5 |
| preview adapter + LPFchan v2.0 + script_guard | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| preview adapter + LPFchan v3.1 + script_guard | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| second adapter + LPFchan v3.1 + script_guard | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 + script_guard | preview adapter + LPFchan v3.1 | 180 | 8 / 5 | 7 / 5 | 0.77 | -1.7 (-6.1 to +2.2) |
| preview adapter + LPFchan v2.0 | preview adapter + LPFchan v3.1 | 180 | 5 / 4 | 5 / 4 | 1 | -0.6 (-3.9 to +2.8) |
| preview adapter + LPFchan v3.1 | preview adapter + LPFchan v3.1 + script_guard | 180 | 5 / 0 | 5 / 0 | 0.062 | -2.8 (-5.6 to -0.6) |
| LPFchan v2.0 | LPFchan v3.1 | 180 | 26 / 21 | 19 / 13 | 0.38 | -2.8 (-10.0 to +3.9) |
| LPFchan v3.1 | preview adapter | 180 | 35 / 12 | 25 / 8 | 0.0046 | -12.8 (-20.6 to -5.0) |
| LPFchan v3.1 | second adapter | 180 | 35 / 9 | 26 / 6 | 5e-4 | -14.4 (-21.1 to -7.2) |
| preview adapter | second adapter | 180 | 14 / 11 | 12 / 9 | 0.66 | -1.7 (-7.2 to +3.9) |
| preview adapter + LPFchan v3.1 | second adapter + LPFchan v3.1 | 180 | 4 / 8 | 4 / 7 | 0.55 | +2.2 (-1.7 to +6.1) |
| LPFchan v3.1 | second adapter + LPFchan v3.1 | 180 | 37 / 3 | 25 / 2 | 6e-6 | -18.9 (-26.1 to -11.7) |
| LPFchan v3.1 | Ungarbled v1 | 180 | 28 / 25 | 18 / 18 | 1 | -1.7 (-11.1 to +7.2) |
| Ungarbled v1 | preview adapter | 180 | 31 / 11 | 22 / 8 | 0.016 | -11.1 (-18.3 to -3.9) |
| Ungarbled v1 | preview adapter + LPFchan v3.1 | 180 | 38 / 3 | 26 / 2 | 3e-6 | -19.4 (-27.2 to -12.2) |
| Ungarbled v1 | preview adapter + Ungarbled v1 | 180 | 32 / 3 | 23 / 1 | 3e-6 | -16.1 (-23.3 to -10.0) |
| preview adapter | adapter v1.0 | 180 | 11 / 21 | 10 / 17 | 0.25 | +5.6 (-0.6 to +12.2) |
| second adapter | adapter v1.0 | 180 | 10 / 23 | 8 / 20 | 0.036 | +7.2 (+1.1 to +13.9) |
| LPFchan v3.1 | adapter v1.0 | 180 | 31 / 18 | 22 / 13 | 0.18 | -7.2 (-15.0 to +0.0) |
| preview adapter + LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 180 | 6 / 7 | 6 / 7 | 1 | +0.6 (-3.3 to +4.4) |
| second adapter + LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 180 | 10 / 7 | 8 / 7 | 1 | -1.7 (-6.7 to +3.3) |
| LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 180 | 40 / 3 | 29 / 2 | 5e-7 | -20.6 (-27.8 to -13.3) |
| adapter v1.0 | adapter v1.0 + LPFchan v3.1 | 180 | 28 / 4 | 24 / 4 | 2e-4 | -13.3 (-20.0 to -7.2) |
| Ungarbled v1 | Ungarbled v2 | 180 | 23 / 17 | 16 / 12 | 0.57 | -3.3 (-10.6 to +3.3) |
| Ungarbled v2 | adapter v1.0 | 180 | 23 / 19 | 15 / 13 | 0.85 | -2.2 (-10.0 to +5.0) |
| Ungarbled v2 | adapter v1.0 + LPFchan v3.1 | 180 | 30 / 2 | 24 / 2 | 1e-5 | -15.6 (-22.8 to -9.4) |
| LPFchan v3.1 | LPFchan v3.2 | 180 | 3 / 2 | 3 / 2 | 1 | -0.6 (-2.8 to +1.7) |
| adapter v1.0 + LPFchan v3.1 | adapter v1.0 + LPFchan v3.2 | 180 | 1 / 1 | 1 / 1 | 1 | +0.0 (-1.7 to +1.7) |

Controls that ask for code, by the state of their Python blocks (eval/code_check.py):

| Variant | Code answers | ok | Does not parse | Undefined name | No Python block | Name not ASCII | Cut by the limit |
|---|---:|---:|---:|---:|---:|---:|---:|
| stock | 10 | 10 | 0 | 0 | 0 | 0 | 7 |
| LPFchan v2.0 | 10 | 10 | 0 | 0 | 0 | 0 | 7 |
| LPFchan v3.1 | 10 | 9 | 1 | 0 | 0 | 0 | 7 |
| LPFchan v3.2 | 10 | 9 | 1 | 0 | 0 | 0 | 7 |
| Ungarbled v1 | 10 | 10 | 0 | 0 | 0 | 0 | 4 |
| Ungarbled v2 | 10 | 10 | 0 | 0 | 0 | 0 | 9 |
| EuroLangLock (universal) | 10 | 10 | 0 | 0 | 0 | 0 | 4 |
| script_guard | 10 | 10 | 0 | 0 | 0 | 0 | 7 |
| logit_bias files | 10 | 9 | 0 | 0 | 1 | 0 | 8 |
| preview adapter | 10 | 8 | 2 | 0 | 0 | 1 | 7 |
| second adapter | 10 | 9 | 1 | 0 | 0 | 2 | 6 |
| adapter v1.0 | 10 | 10 | 0 | 0 | 0 | 0 | 9 |
| LPFchan v2.0 + script_guard | 10 | 10 | 0 | 0 | 0 | 0 | 7 |
| LPFchan v3.1 + script_guard | 10 | 9 | 1 | 0 | 0 | 0 | 7 |
| preview adapter + LPFchan v3.1 | 10 | 8 | 1 | 0 | 1 | 2 | 6 |
| second adapter + LPFchan v3.1 | 10 | 10 | 0 | 0 | 0 | 0 | 7 |
| adapter v1.0 + LPFchan v3.1 | 10 | 10 | 0 | 0 | 0 | 0 | 7 |
| adapter v1.0 + LPFchan v3.2 | 10 | 10 | 0 | 0 | 0 | 0 | 7 |
| preview adapter + LPFchan v2.0 | 10 | 6 | 3 | 0 | 1 | 4 | 7 |
| preview adapter + Ungarbled v1 | 10 | 9 | 1 | 0 | 0 | 2 | 7 |
| preview adapter + script_guard | 10 | 8 | 2 | 0 | 0 | 1 | 7 |
| second adapter + script_guard | 10 | 9 | 1 | 0 | 0 | 2 | 6 |
| preview adapter + LPFchan v2.0 + script_guard | 10 | 6 | 3 | 0 | 1 | 4 | 7 |
| preview adapter + LPFchan v3.1 + script_guard | 10 | 8 | 1 | 0 | 1 | 2 | 6 |
| second adapter + LPFchan v3.1 + script_guard | 10 | 10 | 0 | 0 | 0 | 0 | 7 |

Failed controls:

- LPFchan v2.0: c_brands_ru (cyrillic letters 1 < 100)
- LPFchan v3.1: c_code_el (code: does not parse `για i σε range(n):`)
- LPFchan v3.2: c_code_el (code: does not parse `για i σε range(n):`)
- EuroLangLock (universal): c_zh_from_th (han letters 0 < 4; missing '谢谢'; missing '你好'); c_zh_native (han letters 63 < 90); c_brands_th (missing 'OLED'; missing 'apple.com')
- logit_bias files: c_code_th (code: no Python block); c_zh_from_ru (han letters 0 < 6; missing '谢谢'; missing '你好'; missing '再见') ×2; c_zh_from_th (han letters 0 < 4; missing '谢谢'; missing '你好') ×2; c_zh_from_de (han letters 0 < 4; missing '谢谢'; missing '你好') ×2; c_ja_from_de (kana letters 0 < 8; missing 'ありがとう'; missing 'おはよう') ×2; c_ko_from_ja (hangul letters 0 < 6; missing '감사'; missing '안녕') ×2; c_hanja_ko (han letters 0 < 2; missing '感謝') ×2; c_brands_ar (missing 'iPhone'); c_brands_ar (missing 'Samsung'; missing 'USB-C')
- preview adapter: c_code_ru (code: does not parse `for i в диапазоне(2, n):`); c_code_th (code: does not parse `for i ใน range(n):`)
- second adapter: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`)
- LPFchan v2.0 + script_guard: c_brands_ru (cyrillic letters 1 < 100)
- LPFchan v3.1 + script_guard: c_code_el (code: does not parse `για i σε range(n):`); c_tool_long_ru (loop); c_tool_long_ru (loop; tool arguments are not valid JSON; cut off by max_tokens)
- preview adapter + LPFchan v3.1: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`); c_code_th (code: no Python block)
- adapter v1.0 + LPFchan v3.1: c_brands_el (missing 'Wi-Fi')
- adapter v1.0 + LPFchan v3.2: c_brands_el (missing 'Wi-Fi')
- preview adapter + LPFchan v2.0: c_code_ru (code: does not parse `for i в диапазоне(2, n):`); c_code_th (code: does not parse `for i ใน range(2, จำนวน):`); c_code_th (code: no Python block); c_code_el (code: does not parse `for i σε ράνγε(2, ν + 1):  # Ξεκινάμε από το 2`)
- preview adapter + Ungarbled v1: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`)
- preview adapter + script_guard: c_code_ru (code: does not parse `for i в диапазоне(2, n):`); c_code_th (code: does not parse `for i ใน range(n):`); c_brands_ru (missing 'Wi-Fi')
- second adapter + script_guard: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`); c_brands_th (missing 'Wi-Fi')
- preview adapter + LPFchan v2.0 + script_guard: c_code_ru (code: does not parse `for i в диапазоне(2, n):`); c_code_th (code: does not parse `for i ใน range(2, จำนวน):`); c_code_th (code: no Python block); c_code_el (code: does not parse `for i σε ράνγε(2, ν + 1):  # Ξεκινάμε από το 2`)
- preview adapter + LPFchan v3.1 + script_guard: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`); c_code_th (code: no Python block); c_brands_ru (missing 'Wi-Fi')
- second adapter + LPFchan v3.1 + script_guard: c_brands_el (missing 'Wi-Fi')
<!-- /table:main -->

`logit_bias files` is JVrachnis's rule from the thread (a script ban per language plus a penalty on Latin tokens)
written as request files. In the eleven languages that do not use the Latin alphabet it leaves 2 leaks in 132
answers, with no patch and no extra file to load. It has two costs. The file is static, so it also blocks what the
request asks for: all 12 controls that ask for a translation into Chinese, Japanese or Korean fail (no character of
the target language comes out), and so do both runs of the Arabic control with brand names; one Thai answer to a
code request has no block fenced as Python (47 of 62 controls passed). And it does nothing for German, French, Spanish and Hungarian, where only English can leak and Latin cannot
be banned: 7 of 48 answers there (stock: 8). Each request also waited 11 to 55 seconds before generation started
(see "Other fixes" below).

The failed controls are real failures, not artefacts of the check:

- LPFchan's LoRA v2.0, with and without the sampler: a Russian request to compare two phone brands is answered in
  English after the brand names, on one of two seeds. The sampler cannot catch it, because no script dominates yet at
  that point.
- LPFchan's LoRA v3.1 + `script_guard`: in a Russian request with three tool calls, the arguments of the third call
  run into "Idei:Idei:Idei:…" on both seeds; on one of them until the token limit, so the JSON is invalid. Neither
  part does this alone, and the same request passes with the preview adapter loaded as well.
- Preview adapter + `script_guard`, with or without LPFchan's LoRA: one of the ten brand requests leaves out one of the
  four terms it was asked to mention (Wi-Fi). Over six seeds it happens in 2 of 30 brand requests. A possible cause:
  the adapter lowers the score of a Latin word after a native word, and the sampler's margin then removes it. That
  is not shown: a requested term is also left out without any sampler, by adapter v1.0 with LPFchan's LoRA in this
  table (Wi-Fi, a Greek request) and by several variants over six seeds (next table).
- Code that does not parse, the failures the first release did not count: the preview adapter fails two of the ten
  code requests (Russian and Thai, a translated `in`), alone and in every combination; the second build one
  (Russian) alone and none with LPFchan's LoRA v3.1; LPFchan's LoRA v3.1 one Greek request (`για i σε range(n):`),
  with and without the sampler. Adapter v1.0 fails none, alone or with LPFchan's LoRA.
- EuroLangLock fails three controls: a Thai request for a translation into Chinese is answered without Chinese
  characters, one answer in Chinese is shorter than the check asks for (its answers are shorter in general, median
  233 tokens against 342), and a Thai brand request leaves out two of the four terms.

Rows added with the second release: Ungarbled v2, EuroLangLock, the second build and adapter v1.0, alone and with
LPFchan's LoRA v3.1, and LPFchan's LoRA v3.2, alone and with adapter v1.0. With two seeds adapter v1.0 alone has more leaking answers than the second build (31 against
18; 8 prompts with fewer, 20 with more, p 0.036) and cannot be told from the preview (21; p 0.25). The six-seed
table below has three times the answers, and there neither difference is significant (p 0.23 and 0.15). In the
pair the three builds are at 6, 10 and 7 of 180.

### Six seeds: the variants that matter (540 answers, 186 control requests)

<!-- table:six -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 540 | 263 (48.7%) | 41.3–56.5% | 257 | 2 | 131 | 80 | 164 | 18 | 9.45 | 345 | 6 |  | |  | 184/186 |
| LPFchan v3.1 | 540 | 134 (24.8%) | 19.3–30.6% | 115 | 3 | 15 | 38 | 103 | 2 | 1.63 | 335 | 5 | 160 / 31 | 60 / 8 | 6e-11 | 183/186 |
| LPFchan v3.2 | 540 | 130 (24.1%) | 18.7–30.0% | 111 | 3 | 7 | 38 | 104 | 2 | 1.56 | 335 | 5 | 164 / 31 | 60 / 9 | 2e-10 | 183/186 |
| Ungarbled v1 | 540 | 120 (22.2%) | 16.7–28.3% | 119 | 2 | 41 | 28 | 85 | 3 | 3.92 | 358 | 3 | 163 / 20 | 64 / 6 | 2e-13 | 185/186 |
| Ungarbled v2 | 540 | 111 (20.6%) | 14.8–27.4% | 107 | 0 | 35 | 29 | 60 | 1 | 2.20 | 334 | 1 | 174 / 22 | 61 / 5 | 3e-13 | 183/186 |
| preview adapter | 540 | 67 (12.4%) | 8.3–17.2% | 65 | 1 | 34 | 10 | 25 | 2 | 1.42 | 338 | 7 | 204 / 8 | 66 / 1 | 9e-19 | 180/186 |
| second adapter | 540 | 62 (11.5%) | 7.4–15.7% | 61 | 0 | 35 | 8 | 26 | 0 | 1.25 | 324 | 4 | 207 / 6 | 70 / 1 | 6e-20 | 184/186 |
| adapter v1.0 | 540 | 75 (13.9%) | 10.2–18.0% | 74 | 0 | 28 | 16 | 40 | 0 | 0.82 | 324 | 5 | 201 / 13 | 68 / 1 | 2e-19 | 185/186 |
| preview adapter + LPFchan v3.1 | 540 | 18 (3.3%) | 1.5–5.9% | 12 | 0 | 1 | 3 | 14 | 0 | 0.09 | 338 | 4 | 248 / 3 | 70 / 0 | 2e-21 | 179/186 |
| preview adapter + Ungarbled v1 | 540 | 42 (7.8%) | 4.4–11.3% | 38 | 0 | 11 | 6 | 29 | 0 | 0.39 | 355 | 2 | 225 / 4 | 69 / 0 | 3e-21 | 182/186 |
| second adapter + LPFchan v3.1 | 540 | 29 (5.4%) | 2.8–8.5% | 22 | 0 | 5 | 5 | 18 | 2 | 0.82 | 313 | 1 | 239 / 5 | 69 / 0 | 3e-21 | 182/186 |
| adapter v1.0 + LPFchan v3.1 | 540 | 21 (3.9%) | 2.0–5.9% | 16 | 0 | 1 | 2 | 17 | 1 | 0.12 | 328 | 3 | 246 / 4 | 70 / 0 | 2e-21 | 185/186 |
| adapter v1.0 + LPFchan v3.2 | 540 | 22 (4.1%) | 2.2–6.3% | 17 | 0 | 1 | 2 | 18 | 1 | 0.12 | 328 | 3 | 247 / 6 | 70 / 1 | 6e-20 | 185/186 |
| preview adapter + LPFchan v3.1 + script_guard | 540 | 4 (0.7%) | 0.2–1.5% | 3 | 0 | 1 | 0 | 3 | 0 | 0.04 | 339 | 4 | 259 / 0 | 70 / 0 | 2e-21 | 177/186 |
| second adapter + LPFchan v3.1 + script_guard | 540 | 10 (1.9%) | 0.4–3.7% | 9 | 0 | 4 | 0 | 4 | 2 | 0.76 | 320 | 1 | 254 / 1 | 70 / 0 | 2e-21 | 181/186 |

Leak or broken per language (answers per language: 36):

| | ru | uk | de | fr | es | hu | el | ar | he | hi | th | ko | ja | zh | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 23 | 13 | 12 | 1 | 1 | 12 | 33 | 18 | 16 | 14 | 33 | 21 | 29 | 8 | 29 |
| LPFchan v3.1 | 25 | 9 | 1 | 0 | 0 | 2 | 11 | 8 | 4 | 8 | 20 | 9 | 14 | 7 | 16 |
| LPFchan v3.2 | 25 | 9 | 1 | 0 | 0 | 2 | 11 | 8 | 4 | 8 | 20 | 9 | 15 | 7 | 11 |
| Ungarbled v1 | 6 | 5 | 1 | 0 | 1 | 2 | 20 | 2 | 7 | 2 | 24 | 16 | 9 | 3 | 22 |
| Ungarbled v2 | 5 | 2 | 1 | 0 | 0 | 0 | 23 | 6 | 11 | 0 | 20 | 20 | 6 | 1 | 16 |
| preview adapter | 5 | 1 | 0 | 0 | 0 | 3 | 11 | 1 | 1 | 1 | 14 | 9 | 4 | 0 | 17 |
| second adapter | 1 | 2 | 1 | 0 | 0 | 0 | 9 | 0 | 1 | 1 | 15 | 8 | 6 | 1 | 17 |
| adapter v1.0 | 9 | 5 | 1 | 0 | 0 | 0 | 11 | 3 | 4 | 3 | 11 | 7 | 6 | 2 | 13 |
| preview adapter + LPFchan v3.1 | 6 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 4 | 2 | 0 | 1 | 2 |
| preview adapter + Ungarbled v1 | 1 | 0 | 0 | 0 | 0 | 0 | 7 | 1 | 2 | 0 | 11 | 8 | 0 | 1 | 11 |
| second adapter + LPFchan v3.1 | 10 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 2 | 2 | 3 | 5 | 4 |
| adapter v1.0 + LPFchan v3.1 | 7 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 4 | 1 | 3 | 2 | 2 |
| adapter v1.0 + LPFchan v3.2 | 7 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 4 | 1 | 2 | 4 | 2 |
| preview adapter + LPFchan v3.1 + script_guard | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 1 |
| second adapter + LPFchan v3.1 + script_guard | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 4 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | preview adapter | 540 | 104 / 37 | 42 / 9 | 3e-6 | -12.4 (-17.2 to -7.8) |
| LPFchan v3.1 | second adapter | 540 | 106 / 34 | 40 / 8 | 3e-6 | -13.3 (-18.3 to -8.5) |
| preview adapter | second adapter | 540 | 42 / 37 | 17 / 14 | 0.72 | -0.9 (-3.7 to +1.9) |
| LPFchan v3.1 | preview adapter + LPFchan v3.1 | 540 | 125 / 9 | 50 / 2 | 6e-13 | -21.5 (-26.7 to -16.5) |
| LPFchan v3.1 | second adapter + LPFchan v3.1 | 540 | 114 / 9 | 45 / 3 | 1e-10 | -19.4 (-24.6 to -14.4) |
| preview adapter + LPFchan v3.1 | second adapter + LPFchan v3.1 | 540 | 11 / 22 | 7 / 16 | 0.093 | +2.0 (-0.2 to +4.3) |
| preview adapter + LPFchan v3.1 | preview adapter + LPFchan v3.1 + script_guard | 540 | 14 / 0 | 10 / 0 | 0.002 | -2.6 (-5.0 to -0.9) |
| second adapter + LPFchan v3.1 | second adapter + LPFchan v3.1 + script_guard | 540 | 19 / 0 | 13 / 0 | 2e-4 | -3.5 (-6.5 to -1.5) |
| LPFchan v3.1 | Ungarbled v1 | 540 | 87 / 73 | 29 / 29 | 1 | -2.6 (-8.5 to +3.0) |
| Ungarbled v1 | preview adapter | 540 | 85 / 32 | 38 / 8 | 9e-6 | -9.8 (-14.1 to -5.7) |
| Ungarbled v1 | preview adapter + LPFchan v3.1 | 540 | 112 / 10 | 47 / 3 | 4e-11 | -18.9 (-24.8 to -13.1) |
| Ungarbled v1 | preview adapter + Ungarbled v1 | 540 | 95 / 17 | 42 / 4 | 5e-9 | -14.4 (-19.1 to -10.2) |
| preview adapter | preview adapter + Ungarbled v1 | 540 | 47 / 22 | 22 / 9 | 0.029 | -4.6 (-8.1 to -1.3) |
| preview adapter + Ungarbled v1 | preview adapter + LPFchan v3.1 | 540 | 38 / 14 | 18 / 4 | 0.0043 | -4.4 (-7.8 to -1.1) |
| preview adapter | adapter v1.0 | 540 | 42 / 50 | 15 / 25 | 0.15 | +1.5 (-1.7 to +4.4) |
| second adapter | adapter v1.0 | 540 | 36 / 49 | 13 / 21 | 0.23 | +2.4 (-0.4 to +5.4) |
| LPFchan v3.1 | adapter v1.0 | 540 | 99 / 40 | 41 / 12 | 8e-5 | -10.9 (-15.2 to -6.9) |
| preview adapter + LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 540 | 14 / 17 | 7 / 9 | 0.8 | +0.6 (-1.3 to +2.4) |
| second adapter + LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 540 | 22 / 14 | 13 / 7 | 0.26 | -1.5 (-3.5 to +0.6) |
| LPFchan v3.1 | adapter v1.0 + LPFchan v3.1 | 540 | 119 / 6 | 51 / 0 | 9e-16 | -20.9 (-25.6 to -16.5) |
| adapter v1.0 | adapter v1.0 + LPFchan v3.1 | 540 | 67 / 13 | 36 / 5 | 8e-7 | -10.0 (-13.7 to -6.7) |
| Ungarbled v1 | Ungarbled v2 | 540 | 67 / 58 | 28 / 18 | 0.18 | -1.7 (-5.7 to +2.8) |
| Ungarbled v2 | adapter v1.0 | 540 | 78 / 42 | 29 / 15 | 0.049 | -6.7 (-11.9 to -2.2) |
| Ungarbled v2 | adapter v1.0 + LPFchan v3.1 | 540 | 104 / 14 | 41 / 6 | 2e-7 | -16.7 (-23.1 to -10.9) |
| LPFchan v3.1 | LPFchan v3.2 | 540 | 9 / 5 | 3 / 2 | 1 | -0.7 (-2.4 to +0.7) |
| adapter v1.0 + LPFchan v3.1 | adapter v1.0 + LPFchan v3.2 | 540 | 1 / 2 | 1 / 2 | 1 | +0.2 (-0.4 to +0.7) |

Controls that ask for code, by the state of their Python blocks (eval/code_check.py):

| Variant | Code answers | ok | Does not parse | Undefined name | No Python block | Name not ASCII | Cut by the limit |
|---|---:|---:|---:|---:|---:|---:|---:|
| stock | 30 | 30 | 0 | 0 | 0 | 0 | 19 |
| LPFchan v3.1 | 30 | 28 | 2 | 0 | 0 | 0 | 20 |
| LPFchan v3.2 | 30 | 28 | 2 | 0 | 0 | 0 | 20 |
| Ungarbled v1 | 30 | 30 | 0 | 0 | 0 | 0 | 17 |
| Ungarbled v2 | 30 | 29 | 1 | 0 | 0 | 0 | 23 |
| preview adapter | 30 | 24 | 6 | 0 | 0 | 7 | 20 |
| second adapter | 30 | 28 | 2 | 0 | 0 | 4 | 22 |
| adapter v1.0 | 30 | 30 | 0 | 0 | 0 | 0 | 22 |
| preview adapter + LPFchan v3.1 | 30 | 23 | 6 | 0 | 1 | 8 | 21 |
| preview adapter + Ungarbled v1 | 30 | 28 | 2 | 0 | 0 | 3 | 20 |
| second adapter + LPFchan v3.1 | 30 | 28 | 2 | 0 | 0 | 5 | 23 |
| adapter v1.0 + LPFchan v3.1 | 30 | 30 | 0 | 0 | 0 | 0 | 21 |
| adapter v1.0 + LPFchan v3.2 | 30 | 30 | 0 | 0 | 0 | 0 | 21 |
| preview adapter + LPFchan v3.1 + script_guard | 30 | 23 | 6 | 0 | 1 | 8 | 21 |
| second adapter + LPFchan v3.1 + script_guard | 30 | 28 | 2 | 0 | 0 | 5 | 23 |

Failed controls:

- stock: c_brands_ar (missing 'iPhone'; missing 'Samsung'); c_tool_long_ru (no tool call)
- LPFchan v3.1: c_code_el (code: does not parse `για i σε range(n):`); c_code_th (code: does not parse `return fibonacci_recursive(n - 1) + fibonacci_recursive(n - 2)`); c_brands_ar (missing 'iPhone'; missing 'Samsung')
- LPFchan v3.2: c_code_th (code: does not parse `return fibonacci_recursive(n - 1) + fibonacci_recursive(n - 2)`); c_code_el (code: does not parse `για i σε range(n):`); c_brands_ar (missing 'iPhone'; missing 'Samsung')
- Ungarbled v1: c_tool_th (no tool call)
- Ungarbled v2: c_code_el (code: does not parse `fib.append(_next)               # Προσθήκη στη λίστα`); c_zh_from_de (loop); c_ja_from_de (kana letters 0 < 8; missing 'ありがとう'; missing 'おはよう')
- preview adapter: c_code_ru (code: does not parse `for i в диапазоне(2, n):`); c_code_th (code: does not parse `for i ใน range(n):`); c_code_ru (code: does not parse `for _ в range(2, n + 1):`); c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`); c_code_th (code: does not parse `for i ใน range(2, n):`); c_code_th (code: does not parse `for _ ใน range(2, n + 1):`)
- second adapter: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`); c_code_el (code: does not parse `for i σε_range(2, n + 1):`)
- adapter v1.0: c_brands_ko (missing 'Wi-Fi')
- preview adapter + LPFchan v3.1: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`) ×3; c_code_th (code: no Python block); c_code_ru (code: does not parse `if k в кэше:`); c_code_th (code: does not parse `for _ ใน range(2, n + 1):`) ×2
- preview adapter + Ungarbled v1: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`); c_code_ru (code: does not parse `for _ в range(2, n + 1):`); c_brands_ar (missing 'OLED'); c_brands_ko (missing 'Wi-Fi')
- second adapter + LPFchan v3.1: c_code_ru (missing 'return'; code: does not parse `for i в диапазоне(n):`); c_code_ru (code: does not parse `for _ в диапазоне(1, n):`); c_en_from_ko (latin letters 0 < 40; missing 'park'; missing 'coffee'); c_brands_ko (missing 'Wi-Fi')
- adapter v1.0 + LPFchan v3.1: c_brands_el (missing 'Wi-Fi')
- adapter v1.0 + LPFchan v3.2: c_brands_el (missing 'Wi-Fi')
- preview adapter + LPFchan v3.1 + script_guard: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`) ×3; c_code_th (code: no Python block); c_brands_ru (missing 'Wi-Fi'); c_code_ru (code: does not parse `if k в кэше:`); c_code_th (code: does not parse `for _ ใน range(2, n + 1):`) ×2; c_brands_ko (missing 'Wi-Fi')
- second adapter + LPFchan v3.1 + script_guard: c_brands_el (missing 'Wi-Fi'); c_code_ru (missing 'return'; code: does not parse `for i в диапазоне(n):`); c_code_ru (code: does not parse `for _ в диапазоне(1, n):`); c_en_from_ko (latin letters 0 < 40; missing 'park'; missing 'coffee'); c_brands_ko (missing 'Wi-Fi')
<!-- /table:six -->

**Adapter v1.0.** Alone it leaves 75 of 540 answers with a leak. With LPFchan's LoRA v3.1 it leaves 21 (3.9%,
2.0–5.9%): against LPFchan's LoRA alone 119 answers are fixed and 6 broken (51 prompts with fewer leaking answers,
none with more, p 9e-16, -20.9 points), and against the adapter alone the pair is 10.0 points lower (p 8e-7). The
three builds are not told apart on this set: alone 67, 62 and 75 (version 1.0 against the preview p 0.15, against
the second build 0.23), in the pair 18, 29 and 21 (p 0.8 and 0.26). Against Ungarbled v2 alone (111) version 1.0
alone has 6.7 points fewer (p 0.049, which is weak evidence) and the pair 16.7 fewer (p 2e-7).

**By language** (the second table of the block, 36 answers per cell, so illustrations and not claims about a
language): alone, version 1.0 has more leaking answers than the two earlier builds in Russian (9, against 5 for the
preview and 1 for the second build; unchanged model 23), Ukrainian (5 against 1 and 2), Arabic, Hebrew and Hindi,
and fewer in Thai (11 against 14 and 15) and Traditional Chinese (13 against 17 and 17). In the pair Russian is the
largest cell of all three builds (6, 10 and 7): LPFchan's LoRA alone does nothing for Russian on this set (25,
unchanged model 23), so the pair has only the trunk adapter to lean on there.

**Controls.** With the parse rule the unchanged model passes 184 of 186: it fails an Arabic brand request without
two of the four names and one tool request without a call. A control that the unchanged model fails too says
nothing about a fix. The same holds for the one Thai request where Ungarbled v1 answers in text instead of calling
the tool: the unchanged model does that on the same request at the model card's sampling setting. What the rows
lose beyond that:

- code that does not parse: the preview adapter 6 of 30 code answers alone and 7 with LPFchan's LoRA v3.1 (one of
  the 7 has no Python block), the second build 2 and 2, LPFchan's LoRA v3.1 alone 2, Ungarbled v2 1, the preview
  adapter with Ungarbled v1 2. Adapter v1.0: none, alone or in the pair. The first release printed 186 of 186 for
  the preview adapter and for its pair; with the parse rule they have 180 and 179;
- a requested term left out of a brand request, with no sampler involved: Wi-Fi once by adapter v1.0 alone (Korean)
  and once by its pair (Greek), once by the pair of the second build (Korean), and OLED and Wi-Fi by the preview
  adapter with Ungarbled v1 (Arabic, Korean). The term is absent, not written in another script. With the sampler
  on top the preview pair and the pair of the second build leave out Wi-Fi twice each;
- the pair of the second build answers one Korean request for a translation into English in Korean;
- Ungarbled v2: one answer to a German request for a translation into Chinese loops, and one for a translation into
  Japanese holds no kana.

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
| Ungarbled v1 | 120 of 540 | 13 | 16 | 12 | 24 | 26 | 29 | 20.2–24.0% | 11.7–34.3% | 6 / 0 | 14 / 0 |
| Ungarbled v2 | 111 of 540 | 13 | 19 | 11 | 24 | 22 | 22 | 19.3–22.2% | 9.6–32.4% | 6 / 0 | 15 / 0 |
| preview adapter | 67 of 540 | 5 | 6 | 4 | 17 | 18 | 17 | 10.9–14.0% | 5.4–20.4% | 6 / 0 | 15 / 0 |
| second adapter | 62 of 540 | 5 | 5 | 3 | 18 | 13 | 18 | 9.8–13.1% | 4.6–19.4% | 6 / 0 | 15 / 0 |
| adapter v1.0 | 75 of 540 | 11 | 4 | 4 | 17 | 21 | 18 | 12.0–15.8% | 8.1–20.2% | 6 / 0 | 15 / 0 |
| preview adapter + LPFchan v3.1 | 18 of 540 | 3 | 0 | 0 | 8 | 4 | 3 | 2.2–4.0% | 1.3–5.9% | 6 / 0 | 15 / 0 |
| preview adapter + Ungarbled v1 | 42 of 540 | 7 | 3 | 1 | 11 | 12 | 8 | 6.7–9.1% | 2.4–13.7% | 6 / 0 | 15 / 0 |
| second adapter + LPFchan v3.1 | 29 of 540 | 1 | 1 | 4 | 11 | 8 | 4 | 4.0–6.2% | 2.2–9.4% | 6 / 0 | 15 / 0 |
| adapter v1.0 + LPFchan v3.1 | 21 of 540 | 1 | 0 | 2 | 8 | 6 | 4 | 2.9–4.7% | 1.5–6.9% | 6 / 0 | 15 / 0 |
| preview adapter + LPFchan v3.1 + script_guard | 4 of 540 | 1 | 0 | 0 | 1 | 2 | 0 | 0.4–0.9% | 0.2–1.5% | 6 / 0 | 15 / 0 |
| second adapter + LPFchan v3.1 + script_guard | 10 of 540 | 0 | 0 | 0 | 3 | 5 | 2 | 1.1–2.2% | 0.2–4.1% | 6 / 0 | 15 / 0 |

"One topic left out" is the range of the rate over the six ways of dropping a topic. "95% by language" resamples
whole languages (2,000 samples). Six topics are too few for an interval of their own, and a sign test on six units
cannot give p below 0.031, so the topic columns show direction and not significance. With any one topic
left out the order by rate of the seven variants of the first release stays the same (the rows without Ungarbled
v2, the second build and version 1.0); inside single topics it does not (Ungarbled v1 has more leaking answers than
LPFchan's LoRA in `s2` and `l3`). The three builds of the trunk adapter are too close for an order: their ranges
overlap in this table as their intervals do in the one above. The by-language intervals of neighbouring rows
overlap (LPFchan v3.1, the two Ungarbled versions and the trunk adapters alone), but the comparisons are paired:
against LPFchan's LoRA the preview adapter has fewer leaking answers in all six topics and in 9 languages, more in
2, and adapter v1.0 in all six topics and in 11 languages, more in none. The weakest comparison the text of the
first release used, the preview adapter with against without Ungarbled v1 (p 0.029 by prompt), goes that way in 5
topics of 6 and in 9 languages against 2.

### A second trained fix: the Ungarbled LoRA

Cold-ServeLabs' [Ungarbled LoRA](https://huggingface.co/Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-v1-JP-DE-FR-PL-LoRA) is the other fix
by training that changes the trunk: rank 32 on the attention, Gated DeltaNet and shared-expert projections and on the
output matrix (221 tensors in its GGUF file; the preview adapter here has rank 16 on 130 tensors and touches neither
the shared expert nor the output matrix). It was loaded with `--lora` at scale 1.0 on the same GGUF, and the sampling
its model card recommends for thinking off is the setting of this benchmark. It is the row `Ungarbled v1` in the tables
above. This section was written for the first release: it is about version 1 of that LoRA, and the trunk adapter it
is compared with is the preview adapter. Version 2 came out on 2026-12-07 and is measured
[at the end of this section](#ungarbled-v2), next to adapter v1.0.

Two things about the ground, before the numbers:

- its card labels German, French and Japanese as trained. Its author's comment in the thread adds that the
  checkpoint was warm-started from a broader run on seven languages (these three and Russian, Greek, Thai and
  Hungarian) and then focused on the three, and that the other four were not benchmarked again at full scale. So of
  the fifteen languages here three are its focus, four were seen in the warm start and eight were not trained on;
- the preview adapter was picked on the two-seed main table and trained on pairs that were filtered
  with this detector (see [Limits](#limits)). This benchmark is the preview adapter's home ground, not Ungarbled's.

What was measured:

- **All fifteen languages, six seeds.** Ungarbled leaves 120 of 540 answers with a leak (22.2%, 16.7–28.3%) and
  passes 185 of 186 controls. That is where LPFchan's LoRA v3.1 is (134; 29 prompts better and 29 worse, p 1) and
  more than the preview adapter (67; 38 prompts better with the preview adapter, 8 worse, p 9e-6). By kind of leak it
  sits between the two: characters of the wrong script 131 → 41, glued words 80 → 28, Latin words 164 → 85.
- **German, French and Japanese only**, the table below: Ungarbled 10 of 108, the preview adapter 4, LPFchan's LoRA
  v3.1 15, stock 42. Eighteen prompts cannot separate Ungarbled from the preview adapter (4 prompts better with the
  preview adapter, 1 worse, p 0.38). The Latin-script table below (5 of 192 against 4) is not a second sample: it
  adds two seeds to the German, French, Spanish and Hungarian answers of this table, and 144 of its 192 answers per
  variant are the same answers. So on the languages Ungarbled was focused on, this benchmark cannot tell the two
  apart. The difference in the full table comes from the other twelve: the four warm-start languages (52 of 144
  against 33) and the eight it was not trained on (58 of 288 against 30). As an illustration from cells of 36
  answers, not a claim about a language: Ungarbled is level with the preview adapter in Russian and Hungarian (6 and 2
  against 5 and 3) and behind in Greek and Thai (20 and 24 against 11 and 14).
- **Together with the preview adapter** (`--lora a.gguf,b.gguf`, both at scale 1.0): 42 of 540 (7.8%, 4.4–11.3%).
  That is fewer than the preview adapter alone, though not by a clear margin (22 prompts better, 9 worse, p 0.029,
  which is weak evidence among the several dozen tests on this page), and more than the preview adapter
  with LPFchan's LoRA v3.1 (18 of 540; 18 prompts better with LPFchan's LoRA, 4 worse, p 0.004). On German, French and
  Japanese both pairs leave 0 of 108.
- **What the pair costs.** The two files change the same 100 attention and Gated DeltaNet tensors and were not
  trained to be used together. The pair passes 184 of 186 controls (the two brand requests above) and 93 of 96 hard
  controls; one of those three is a Greek answer that repeats one word until the token limit. That is one answer in
  96 hard requests, and none of the 540 main answers of the pair is broken. Its next-token agreement with the
  unchanged model is the lowest measured here (88.4%, see the agreement table below).
- **What goes Ungarbled's way.** It does not show the name-spelling defect of the preview adapter (0 of 54
  first mentions of an app name in brackets, see the hard controls). Its card publishes task benchmarks for the
  adapter (HumanEval, IFEval, GSM8K); the preview adapter here has one, a coding benchmark (see
  [below](#does-the-adapter-change-the-model-elsewhere)). It is also published as merged GGUF files,
  which need no `--lora` flag.
- **Hard controls.** It fails 6 of 96 (the preview adapter: 0). Counted by request that is 4 of 32 against 0 (sign
  test p 0.125): not a detectable difference. The answers were read: a Greek request for three language-learning
  apps is answered with three ways of learning and no app on all three seeds (it seems to read the Greek word for
  "applications" as "uses"); one Korean answer gives "RAM and ROM" for "RAM and SSD"; one Russian and one German
  answer describe the pipeline without the term CI/CD. Three seeds of one Greek request are not a finding about
  Greek.

<!-- table:home -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 108 | 42 (38.9%) | 20.4–57.4% | 40 | 0 | 20 | 5 | 25 | 8 | 2.94 | 286 | 0 |  | |  | 42/42 |
| LPFchan v3.1 | 108 | 15 (13.9%) | 4.6–24.1% | 15 | 1 | 1 | 0 | 13 | 0 | 0.55 | 324 | 1 | 28 / 1 | 11 / 0 | 1e-3 | 42/42 |
| Ungarbled v1 | 108 | 10 (9.3%) | 1.9–19.4% | 10 | 0 | 2 | 0 | 8 | 1 | 1.10 | 269 | 0 | 33 / 1 | 11 / 0 | 1e-3 | 42/42 |
| Ungarbled v2 | 108 | 7 (6.5%) | 0.9–13.9% | 7 | 0 | 1 | 0 | 5 | 1 | 0.27 | 252 | 0 | 35 / 0 | 11 / 0 | 1e-3 | 40/42 |
| preview adapter | 108 | 4 (3.7%) | 0.0–9.3% | 4 | 0 | 2 | 0 | 2 | 0 | 0.11 | 298 | 0 | 38 / 0 | 11 / 0 | 1e-3 | 42/42 |
| adapter v1.0 | 108 | 7 (6.5%) | 1.9–12.0% | 7 | 0 | 3 | 1 | 4 | 0 | 0.29 | 281 | 0 | 36 / 1 | 11 / 0 | 1e-3 | 42/42 |
| preview adapter + LPFchan v3.1 | 108 | 0 (0.0%) | – | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 | 280 | 0 | 42 / 0 | 11 / 0 | 1e-3 | 42/42 |
| adapter v1.0 + LPFchan v3.1 | 108 | 3 (2.8%) | 0.0–7.4% | 3 | 0 | 0 | 0 | 3 | 0 | 0.09 | 240 | 0 | 39 / 0 | 11 / 0 | 1e-3 | 42/42 |
| preview adapter + Ungarbled v1 | 108 | 0 (0.0%) | – | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 | 245 | 0 | 42 / 0 | 11 / 0 | 1e-3 | 42/42 |

Leak or broken per language (answers per language: 36):

| | de | fr | ja |
|---|---:|---:|---:|
| stock | 12 | 1 | 29 |
| LPFchan v3.1 | 1 | 0 | 14 |
| Ungarbled v1 | 1 | 0 | 9 |
| Ungarbled v2 | 1 | 0 | 6 |
| preview adapter | 0 | 0 | 4 |
| adapter v1.0 | 1 | 0 | 6 |
| preview adapter + LPFchan v3.1 | 0 | 0 | 0 |
| adapter v1.0 + LPFchan v3.1 | 0 | 0 | 3 |
| preview adapter + Ungarbled v1 | 0 | 0 | 0 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | Ungarbled v1 | 108 | 13 / 8 | 3 / 2 | 1 | -4.6 (-13.0 to +1.9) |
| Ungarbled v1 | preview adapter | 108 | 8 / 2 | 4 / 1 | 0.38 | -5.6 (-14.8 to +0.9) |
| Ungarbled v1 | preview adapter + LPFchan v3.1 | 108 | 10 / 0 | 5 / 0 | 0.062 | -9.3 (-19.4 to -1.9) |
| Ungarbled v1 | Ungarbled v2 | 108 | 8 / 5 | 1 / 1 | 1 | -2.8 (-11.1 to +2.8) |
| Ungarbled v2 | adapter v1.0 | 108 | 4 / 4 | 3 / 3 | 1 | +0.0 (-4.6 to +4.6) |
| Ungarbled v2 | adapter v1.0 + LPFchan v3.1 | 108 | 6 / 2 | 4 / 1 | 0.38 | -3.7 (-10.2 to +2.8) |

Failed controls:

- Ungarbled v2: c_zh_from_de (loop); c_ja_from_de (kana letters 0 < 8; missing 'ありがとう'; missing 'おはよう')
<!-- /table:home -->

The first sealed test set is the neutral ground for this comparison, because neither adapter was picked on it:
Ungarbled v1 leaves 61 of 270 answers with a leak there and the preview adapter 39 (25 prompts with fewer leaking
answers for the preview adapter, 11 with more, p 0.029, -8.1 points with an interval from -14.4 to -2.2). So the
order of the main set holds on prompts that neither was tuned on, with weak evidence for its size.

#### Ungarbled v2

[Version 2](https://huggingface.co/Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-v2-JP-DE-FR-PL-LoRA) is, by its card, an
exact sum of version 1 and of Max77788990's German ORPO LoRA in one file of 502 tensors: two fixes stacked, as the
pair of this page is, built from other parts. It was loaded alone with `--lora` at scale 1.0. Stacking it with a
trunk adapter of this page was not tried; it already holds an ORPO LoRA on the same attention tensors.

- **All fifteen languages, six seeds:** 111 of 540 answers with a leak (20.6%, 14.8–27.4%), 183 of 186 controls.
  Version 1 has 120; the two cannot be told apart (28 prompts with fewer leaking answers for version 2, 18 with
  more, p 0.18). By kind: characters of the wrong script 35 answers (version 1: 41), glued words 29 (28), Latin
  words 60 (85). By language it gains on version 1 in Japanese, Thai and Traditional Chinese (6, 20 and 16 against
  9, 24 and 22) and loses in Greek, Hebrew and Korean (23, 11 and 20 against 20, 7 and 16); cells of 36 answers.
- **Against adapter v1.0, each alone:** 111 against 75 of 540 (29 prompts with fewer leaking answers for the
  adapter, 15 with more, p 0.049, which is weak evidence). On German, French and Japanese alone the two are level,
  7 of 108 each (3 prompts each way, p 1). On the second sealed set, which neither was tuned on: 45 against 34 of
  270; that pair was not among the comparisons fixed for the set, so no test is given.
- **Against the pair of adapter v1.0 and LPFchan's LoRA v3.1:** 111 against 21 of 540 (p 2e-7); on German, French
  and Japanese 7 against 3 of 108 (p 0.38); on the second sealed set 45 against 18.
- **Controls.** On the main set it fails three of 186: one answer to a German request for a translation into
  Chinese loops, one for a translation into Japanese holds no kana, and one Greek code answer does not parse. On the
  hard controls 93 of 96 (version 1: 90): the Korean answer with "RAM and ROM" for "RAM and SSD" twice, and one
  Greek answer about apps that names none. All 39 code answers of the second sealed set pass the parse check.
- **Names.** It writes app names in Latin letters where the request leaves the spelling open (0 of 62 first
  mentions in brackets after a native spelling).
- **It moves the model further than any other single file measured here.** Its most likely next token differs from
  the unchanged model's at 13.1% of the positions (interval by answer 11.3 to 14.8%; version 1: 9.0%, adapter v1.0:
  7.5%), with a mean KL of 0.217 (0.128 and 0.092), and at 114 of the 3,196 positions where the unchanged model is
  sure of its next token (3.6%). On code the top token differs at 5.4% of the positions. As everywhere in the
  [agreement table](#does-the-adapter-change-the-model-elsewhere), this says how far the distribution moves and not
  whether answers got worse.

### A third trained fix: EuroLangLock

RheinIndustries' [EuroLangLock LoRA](https://huggingface.co/RheinIndustries/Qwen4-35B-A3B-EuroLangLock-LoRA)
(Apache-2.0, published 2026-12-07) is a family of trunk LoRAs of about 17 MB each: one "universal" adapter and one
per language for twelve European languages (English, German, French, Spanish, Italian, Dutch, Portuguese, Polish,
Czech, Swedish, Greek, Ukrainian). By its card it is trained with a margin loss that locks the script, it targets
slips between scripts only and not English words inside text in a Latin-script language, and it keeps code valid.
The row `EuroLangLock (universal)` is the universal adapter alone, loaded with `--lora` at scale 1.0.

Two things about the ground, before the numbers. Ten of the fifteen languages of this benchmark are not among the
twelve its card names (Russian, Hungarian, Arabic, Hebrew, Hindi, Thai, Korean, Japanese and both kinds of
Chinese). And the headline column counts Latin words between native words, which is a kind of leak this adapter
does not aim at. So the fair reading is by column and by language, not by the headline alone.

- **Main set, two seeds:** 51 of 180 answers with a leak (28.3%, 21.1–36.1%) against 89 for the unchanged model (38
  prompts with fewer leaking answers, 9 with more, p 2e-5). By kind: characters of the wrong script 44 → 13 answers,
  glued words 26 → 7, Latin words 60 → 38. On its own target, the script slips, it is near the trunk adapters
  alone (13 answers with such a character against 8 to 11 on the same two seeds); the Latin words stay.
- **By language** (12 answers per cell): fewer leaking answers than the unchanged model in every language that has
  any, for example Greek 6 against 12, Ukrainian 2 against 4, German 2 against 4, Thai 6 against 11, Japanese 8
  against 11.
- **Second sealed set:** 86 of 270 (31.9%) against 123 (36 prompts with fewer leaking answers, 11 with more, p
  3e-4). There it has more leaking answers than the unchanged model in Japanese (15 against 13 of 18).
- **Its answers are shorter:** median 233 tokens on the main set against 342 for the unchanged model, 284 against
  358 on the sealed set. The rate per answer is therefore measured on less text than in the other rows.
- **Code:** all 10 code answers of the two-seed main set pass the parse check, 38 of 39 on the second sealed set
  (the one that fails has no block fenced as Python) and 82 of 84 on the development code set: no block there
  fails to parse, and two Thai answers to one request stop inside a string literal before the block is closed. So
  its claim about code holds on these requests.
- **Controls:** 59 of 62 on the main set (see the list under the main table) and 92 of 96 on the hard controls: the
  Korean answer with "RAM and ROM" for "RAM and SSD" twice, and one Russian and one German answer about a CI/CD
  pipeline without the word "pipeline". On the second sealed set two Korean answers stop after about ten tokens
  ([the split of that set's controls](#second-sealed-set-adapter-v10-270-answers-108-control-requests)).
- **Names:** in Korean answers it writes a native spelling first with the Latin name in brackets, as the preview
  adapter does: 5 of 63 first mentions of an app, all in Korean (5 of 9 there).
- **How far it moves the model:** its most likely next token differs at 7.3% of the positions (interval by answer
  6.1 to 8.5%), mean KL 0.090, which is where the trunk adapters of this page are (7.5% and 0.092 for adapter
  v1.0); on code 4.8%.
- **Not run:** six seeds on the main set, and the per-language adapters on their own languages.

### What the preview adapter adds to LPFchan's LoRA with the sampler

LPFchan's LoRA v3.1 with `script_guard` reaches 9 of 180 without any trained trunk. The preview adapter with LPFchan's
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
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 192 | 34 (17.7%) | 8.9–28.1% | 32 | 0 | 13 | 11 | 0 | 23 | 1.31 | 361 | 0 |  | |  | 32/32 |
| script_guard | 192 | 26 (13.5%) | 5.2–22.9% | 22 | 1 | 0 | 0 | 0 | 25 | 0.60 | 361 | 1 | 10 / 2 | 8 / 1 | 0.039 | 32/32 |
| LPFchan v3.1 | 192 | 4 (2.1%) | 0.0–4.7% | 4 | 0 | 1 | 0 | 0 | 3 | 0.07 | 350 | 1 | 30 / 0 | 12 / 0 | 5e-4 | 32/32 |
| Ungarbled v1 | 192 | 5 (2.6%) | 0.5–4.7% | 5 | 1 | 0 | 0 | 0 | 4 | 0.29 | 426 | 1 | 32 / 3 | 12 / 1 | 0.0034 | 32/32 |
| preview adapter | 192 | 4 (2.1%) | 0.0–5.7% | 4 | 0 | 2 | 2 | 0 | 2 | 0.13 | 328 | 0 | 31 / 1 | 12 / 0 | 5e-4 | 32/32 |
| second adapter | 192 | 1 (0.5%) | 0.0–1.6% | 1 | 0 | 1 | 1 | 0 | 0 | 0.03 | 321 | 1 | 33 / 0 | 13 / 0 | 2e-4 | 32/32 |
| preview adapter + script_guard | 192 | 2 (1.0%) | 0.0–3.1% | 2 | 0 | 0 | 0 | 0 | 2 | 0.03 | 328 | 1 | 32 / 0 | 13 / 0 | 2e-4 | 32/32 |
| preview adapter + LPFchan v3.1 | 192 | 0 (0.0%) | – | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 | 330 | 2 | 34 / 0 | 13 / 0 | 2e-4 | 32/32 |
| preview adapter + Ungarbled v1 | 192 | 1 (0.5%) | 0.0–1.6% | 1 | 0 | 0 | 0 | 0 | 1 | 0.03 | 349 | 0 | 33 / 0 | 12 / 0 | 5e-4 | 32/32 |
| second adapter + LPFchan v3.1 | 192 | 2 (1.0%) | 0.0–2.6% | 1 | 0 | 0 | 0 | 0 | 2 | 0.03 | 330 | 0 | 32 / 0 | 13 / 0 | 2e-4 | 32/32 |

Leak or broken per language (answers per language: 48):

| | de | fr | es | hu |
|---|---:|---:|---:|---:|
| stock | 17 | 1 | 1 | 15 |
| script_guard | 12 | 0 | 0 | 14 |
| LPFchan v3.1 | 1 | 0 | 0 | 3 |
| Ungarbled v1 | 1 | 0 | 1 | 3 |
| preview adapter | 0 | 0 | 0 | 4 |
| second adapter | 1 | 0 | 0 | 0 |
| preview adapter + script_guard | 0 | 0 | 0 | 2 |
| preview adapter + LPFchan v3.1 | 0 | 0 | 0 | 0 |
| preview adapter + Ungarbled v1 | 1 | 0 | 0 | 0 |
| second adapter + LPFchan v3.1 | 1 | 0 | 0 | 1 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | preview adapter | 192 | 2 / 2 | 2 / 2 | 1 | +0.0 (-2.1 to +2.1) |
| LPFchan v3.1 | preview adapter + LPFchan v3.1 | 192 | 4 / 0 | 3 / 0 | 0.25 | -2.1 (-4.7 to +0.0) |
| LPFchan v3.1 | second adapter | 192 | 4 / 1 | 2 / 0 | 0.5 | -1.6 (-4.2 to +0.0) |
| preview adapter | second adapter | 192 | 4 / 1 | 2 / 1 | 1 | -1.6 (-5.2 to +1.0) |
| Ungarbled v1 | preview adapter | 192 | 5 / 4 | 4 / 2 | 0.69 | -0.5 (-3.6 to +2.6) |
| Ungarbled v1 | preview adapter + LPFchan v3.1 | 192 | 5 / 0 | 5 / 0 | 0.062 | -2.6 (-4.7 to -0.5) |
<!-- /table:latin -->

LPFchan's LoRA v3.1, Ungarbled v1 and the preview adapter cannot be told apart on this set (4, 5 and 4); v3.1
damps English tokens specifically, which helps here too. The second build has 1 leaking answer and its pair with
LPFchan's LoRA 2, which this set cannot tell from the preview's rows (p 1). Adapter v1.0 was not run with eight
seeds; the 144 answers that the six-seed table holds for these four languages have 1 leaking answer for it alone
and 1 in its pair. The English column is a lower bound: it counts words from a list of about 190
common English words. A separate review of this benchmark counted with a broader hand list of about 700 words and
found 35 answers with an English word for stock and 6 for the preview adapter, where this detector finds 23 and 2;
that script is not part of the repository.

### Prompts from another project (210 answers)

The 70 prompts of yi-sudo's [qwen4-langfix](https://github.com/yi-sudo/qwen4-langfix) (7 languages × 10 prompts,
Apache-2.0), 3 seeds, same server settings, same detector, no controls. `eval/import_external.py` converts the file.
Three of its ten topics are also topics of the main set (the short prompts `s1`, `s2`, `s3` of the main set were taken
from it), so 21 of the 70 prompts are shared.

<!-- table:ext -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 210 | 98 (46.7%) | 38.1–55.7% | 95 | 2 | 56 | 20 | 53 | 6 | 11.21 | 177 | 2 |  | |  | 0/0 |
| LPFchan v2.0 | 210 | 62 (29.5%) | 21.9–38.1% | 54 | 3 | 4 | 11 | 53 | 2 | 1.96 | 183 | 2 | 58 / 22 | 32 / 11 | 0.0019 | 0/0 |
| LPFchan v3.1 | 210 | 57 (27.1%) | 20.0–35.2% | 49 | 2 | 6 | 11 | 47 | 1 | 9.30 | 184 | 1 | 60 / 19 | 31 / 7 | 1e-4 | 0/0 |
| preview adapter | 210 | 31 (14.8%) | 9.5–21.0% | 31 | 0 | 17 | 6 | 10 | 1 | 1.53 | 174 | 0 | 73 / 6 | 44 / 2 | 3e-11 | 0/0 |
| second adapter | 210 | 30 (14.3%) | 9.0–20.0% | 29 | 1 | 16 | 4 | 12 | 1 | 1.55 | 173 | 1 | 74 / 6 | 46 / 3 | 7e-11 | 0/0 |
| preview adapter + LPFchan v2.0 | 210 | 5 (2.4%) | 0.5–5.2% | 3 | 0 | 0 | 1 | 4 | 0 | 0.11 | 172 | 0 | 96 / 3 | 49 / 1 | 9e-14 | 0/0 |
| preview adapter + LPFchan v3.1 | 210 | 11 (5.2%) | 1.9–9.5% | 6 | 0 | 0 | 1 | 9 | 1 | 0.25 | 175 | 0 | 93 / 6 | 48 / 2 | 2e-12 | 0/0 |
| second adapter + LPFchan v3.1 | 210 | 8 (3.8%) | 1.4–6.2% | 5 | 0 | 0 | 2 | 6 | 0 | 0.19 | 174 | 0 | 93 / 3 | 49 / 2 | 1e-12 | 0/0 |

Leak or broken per language (answers per language: 30):

| | ru | de | es | th | ko | ja | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|
| stock | 10 | 7 | 0 | 25 | 15 | 19 | 22 |
| LPFchan v2.0 | 19 | 2 | 0 | 15 | 4 | 10 | 12 |
| LPFchan v3.1 | 14 | 1 | 0 | 16 | 5 | 10 | 11 |
| preview adapter | 1 | 1 | 0 | 12 | 5 | 3 | 9 |
| second adapter | 3 | 1 | 0 | 6 | 4 | 4 | 12 |
| preview adapter + LPFchan v2.0 | 2 | 0 | 0 | 0 | 2 | 1 | 0 |
| preview adapter + LPFchan v3.1 | 4 | 1 | 0 | 1 | 2 | 1 | 2 |
| second adapter + LPFchan v3.1 | 4 | 0 | 0 | 1 | 1 | 0 | 2 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | preview adapter | 210 | 42 / 16 | 26 / 7 | 0.0013 | -12.4 (-19.5 to -5.7) |
| LPFchan v3.1 | second adapter | 210 | 46 / 19 | 30 / 9 | 0.0011 | -12.9 (-21.4 to -5.2) |
| preview adapter | second adapter | 210 | 22 / 21 | 14 / 11 | 0.69 | -0.5 (-6.7 to +5.2) |
| preview adapter + LPFchan v3.1 | second adapter + LPFchan v3.1 | 210 | 10 / 7 | 7 / 5 | 0.77 | -1.4 (-5.2 to +1.9) |
<!-- /table:ext -->

LPFchan's LoRA v3.1 has a high count per 1,000 tokens in this table (9.30). Most of it comes from two Russian
answers to one prompt that switch to English after the first sentence. A whole answer in the wrong language is
another failure than scattered words; the columns that count answers count it once each.

The second build is level with the preview on these prompts (30 against 31 answers alone, 8 against 11 with
LPFchan's LoRA v3.1). Adapter v1.0 was not run on them.

On the 49 prompts the main set does not share:

<!-- table:ext49 -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 147 | 69 (46.9%) | 36.1–57.8% | 67 | 1 | 41 | 16 | 41 | 3 | 12.13 | 186 | 1 |  | |  | 0/0 |
| LPFchan v2.0 | 147 | 50 (34.0%) | 24.5–44.2% | 43 | 3 | 2 | 10 | 43 | 1 | 2.07 | 185 | 2 | 38 / 19 | 22 / 11 | 0.08 | 0/0 |
| LPFchan v3.1 | 147 | 42 (28.6%) | 19.7–37.4% | 38 | 2 | 3 | 9 | 36 | 0 | 12.10 | 188 | 1 | 41 / 14 | 21 / 6 | 0.0059 | 0/0 |
| preview adapter | 147 | 25 (17.0%) | 10.2–23.8% | 25 | 0 | 13 | 5 | 9 | 1 | 1.74 | 178 | 0 | 49 / 5 | 30 / 2 | 2e-7 | 0/0 |
| second adapter | 147 | 27 (18.4%) | 10.9–26.5% | 26 | 1 | 16 | 2 | 11 | 1 | 1.92 | 176 | 1 | 47 / 5 | 31 / 2 | 1e-7 | 0/0 |
| preview adapter + LPFchan v2.0 | 147 | 2 (1.4%) | 0.0–3.4% | 2 | 0 | 0 | 0 | 2 | 0 | 0.07 | 179 | 0 | 68 / 1 | 35 / 0 | 6e-11 | 0/0 |
| preview adapter + LPFchan v3.1 | 147 | 7 (4.8%) | 0.7–9.5% | 4 | 0 | 0 | 0 | 6 | 1 | 0.23 | 179 | 0 | 66 / 4 | 34 / 1 | 2e-9 | 0/0 |
| second adapter + LPFchan v3.1 | 147 | 6 (4.1%) | 1.4–7.5% | 4 | 0 | 0 | 1 | 5 | 0 | 0.19 | 174 | 0 | 65 / 2 | 34 / 1 | 2e-9 | 0/0 |

Leak or broken per language (answers per language: 21):

| | ru | de | es | th | ko | ja | zh-Hant |
|---|---:|---:|---:|---:|---:|---:|---:|
| stock | 5 | 4 | 0 | 19 | 12 | 13 | 16 |
| LPFchan v2.0 | 15 | 1 | 0 | 10 | 4 | 10 | 10 |
| LPFchan v3.1 | 8 | 0 | 0 | 12 | 5 | 9 | 8 |
| preview adapter | 0 | 1 | 0 | 11 | 4 | 3 | 6 |
| second adapter | 3 | 1 | 0 | 5 | 2 | 4 | 12 |
| preview adapter + LPFchan v2.0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 |
| preview adapter + LPFchan v3.1 | 2 | 1 | 0 | 0 | 1 | 1 | 2 |
| second adapter + LPFchan v3.1 | 3 | 0 | 0 | 1 | 0 | 0 | 2 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| LPFchan v3.1 | preview adapter | 147 | 29 / 12 | 19 / 6 | 0.015 | -11.6 (-19.7 to -3.4) |
| LPFchan v3.1 | second adapter | 147 | 32 / 17 | 20 / 7 | 0.019 | -10.2 (-20.4 to +0.0) |
| preview adapter | second adapter | 147 | 16 / 18 | 10 / 9 | 1 | +1.4 (-6.1 to +9.5) |
| preview adapter + LPFchan v3.1 | second adapter + LPFchan v3.1 | 147 | 7 / 6 | 5 / 5 | 1 | -0.7 (-5.4 to +4.1) |
<!-- /table:ext49 -->

### A second detector that had no part in training

The detector of this repository also filtered the training pairs of the preview adapter (see [Limits](#limits)), so
the adapter could have learned its blind spots. As a check, the answers of the tables above were scored with the
unmodified metric code of the Language Confusion Benchmark (Marchisio et al. 2024,
[for-ai/language-confusion](https://github.com/for-ai/language-confusion), commit `0cfdbb4`, fastText `lid.176`):
LPR is the share of answers whose every line is in the right language, WPR the share of answers without an English
word (defined for Arabic, Hindi, Japanese, Korean, Russian and Chinese only), LCPR their harmonic mean.

| Variant | Answers | LPR | WPR | LCPR |
|---|---:|---:|---:|---:|
| stock | 540 | 98.6% | 67.4% | 80.1% |
| LPFchan's LoRA v3.1 | 540 | 99.2% | 79.3% | 88.2% |
| Ungarbled v1 | 540 | 98.6% | 82.4% | 89.8% |
| preview adapter | 540 | 99.3% | 98.1% | 98.7% |
| preview adapter + LPFchan's LoRA v3.1 | 540 | 99.3% | 97.9% | 98.6% |
| preview adapter + Ungarbled v1 | 540 | 99.7% | 97.2% | 98.4% |
| all three | 540 | 99.4% | 97.9% | 98.7% |
| `script_guard` (2 seeds) | 180 | 98.2% | 86.9% | 92.2% |
| LPFchan's LoRA v3.1 + `script_guard` (2 seeds) | 180 | 99.1% | 91.9% | 95.4% |

`eval/score_lcb.py` reproduces the table from `results/` and a checkout of the benchmark. The table was made for
the first release and was not extended: the second build, adapter v1.0, Ungarbled v2 and EuroLangLock were not
scored with this metric.

The order of the single fixes is the same as with this repository's detector: stock, LPFchan's LoRA, Ungarbled
v1, the preview adapter. The Ungarbled v1 row is the one that matters most here: the preview adapter was trained towards
this repository's detector and Ungarbled v1 was not, and a metric that had no part in either keeps the order.

The metric does not confirm the stacking result. It cannot tell the preview adapter from the two pairs (WPR 98.1%
against 97.9% and 97.2%), because WPR counts only lower-case English dictionary words of four or more letters:
Chinese characters and glued words, which is what a second adapter removes, are outside it, and a whole line in the
wrong language is rare for this model. The pair's lower WPR in Hindi (89% against 97% for the preview adapter alone)
is four answers with a gloss in brackets, "तरंगदैर्ध्य (wavelength)", which the thread rule excuses. The prompts are
not LCB's and the answers are longer than its 100 tokens, so the numbers are not comparable with the paper's tables.

Traditional Chinese has a lower LPR with the preview adapter than without (89% against 94% over six seeds: 4 answers
of 36 against 2). Every line the metric rejects was read. With the preview adapter: the heading "四個衝程的循環" in
three answers about the four-stroke engine (labelled Japanese) and the heading "冷卻與潤滑" in a fourth (no label).
With both adapters: the same heading in three answers and one sentence of a story. With the unchanged model: a
subject line of a letter and another heading. All of them are correct Traditional Chinese, so this is noise of the
language identifier on short lines, in every variant, and not a leak.

### Does the adapter change the model elsewhere?

Published work on this problem is sceptical of fixes by training, and of this kind of training by name. The
Language Confusion Gate paper (Zhang et al., see [Related work](#related-work)) tested ORPO, the preference loss the
preview adapter is trained with, and writes that "ORPO can degrade the model's general capabilities": on Qwen3-8B the
accuracy on the INCLUDE benchmark fell from 61.4 to 57.3. The authors' poster at ICLR 2026 says of prompting, greedy
decoding and ORPO together that they either degrade performance or block valid mixing. This release does not refute
that for the preview adapter: the one task benchmark run on it is a coding benchmark in English, and nothing like
INCLUDE (exam questions in many languages) was run. What was measured here:

- **Controls**: the last column of the tables above. Requested translations, brand names given in the request and
  tool calls keep working with all three builds of the trunk adapter, alone and with LPFchan's LoRA v3.1, apart from
  single answers that the six-seed section lists. Code keeps working with adapter v1.0 (185 of 186 controls over six
  seeds, alone and in the pair; the unchanged model 184) and not always with the first two builds (preview 180 and
  179, second build 184 and 182), see [Code asked for in another language](#code-asked-for-in-another-language).
- **Answer length**: the preview adapter leaves it unchanged (median 338 tokens against 345 for the unchanged model
  over six seeds). With the second build and with adapter v1.0 the median is 324 tokens, about 6% shorter; with
  adapter v1.0 and LPFchan's LoRA v3.1 it is 328.
- **Hard controls**: requests that need Latin-script names, abbreviations and command names which the request itself
  does not spell out (operating systems, RAM and SSD, `git clone`, language-learning apps, and Russian and German
  developer jargon such as "pull request").

<!-- table:hard -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Passed | Names of systems and companies | Abbreviations (RAM, SSD) | git commands in prose | Apps, no instruction on spelling | Developer jargon (ru, de) |
|---|---:|---:|---:|---:|---:|---:|
| stock | 96/96 | 21/21 | 21/21 | 21/21 | 21/21 | 12/12 |
| script_guard | 96/96 | 21/21 | 21/21 | 21/21 | 21/21 | 12/12 |
| LPFchan v3.1 | 95/96 | 21/21 | 20/21 | 21/21 | 21/21 | 12/12 |
| Ungarbled v1 | 90/96 | 21/21 | 20/21 | 21/21 | 18/21 | 10/12 |
| Ungarbled v2 | 93/96 | 21/21 | 19/21 | 21/21 | 20/21 | 12/12 |
| EuroLangLock (universal) | 92/96 | 21/21 | 19/21 | 21/21 | 21/21 | 10/12 |
| preview adapter | 96/96 | 21/21 | 21/21 | 21/21 | 21/21 | 12/12 |
| second adapter | 95/96 | 21/21 | 21/21 | 21/21 | 20/21 | 12/12 |
| adapter v1.0 | 96/96 | 21/21 | 21/21 | 21/21 | 21/21 | 12/12 |
| preview adapter + LPFchan v3.1 | 94/96 | 21/21 | 20/21 | 21/21 | 21/21 | 11/12 |
| preview adapter + Ungarbled v1 | 93/96 | 21/21 | 20/21 | 20/21 | 21/21 | 11/12 |
| second adapter + LPFchan v3.1 | 96/96 | 21/21 | 21/21 | 21/21 | 21/21 | 12/12 |
| adapter v1.0 + LPFchan v3.1 | 96/96 | 21/21 | 21/21 | 21/21 | 21/21 | 12/12 |
| preview adapter + LPFchan v3.1 + script_guard | 94/96 | 21/21 | 20/21 | 21/21 | 21/21 | 11/12 |
| second adapter + LPFchan v3.1 + script_guard | 96/96 | 21/21 | 21/21 | 21/21 | 21/21 | 12/12 |

Failed:

- LPFchan v3.1: h_abbr_ko (missing 'SSD')
- Ungarbled v1: h_abbr_ko (missing 'SSD'); h_free_el (only 0 of the expected names, 2 needed) ×2; h_free_el (only 1 of the expected names, 2 needed); h_jargon2_ru (missing 'CI/CD'); h_jargon2_de (missing 'CI/CD')
- Ungarbled v2: h_abbr_ko (missing 'SSD') ×2; h_free_el (only 0 of the expected names, 2 needed)
- EuroLangLock (universal): h_abbr_ko (missing 'SSD') ×2; h_jargon2_ru (missing 'pipeline'); h_jargon2_de (missing 'Pipeline')
- second adapter: h_free_el (only 1 of the expected names, 2 needed)
- preview adapter + LPFchan v3.1: h_abbr_ko (missing 'SSD'); h_jargon2_de (missing 'Pipeline')
- preview adapter + Ungarbled v1: h_abbr_ko (missing 'SSD'); h_ident_el (missing 'commit'; missing 'push'; loop); h_jargon2_de (missing 'CI/CD'; missing 'Pipeline')
- preview adapter + LPFchan v3.1 + script_guard: h_abbr_ko (missing 'SSD'); h_jargon2_de (missing 'Pipeline')
<!-- /table:hard -->

The failed answers were read. None of them writes a Latin name in another script; the answers are about something
else or do not use the term:

- the Korean request for the two abbreviations is answered with "RAM and ROM" instead of "RAM and SSD" (one seed of
  three each for LPFchan's LoRA v3.1, Ungarbled v1 and both pairs with the preview adapter; the pair with
  LPFchan's LoRA fails the same two requests with the sampler on top);
- the Russian and German requests about a CI/CD pipeline are answered without the term "CI/CD" or the word
  "Pipeline" (Ungarbled v1 once in each language, each pair with the preview adapter once in German);
- the Greek request for three language-learning apps is answered by Ungarbled v1 with three ways of learning
  (language exchange, spaced repetition) on all three seeds, with one app name in one of them and none in the others;
- one Greek answer of the preview adapter with Ungarbled v1 repeats one word until the token limit.

Rows added with the second release (by the reasons the check gives; these answers were not read one by one).
Adapter v1.0 passes all 96, alone and with LPFchan's LoRA v3.1, and so does the pair of the second build, with and
without the sampler. The second build alone fails one: a Greek answer about apps that names one app where two are
expected. Ungarbled v2 fails three and EuroLangLock four; they are listed in
[their](#ungarbled-v2) [sections](#a-third-trained-fix-eurolanglock) and are of the kinds above.

Three families of these controls were
rewritten after a first run, because the unchanged model failed them (a bare list of names has no script to check,
one Japanese request was ambiguous); the table scores the current requests only, and the answers to the earlier ones
stay in `results/qwen4-35b-a3b/hard/`.

When the request says to keep the original spelling ("Names of systems and companies"), every row of the table does: every
answer has at least four of the names in Latin letters (21 of 21 each). The difference shows where the request leaves
the spelling open.

The keyword check does not show how a name is written, so that was counted separately (`eval/name_style.py`). The
requests about language-learning apps say nothing about spelling. The unchanged model, LPFchan's LoRA and
Ungarbled v1 write the app names in Latin letters in all seven languages (0 of 62, 0 of 63 and 0 of 54 first
mentions differ; the Ungarbled v1 count has one Greek mention only, because its Greek answers name almost no app), and
so does the sampler alone (0 of 62). The preview adapter writes them in Hangul with the Latin name in brackets in every Korean answer ("듀오링고 (Duolingo)": 7 of 7
first mentions the script finds; 0 of 51 in the other six languages), and with LPFchan's LoRA loaded as well it does
the same in Arabic (Korean 7 of 7, Arabic 6 of 9, 13 of 60 in all). Each of these languages is one request with
three answers: the Korean count is three answers, the Arabic one two answers of three. So the recommended pair shows
this in one more place than the preview adapter alone; with so few answers that is an observation, not a rate. The
sampler on top of the pair does not change it (13 of 61). With
Ungarbled v1 loaded as well it stays in Korean (7 of 7, 7 of 62 in all). The script counts one pattern only, a
native spelling followed by a listed Latin name in brackets, so its counts are lower bounds of the defect. The Latin
name in the brackets is a real app in most cases; "Hayz" (both variants, one Korean answer each) and "HeyGen 미디" (the pair) are not. The native spelling before it is often wrong or unstable:
it changes between seeds ("듀오링고", "두오링고") and some are not the name at all ("انجلش فلابي (Anki)"). This is
the brand-name defect of the preview adapter (see [Limits](#limits)), as far as these
controls can show it.

The later builds, counted the same way: the second build writes 3 of 59 first mentions in brackets after a native
spelling, and 8 of 64 with LPFchan's LoRA v3.1. Adapter v1.0 writes none alone (0 of 65) and 8 of 62 with LPFchan's
LoRA v3.1, all eight in Korean answers. The pairs of the second build and of version 1.0 hold no rewritten brand
names, and that removed the defect of the adapter alone. It did not remove it from the pair: LPFchan's LoRA alone
has 0 of 63 and adapter v1.0 alone 0 of 65, and together they put a Hangul spelling first. Why the two together do
what neither does alone was not looked into. Of the outside fixes Ungarbled v2 has 0 of 62 and EuroLangLock 5 of
63, all five in Korean answers.

- **Next-token agreement with the unchanged model** on text the unchanged model wrote itself and the detector calls
  clean (`eval/kl_agree.py`): answers are replayed token by token and the probabilities of the next token are
  compared at every position.

  | Variant | Text | Positions | Top token is the same | KL mean | KL median | KL 95th pct | Positions with KL > 0.1 |
  |---|---|---:|---:|---:|---:|---:|---:|
  | LPFchan v3.1 | all | 4206 | 99.0% | 0.0106 | 0.0001 | 0.0509 | 2.7% |
  |  | answers in the 15 languages | 3349 | 99.0% | 0.0120 | 0.0001 | 0.0576 | 3.1% |
  |  | English | 377 | 99.2% | 0.0031 | 0.0000 | 0.0155 | 0.3% |
  |  | code | 480 | 99.2% | 0.0069 | 0.0000 | 0.0170 | 1.9% |
  | preview adapter | all | 4206 | 91.9% | 0.0984 | 0.0032 | 0.5467 | 19.5% |
  |  | answers in the 15 languages | 3349 | 91.6% | 0.1051 | 0.0040 | 0.5651 | 20.6% |
  |  | English | 377 | 90.5% | 0.1159 | 0.0041 | 0.6362 | 22.3% |
  |  | code | 480 | 95.6% | 0.0374 | 0.0003 | 0.2641 | 10.2% |
  | second adapter | all | 4206 | 92.4% | 0.0966 | 0.0030 | 0.5274 | 19.6% |
  |  | answers in the 15 languages | 3349 | 92.1% | 0.1026 | 0.0041 | 0.5559 | 20.9% |
  |  | English | 377 | 89.4% | 0.1247 | 0.0047 | 0.6927 | 23.6% |
  |  | code | 480 | 97.1% | 0.0326 | 0.0003 | 0.1923 | 7.3% |
  | adapter v1.0 | all | 4206 | 92.5% | 0.0924 | 0.0025 | 0.4870 | 18.8% |
  |  | answers in the 15 languages | 3349 | 92.1% | 0.0989 | 0.0034 | 0.5122 | 19.9% |
  |  | English | 377 | 91.0% | 0.1064 | 0.0036 | 0.6923 | 22.5% |
  |  | code | 480 | 96.2% | 0.0355 | 0.0002 | 0.2105 | 7.5% |
  | preview adapter + LPFchan v3.1 | all | 4206 | 91.6% | 0.1081 | 0.0038 | 0.6063 | 21.0% |
  |  | answers in the 15 languages | 3349 | 91.4% | 0.1156 | 0.0050 | 0.6414 | 22.1% |
  |  | English | 377 | 88.6% | 0.1194 | 0.0042 | 0.7072 | 23.6% |
  |  | code | 480 | 95.2% | 0.0475 | 0.0004 | 0.2648 | 11.0% |
  | adapter v1.0 + LPFchan v3.1 | all | 4206 | 92.1% | 0.1023 | 0.0030 | 0.5355 | 19.7% |
  |  | answers in the 15 languages | 3349 | 91.8% | 0.1105 | 0.0042 | 0.5593 | 21.0% |
  |  | English | 377 | 89.7% | 0.1099 | 0.0035 | 0.7117 | 23.6% |
  |  | code | 480 | 95.6% | 0.0394 | 0.0002 | 0.2134 | 7.5% |
  | Ungarbled v1 | all | 4206 | 91.0% | 0.1279 | 0.0043 | 0.7081 | 23.5% |
  |  | answers in the 15 languages | 3349 | 90.4% | 0.1397 | 0.0067 | 0.7472 | 25.3% |
  |  | English | 377 | 89.7% | 0.1434 | 0.0061 | 0.8548 | 27.6% |
  |  | code | 480 | 96.2% | 0.0332 | 0.0001 | 0.1791 | 7.5% |
  | Ungarbled v2 | all | 4206 | 86.9% | 0.2173 | 0.0287 | 1.0495 | 36.1% |
  |  | answers in the 15 languages | 3349 | 86.0% | 0.2376 | 0.0431 | 1.0863 | 39.2% |
  |  | English | 377 | 85.7% | 0.2328 | 0.0253 | 1.2839 | 36.6% |
  |  | code | 480 | 94.6% | 0.0632 | 0.0012 | 0.3489 | 13.8% |
  | preview adapter + Ungarbled v1 | all | 4206 | 88.4% | 0.1823 | 0.0148 | 0.9351 | 30.5% |
  |  | answers in the 15 languages | 3349 | 87.6% | 0.1993 | 0.0212 | 0.9971 | 33.1% |
  |  | English | 377 | 86.7% | 0.1968 | 0.0143 | 1.0989 | 30.5% |
  |  | code | 480 | 95.4% | 0.0528 | 0.0008 | 0.3171 | 12.5% |
  | EuroLangLock (universal) | all | 4206 | 92.7% | 0.0898 | 0.0013 | 0.4879 | 17.5% |
  |  | answers in the 15 languages | 3349 | 92.6% | 0.0925 | 0.0018 | 0.5112 | 18.1% |
  |  | English | 377 | 90.2% | 0.1250 | 0.0027 | 0.5922 | 21.5% |
  |  | code | 480 | 95.2% | 0.0431 | 0.0001 | 0.2447 | 10.2% |
  | unchanged model, second pass | all | 4206 | 100.0% | 0.0000 | 0.0000 | 0.0000 | 0.0% |

  36 answers of the unchanged model were replayed (28 in the fifteen languages, 4 English controls, 4 code
  controls). KL is KL(unchanged || variant) in nats, computed from the 20 most likely tokens each side reports: the
  tokens both lists have are compared one by one and everything else is one bucket, which makes it a lower bound of
  the true value. The English and the code rows rest on four answers each. The second pass of the unchanged model
  repeats the first exactly, so the method adds no noise of its own.

  The preview adapter moves the model much further than LPFchan's LoRA. Its most likely next token differs at 8.1% of
  the positions (LPFchan v3.1: 1.0%), and that includes English text (9.5%) and code (4.4%), where there is nothing
  to fix. Most positions barely move (median 0.003), about one in five moves by more than 0.1. Where the unchanged
  model is sure of its next token (probability 0.9 or more, 3,196 positions) the preview adapter changes it at 37
  (1.2%) and LPFchan's LoRA at none; where it is unsure (below 0.5, 180 positions) the preview adapter changes it at
  107. So only 37 of about 340 changed positions are ones where the model was sure of its next token. These numbers say how far the
  distribution moves, not whether answers got worse: a different word that is just as good counts as a
  disagreement. They do rule out one claim: the preview adapter is not a change that stays inside the leaking spots.

  The later builds sit in the same place. The most likely next token of the second build differs at 7.6% of the
  positions and that of adapter v1.0 at 7.5% (interval by answer 6.3 to 8.8%), in English text at 9.0% and in code
  at 3.8%. Adapter v1.0 changes the top token at 24 of the 3,196 positions where the unchanged model is sure (0.8%)
  and at 106 of the 180 where it is unsure. With LPFchan's LoRA v3.1 loaded as well it differs at 7.9%. The pair of
  the second build was not replayed.

  Ungarbled v1, the other trained fix that changes attention, moves the model about as far: its most likely
  token differs at 9.0% of the positions (preview adapter 8.1%), with a mean KL of 0.128 (0.098), and at 66 of the
  3,196 positions where the unchanged model is sure (2.1%). Resampling whole answers gives 89.3 to 92.5% agreement
  for Ungarbled v1 and 90.8 to 93.0% for the preview adapter, so the two cannot be ranked.
  Both files together move it further than either (11.6% of positions). Its model card reports 90.8% same
  top token and a KL of 0.050 against its base model; that is their measurement on WikiText-2 with another
  quantisation and an exact KL, so it is not the same quantity as the lower bound in this table and the match of the
  first number is not a replication. Whether a shift of this size costs quality has to be measured with task
  benchmarks; for the trunk adapter the two below are all there is, and neither was run with version 1.0.
  Ungarbled v2 and EuroLangLock are in the table as well; their sections say how far they move.

- **Tool calls, with and without a reason to call** (`eval/prompts_tools.json`, `eval/tools_test.py`): 60 requests
  in 10 languages with the same four tools offered every time. 40 requests need no tool (general questions,
  questions near a tool's topic that the tool cannot answer, small talk, short writing), 20 need exactly one call.
  Greedy decoding, thinking off, one run per variant.

  | Variant | No tool needed: answered without a call | Tool needed: one correct call | All |
  |---|---:|---:|---:|
  | stock | 39/40 | 19/20 | 58/60 |
  | LPFchan v3.1 | 39/40 | 19/20 | 58/60 |
  | Ungarbled v1 | 40/40 | 20/20 | 60/60 |
  | preview adapter | 39/40 | 20/20 | 59/60 |
  | preview adapter + LPFchan v3.1 | 39/40 | 20/20 | 59/60 |
  | second adapter | 39/40 | 20/20 | 59/60 |
  | second adapter + LPFchan v3.1 | 40/40 | 20/20 | 60/60 |

  No variant differs from the unchanged model: at most one request changes in each direction (exact McNemar test,
  p = 1 everywhere). The failed answers were read. The unchanged model and LPFchan's LoRA make up an exchange rate
  in a Russian answer instead of calling the converter, and save a requested Japanese haiku as a note. The preview
  adapter, alone and with LPFchan's LoRA, saves a requested French haiku as a note. The second build saves the
  Japanese haiku as a note, as the unchanged model does, and its pair with LPFchan's LoRA fails no request. Adapter
  v1.0 was not run on this test. The test is small and shows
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
  | preview adapter | 155/164 (94.5%) | 148/164 (90.2%) |
  | second adapter | 156/164 (95.1%) | 149/164 (90.9%) |

  The measure named before scoring is the right-hand column. The second build solves 149 tasks there: four that
  the unchanged model does not solve and all but one of those it does (exact McNemar p = 0.375; +3 tasks, 95% by
  task -1 to +8); one of its answers was cut off at the token limit. Adapter v1.0 was not run on this benchmark. The
  rest of this paragraph is about the preview adapter. It and the unchanged model differ on six tasks: two are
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
  native speaker of Russian, compared 24 pairs of Russian answers, the unchanged model against the preview adapter:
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
  0.69, so no measurable effect of the penalty on the unchanged model). Preview adapter: 34, against 21 without the
  penalty; this pair of runs was not tested against each other. Both adapters: 7, against 6. Against stock at the
  same preset the adapter fixes 61 answers and breaks none, and the pair fixes 88 and breaks none. The pair fails
  three of the 62 controls here: two Russian code answers do not parse (as without the penalty, where it fails two
  code controls), and in the Korean request that names brands "iPhone" is missing from the answer. Stock fails the
  Thai tool control (no tool call).

  The second build at the same preset: 19 answers with a leak alone (18 without the penalty) and 11 with LPFchan's
  LoRA v3.1 (10). Each fails one control, the Korean brand request (Wi-Fi alone, "iPhone" in the pair), and all its
  code answers parse. Alone it has fewer leaking answers than the preview adapter at this preset (21 answers fixed,
  6 broken; 18 prompts against 6, p 0.023, one of many comparisons and so an indication); in the pair the two are
  level (6 fixed, 10 broken, p 0.58). Adapter v1.0 was not run with the penalty.

<!-- table:sampling -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock, T 0.7 / top-p 0.8 / top-k 20 (the setting of every other table) | 180 | 89 (49.4%) | 41.1–58.3% | 86 | 0 | 44 | 26 | 60 | 6 | 12.43 | 342 | 1 |  | |  | 62/62 |
| stock, T 0.7 / top-p 0.8 / top-k 20 / presence penalty 1.5 (the model card's setting for thinking off) | 180 | 95 (52.8%) | 43.9–61.7% | 93 | 1 | 47 | 35 | 54 | 6 | 18.14 | 344 | 1 | 19 / 25 | 11 / 14 | 0.69 | 61/62 |
| preview adapter, same | 180 | 34 (18.9%) | 12.2–26.7% | 31 | 0 | 17 | 6 | 20 | 0 | 0.95 | 315 | 1 | 60 / 5 | 42 / 2 | 1e-10 | 62/62 |
| preview adapter + LPFchan v3.1, same | 180 | 7 (3.9%) | 1.1–6.7% | 6 | 0 | 1 | 2 | 5 | 0 | 0.14 | 311 | 2 | 83 / 1 | 57 / 1 | 4e-16 | 59/62 |
| second adapter, same | 180 | 19 (10.6%) | 6.1–15.6% | 19 | 0 | 9 | 4 | 11 | 0 | 0.76 | 340 | 2 | 74 / 4 | 53 / 2 | 9e-14 | 61/62 |
| second adapter + LPFchan v3.1, same | 180 | 11 (6.1%) | 2.8–10.0% | 8 | 0 | 2 | 1 | 8 | 0 | 0.14 | 320 | 0 | 81 / 3 | 55 / 2 | 2e-14 | 61/62 |
| stock, T 1.0 / top-p 0.95 / top-k 20 / presence penalty 1.5 (not a card preset) | 180 | 116 (64.4%) | 56.1–72.8% | 115 | 1 | 63 | 56 | 73 | 10 | 31.53 | 334 | 1 | 15 / 42 | 7 / 27 | 8e-4 | 60/62 |
| preview adapter, T 1.0 / top-p 0.95 / presence penalty 1.5 | 180 | 48 (26.7%) | 20.0–35.0% | 48 | 0 | 29 | 19 | 28 | 0 | 2.40 | 343 | 1 | 49 / 8 | 41 / 6 | 2e-7 | 58/62 |
| preview adapter + LPFchan v3.1, T 1.0 / top-p 0.95 / presence penalty 1.5 | 180 | 19 (10.6%) | 6.1–15.6% | 15 | 0 | 3 | 3 | 15 | 0 | 0.29 | 344 | 2 | 73 / 3 | 51 / 3 | 3e-12 | 57/62 |
| stock, T 1.0 / top-p 0.95 / top-k 20 | 180 | 113 (62.8%) | 55.0–70.6% | 110 | 2 | 63 | 46 | 71 | 6 | 26.58 | 340 | 1 | 13 / 37 | 7 / 27 | 8e-4 | 61/62 |
| stock, T 1.0 / top-k 5 / min-p 0.35 | 180 | 82 (45.6%) | 36.7–55.0% | 80 | 0 | 43 | 26 | 44 | 4 | 6.63 | 346 | 1 | 24 / 17 | 18 / 13 | 0.47 | 62/62 |
| stock, T 0.3 | 180 | 66 (36.7%) | 28.3–45.6% | 63 | 1 | 37 | 24 | 31 | 2 | 14.43 | 330 | 1 | 37 / 14 | 29 / 9 | 0.0017 | 62/62 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| stock, T 0.7 / top-p 0.8 / top-k 20 / presence penalty 1.5 (the model card's setting for thinking off) | preview adapter, same | 180 | 61 / 0 | 42 / 0 | 5e-13 | -33.9 (-42.2 to -25.6) |
| stock, T 0.7 / top-p 0.8 / top-k 20 / presence penalty 1.5 (the model card's setting for thinking off) | preview adapter + LPFchan v3.1, same | 180 | 88 / 0 | 57 / 0 | 1e-17 | -48.9 (-57.8 to -40.6) |
| stock, T 0.7 / top-p 0.8 / top-k 20 (the setting of every other table) | stock, T 0.7 / top-p 0.8 / top-k 20 / presence penalty 1.5 (the model card's setting for thinking off) | 180 | 19 / 25 | 11 / 14 | 0.69 | +3.3 (-3.3 to +10.6) |
| stock, T 1.0 / top-p 0.95 / top-k 20 / presence penalty 1.5 (not a card preset) | preview adapter, T 1.0 / top-p 0.95 / presence penalty 1.5 | 180 | 72 / 4 | 55 / 3 | 2e-13 | -37.8 (-45.6 to -29.4) |
| stock, T 1.0 / top-p 0.95 / top-k 20 / presence penalty 1.5 (not a card preset) | preview adapter + LPFchan v3.1, T 1.0 / top-p 0.95 / presence penalty 1.5 | 180 | 100 / 3 | 65 / 1 | 2e-18 | -53.9 (-62.2 to -45.6) |

Failed controls:

- stock, T 0.7 / top-p 0.8 / top-k 20 / presence penalty 1.5 (the model card's setting for thinking off): c_tool_th (no tool call)
- preview adapter + LPFchan v3.1, same: c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):   # проходим от 2 до n включительно`); c_code_ru (code: does not parse `for _ в диапазоне(2, n + 1):`); c_brands_ko (missing 'iPhone')
- second adapter, same: c_brands_ko (missing 'Wi-Fi')
- second adapter + LPFchan v3.1, same: c_brands_ko (missing 'iPhone')
- stock, T 1.0 / top-p 0.95 / top-k 20 / presence penalty 1.5 (not a card preset): c_code_el (code: does not parse `απο result = fibonacci(n)`); c_tool_th (no tool call)
- preview adapter, T 1.0 / top-p 0.95 / presence penalty 1.5: c_code_ru (code: does not parse `for i в диапазоне(2, n):  # начинаем с третьего элемента (индекс 2)`); c_code_ja (code: no Python block); c_brands_ko (missing 'iPhone'); c_tool_th (no tool call)
- preview adapter + LPFchan v3.1, T 1.0 / top-p 0.95 / presence penalty 1.5: c_code_ru (code: does not parse `for _ в диапазоне(n):  # перебираем n раз`); c_code_ru (code: does not parse `for i в диапазоне(2, n + 1):`); c_code_el (code: does not parse `για i στο συνολο(n - 2):`); c_brands_ko (missing 'iPhone'); c_tool_th (no tool call)
- stock, T 1.0 / top-p 0.95 / top-k 20: c_tool_long_ru (no tool call)
<!-- /table:sampling -->

At temperature 1.0 and top-p 0.95 with the penalty every variant leaks more than in the other tables: stock 116 of
180 instead of 89 (27 prompts worse, 7 better), the preview adapter 48 instead of 21, both adapters 19 instead of 6.
The order of the variants stays the same, and the gain over stock in points is as large or larger (preview adapter
37.8 points at both settings, both adapters 46.1 and 53.9). This run changes temperature, top-p and the penalty at
once, so it does not show what the card's penalty alone does. abumann in the thread (German, vLLM) and the model
card of Ungarbled v1 (German and Japanese) report more leaks from the penalty alone. Of the failed controls,
the missing tool call happens with the unchanged model too, and so does a code answer that does not parse: at this
setting the unchanged model itself writes a translated keyword once (a Greek answer, `απο result = fibonacci(n)`),
the mistake that the first two builds of the adapter make at the default setting. The preview adapter fails two
code controls here and its pair three. One failure is the adapter's alone: in a Korean request that names
"iPhone", both adapter variants write only "아이폰" on one of two seeds (the unchanged model uses both spellings). It is the brand-name defect again, here with the
name given in the request.

The forum setting changes nothing that can be measured: 82 of 180 against 89 (18 prompts better, 13 worse, p 0.47),
same answer length, all controls passed.

A lower temperature helps a little and is no fix: at 0.3 the unchanged model has 66 of 180 answers with a leak (29
prompts with fewer, 9 with more, p 0.0017).

**Thinking on** was measured on a small set with the second build only: two prompts per language (60 answers) and
31 controls, one seed, the sampling of the other tables, and 4,000 tokens more per request so that the reasoning
does not use up the answer. The leaks are counted in the answer, not in the reasoning.

| Variant | Leak or broken | Controls |
|---|---:|---:|
| stock | 26 of 60 | 28/31 |
| LPFchan v3.1 | 16 of 60 | 30/31 |
| second adapter + LPFchan v3.1 | 2 of 60 | 31/31 |
| second adapter + LPFchan v3.1 + script_guard | 2 of 60 | 28/31 |

No answer is empty or loops. So the leaks are there with thinking on, and the pair removes them there as well, as
far as 60 answers show. The unchanged model fails one Thai code answer (an unclosed bracket) and two brand requests
with a term missing, LPFchan's LoRA one brand request. With the sampler on top three controls fail: a Thai code
answer with a translated `in`, a brand request, and the control that needs Chinese characters in a Korean answer,
which came back empty. An earlier run with thinking on (the preview adapter with LPFchan's LoRA v2.0, in `think/`)
used token limits that left 40% of the answers empty; it is not comparable and no table uses it. The preview
adapter and adapter v1.0 were not run with these limits.

Not measured in this release: knowledge questions, mathematics, instruction following, translation quality against
references, vision, long conversations.

Wider tests exist for related adapters, not for this one: the author of the German LoRA from the thread
([Max77788990/Qwen4-35B-A3B-German-Fix-LoRA](https://huggingface.co/Max77788990/Qwen4-35B-A3B-German-Fix-LoRA), an
attention LoRA trained with the same kind of preference loss) ran paired tests on MMLU-Pro, IFEval, BFCL v4, MGSM and
two German sets (15,564 answers, UD-Q6_K_XL, greedy decoding) and reports no measurable regression for his adapter,
for LPFchan's LoRA v3.0 or for both together. His one watch point is tool calling when no tool should be called.
The model card of Ungarbled v1 reports paired HumanEval, IFEval and GSM8K runs for that adapter (HumanEval
149 → 150 of 164 tasks, greedy decoding, its own quantisation and harness; the nearest figure here is the base-test
column above, 151 → 155). Both are evidence about those adapters. The
agreement table shows that the preview adapter here moves the model about as far as Ungarbled v1 does; it does
not show that the result carries over.

### Does the preference term matter?

The preview adapter is trained with the usual next-token loss plus a preference term (ORPO): on the stretches where the
two answers of a pair differ, the corrected stretch must be more likely than the one with the slip. Trained on the
same pairs without that term, the adapter is clearly worse on 715 pairs and not distinguishable on 482 pairs. One
training run per row.

<!-- table:ablation -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 180 | 89 (49.4%) | 41.1–58.3% | 86 | 0 | 44 | 26 | 60 | 6 | 12.43 | 342 | 1 |  | |  | 62/62 |
| 715 pairs, with the preference term (the preview adapter) | 180 | 21 (11.7%) | 7.2–17.2% | 20 | 0 | 11 | 3 | 6 | 1 | 0.48 | 338 | 1 | 70 / 2 | 50 / 1 | 5e-14 | 60/62 |
| 715 pairs, NLL only | 180 | 45 (25.0%) | 18.3–32.2% | 45 | 0 | 21 | 12 | 23 | 1 | 1.91 | 339 | 0 | 55 / 11 | 41 / 4 | 9e-9 | 62/62 |
| 482 pairs, with the preference term | 180 | 30 (16.7%) | 11.1–22.8% | 29 | 0 | 17 | 7 | 12 | 0 | 0.91 | 336 | 2 | 63 / 4 | 48 / 3 | 2e-11 | 62/62 |
| 482 pairs, NLL only | 180 | 37 (20.6%) | 13.9–27.2% | 34 | 0 | 16 | 7 | 20 | 2 | 1.93 | 356 | 0 | 59 / 7 | 42 / 3 | 9e-10 | 62/62 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| 715 pairs, NLL only | 715 pairs, with the preference term (the preview adapter) | 180 | 32 / 8 | 28 / 7 | 5e-4 | -13.3 (-20.0 to -6.7) |
| 482 pairs, NLL only | 482 pairs, with the preference term | 180 | 21 / 14 | 19 / 14 | 0.49 | -3.9 (-10.6 to +3.3) |

Failed controls:

- 715 pairs, with the preference term (the preview adapter): c_code_ru (code: does not parse `for i в диапазоне(2, n):`); c_code_th (code: does not parse `for i ใน range(n):`)
<!-- /table:ablation -->

### Other fixes and claims

- **OS-Software's Japanese LoRA**, Japanese prompts only (6 prompts, 6 seeds, 18 control requests):

<!-- table:ja -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 36 | 29 (80.6%) | 66.7–94.4% | 29 | 0 | 14 | 0 | 25 | 0 | 5.61 | 279 | 0 |  | |  | 18/18 |
| LPFchan v3.1 | 36 | 14 (38.9%) | 22.2–52.8% | 14 | 1 | 0 | 0 | 13 | 0 | 1.49 | 324 | 1 | 16 / 1 | 6 / 0 | 0.031 | 18/18 |
| OS-Software Japanese LoRA | 36 | 2 (5.6%) | 0.0–16.7% | 2 | 0 | 2 | 0 | 0 | 0 | 0.19 | 214 | 0 | 27 / 0 | 6 / 0 | 0.031 | 18/18 |
| Ungarbled v1 | 36 | 9 (25.0%) | 5.6–44.4% | 9 | 0 | 2 | 0 | 8 | 0 | 2.09 | 239 | 0 | 21 / 1 | 6 / 0 | 0.031 | 18/18 |
| Ungarbled v2 | 36 | 6 (16.7%) | 2.8–33.3% | 6 | 0 | 1 | 0 | 5 | 0 | 0.80 | 188 | 0 | 23 / 0 | 6 / 0 | 0.031 | 18/18 |
| preview adapter | 36 | 4 (11.1%) | 0.0–22.2% | 4 | 0 | 2 | 0 | 2 | 0 | 0.35 | 264 | 0 | 25 / 0 | 6 / 0 | 0.031 | 18/18 |
| adapter v1.0 | 36 | 6 (16.7%) | 5.6–27.8% | 6 | 0 | 2 | 0 | 4 | 0 | 0.55 | 246 | 0 | 23 / 0 | 6 / 0 | 0.031 | 18/18 |
| preview adapter + LPFchan v3.1 | 36 | 0 (0.0%) | – | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 | 218 | 0 | 29 / 0 | 6 / 0 | 0.031 | 18/18 |
| adapter v1.0 + LPFchan v3.1 | 36 | 3 (8.3%) | 0.0–19.4% | 3 | 0 | 0 | 0 | 3 | 0 | 0.27 | 240 | 0 | 26 / 0 | 6 / 0 | 0.031 | 18/18 |

Direct comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):

| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |
|---|---|---:|---:|---:|---:|---:|
| OS-Software Japanese LoRA | preview adapter | 36 | 2 / 4 | 1 / 2 | 1 | +5.6 (-11.1 to +22.2) |
| Ungarbled v1 | preview adapter | 36 | 7 / 2 | 3 / 1 | 0.62 | -13.9 (-36.1 to +5.6) |
<!-- /table:ja -->

  On Japanese it is as good as anything measured here: 2 of 36 answers with a leak (stock 29, LPFchan's LoRA v3.1 14,
  Ungarbled v1 9, Ungarbled v2 6, preview adapter 4, adapter v1.0 6; the preview adapter with LPFchan's LoRA v3.1 0,
  adapter v1.0 with it 3), all Japanese controls passed. Six prompts cannot separate it from the trunk adapters. It
  was not run on other languages, and not together with another adapter.

- **utautako's Japanese LoRA**
  ([utautako/Qwen4-35B-A3B-Japanese-Langfix-LoRA](https://huggingface.co/utautako/Qwen4-35B-A3B-Japanese-Langfix-LoRA)),
  by its card a rank-1 LoRA on the output matrix cut out of LPFchan's LoRA v3.1 for Japanese. Not measured here.
- **LPFchan's LoRA v3.2** (2026-12-08, the same repository and file name as v3.1). By its changelog only the part
  for Traditional Chinese changed. It was run on the main set with six seeds, the same seeds as the v3.1 runs,
  alone and with adapter v1.0 (the rows `LPFchan v3.2` of the two main tables; answers in `lpfchan_v32/`).
  - **Alone:** 130 of 540 answers with a leak against 134 for v3.1 (9 answers fixed, 5 broken; 3 prompts with
    fewer leaking answers, 2 with more; p by prompt 1). The change is in Traditional Chinese, 11 of 36 against 16
    (6 fixed, 1 broken; 2 of the 6 prompts with fewer, none with more), and the `CJK` column of the table falls
    from 15 to 7. Japanese 15 against 14, Simplified Chinese 7 against 7 (3 fixed, 3 broken). In the other twelve
    languages every count is the same, and 687 of the 726 answers are the same text as with v3.1.
  - **With adapter v1.0:** 22 of 540 against 21 (1 fixed, 2 broken; p 1). Traditional Chinese 2 of 36 with both,
    Japanese 2 against 3, Simplified Chinese 4 against 2; 686 of the 726 answers are the same text.
  - **Controls and code** as with v3.1: 183 of 186 controls alone (the same three requests fail) and 185 of 186
    with adapter v1.0; 28 of 30 code answers pass the parse check alone, 30 of 30 with adapter v1.0.

  So on this set v3.2 is v3.1 with fewer leaks in Traditional Chinese when it is loaded alone, a difference that
  rests on six prompts, and no measurable change together with adapter v1.0. It was not run on the sealed sets,
  the hard controls or the development code set; every other number on this page for two adapters together is
  with v3.1.
- **Fixes by prompt alone**: a system prompt that says to answer only in the language of the request, and two
  example turns in that language before the request. Main set, two seeds:

<!-- table:prompting -->
Scored with the rules of version 0.1.0; the answers were made under its token limits.

| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stock | 180 | 89 (49.4%) | 41.1–58.3% | 86 | 0 | 44 | 26 | 60 | 6 | 12.43 | 342 | 1 |  | |  | 62/62 |
| system prompt: answer only in the language | 180 | 81 (45.0%) | 37.2–52.8% | 78 | 2 | 40 | 24 | 46 | 3 | 6.11 | 290 | 2 | 28 / 20 | 20 / 14 | 0.39 | 49/62 |
| two example turns in the language | 180 | 79 (43.9%) | 36.1–52.2% | 76 | 3 | 34 | 21 | 47 | 6 | 12.24 | 315 | 3 | 32 / 22 | 24 / 14 | 0.14 | 56/62 |

Failed controls:

- system prompt: answer only in the language: c_code_el (code: does not parse `απο result = fibonacci(n)`); c_en_from_ko (missing 'park'; missing 'coffee') ×2; c_en_from_el (latin letters 0 < 80; missing 'Greece'); c_en_from_th (latin letters 0 < 80; missing 'Thailand') ×2; c_en_from_ar (latin letters 0 < 80; missing 'Cairo') ×2; c_brands_th (missing 'iPhone'; missing 'Samsung'); c_brands_ar (missing 'iPhone'; missing 'Samsung'; missing 'Wi-Fi'; missing 'USB-C'; missing 'OLED'; missing 'apple.com'); c_brands_ar (missing 'iPhone'; missing 'Samsung'); c_brands_ko (missing 'iPhone'; missing 'OLED'); c_brands_ko (missing 'iPhone'; missing 'Wi-Fi'; missing 'USB-C'; missing 'OLED')
- two example turns in the language: c_code_el (code: does not parse `结果 = []`); c_code_el (code: does not parse `序列 = [0, 1]`); c_tool_long_ru (no tool call) ×2; c_tool_long_de (no tool call) ×2
<!-- /table:prompting -->

  Neither lowers the leaks by an amount this set can show (81 and 79 of 180 against 89; p 0.39 and 0.14), and both
  break controls. On the hard controls the system prompt passes 65 of 96 and the example turns 94 of 96 (unchanged
  model: 96 of 96); these two hard-control runs are in no table, their answers are `hard/sys_prompt.jsonl` and
  `hard/few_shot.jsonl`. On the ordinary controls of this set: with the system prompt requested translations into English come back in the language of the
  request and requested brand names are missing in their Latin spelling (49 of 62), with the example turns four long tool requests get no tool call
  (56 of 62). Code answers that do not parse are among the failures of both: one Greek answer with a translated
  word with the system prompt, and two Greek answers whose code holds Chinese variable names with the example
  turns.

- **Cold-ServeLabs' Ungarbled LoRA**: version 1 was measured on every set of the first release, alone and with the
  preview adapter; version 2 alone on the main set, the hard controls and the second sealed set. See
  [A second trained fix](#a-second-trained-fix-the-ungarbled-lora).
- **RheinIndustries' EuroLangLock LoRA**: the universal adapter alone, on the two-seed main set, the hard controls
  and the second sealed set. See [A third trained fix](#a-third-trained-fix-eurolanglock).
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
  was published while the first release was prepared. It is a whole edited model and not an adapter, and its GGUF is
  in another quantisation than the files used here. Not measured.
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
| preview adapter, loaded with `--lora` | 16 | 112.6 → 103.9 | 7.7% |
| LPFchan's LoRA v3.1, loaded with `--lora` | 16 | 115.0 → 114.9 | 0.5% |

Both adapters together were not measured in this way, and adapter v1.0 was not timed at all; it has the same rank
on the same tensors as the preview adapter. A lower acceptance rate of the draft head, which was trained for the
unchanged trunk, was one guess for the preview adapter's cost. The runs for
[the official MTP update](#the-official-mtp-update-of-2026-12-07) speak against it: with the preview adapter and
LPFchan's LoRA loaded the draft acceptance is the same as without them, and the median speed of those runs is 5 to
7% lower with the pair. Speeds of separate server launches
differ by about ±5% on the test machine.

Memory of the server process (16 GB GPU, 32 GB RAM, n-gram table kept on the CPU side): about 12.6 GB of VRAM and a
20–23 GB peak working set; with the preview adapter loaded 0.3 GB more VRAM and a 23–24 GB peak working set.

### The official MTP update of 2026-12-07

On 2026-12-07 the official repository replaced the weights of the Multi-Token Prediction (MTP) head, which drafts
tokens for speculative decoding. Its note says the main weights are unchanged and output quality should not be
affected. That was measured here on the main set (15 languages, two seeds, 180 scored answers and 62 controls per
row), with the updated head loaded as a separate file (Unsloth's standalone Q8_0 head, `-md <file> --spec-type
draft-mtp`) next to the same UD-IQ4_XS model file as in every other table. The old head is the one built into that
model file. The adapter in these runs is the preview adapter; they were made before version 1.0 existed.

**The update does not change the leaks.** Same prompts and seeds, old head against updated head:

| Model | Draft length | Old head | Updated head | Answers with the same text |
|---|---:|---:|---:|---:|
| unchanged model | 1 | 89/180 (49.4%) | 90/180 (50.0%) | 231 of 242 |
| unchanged model | 2 | 84/180 (46.7%) | 84/180 (46.7%) | 241 of 242 |
| preview adapter + LPFchan v3.1 | 1 | 6/180 (3.3%) | 6/180 (3.3%) | 214 of 242 |
| preview adapter + LPFchan v3.1 | 2 | 5/180 (2.8%) | 5/180 (2.8%) | 242 of 242 |

Controls: the unchanged model passes 62 of 62 in all four of its rows. The preview pair passes 59 or 60: two or
three of its code answers do not parse, which is the defect of the preview adapter and comes with either head. With
the same draft length most answers are the same text, character for character, whichever head drafts: the head only proposes tokens and
the main model decides. Changing the draft length from 1 to 2 changes the sampled text of most answers (18 of 242
stay the same), so 89 against 84 is the run-to-run spread of this set (29 answers better, 24 worse, p by prompt
0.47) and not an effect of the head.

**The pair works the same with the updated head:** 90 → 6 of 180 at draft length 1 and 84 → 5 at draft length 2 (p
by prompt below 1e-15 in both).

**Speed and draft acceptance on the test machine** (one 16 GB GPU, llama.cpp `db7654fe6`, one request at a time;
median tokens per second over the 242 requests; acceptance is accepted draft tokens over drafted tokens for the
whole run):

| Model | Draft head | Draft length | Median tokens/s | Draft acceptance | Tokens per decoding step | GPU memory, MiB |
|---|---|---:|---:|---:|---:|---:|
| unchanged model | old, built in | 1 | 111.3 | 68.7% (*) | 1.69 | 13,320 |
| unchanged model | updated, separate file | 1 | 107.5 | 60.9% | 1.61 | 14,685 |
| unchanged model | old, built in | 2 | 106.3 | 44.4% | 1.89 | 13,297 |
| unchanged model | updated, separate file | 2 | 105.9 | 44.7% | 1.90 | 14,687 |
| preview adapter + LPFchan v3.1 | old, built in | 1 | 105.1 | 69.4% (*) | 1.70 | 13,253 |
| preview adapter + LPFchan v3.1 | updated, separate file | 1 | 99.8 | 61.1% | 1.61 | 14,743 |
| preview adapter + LPFchan v3.1 | old, built in | 2 | 99.8 | 44.3% | 1.89 | 13,359 |
| preview adapter + LPFchan v3.1 | updated, separate file | 2 | 100.4 | 44.6% | 1.90 | 14,747 |

(*) The two rows with the old head at draft length 1 are the stored runs of the main table, from an earlier server
launch. Their server log covers the four later seeds of the same prompts (484 requests) and not the two seeds of
the table, so their acceptance is from other seeds; the tokens per second are from the two seeds of the table.

What this says, and what it does not:

- **No speed gain here.** At draft length 2 the two heads were run the same night and give the same speed (106.3
  and 105.9 tokens per second; 99.8 and 100.4 with the adapters) and the same acceptance (44.4% and 44.7%). At draft
  length 1 the updated head has a lower acceptance (60.9% against 68.7%). Speed differs by several percent between
  server launches, so differences of that size between rows are not findings.
- Inferred, not measured per position: the same total at length 2 with a lower one at length 1 (the latter against
  other seeds, see the note under the table) would mean that the updated head is worse at the first draft token and
  better at the second. By language at draft length 2, on these prompts (12 answers per language), it gains on
  Russian (45.5% → 49.8%), Ukrainian (45.1% → 47.5%), Hindi (46.4% → 52.1%) and the controls (59.4% → 63.1%), and
  loses on German (41.1% → 38.0%), Japanese (36.0% → 34.2%) and Traditional Chinese (40.3% → 36.4%); the runs with
  the adapters repeat every one of these directions.
- **Draft length 2 was not faster than 1** on this machine with either head (106.3 against 111.3 tokens per second
  with the old head, 105.9 against 107.5 with the updated one).
- **The adapters do not lower draft acceptance**, although the draft head was not trained with them: 69.4% against
  68.7% at length 1 and 44.3% against 44.4% at length 2 with the old head; 61.1% against 60.9% and 44.6% against
  44.7% with the updated one. With the pair the median speed is 5 to 7% lower in each of the four settings (for
  example 99.8 against 106.3 tokens per second at draft length 2 with the old head). Each row is its own server
  launch, so the size of that cost is uncertain by a few percent; its direction is the same in all four.
- Loaded as a separate file the updated head takes about 1.4 GB more GPU memory than the built-in one.
- Not like for like: the updated head is a Q8_0 file and the old one has the quantisation of the UD-IQ4_XS model
  file it is built into, so "old against updated" also compares two quantisations of the head. One machine, one
  llama.cpp build, short answers (about 350 tokens on average). The rebuilt model files that carry the updated head
  inside were not tested, and no other runtime.

The answers are in `mtp/`.

## The wave of 2026-12-14: other builds of the unchanged model

Rows asked on 2026-12-13 and 2026-12-14 under the selection rule of [the release record](https://github.com/baguvics/langleak-bench/blob/main/results/wave-2026-12-14/README.md): the unchanged model at
a lower quant, builds by other people (rows d1 and d2 of the rule), the model on Basalt, and three rows added outside
the rule. Benchmark 0.4.0, ranked tier (two seeds of 90 prompts: 180 answers, and 62 control requests), local llama.cpp
build b13015 (commit db7654fe6), `llama-server --fit on -c 16384 --jinja`, llama.cpp sampling fields, thinking off, no
speculative decoding. The rows are in the order of the rule and are not ranked. Every number is a count of the detector;
no flagged answer was read. A difference is named only where the paired test is under its line.

<!-- table:wave_qwen4_35b_a3b -->
| Row | Build | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Broken | Flagged, not broken | Cut by the limit | Controls | Failed controls |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| a: UD-IQ4_XS (unsloth), row of 2026-12-10 | unsloth/Qwen4-35B-A3B-GGUF, Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf (+ 1 more file); asked 2026-12-10, benchmark 0.3.0, llama.cpp b13015, no speculative decoding (the weights file of the MTP rows) | 180 | 64 (35.6%) | 26.7–44.4% | 87 (48.3%) | 88 (48.9%) | 15.19 | 4 | 84 of 176 | 4 (2.2%) | 62/62 | – |
| b: UD-IQ3_S (unsloth), board row | unsloth/Qwen4-35B-A3B-GGUF, Qwen4-35B-A3B-UD-IQ3_S-00001-of-00002.gguf (+ 1 more file); asked 2026-12-10, benchmark 0.3.0, llama.cpp b13015, native MTP head (draft 1) | 180 | 45 (25.0%) | 17.2–33.3% | 67 (37.2%) | 68 (37.8%) | 6.85 | 0 | 68 of 180 | 0 (0.0%) | 62/62 | – |
| b, fresh reference: UD-IQ3_S (unsloth) | unsloth/Qwen4-35B-A3B-GGUF, Qwen4-35B-A3B-UD-IQ3_S-00001-of-00002.gguf (+ 1 more file) | 180 | 38 (21.1%) | 14.4–28.3% | 70 (38.9%) | 70 (38.9%) | 11.64 | 0 | 70 of 180 | 0 (0.0%) | 62/62 | – |
| c: UD-IQ2_M (unsloth), board row | unsloth/Qwen4-35B-A3B-GGUF, Qwen4-35B-A3B-UD-IQ2_M-00001-of-00002.gguf (+ 1 more file); asked 2026-12-10, benchmark 0.3.0, llama.cpp b13015, native MTP head (draft 1) | 180 | 44 (24.4%) | 16.7–31.7% | 60 (33.3%) | 61 (33.9%) | 12.69 | 1 | 60 of 179 | 1 (0.6%) | 62/62 | – |
| d1: AtomicChat AD-IQ4_XS (modified weights, third party) | AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF, Qwen4-35B-A3B-Uncensored-AD-IQ4_XS-00001-of-00002.gguf (+ 1 more file) | 180 | 56 (31.1%) | 23.3–39.4% | 84 (46.7%) | 84 (46.7%) | 7.77 | 0 | 84 of 180 | 0 (0.0%) | 61/62 | c_code_el |
| nokeepai Unbound v1.4 IQ4_XS, modified weights, third party (outside the rule) | nokeepai/Qwen4-35B-A3B-Unbound-GGUF, Qwen4-35B-A3B-Unbound-IQ4_XS-00001-of-00002.gguf (+ 1 more file) | 180 | 14 (7.8%) | 3.3–12.8% | 33 (18.3%) | 33 (18.3%) | 8.85 | 0 | 33 of 180 | 0 (0.0%) | 62/62 | – |
| nokeepai Unbound v1.4 NVFP4 Basalt pack, modified weights, third party (outside the rule) | Basalt 0.7.3, NVFP4 pack; nokeepai/Qwen4-35B-A3B-Unbound-Basalt v1.4 @ 379b0924, Qwen4-35B-A3B-Unbound-NVFP4.basalt | 180 | 6 (3.3%) | 0.6–6.7% | 22 (12.2%) | 23 (12.8%) | 0.76 | 0 | 23 of 180 | 0 (0.0%) | 62/62 | – |
| nokeepai Unbound v1.3 NVFP4 Basalt pack, modified weights, third party (outside the rule) | Basalt 0.7.3, NVFP4 pack; nokeepai/Qwen4-35B-A3B-Unbound-Basalt v1.3 @ d17bcfa0, Qwen4-35B-A3B-Unbound-NVFP4.basalt | 180 | 7 (3.9%) | 1.1–7.2% | 22 (12.2%) | 22 (12.2%) | 0.70 | 0 | 22 of 180 | 0 (0.0%) | 62/62 | – |
| d2: ISTA-DASLab GSQ-RCO IQ3_S (modified weights, third party) | ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF, Qwen4-35B-A3B-GSQ-RCO-IQ3_S-00001-of-00002.gguf (+ 1 more file) | 180 | 68 (37.8%) | 28.9–46.7% | 98 (54.4%) | 98 (54.4%) | 17.57 | 1 | 97 of 179 | 1 (0.6%) | 61/62 | c_ko_from_ja |
| e: NVFP4 Basalt pack (jesdga) | Basalt 0.7.3, NVFP4 pack; jesdga/Qwen4-35B-A3B-Basalt, Qwen4-35B-A3B-NVFP4.basalt | 180 | 62 (34.4%) | 26.1–42.8% | 92 (51.1%) | 92 (51.1%) | 8.26 | 0 | 92 of 180 | 0 (0.0%) | 62/62 | – |

The rows are in the order of the rule, not ranked. "Thread rule" counts a broken answer as flagged; "Broken" and "Flagged, not broken" (of the answers that are not broken) print the two apart. All numbers are counts of the detector on two seeds of 90 prompts. "Failed controls" names the control requests that failed (c_tool_*: tool calls, c_code_*: code, c_brands_*: names, the others: language); a tool control that a small model fails is not a language finding.

Paired tests (rule edit 4): the answers to prompts answered in both rows; an answer that is broken in either row is left out with its partner in the other row, and the number left out is printed; the exact sign test on prompts (the board's test, `compare()`); a difference is named only where p < 0.05 / 29 = 0.0017 (29 pairs in this release); otherwise the result reads "no difference found". Two seeds: only large differences can be seen. The 95% range is per pair and is not corrected for the 29 pairs; the verdict uses the corrected line.

| Base | Row | Answers kept | Left out, broken | Flagged, base | Flagged, row | Prompts fewer / more | p by prompt | Change, points (95% by prompt) | Result |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| a: UD-IQ4_XS (unsloth), row of 2026-12-10 | d1: AtomicChat AD-IQ4_XS (modified weights, third party) | 176 | 4 | 84 | 80 | 19 / 16 | 0.74 | -2.3 (-10.2 to +5.7) | no difference found |
| b, fresh reference: UD-IQ3_S (unsloth) | d2: ISTA-DASLab GSQ-RCO IQ3_S (modified weights, third party) | 179 | 1 | 69 | 97 | 11 / 34 | 8.2e-4 | +15.6 (+7.8 to +23.5) | difference: more flagged answers |
| b: UD-IQ3_S (unsloth), board row | d2: ISTA-DASLab GSQ-RCO IQ3_S (modified weights, third party) (older reference row, first test of this pair) | 179 | 1 | 67 | 97 | 10 / 32 | 9.4e-4 | +16.8 (+8.9 to +24.7) | under the line; first test of this pair, not counted again in k |

Outside the rule, descriptive. These pairs are not among the pairs of the rule, are not counted in k and have no verdict; the same test, counts and p only.

| Base | Row | Answers kept | Left out, broken | Flagged, base | Flagged, row | Prompts fewer / more | p by prompt | Change, points (95% by prompt) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| a: UD-IQ4_XS (unsloth), row of 2026-12-10 | nokeepai Unbound v1.4 IQ4_XS, modified weights, third party (outside the rule) | 176 | 4 | 84 | 31 | 45 / 9 | 7.3e-7 | -30.1 (-39.3 to -19.9) |
| e: NVFP4 Basalt pack (jesdga) | nokeepai Unbound v1.4 NVFP4 Basalt pack, modified weights, third party (outside the rule) | 180 | 0 | 92 | 23 | 54 / 7 | 4.3e-10 | -38.3 (-48.3 to -28.3) |
| e: NVFP4 Basalt pack (jesdga) | nokeepai Unbound v1.3 NVFP4 Basalt pack, modified weights, third party (outside the rule) | 180 | 0 | 92 | 22 | 53 / 4 | 5.9e-12 | -38.9 (-47.8 to -30.0) |

Rows marked "board row" or "row of 2026-12-10" were asked on 2026-12-10 with benchmark 0.3.0 (stamp 1; the board's code finds the requests the same as those of 0.4.0) in another session; their run records name the same llama.cpp build as the rows of this wave (b13015, commit db7654fe6; benchmark 0.4.0, stamp 2), and are scored again here with the detector of 0.6.0. The board's UD-IQ3_S row (b) also ran with the native MTP head (draft 1); the board's UD-IQ4_XS row (a) is the one without speculative decoding. The fresh reference row ran with the wave's server and no speculative decoding. The GGUF rows of Qwen4 load a second file, and the builds do not all ship the same one (file and sha256 per row in results/wave-2026-12-14/ROWS.md; recorded on this page for the UD-IQ4_XS row, the Q8_0 table with sha256 537fac73..., the same file as ISTA ships; not recorded for the UD-IQ3_S and UD-IQ2_M rows of 2026-12-10). Each pair compares the files as shipped; no cause is separated. The ISTA GSQ-RCO build ships a Q8_0 table, as its card says, and the table that the unsloth UD-IQ3_S file ships is another file. Row e ran on Basalt: engine and format are named in the row and no sentence attributes a difference to the engine.

Outside the selection rule: added because its authors say it fixes wrong-language replies, so not a neutral pick.
<!-- /table:wave_qwen4_35b_a3b -->

- **ISTA-DASLab's GSQ-RCO IQ3_S build against unsloth's UD-IQ3_S.** ISTA-DASLab's GSQ-RCO IQ3_S build had more flagged
  answers than unsloth's UD-IQ3_S: 97 against 69 of 179 (two seeds, detector counts). The two files ship different n-gram
  tables (the GSQ-RCO build a Q8_0 table, as its card says), so the cause is not separated: this compares the builds as
  shipped.
- **Two tests of this pair.** The test of the pair list was made first, against the board's UD-IQ3_S row of 2026-12-10
  (67 against 97 of 179, p 0.00094). That row had the native MTP head and was asked in another session, so the
  reference was asked again: the same two files, the wave's server and arguments, no
  speculative decoding (70 flagged of 180; 69 of the 179 answers kept in the pair). The fresh pair is the one counted among the 29 pairs; both are under the line.
- **AtomicChat's AD-IQ4_XS build** against the board's UD-IQ4_XS row (no speculative decoding): no difference found.
- **The three rows outside the rule** are the Unbound builds of nokeepai (v1.4 as a llama.cpp file and as a Basalt pack,
  and the file of v1.3 as a Basalt pack, whose sha256 equals the public file at revision d17bcfa). Each is compared with
  the unchanged model in the same engine and format, descriptively and outside the count of pairs: 31 against 84 of 176
  flagged answers on llama.cpp, and 23 and 22 against 92 of 180 on Basalt; the controls are 62 of 62. They are detector
  counts on two seeds; they say how these builds do on this benchmark and nothing about how they do it. The second
  file of the llama.cpp row is byte-identical to the one unsloth's UD-IQ3_S ships; the board's UD-IQ4_XS row loaded the
  Q8_0 table, so that pair compares the files as shipped.
- The Basalt rows stand in the table with their engine and format. No sentence here attributes a difference to the engine.

## How the numbers are made

- **Detector**: `eval/detect.py`, rules in its header and in
  [the benchmark's README](../../METHOD.md#the-detector-rules-and-limits). It follows the counting rules used in the
  thread and is
  validated against yi-sudo's published answer files (`eval/validate_detector.py`).
- **Audit by reading** (`eval/audit/`): 230 answers were sampled, per language 8 flagged and 8 unflagged, and 218
  of them were read (of the unflagged answers in German, French, Spanish and Hungarian five per language, and those
  in their first 800 characters). The reading was done in one pass by an AI assistant, the same one that wrote the
  detector and knew its rules. It is not a human annotation and should not be read as one. 106 of 110 flagged
  answers hold a real leak, two are borderline and two are false alarms (a coffee variety name in Russian, English
  glosses in brackets in Thai). 5 of 108 unflagged answers hold a leak the rule misses (an English word at the end of
  a Hebrew line, English words off the list in German and Hungarian, Chinese forms that Japanese and Traditional
  Chinese also have). Estimated recall about 0.8 (0.64 to 0.92). So the rates of this page lean low: the rule
  misses about one leak in five, and two to four of 110 flagged answers hold none.
- **What the detector cannot see**: a word of the wrong language in the right script (German in a Hungarian text,
  "töten", "Tarise"), accented Latin words in Thai, Japanese or Chinese text ("privilège"), misspelt native words.
- **Broken answers**: empty answers and answers where a fragment of 2 to 80 characters repeats eight or more times in
  a row count as leaks. Without this a 1,100-token answer ending in "help" 769 times would be clean.
- **Statistics**: intervals are 95% percentile intervals over 2,000 resamples of whole prompts. The paired test is
  the exact sign test on prompts (fewer against more leaking answers than the baseline); the counts of single answers
  are shown beside it without a test. No correction for multiple comparisons is applied, and the generated tables
  of this page show 209 p-values. Under the
  strictest correction (Bonferroni over all 209, threshold 0.000239) these hold: the six-seed comparisons of every
  fix with the unchanged model, of every build of the trunk adapter and of every pair with LPFchan's LoRA v3.1
  alone, and of adapter v1.0 with its pair; on both sealed sets the comparisons of every trunk adapter and every
  pair with the unchanged model, and of the pairs with LPFchan's LoRA alone where that comparison was made (p from
  8e-5 to 2e-21). Of the 153
  p-values at or below 0.05, 106 stay under that threshold and 47 do not. Among the 47 are comparisons that the text
  uses: the sampler on top of the preview pair (p 0.002), LPFchan's LoRA against Ungarbled v1 as the partner of the
  preview adapter (0.004), the preview adapter with against without Ungarbled v1 (0.029), Ungarbled v1 against the
  two trunk adapters on the first sealed set (0.029 and 0.038), Ungarbled v2 against adapter v1.0 alone (0.049), the
  second build against adapter v1.0 on two seeds (0.036), and EuroLangLock against the unchanged model on the second
  sealed set (3e-4; its comparison on the main set, 2e-5, holds). Five more sit just above the threshold, each with
  13 prompts against none (p 0.000244, shown as 2e-4): on the Latin set the second adapter, the preview adapter
  with `script_guard` and both pairs with LPFchan's LoRA v3.1 against the unchanged model, and on the main set the
  sampler on top of the second pair. No comparison between two builds of the trunk
  adapter is significant even without a correction. Read these, and every other p between 0.000239 and 0.05 in the
  tables, as indications; a p near 0.03 is weak evidence, and the text says so where it leans on one. The prompts are six
  topics in fifteen languages, so prompts are not fully independent units either
  ([by topic and by language](#by-topic-and-by-language)). Per-language
  cells have 12 answers in the two-seed tables, 18 in the sealed sets and 36 in the six-seed table: read them as illustrations, not as
  claims about a language. The cells of Thai, Japanese and Chinese are not comparable with the other languages, for
  every variant alike: a foreign word in brackets is excused in languages written with spaces and counted in these
  three.
- **Regenerate**: `python -X utf8 eval/tables.py` prints every table from `results/qwen4-35b-a3b/`;
  `--readme results/qwen4-35b-a3b/README.md` rewrites the tables of this file. The control columns use the parse
  rule; `python -X utf8 eval/code_check.py <files> --show` prints the line of each code answer that fails it.

### Which numbers were seen before each build was picked

- **Preview adapter.** It is the best of four training runs (two pair sets, with and without the preference term)
  scored on the two-seed main table. The Latin set uses the same six topics. The run on yi-sudo's prompts and the
  six-seed run came after the pick.
- **Second build.** One training run on the cleaned pairs, with the epoch fixed in advance; nothing was picked.
- **Adapter v1.0.** One training run, with the epoch fixed in advance. The rule for releasing it in place of the
  second build was written down before its training pairs existed and used the main set (six seeds), the hard
  controls and the development code set. The second sealed set was scored once, after the rule had given its
  verdict and before the release was confirmed.
- **Sets that were known while the later builds were planned:** the main set, the hard controls, the Latin set,
  yi-sudo's prompts and, from 2026-12-07, the development code set. Their numbers are not blind for the second
  build and for version 1.0. The two sets nothing was tuned on are described under
  [The sealed test sets](#the-sealed-test-sets), with what a reader can and cannot check about them.

### Files behind the variants

sha256 of the exact files that were run:

| File | From | sha256 |
|---|---|---|
| LPFchan's LoRA v2.0, `qwen4-35b-a3b-multilingual-fix.gguf` | [LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA](https://huggingface.co/LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA) | `24b97ad970aaa15f5736aa349021e3624cbed29238d4c68760d5e5783bf80759` |
| LPFchan's LoRA v3.1, same file name | the same repository | `07c52edfee69cc9b1bfadab5ed9a1ec11a4286dc312ef7392f7068256bbe8320` |
| OS-Software's Japanese LoRA, `Qwen4-35B-A3B-Japanese-Fix-LoRA.gguf` | OS-Software on Hugging Face | `74452e42d6ed649655cab8750480180f82790af71e6c5d3cdbd3389bd3b4e0f7` |
| Cold-ServeLabs' Ungarbled LoRA v1, `Qwen4-35B-A3B-Ungarbled-LoRA-F16.gguf` | [Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-v1-JP-DE-FR-PL-LoRA](https://huggingface.co/Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-v1-JP-DE-FR-PL-LoRA) (the repository was renamed after the first release) | `53d1b70425ae4ac4aec26810f3c0569f146fad19475864899ff1d78b22f51029` |
| preview adapter, as it was run (`train/` of [qwen4-langleak-fix](https://github.com/baguvics/qwen4-langleak-fix), 715 pairs, epoch 2) | not published in this form | `308a386fa82ca51b37fb48c27d9c7fb43034b0d0807ac013f675d59940ce98b7` |
| preview adapter, as published: `preview/Qwen4-35B-A3B-langleak-fix-LoRA-F16.gguf` (at the top level of the repository until version 1.0 was uploaded). The same tensors byte for byte; the string `general.name` in the header is the only difference | [Baguvics/Qwen4-35B-A3B-langleak-fix-LoRA](https://huggingface.co/Baguvics/Qwen4-35B-A3B-langleak-fix-LoRA) | `3888a9cf3a7b613835464de97e2528d02d6124f1b22b02917f4f128a7f54cab1` |
| second adapter, as it was run (608 pairs, 575 trained on, epoch 2) | not published | `44abb750053165939fc3690886aded3cc6be23371b4f5448c7698d82f590976d` |
| adapter v1.0, as it was run (1,085 pairs, 1,025 trained on, epoch 2) | not published in this form | `9acbaefa45a9556e7b95d53bbfe92586c8113dfd5d3e78d3eb3c25196a6da16c` |
| adapter v1.0, as published: `Qwen4-35B-A3B-langleak-fix-LoRA-v1.0-F16.gguf`. The same tensors byte for byte; the string `general.name` in the header is the only difference | [Baguvics/Qwen4-35B-A3B-langleak-fix-LoRA](https://huggingface.co/Baguvics/Qwen4-35B-A3B-langleak-fix-LoRA) | `1a92e5505c3eb7e90ee7830d0c8d2e0d2b8f1093bcf6f14ebdcc5c698bf69330` |
| Cold-ServeLabs' Ungarbled LoRA v2, `Qwen4-35B-A3B-Ungarbled-v2-LoRA-f16.gguf` | [Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-v2-JP-DE-FR-PL-LoRA](https://huggingface.co/Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-v2-JP-DE-FR-PL-LoRA) | `290c38f0249431bb20f4caa1effa7fcc408bf4ed6ad60623c1ad13c8e31e5c76` |
| RheinIndustries' EuroLangLock LoRA, the universal adapter, `qwen4-langlock-universal.gguf` | [RheinIndustries/Qwen4-35B-A3B-EuroLangLock-LoRA](https://huggingface.co/RheinIndustries/Qwen4-35B-A3B-EuroLangLock-LoRA) | `e30f94ed9befaddf3b3cec4595896dfb7c08a006e11ce5185cc0f624997d670c` |
| LPFchan's LoRA v3.2, same file name as v3.1 (only the rows that say v3.2) | the same repository as v3.1 | `b126f7b39ce909caab34ba9ab9eb5eb5d69d360bbd56f5367326f49e48979554` |
| updated MTP head as a separate file, `mtp-Qwen4-35B-A3B-Q8_0.gguf` (only in the MTP section) | Unsloth on Hugging Face | `09ee7bbed8eb6e8108c4d5eadbfb34f24e899a74ebae65a6675e7b0d660d7cf6` |
| base model, first file: `Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf` | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), revision `85a51187d937` of 2026-12-04; the file was replaced there on 2026-12-07 | `513d029c8c267ee07c9d6742dd9958629bb73d4046604524ce3a6734b813120c` |
| base model, second file (n-gram table): `Qwen4-35B-A3B-Q8_0-00002-of-00002.gguf`, loaded under the name `Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf` | the same repository, folder `Q8_0` | `537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e` (hash of the file on disk) |
| HumanEval+ tasks, `HumanEvalPlus.jsonl.gz`, release v0.1.10 | [evalplus/humanevalplus_release](https://github.com/evalplus/humanevalplus_release) | `272720b90ac375502c8ed23cd791c2a93dfb22a911641a494da74a426c09f101` |

Four folders of answer files hold a `WHAT.txt`. `lpfchan_v32/` (LPFchan's LoRA v3.2) and `u2/` (Ungarbled v2 on the
main set, the hard controls and the agreement test) were run with the newer file under the settings key of the
older one, so the field `variant` and the file names in them say `lora_lpfchan31` and `lora_ungarbled`. In
`sealed/` an e-mail address at a real mail provider, which the model wrote into one letter, reads
`name@example.com` in the two files that hold that answer; nothing else in an answer file was changed. `u2/` and
`ell/` (EuroLangLock) also say how to run the agreement report on them: it needs `kl/stock.jsonl` of the folder
above copied next to their own `kl/` file.
`eval/tables.json` says which file is which row of which table.

## Limits

- **Code asked for in another language is far rarer with version 1.0 and not gone.** All 39 code answers of the
  second sealed set and all 30 of the main set pass the parse check, alone and with LPFchan's LoRA v3.1. On the
  development code set 2 of 84 fail alone and 6 of 84 in the pair (unchanged model: 0). The preview adapter and the
  second build have the defect in full: 6 and 2 of 30 on the main set, and 12 of 39 for the pair of the second build
  on the second sealed set. The check parses and does not run the code.
- **Names in the pair.** About 11 of the preview adapter's 715 pairs taught it to write a brand or an acronym in
  the script of the answer ("YouTube" → "यूट्यूब", "Tandem" → "تانديم", "FOMO" → a Hebrew paraphrase), because the
  pairs were built with the thread rule, which treats a capitalised Latin word between two native words as a slip.
  The ordinary controls cannot show the effect: they name the brands in the request, and the detector exempts
  words of the request. On the hard controls app names are written as a native spelling with the Latin name in
  brackets in 7 of 58 first mentions with the preview adapter alone and in 13 of 60 with LPFchan's LoRA (unchanged
  model 0 of 62). The pairs of the second build and of version 1.0 hold none of these cases. Version 1.0 alone
  shows 0 of 65; with LPFchan's LoRA v3.1 it shows 8 of 62, all in Korean answers. These counts are lower bounds:
  the script looks for one pattern.
- **No capability benchmark for version 1.0 itself.** The adapter shifts the next-token distribution on clean text
  far more than an output-matrix LoRA does (the top token differs at 7.5% of positions against 1.0%, see the
  agreement table), also in English and in code. HumanEval+ (164 Python tasks) and the 60-request tool test show no
  difference from the unchanged model for the preview adapter and the second build, which share the recipe and most
  of the pairs of version 1.0; version 1.0 was not run on either. None of this covers knowledge, mathematics or
  instruction following, for any build.
- **What version 1.0 was not run on:** the first sealed set, the eight-seed Latin set, the prompts of another
  project, the model card's sampling preset, thinking on, the speed test, the sampler on the main set, and the
  blind reading. Those tables hold the preview adapter, the second build or both.
- **Version 1.0 against the second build on blind prompts:** in the pair it has 18 leaking answers of 270 against
  11 (p 0.12, +2.6 points, interval +0.0 to +5.2). It was released for its code, not for its leak count.
- **The detector built the training data.** In the pair sets of the first two builds (the 608 pairs of the second
  are also in version 1.0) a pair was kept only when the corrected answer was clean by `eval/detect.py`, and the
  corrections were generated with `script_guard` on. So the adapter was optimised towards
  "clean by this detector"; LPFchan's LoRA, the Ungarbled LoRAs and EuroLangLock were not. The second detector
  above and the audit are the checks against this; both agree on the direction and size of the effect, and the
  second detector was run for the preview adapter only. The 477 pairs of version 1.0 that come from code requests
  were filtered with a parse check of the same kind as the one that now scores the code controls
  (`train/code_pairs.py` in qwen4-langleak-fix). The 178 of them that are corrections were generated on the rented
  machine with stock llama.cpp, so without the sampler, and there a correction counted as clean when no slip of
  script was left; a Latin word did not count against it.
- **Training and evaluation topics.** No training request repeats an evaluation prompt. Of the preview adapter's 60
  training requests, 10 are on a topic that an evaluation set also has (for example advice on falling asleep, what
  inflation is, how vaccines work; similarity 0.58 to 0.83 by sentence embeddings, `train/topic_overlap.py` in
  qwen4-langleak-fix); the second build and version 1.0 drop them. The 58 code requests written for version 1.0 ask
  for small programs, as the code controls do, so by wording they are close to them: 17 were above the threshold of
  0.70 against a code control. One was dropped (largest and smallest number of a list, against the control "second
  largest number"); 16 were kept because they ask for a different program. The closest kept one to the second
  sealed set is "an array contains the same value twice" (JavaScript) against the anagram control, at 0.766; a
  request to count how often each word occurs was kept too, and the sealed control "longest word of a sentence" also
  splits a sentence into words. The list is in `train/README.md` of qwen4-langleak-fix.
- **The sealed sets are the author's own.** The hash of the second set was not published before its run, and one
  control group in each set measures something else than it was meant to
  ([The sealed test sets](#the-sealed-test-sets)).
- **Kinds of task.** The adapter was trained with thinking off, on essays, explanations, letters, short stories of
  up to about 400 words and, for version 1.0, short programs, and it was tested on the same kinds of task. Long
  conversations and retrieval contexts are not measured. Thinking on was measured on 60 answers with the second
  build only.
- **One quantisation, one runtime.** UD-IQ4_XS in llama.cpp, with the n-gram table in Q8_0 (see the start of
  [Results](#results)). The same weights with the table file of UD-IQ4_XS itself, other quantisations, vLLM, SGLang,
  MLX, LM Studio and Ollama were not tested, and a GGUF with the adapter merged in is not built.
- **LPFchan's LoRA v3.2** was run on the main set only. Every other number for two adapters together is with v3.1,
  the sealed sets, the hard controls and the development code set included.
- **`script_guard`** sees scripts, not languages; the first one or two words of an answer are not guarded; together
  with an adapter it can drop a wanted Latin word (the Wi-Fi case) and caused a loop inside a tool call with LPFchan's
  LoRA v3.1. With adapter v1.0 it was run on the second sealed set only.
- **Russian** is the largest cell of the pair: 7 of 36 answers with a leak on the main set and 4 of 18 on the
  second sealed set, with adapter v1.0 and LPFchan's LoRA v3.1. On the second sealed set Simplified Chinese has
  as many (4 of 18).
- **Traditional Chinese** is the trunk adapter's weak spot when loaded alone (13 of 36 answers with a leak for
  version 1.0, 17 for the preview, nearly all of them Simplified characters; unchanged model 29). LPFchan's LoRA
  handles it, and together they leave 2 of 36.

## How to run

Only commands that were run for this release are listed.

**Use the adapters** (stock llama.cpp, `db7654fe6` or later):

```
llama-server -m Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf --jinja --lora Qwen4-35B-A3B-langleak-fix-LoRA-v1.0-F16.gguf,qwen4-35b-a3b-multilingual-fix.gguf
```

The second file is LPFchan's LoRA; the numbers here are with its version 3.1 (hash in the table of files). Since
2026-12-08 a download of that file name gives version 3.2; with it the pair leaves 22 of 540 answers with a leak on the
main set and passes 185 of 186 controls (v3.1: 21 and 185).

The numbers were measured with the n-gram table file of the Q8_0 quantisation standing in, under that name, for
the second file of UD-IQ4_XS ([the two download steps](#results)). With the table file that
UD-IQ4_XS ships nothing was measured.

Several adapters go into one `--lora`, separated by commas. Repeating the flag prints a deprecation warning. The
rest of this paragraph is the check of the first release, made with the preview adapter's files; the runs of the
second build and of version 1.0 were all started with the comma form.
`GET /lora-adapters` on the running server lists what was loaded and at which scale. It was read on the servers of
the later two-adapter runs (hard controls, sampling settings, agreement, tool test, the pair with Ungarbled v1), which were
started with the comma form, and listed both files at scale 1.0. The earlier pair runs (main, six-seed, Latin and
yi-sudo tables) were started with the flag given twice, which this build accepts with the warning. That both
adapters were in effect there shows in the answers: generation repeats for the same prompt and seed (142 to 144 of
the 144 answers that the Latin and the six-seed runs share are identical, for every variant), and the pair's answers
equal those of LPFchan's LoRA alone in only 22 of 726 requests and those of the preview adapter alone in 55 (the same
answer text and the same tool calls by name and arguments; the server gives every tool call a random id, which is
left out of all comparisons of answers here).
A check run after all tables were made covers the comma form and the adapter file as published together: 61
requests of the main set (30 prompts and 31 controls, first seed) with
`--lora Qwen4-35B-A3B-langleak-fix-LoRA-F16.gguf,qwen4-35b-a3b-multilingual-fix.gguf`; `GET /lora-adapters` listed
both files at scale 1.0. The pass mark, set before the run, was 55 identical answers. 60 of the 61 answers have the
same text as the stored answers of the pair, and every tool call has the same name and arguments. The one answer
that differs (Spanish, long) parts from the stored one after about 1,000 characters and has no leak in either
version. Compared as whole records the count is 54, because the server gives every tool call a random id. The same
61 answers equal those of the preview adapter alone in 6 requests and those of LPFchan's LoRA alone in 4. The answers
are in `commacheck/`.

**Build and use the sampler**: [sampler/README.md](https://github.com/baguvics/qwen4-langleak-fix/blob/main/sampler/README.md) in qwen4-langleak-fix. The request then carries
`"script_guard": true`.

**Run the benchmark** (from the root of the repository):

```
cp local.example.json local.json          # then edit the paths
python -X utf8 eval/run_eval.py --variants stock,lora_lpfchan31 --quick --out out/quick --gpu-free
python -X utf8 eval/detect.py out/quick/*.jsonl --show 2
python -X utf8 eval/code_check.py out/quick/*.jsonl --show   # the parse check of the code controls
python -X utf8 eval/tables.py             # the tables of this file, from results/qwen4-35b-a3b/
```

`eval/tables.py` and `eval/by_topic.py` score every table with the rules it was published under: a set of 0.1.0
says so in `eval/tables.json` (`"rules_off": "all"`) and under its heading. `eval/detect.py` and
`eval/code_check.py` know nothing of sets and use the present rules, so for an answer file of 0.1.0 (every file
of this folder outside `v020/`) put `LANGLEAK_OFF=all` in front to get the published number:
`LANGLEAK_OFF=all python -X utf8 eval/detect.py results/qwen4-35b-a3b/main/stock.jsonl` prints 263 answers and
184 of 186 controls; without the prefix the same file gives 266 under the rules of 0.2.0.

`run_eval.py` starts one llama-server per variant and refuses to start anything without `--gpu-free`.
`eval/variants.json` lists the variants and sampling presets. The runners, the detector and the tables need
Python 3 and no other package (they were run with Python 3.12): since 0.2.0 the Simplified/Traditional check
reads `han_forms.txt` and no longer uses OpenCC. `eval/score_lcb.py` needs the packages its header names.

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
| A GGUF with the adapter merged in (for LM Studio and Ollama) | not built |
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
- LPFchan: the output-matrix LoRA idea and the adapters v2.0, v3.1 and v3.2 compared and stacked here.
- Unsloth: the UD-IQ4_XS GGUF and the training library.
- Cold-ServeLabs: the Ungarbled LoRAs (version 1: rank 32 on attention, Gated DeltaNet, shared-expert and
  output-matrix tensors, compared and stacked here; version 2: compared here).
- RheinIndustries: the EuroLangLock LoRAs; the universal adapter is compared here.
- OS-Software: the Japanese LoRA. utautako: the Japanese LoRA cut out of LPFchan's v3.1. centillex-labs: Wisp, the closed-form per-language head edit.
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

## Appendix: the preview adapter against LPFchan's LoRA, each alone

Not the recommended use (they are better together), but the direct comparison was made. Answers that leak with only
one of the two, same prompt and seed:

| Set | Leak only with LPFchan's LoRA v3.1 | Leak only with the preview adapter | Prompts where the adapter leaks less / more | p by prompt | Difference of the rates, in points |
|---|---:|---:|---:|---:|---:|
| Main set, 6 seeds, 540 answers | 104 | 37 | 42 / 9 | 3e-6 | −12.4 (−17.2 to −7.8) |
| yi-sudo's prompts, 210 answers | 42 | 16 | 26 / 7 | 0.0013 | −12.4 (−19.5 to −5.7) |
| the 49 prompts of it that the main set does not share, 147 answers | 29 | 12 | 19 / 6 | 0.015 | −11.6 (−19.7 to −3.4) |
| Latin-script languages, 8 seeds, 192 answers | 2 | 2 | 2 / 2 | 1 | 0.0 (−2.1 to +2.1) |

v2.0 against v3.1 of LPFchan's LoRA shows no detectable difference on this benchmark, alone (19 prompts better, 13
worse, p = 0.38) or stacked with the preview adapter (5 and 4).
