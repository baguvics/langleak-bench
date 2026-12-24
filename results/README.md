# Results across models

Unchanged models on the main set, six seeds, asked under version 0.2.0 and scored with the present detector (the table is written by
`python -X utf8 eval/tables.py --readme results/README.md`). The second column, plus foreign words, orders the rows, as on
the leaderboard; where the intervals of two rows overlap, their order means nothing. The two development rows are shown for scale and are not ranked: the
rules were revised on their answers.

<!-- table:cross -->
| Model | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Cut by the limit | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Gemma 3 12B it QAT, UD-Q4_K_XL (development row, no tool calls) | 540 | 4 / 4 (0.7%) | 0.2–1.5% | 10 / 9 (1.9%) | 16 / 9 (3.0%) | 0.17 | 0 (0.0%) | 150/150 (36 n/a) |
| Qwen3-4B-Instruct-2507, Q4_K_M (development row) | 540 | 28 (5.2%) | 2.4–8.5% | 31 (5.7%) | 31 (5.7%) | 0.29 | 7 (1.3%) | 182/186 |
| Qwen4-35B-A3B, UD-IQ4_XS | 540 | 178 (33.0%) | 26.3–40.2% | 268 (49.6%) | 269 (49.8%) | 15.35 | 2 (0.4%) | 182/186 |

Not ranked: text written by people, scored from the file in the repository (no model is asked). Nothing in it is a leak: what is flagged is foreign text the authors quote on purpose (original titles, terms in brackets, names). It is not a noise floor for chat answers; it shows that the detector cannot tell a deliberate quotation from a leak.

| Reference | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Cut by the limit | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Wikipedia articles, written by people | 325 | 12 (3.7%) | 1.8–6.0% | 53 (16.3%) | 65 (20.0%) | 2.62 | 0 (0.0%) | – |

A cell with two counts is "flagged / confirmed": the row's thread-rule rate is under 5%, so every flagged answer was read and the second count is the answers that hold a real leak (labels next to the result file).
<!-- /table:cross -->

- **Qwen4-35B-A3B** is the model the benchmark grew out of. Its public fixes are compared, with the same three
  columns, [on its page](../results/qwen4-35b-a3b/README.md#version-020-the-six-seed-table-asked-again).
- **The wave of 2026-12-14** (release 0.4.1) added 40 rows of eight models (37 under a selection rule written before the
  list was drawn, 3 added outside it): lower quants, builds by other people, one other engine. They are in two seeds, not six, and are
  shown model by model in the `README.md` of each model folder, with paired tests and without ranks; the rule, the
  list and the record of every row, including the rows that were not run, are in
  [results/wave-2026-12-14](../results/wave-2026-12-14/README.md).
- **Development rows** are not independent measurements. Qwen3-4B and Gemma 3 12B are the two models whose
  answers under 0.1.0 were read in full to revise the rules of the detector and to set the token limits
  (`eval/audit/VALIDATION.md`, `eval/audit/LIMITS.md`). The rows show what the rules give on the models they
  were tuned on. Both models were asked again under 0.2.0 with the commands of [SUBMITTING.md](../SUBMITTING.md);
  the answers and their descriptions are in `results/qwen3-4b/` and `results/gemma3-12b/`.
- **Settings.** Every row uses the preset `t07` with the llama.cpp fields (`--llama`) and thinking off. The Qwen4
  row was run with the server arguments listed on its page, the development rows with a plain `llama-server`.
  The chat template of the Gemma file has no tool calls, so it was run with `--no-tools` and its tool controls
  are not counted.
  Qwen3.6, Qwen3.8 and Qwen4 think by default as shipped; their rows here and on the leaderboard are measured with
  thinking off. In the thinking pilot ([pilot/](https://github.com/baguvics/langleak-bench/tree/main/pilot)) no rise
  was found in the final answers of Qwen3.6 and Gemma 4 with thinking on, and Qwen4 leaked about as often in both.
  In the effort run ([pilot/effort](https://github.com/baguvics/langleak-bench/tree/main/pilot/effort)), on the
  benchmark's own 90 prompts, Qwen4 leaked less at its default effort `high` than with thinking off (197 against 263
  of 539 pairs, p 0.008 by prompt); why the two results differ is not known.
  Nothing is concluded for Qwen3.8, which reached the reasoning budget too often to be compared. Gemma 4 ships with
  thinking off. Inkling-2-Mini thinks by default and its chat template has no switch for it (only a reasoning effort
  level, which does not stop the reasoning), so it could not be asked with thinking off and has no row.

  Release 0.5.0 asked seven models again with thinking on under a rule written before the runs
  ([Thinking on](https://baguvics.github.io/langleak-bench/thinking.html)): for none of the four that could be compared is a difference
  between thinking on and off shown.

## The first model, with the public fixes

The unchanged model and the public fixes of other
authors, asked under version 0.2.0 and scored with the present detector (540 answers and 186 control requests per
row, six repeats per prompt). The fixes of the benchmark's author are on the
[Qwen4 page](../results/qwen4-35b-a3b/README.md). The rows are
ordered by the second column, as on the page of one model:

<!-- table:front_v020 -->
| Model | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | Per 1k words | Cut by the limit | Controls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| with Cold-ServeLabs' Ungarbled LoRA v2 | 540 | 60 (11.1%) | 6.7–16.5% | 113 (20.9%) | 114 (21.1%) | 3.34 | 0 (0.0%) | 183/186 |
| with LPFchan's LoRA v3.2 | 540 | 48 (8.9%) | 6.1–12.0% | 135 (25.0%) | 140 (25.9%) | 2.22 | 3 (0.6%) | 183/186 |
| with LPFchan's LoRA v3.1 | 540 | 56 (10.4%) | 7.0–14.1% | 140 (25.9%) | 145 (26.9%) | 2.35 | 3 (0.6%) | 183/186 |
| Qwen4-35B-A3B, unchanged | 540 | 178 (33.0%) | 26.3–40.2% | 268 (49.6%) | 269 (49.8%) | 15.35 | 2 (0.4%) | 182/186 |
<!-- /table:front_v020 -->

The control column includes the parse check of the code answers (182 of 186 for the unchanged model; 0.2.0
printed 181 because of a false alarm of that check, corrected in 0.3.1). All fifteen rows of this set,
the tests between them and the failed controls are on the
[Qwen4-35B-A3B page](../results/qwen4-35b-a3b/README.md#version-020-the-six-seed-table-asked-again); the same page
is the record of version 0.1.0, where the same five variants read 263, 134, 111, 75 and 21 answers with a leak or
broken (the unchanged model first, the pair last).

The 90 prompts are six topics in fifteen languages, so the by-prompt interval is on the narrow side;
`python -X utf8 eval/by_topic.py six_v020` counts the same answers by topic and by language (for the first row
of the table, 22 answers by the thread rule, resampling whole languages gives 1.7–7.0%). On 90 other prompts
that no fix was tuned on, that pair has 18 of 270 answers with a leak (6.7%) against 123 for the unchanged model;
this set was asked under version 0.1.0 and has not been asked again.

**First model measured: [Qwen4-35B-A3B](../results/qwen4-35b-a3b/README.md)**: all tables, the other fixes, sampling
settings, a second detector, side effects of the fixes, limits, and how each number was made.
