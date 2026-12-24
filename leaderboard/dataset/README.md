---
license: apache-2.0
pretty_name: langleak-bench results
language:
  - ru
  - uk
  - de
  - fr
  - es
  - hu
  - el
  - ar
  - he
  - hi
  - th
  - ko
  - ja
  - zh
tags:
  - leaderboard
  - multilingual
  - evaluation
  - language-confusion
size_categories:
  - 1K<n<10K
configs:
  - config_name: leaderboard
    data_files: leaderboard/leaderboard.csv
---

# langleak-bench results

The answer files behind the [langleak-bench leaderboard](https://baguvics.github.io/langleak-bench/) (mirror: [Space](https://huggingface.co/spaces/Baguvics/langleak-leaderboard)).
[langleak-bench](https://github.com/baguvics/langleak-bench) counts how often a language model puts foreign words or
characters into answers in 15 languages. Every row of the leaderboard is one file of answers here, scored again
from the answers by the benchmark's own detector: no number in the table rests on a number somebody typed.

## Layout

```
results/leaderboard_rows.json          one entry per row: the file and its configuration
results/<model>/.../<name>.jsonl       the answers, one JSON object per request
results/<model>/.../<name>.meta.json   written by `langleak-bench check`: model, server, hashes, run record
results/<model>/.../<name>.labels.json optional: flagged answers read by a person or an assistant
results/<model>/.../WHAT.txt           what the files of a folder are, when the file names do not say it
results/<model>/README.md              the model's results page from the benchmark repository
leaderboard/leaderboard.json           built by eval/leaderboard.py from the two above
leaderboard/leaderboard.csv            the same, one line per row (the viewer of this dataset)
leaderboard/charts/                    the pictures, built by eval/leaderboard_chart.py
```

A row is a **configuration**: model, weights (official, an adapter loaded at run time, an adapter merged into the
weights, or weights modified by someone else), quant, engine, sampling, drafter (speculative decoding), thinking,
benchmark version and tier. The
fields are described at the top of `leaderboard_rows.json`; the row format of the answer files in
[SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md#the-row-format).

## The rows so far

- **Qwen4-35B-A3B** (UD-IQ4_XS GGUF unless named): the unchanged model on llama.cpp (six seeds; a ranked run with
  standard sampling; runs without speculative decoding and with the DFlash2 drafter) and on Strata; 14 fix
  configurations (adapters, their stacks, a sampler), six seeds each; the merged adapter on llama.cpp (F16 tensors)
  and on Strata (Q8_0 tensors); a third-party merged build (kataguru No-CJK-Bleed); a quant ladder: BF16 and Q8_0 on
  upstream llama.cpp on rented GPUs, UD-Q5_K_M, UD-IQ3_S and UD-IQ2_M on the local build of the UD-IQ4_XS rows. Each
  quant ships its own second file (the n-gram / per-layer embedding table: 11.5, 15.4 or 21.8 GB); the UD-Q5_K_M,
  UD-IQ3_S and UD-IQ2_M rows loaded their own, the UD-IQ4_XS rows the Q8_0 table, so the ladder is not yet a clean
  quant effect.
- **Other models**, unchanged, thinking off: Qwen3.8-27B, Qwen3.6-35B-A3B, Gemma 4 26B-A4B, Gemma 4 31B (also asked
  four requests at a time, kept off the boards), Mistral Small 4 119B, Mistral Small 3.2 24B and Ministral 3 14B.
  Llama 4 Scout: the server could not parse its tool calls (HTTP 500 on the 12 tool requests); since 0.3.1 those controls are n/a.
- **The wave of 2026-12-14** (0.4.1): 40 rows (37 under a selection rule written before the list was drawn, 3 added outside it), in
  `results/<model>/wave-2026-12-14/`: Qwen3.5-9B, Ornith-1.5-9B, Ornith-1.5-35B-A3B and Gemma 4 E2B (the official
  4-bit row, a 3-bit and a 2-bit file, and two modified third-party builds each), further 3-bit and 2-bit files and
  third-party builds of Gemma 4 26B-A4B, Qwen3.8-27B, Qwen3.6-35B-A3B and Qwen4-35B-A3B, two Basalt packs under the rule (four with the two Unbound packs), and a
  fresh Qwen4 UD-IQ3_S reference row. The main board holds the models themselves, run as their official card says. The 3-bit and
  2-bit rows are on the quants boards. The 15 modified third-party builds, the fresh reference row and the three rows
  added outside the rule are on no board: they are in `leaderboard.json` and the CSV and in the per-model tables, without ranks. The
  rule, the saved listings and every row, including the ones that were not run, are in
  `results/wave-2026-12-14/README.md`; the tables with the paired tests are in the `README.md` of each model folder.
- **The n-gram experiment of 2026-12-16** (0.4.2): six Qwen4-35B-A3B rows in `results/qwen4-35b-a3b/ngram-2026-12-16/` that
  change the weights (unsloth UD-IQ4_XS, UD-IQ3_S, UD-IQ2_M) and the second GGUF file, the per-layer n-gram table (IQ4_NL,
  Q5_1, Q8_0, BF16), one at a time. They are on no board. The rule, the ten pairs and the result are in
  `results/ngram-2026-12-16/README.md`: one pair passes (unsloth UD-IQ3_S against ISTA GSQ-RCO IQ3_S, both with the Q8_0
  table); no step of the table does.
- **Qwen3.8-Flash-Next 125B, large-model track** (0.4.3): three rows of unsloth's files in
  `results/large-models/qwen38fn/`, under a rule hashed before the first answer (`results/large-models/rule.md`).
  UD-Q4_K_XL on one rented RTX PRO 6000 96 GB is the model's main-board row; UD-Q2_0 and UD-IQ1_M ran on the reference
  desktop with the weights paged from NVMe and are shown without a rank. Where the runs departed from the rule's
  wording is in `results/large-models/qwen38fn/departures-2026-12-18.md`.
- **Nemotron-Labs-Cascade-3-30B-A3B, a requested row** (0.4.3), in `results/nemotron-labs-cascade-3/`: mradermacher's
  static IQ4_XS (no importance matrix) is the model's main-board row, taken under a dated note pushed before the run
  (`selection-note-2026-12-21.md`), because no 4-bit file came from the repos the wave rule names within 72 hours. A
  Q4_K_M from Jpluethe, run on release day, is kept as a provisional row without a rank. Since 0.5.0 the board's row is a rerun
  of the same file without the extra start token its GGUF adds (`rerun-2026-12-24/`, with the model card's sampling and the
  conversations beside it); IQ4_XS, Q8_0, BF16 and one third-party build on a rented GPU are in `precision-2026-12-22/`.
- **Rows sent by others** (0.4.4), in `results/qwen4-35b-a3b/outside-2026-12-21/`: three rows by lxkees on vLLM
  (an unchanged W4A16 build, LPFchan's fix merged, a Dutch LoRA on top), one by serega404 on Basalt 0.8.0 (LPFchan's
  fix in an NVFP4 pack; its unchanged base came with 0.5.0, in `outside-2026-12-23/`) and a CPU run of the benchmark author's own merged fix by kasch1.
  Fixes on another setup are shown against the unchanged model on their own setup, not ranked
  ([SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md#fixes-on-another-setup)).
- **Thinking on** (0.5.0), in `results/thinking-2026-12-23/`, `results/muse-glimmer-1.5/` and `results/mistral-5-nano/`: seven
  models with thinking on, five of them with a thinking-off twin of the same file. They are listed in
  `results/thinking_rows.json`, counted under `eval/thinking-tier-rule.md`, on a page of their own and not ranked.
- **Conversations of three turns** (0.5.0), in `pilot/multiturn/`: a pilot on five models with its rule, runner, scorer,
  answers and result; Mistral 5 Nano Preview, exploratory, in `results/mistral-5-nano/conversations/`.
- **Qwen3-4B-Instruct-2507** and **Gemma 3 12B it QAT**: *development rows*. The detector's rules were tuned while
  reading these two models' answers, so they are shown without a rank and are not independent measurements.

**Which files have a `.meta.json`.** The rows made with benchmark 0.3.0 (`v030/`, `wave-2026-12-10/`), those of 0.4.0 (`wave-2026-12-14/`, `ngram-2026-12-16/`) and the two
development rows carry
the description `check` wrote. The Qwen4 rows of 0.2.0 (`v020/`) were made before that description existed, and
`check` of 0.3.0 refuses files with an older stamp; their model files, adapters and server arguments are in
`WHAT.txt` and on the Qwen4 results page, and they are scored here from the answers like every other row (0.2.0 to
0.4.0 ask the same requests). New submissions need the `.meta.json`.

The fixes of [qwen4-langleak-fix](https://github.com/baguvics/qwen4-langleak-fix) were chosen while looking at the
main prompt set; their numbers on held-out prompts are on the
[Qwen4 results page](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md).

## Adding a row

1. Run the benchmark against your server, thinking off, at least the ranked tier (two seeds):

   ```
   uvx langleak-bench --base-url http://127.0.0.1:8080 --tier ranked
   ```

2. Send it:

   ```
   uvx langleak-bench submit langleak-results/<name> --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234" --files "<weights file>=<sha256>"
   ```

   It runs `check`, shows the two files and the description, asks, and opens a pull request here that adds
   `submissions/<name>/<name>.jsonl` and `.meta.json`. It needs a Hugging Face token with write access (`HF_TOKEN`
   or `hf auth login`); without one it prints how to open the same pull request in the browser. Read the `runs`
   part of the `.meta.json` before you say yes: it is published as it is.

We move the files to `results/<model>/`, add the row to `results/leaderboard_rows.json` and rebuild the leaderboard.
A pull request is merged when its files pass `langleak-bench check` again on our side, with the same version of the
benchmark, and the leaderboard is rebuilt from the answers. Not accepted: quick-tier runs, answers edited after
generation, files with requests left out, results from other prompts under the names of these. Hosted APIs are
welcome as their own rows; say in `--notes` what cannot be seen from outside (provider, quantisation unknown).
The full rules: [SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md).

## How the table counts

- All rows are counted on the same slice: seeds 1–2 of the main set (180 answers, 62 control requests). Six-seed
  files also get their six-seed numbers in a separate tab.
- Three columns, each a count of answers with a 95% range (exact binomial; answers taken as independent, so the
  true range is at least this wide): script-level leak or broken answer; plus foreign words; the thread rule.
- Rows are ordered by the second column, plus foreign words. Ranks are ranges: rows whose ranges overlap share
  ranks. Development rows are shown after the ranked rows, without a rank.
<!-- fill:comparable -->
- Rows of benchmark 0.2.0 to 0.6.0 were asked the same way and are scored with the detector of 0.6.0, so they
  are comparable. A change of the detector rescores every row from its stored answers, and the CHANGELOG of the
  repository says what moved; a change of the prompts or token limits needs the rows asked again.
<!-- /fill:comparable -->
- The fixes of the benchmark's author carry `author_row`: they are listed apart and are not ranked.

## Licence

The answer files hold text generated by language models in answer to the prompts of langleak-bench, and the
prompts; they are under the Apache License 2.0, as in the benchmark's repository
([NOTICE.md](https://github.com/baguvics/langleak-bench/blob/main/NOTICE.md)). Three of the short prompts come from
[yi-sudo/qwen4-langfix](https://github.com/yi-sudo/qwen4-langfix) (Apache-2.0).

## Citation

The benchmark and its released answers are archived on Zenodo: DOI
[10.5281/zenodo.25027455](https://doi.org/10.5281/zenodo.25027455) (resolves to the latest version), or
[CITATION.cff](https://github.com/baguvics/langleak-bench/blob/main/CITATION.cff) of the repository. A single row is
cited by its id in `results/leaderboard_rows.json` and its answer file here.
