# Changelog

The version in `VERSION` is the version of the benchmark and of the package. The section "Versions and
comparability" of [METHOD.md](METHOD.md#versions-and-comparability) says what a version change means for the comparability of results.

## 0.6.0

Two corrections. The prompts, seeds and requests are those of 0.4.0; the detector changes, so every row is scored again from its
stored answers and some published numbers move.

Fixed
- **LaTeX commands are no longer counted as foreign words** (rule `latex`; `LANGLEAK_OFF=latex` switches it off). `$\rightarrow$`
  between two words was read as a Latin word. Only the names of known LaTeX commands inside a one-line formula are left out; what stands in
  their braces, any other word behind a backslash and a command outside of a formula are read as before. The error was named in the labels of 2026-12-11 and stayed in five releases. 18 of 102 rows have lower counts, none a
  higher one: Gemma 4 31B 15 of 180 (24 before), Gemma 4 26B 13 (17), Nemotron C3 80 (83); Qwen4 is unchanged. Rank ranges of five models
  move by one or two places. No paired test changes its verdict, and the conversation pilot's test is the same.
  The conversation pilot is stored scored again (`pilot/multiturn/result-0.6.0/`). The two pilots before it were not scored again; in the
  thinking pilot two answers of Gemma 4 26B would no longer be flagged, and the reader had marked both as no leak.
- **"Is it the sampling?" was answered with "No", which was too strong.** The temperature moves the count of Qwen4 (71, 91 and 119 of 180 at
  0.3, 0.7 and 1.0) as it does that of Nemotron C3. 0.5.0 also said that no other model had been asked with the values of Nemotron's
  card; Qwen4 had been asked with nearly the same ones (top-k 20 in place of none).

## 0.5.0

Thinking on, conversations of three turns, and a new site. The prompts, seeds, default requests and the detector are those of
0.4.0 (stamp 2: request 05b2915b, score 78b9de66). One board row is replaced: Nemotron C3 was measured again without an extra
start token of its GGUF, 83 of 180 for 88, the same rank (decided when both counts were known; the old row stays published). No other published number and no rank moves.

Added
- **Rows with thinking on** under `eval/thinking-tier-rule.md` (Amendments 1 to 5; hashes in `pilot/multiturn-sha256.txt`).
  Reasoning has a limit of 8192 tokens and the answer keeps its own room; answers whose reasoning reached the limit are left
  out and shown. Flagged of the answers kept, thread rule: Mistral 5 Nano Preview 2 of 180, Muse Glimmer 1.5 3 of 178,
  Gemma 4 26B 9 of 178 (its twin with thinking off 23 of 180), Qwen3.6 10 of 163 (18), Ornith 35B 30 of 179 (32), Qwen4 69
  of 180 (84), Nemotron C3 68 of 158 (84; not decidable, 22 left out). No test passes the line of 0.05 / 11. No ranks until
  the other models of the rule have been run.
- **Muse Glimmer 1.5 in five builds at effort low** (3, 3, 3, 3 and 4 of 180): neither compression nor the two modified
  builds show a difference.
- **A pilot of three-turn conversations** (`pilot/multiturn/`): Gemma 4 26B, Ornith 35B, Qwen3.6 and Qwen4 in the test, 26
  conversations with more flagged answers in the third turn than alone and 13 with fewer, p = 0.053: not shown. Nemotron C3
  loses 168 of 180 conversations when its earlier reasoning is not sent back, and 22 when it is (167 and 26 without the extra
  start token).
- **Nemotron C3 measured again** ([results/nemotron-labs-cascade-3](results/nemotron-labs-cascade-3/README.md); a section on the
  Experiments page). NVIDIA wrote that GGUF conversions put an unintended `<s>` before every prompt and asked for a rerun. The
  token makes no difference that shows (-0.6 points, -9.9 to 9.3). The sampling of the model card does (temperature 1.0,
  top-p 0.95, no top-k): 123 of 180 for 84 with thinking off, 96 of 163 for 68 of 158 with thinking on, and BF16 has 123 as
  well. No other model was asked with those values; the ranks hold for the benchmark's sampling. Under a rule hashed before the
  runs, no difference is shown between IQ4_XS and BF16 (p = 0.243) or between the official Q8_0 and a third-party build (p = 0.736).
- **Both can be sent by others**: `check` and `submit` take files of `--thinking on` (with `--twin`), and
  `langleak-bench multiturn` with `check` and `submit` handles the conversations. See SUBMITTING.md.
- `--extra` also takes `key=value` and `@file.json`; hints for LM Studio and Ollama on how thinking is switched off.
- **serega404's unchanged NVFP4 pack on Basalt 0.8.0** (dataset PR #8): 88 of 180. LPFchan's v3.2 on the same setup is now
  shown against it: -21.8 points (-30.9 to -13.3; 38 prompts fewer, 8 more).

Changed
- **The site is eight pages** (Leaderboard, Models, Fixes, Languages, Thinking on, Conversations, Experiments, Method) with
  the 95% range drawn in every row, a map of models by language, and a dark mode. Old `#` addresses lead to the new places.
- CI runs more of the tests, builds the site and checks it; publishing runs them as well.

Fixed
- `check` refuses a file that was asked with other sampling values than its preset names (for example `--extra` with
  temperature 1.0). Until now such a file passed as a normal row. No published row is affected.
- `submit` runs `check` once more on every file, not only on those with thinking on. `check` takes the kind, the language and the
  check of a row from the prompt file, and refuses fields the runner does not write and marks that contradict the row's numbers.
- The cleaner of published records no longer removes settings such as `add_bos_token`, versions and model names; only the fields the
  runner writes are published from a run record.
- **`leaderboard.csv`, 0.3.2 to 0.4.4: the column `words_hi` held the count for Hindi** instead of the upper end of the
  range. The per-language columns are now `words_lang_<code>`, and `words_hi` is the upper end again. `leaderboard.json` was right.
- README: the example output and three counts were those of the detector before 0.4.0 (266 for 269), and the number of models.

## 0.4.4

Rows sent by others, and a block for fixes run on another setup. The prompts, seeds, runner and detector are those of
0.4.0 (stamp 2, no stamped file changed); no published row's numbers move and no existing rank moves (checked:
every row and every board entry of 0.4.3 is unchanged apart from one added entry in the author's block). The
package's code is unchanged; `eval/leaderboard.py` and `leaderboard/build_site.py` gain the new block.

Added
- **Fixes on another setup** (`eval/leaderboard.py`, board `setups`; fields `setup_group`, `setup_label`,
  `base_row`): rows sent on another engine, quant or hardware are shown under the Fixes board, one group per setup,
  led by the unchanged model on the same setup, each fix with the paired test against that base (`vs_base`) and no
  rank. They are on no other board and never the stock row of another fix. The rule, including when a group can get a
  ranking of its own, is in `SUBMITTING.md`, "Fixes on another setup"; it was written after the two groups below were
  seen, and neither meets it. New CSV columns, last: `setup_group`, `base_row`, `vs_base_pts`, `vs_base_ci`,
  `vs_base_prompts`, `vs_base_p`.
- **lxkees, vLLM 0.35.0rc1 XPU on an Intel Arc Pro B60** (dataset PRs #4, #6, #7), in
  `results/qwen4-35b-a3b/outside-2026-12-21/`: the unchanged W4A16 AutoRound build of ultimaterex (104 of 180, thread
  rule), the same with LPFchan's v3.1 merged into lm_head (60; weights not public) and with lxkees' Dutch LoRA on top
  (27; tuned on these prompts: yes, by the rule's wording, as the sender described). Against their base: −24.6 points
  (−32.8 to −15.2; 40 prompts fewer, 6 more) and −43.0 (−51.7 to −33.9; 52 fewer, 1 more).
- **serega404, Basalt 0.8.0 on an RTX 5090** (dataset PR #5): pierpaolo's NVFP4 pack with LPFchan's v3.2 merged, 49 of
  180; base pending (the unchanged pack on Basalt 0.8.0 is to be sent as its own row).
- **kasch1, a CPU run of the author's own fix** (dataset PR #2, merged 2026-12-16 and left out of 0.4.2 and 0.4.3 by
  mistake): adapter v1.0 merged with Q8_0 tensors on llama.cpp 1579b02, CPU only, llama sampling (top_k 20 and
  min_p 0 sent), 32 of 180; in the author's block, not ranked.
- `SUBMITTING.md`: "A result that is already on the board" (a repeat or a row of its own; a submitted row never
  replaces another) and "Fixes on another setup".
- README: the two kinds of change (a row's numbers, ranks); lxkees' fix in the FAQ list of public fixes.

Fixed
- `results/qwen4-35b-a3b/wave-2026-12-14/WHAT.txt` said the fresh UD-IQ3_S reference row used the "same files" as the
  row of 2026-12-10. That cannot be shown: the earlier row recorded no file hashes. It now says which revision the
  fresh row used and that the files of the earlier row were not recorded.
- The Fixes tab no longer says that nobody else has rerun the author's fixes.

## 0.4.3

Two models join the main board. The prompts, seeds, runner and detector are those of 0.4.0 (stamp 2, no stamped file
changed); no published row's numbers move; the ranks of the main board shift by the two new rows. The package's code is
unchanged; the version is raised for the new rows.

Added
- **Qwen3.8-Flash-Next 125B, large-model track** ([results/large-models](results/large-models/README.md); rule hashed
  and pushed in 0c73624 before any answer). Three rows of unsloth's files at one revision, every shard hash checked:
  - UD-Q4_K_XL on one rented RTX PRO 6000 96 GB with the same llama.cpp commit: 22 of 180 flagged or broken, controls
    59/62; the model's main-board row.
  - UD-Q2_0 on the reference desktop (16 GB VRAM, 32 GB RAM, weights paged from NVMe): 20 of 180, controls 61/62.
  - UD-IQ1_M on the reference desktop, descriptive: 22 of 180, controls 60/62.
  - No reasoning, no answer cut by the limit. Pairs against UD-Q4_K_XL are descriptive (two machines). Where the runs
    departed from the rule's wording is written in `results/large-models/qwen38fn/departures-2026-12-18.md`; `rule.md`
    is unchanged.
- **Nemotron-Labs-Cascade-3-30B-A3B, a requested row** ([results/nemotron-labs-cascade-3](results/nemotron-labs-cascade-3/README.md)).
  No 4-bit GGUF came from the five repos of the wave rule's row (a) within 72 hours; a dated note, pushed in 325f592
  before the row was run, takes mradermacher's static repo, which edit 3 of that rule names as a plain quantiser.
  - IQ4_XS (static, no importance matrix): 88 of 180 flagged or broken (thread rule 81, broken 14, 7 of them both), controls 38/62, tool
    controls 0/12 with thinking off; the model's main-board row.
  - Q4_K_M from Jpluethe, run on release day on the only GGUF then available: provisional, kept in the model's table,
    88 of 180; the pair is descriptive.
  - The note also defines requested rows for later releases.
- Site: the two models on the main board and the Models tab, with notes; the FAQ names models that leak about as often
  as Qwen4-35B-A3B apart from those that leak less (`leaderboard/build_site.py`).

Known gap
- `tools_unparsed` in `.meta.json` did not count tool calls that a model wrote as text in a syntax the server does not
  parse (3 answers of the provisional Nemotron row).

## 0.4.2

Two Qwen4 experiments and their records. The prompts, seeds, runner and detector are those of 0.4.0 (stamp 2, no stamped
file changed), no published row's numbers move, no rank changes, and no row joins a board. The package's code is
unchanged; the version is raised for the new records.

Added
- **The n-gram experiment** ([results/ngram-2026-12-16](results/ngram-2026-12-16/README.md)): six rows of
  Qwen4-35B-A3B (`results/qwen4-35b-a3b/ngram-2026-12-16/`, each with its `.meta.json`) that change the weights and the
  second GGUF file (the per-layer n-gram table) one at a time, plus two reused rows of 0.4.1; ten pairs fixed in a rule
  written before the first answer (k = 10, line 0.005). One pair passes: unsloth UD-IQ3_S against ISTA GSQ-RCO IQ3_S,
  both with the Q8_0 table, 67 against 96 of 178. No step of the table passes. The rule's hash was recorded locally on
  2026-12-16, not in a public commit; the published copy has local paths removed, so its hash differs (said in the file).
  The rows are on no board and are shown on the site's tab "Qwen4: what moves it" and in the Qwen4 table of the Models tab.
- **The effort run** ([pilot/effort](pilot/effort/README.md)): Qwen4-35B-A3B on the benchmark's 90 leak prompts, full
  tier, with reasoning effort `off`, `low`, `high` and `xhigh`; rule and runner hashed in 54ddd0b before the first
  answer. At the default effort `high` it leaked less than with `off`: 197 against 263 of 539 pairs (McNemar p = 9.7 ×
  10⁻⁷; by prompt, a test added after the result, p = 0.008). All answers of the four arms, the scoring, the token
  counts and an AI check of the flagged words, blind to the arm (121 of 123 and 56 of 57 confirmed; it checks false
  alarms only). The arms were asked another way (six seeds, effort per arm) and are compared only with each other.
- README: one sentence each under "Where it is useful" and in the settings of the development rows, on the effort
  result beside the thinking pilot's.
- Site: the tab "Qwen4: what moves it" shows the n-gram rows with their table and a paragraph on the effort run;
  `leaderboard/build_site.py` names the table of each n-gram row.

Not run
- Inkling-2-Mini in the effort run. The rule asks for the same test on it if the first result holds, but it needs an
  `off` level with zero reasoning; at its lowest level Inkling-2-Mini reasoned in 20 of 21 answers.

Note on 0.4.1
- The ISTA GSQ-RCO pair of 0.4.1 (69 against 97 of 179) compared the two builds as shipped, with different n-gram
  tables. The n-gram experiment has since tested the table step: of the 28 answers between the builds, −1 lie on the
  table step and +29 on the weights step; the gap goes with the weights file.

## 0.4.1

New rows and the tools to print them. The prompts, seeds, runner and detector are those of 0.4.0 (stamp 2, unchanged: no
stamped file changed, and rows asked under 0.4.0 stay comparable), and no published row's numbers move. The package
changes only in `eval/tables.py`, which it ships: additions for the tables of this batch, no number of `langleak-bench
score` or `check` changes. The ranks of the main board widen because four models joined it (rank ranges, old to new:
Llama 4 Scout 1-6 to 1-8, Qwen3.8-27B 1-7 to 1-9, Qwen3.6-35B-A3B 1-7 to 1-9, Gemma 4 26B-A4B 1-7 to 1-10, Mistral Small 4
1-8 to 1-12, Gemma 4 31B 1-8 to 1-12, Mistral Small 3.2 2-8 to 2-12, Ministral 3 14B 5-8 to 6-12, Qwen4-35B-A3B 9 to 13).
The record of the batch, with the rules, the saved listings, every row with its files and hashes, the pair list and its
results, is [results/wave-2026-12-14/README.md](results/wave-2026-12-14/README.md).

Added
- 40 rows of eight models, 37 under a selection rule written before the list was drawn and 3 added outside it (`results/<model>/wave-2026-12-14/`, each with its `.meta.json` from `langleak-bench check`):
  Qwen3.5-9B, Ornith-1.5-9B, Ornith-1.5-35B-A3B and Gemma 4 E2B (new models, five rows each, 3-bit and 2-bit files,
  two modified third-party builds each), and further rows of Gemma 4 26B-A4B (6), Qwen3.8-27B (3), Qwen3.6-35B-A3B (4)
  and Qwen4-35B-A3B (7, with the fresh reference row and the three rows outside the rule). The 37 were drawn by the rule. Ranked tier, one local
  llama.cpp build (b13015) for every llama.cpp row, thinking off (checked on every row: 0 of 242 requests with reasoning).
- The rule: the first rule (2026-12-13, five models, replaced the same day before any download), rule v3 (eight base
  models, up to six rows each) with its edits 1 to 3 of 2026-12-13 and edit 4 of 2026-12-14 (the paired test, the
  threshold p < 0.05 / k with k = 29, broken answers counted apart, old rows as baselines only where the requests are
  the same), and the dated notes after the runs; both saved listings of the Hugging Face API that the draws used.
- Per-model tables with the paired tests, in the `README.md` of each model folder (no ranks inside a table). Of 29 pairs
  3 show a difference: Gemma 4 E2B UD-Q2_K_XL against IQ4_XS (46 against 14 of 178 flagged answers),
  Ternary-Bonsai-2-9B Q2_0 against UD-IQ3_XXS of Qwen3.5-9B (42 against 16 of 171; different bit levels, a retrained
  ternary model), and ISTA-DASLab's GSQ-RCO IQ3_S against unsloth's UD-IQ3_S of Qwen4-35B-A3B (97 against 69 of 179; the
  two files ship different n-gram tables, so the cause is not separated). With two seeds only large differences can be
  seen. The 2-bit finding is the broken count: Ornith-1.5-9B IQ2_M 48 of 180, Qwen3.5-9B UD-Q2_K_XL 15.
- A fresh reference row of the unchanged Qwen4 at UD-IQ3_S (the board's row had the MTP head and another session), run
  because the first test of the ISTA pair used the board's row; both tests are printed, k stays 29.
- The maker's plain QAT Q4_0 row of Gemma 4 26B-A4B, as the pair of the build that is made on QAT weights.
- Three rows added outside the selection rule on 2026-12-14: nokeepai's Unbound build of Qwen4-35B-A3B (v1.4 as a
  llama.cpp file and as a Basalt pack, and the file of v1.3 as a Basalt pack). They sit under the AtomicChat row of the
  Qwen4 table, labelled "(outside the rule)", are not ranked and are on no board; their descriptive tests are outside
  the count of pairs.

Not run (listed in the record)
- Qwen3.8-Flash-Next: the smallest public GGUF files are 66.4 GB.
- Inkling-2-Mini, six rows: the chat template has no switch for thinking and with its lowest effort level 20 of the first
  21 answers still held reasoning. Two runs made with thinking on by mistake and a stopped run are listed, with no
  numbers. Gemma 4 E2B took its place from the reserve list.
- Qwen3.8-27B d1 (23.9 tokens/s, under the floor of 25) and e (the Basalt pack needs 16 GiB of weights on a 16 GB GPU).
- The Gemma 4 26B-A4B Basalt row was run again with `--kv fp8` (the pack refuses int8).

Tools
- `eval/tables.py`: sets with `"wave": true` (rows in the order of the rule, broken answers apart, controls with the
  ids of the failed ones, the paired tests of rule edit 4, descriptive pairs outside the count), `--wave-json`, and
  names after `--readme` refill only those blocks. `eval/test_wave_tables.py` checks the pair results.
- `eval/leaderboard.py`: the row field `reference` (false keeps a row from being a model's reference row), and a row
  with `board` false is also kept off the variants board (which stays empty: the 15 modified third-party builds, the three
  outside rows and the fresh reference row of this batch are on no board). The wave's rows are in `results/leaderboard_rows.json`.
- README: Inkling-2-Mini thinks by default and has no switch to turn it off.

## 0.4.0

Release note. The tag `v0.4.0` was first set on eef4d8b; its source distribution lacked `english_words.txt`, so the
publish workflow failed before any upload and nothing was published from it. The tag was moved to the commit that
adds the file to the sdist (and holds 009a528, which changes no number). Before a tag: read `.github/workflows/`
and run the `test-v*` tag on TestPyPI first.

Changed (stamped files: a new version; every published row scored again from its stored answers)
- New rule `english_word` (German, French, Spanish): a lowercase English word of five or more letters among the
  5,000 most frequent English ones (OpenSubtitles counts of hermitdave/FrequencyWords) that the language's own
  50,000-word list does not hold counts as an English word, outside the request, quotation marks, brackets and
  code. The first half of a suspended compound ("inner- und") is skipped; a word inside a hyphenated compound counts
  ("health-related"). It goes into the thread and strict rules and the second column ("plus foreign words").
  Suggested in issue #1 (English glued onto German words); the glued-word part stays out of the verdict.
- New data file `english_words.txt` (CC BY-SA 4.0, see NOTICE.md), made by `eval/make_english_words.py`; it is in
  the detector hash of the stamp and in the wheel.
- `LANGLEAK_OFF=english_word` gives the verdicts of 0.3.2 exactly (checked on all 38,587 stored answers).
- The request hash does not change: files of 0.2.0 to 0.3.2 stay "asked the same way"; `STAMP1_SAME_REQUEST` keeps
  0.3.2. The board of 0.3.2 is kept as it was under `docs/archive/0.3.2/` (page, JSON, CSV).
- Checked before the release on text written by people (README, "Text written by people"): detector errors of the
  new rule in German 0.15%, French 0.40%, Spanish 0 of 2,000 Wikipedia pieces each, read by an AI reader; script,
  ids and read hits in `results/reference/floor/` (new: `eval/floor.py`). A longer French list
  was tested under a rule written before the test and not adopted (it removed 6 of 9 errors and 23 of 48 English
  words in stored answers). The skip of a hyphenated compound was narrowed to suspended compounds: the wider form
  would have removed 11 English words from stored German and French answers; the narrow form removes none.
- 17 of the 40 rows move on the ranked tier, by 0 to 5 answers of 180; five more move only on the six-seed tier
  (0 to 9 of 540 in all). The ranks of the main board do not change;
  on the Fixes board one end of the rank range moves by one place in four rows (preview + LPFchan v3.1 1-8 -> 1-7,
  second build 3-13 -> 4-13, v1.0 merged F16 7-16 -> 7-17, kataguru No-CJK 11-17 -> 10-17; ranks of the board as it
  was before the author's rows were taken out of it, below). On the board of 0.4.0 the five remaining fixes share
  ranks 1 to 5. The pre-registered verdicts of the held-back sets and
  the tables of the fix repository were scored under 0.3.2 and keep those numbers; they say so.

Rows of other people and unchanged models:

| row | ranked, of 180 | full, of 540 |
|---|---:|---:|
| `qwen4-stock-llama-6s` | 89 → 90 | 265 → 268 |
| `qwen4-stock-standard` | 89 → 90 | – |
| `qwen4-stock-nospec` | 86 → 87 | 250 → 259 |
| `qwen4-nomtp-030` | 86 → 87 | – |
| `qwen4-stock-dflash3` | 78 → 82 | 247 → 256 |
| `qwen4-q8_0-a40` | 83 → 87 | – |
| `qwen4-bf16-h200` | 84 → 85 | – |
| `qwen4-iq3s` | 64 → 67 | – |
| `qwen4-iq2m` | 58 → 60 | – |
| `qwen4-q5km` | 82 → 87 | – |
| `qwen4-kataguru-nocjk` | 50 → 50 | – |
| `qwen4-strata-stock` | 94 → 99 | – |
| `qwen4-strata-udq4km-ext` | 89 → 92 | – |
| `qwen4-lpfchan31` | 46 → 46 | 137 → 140 |
| `qwen4-lpfchan32` | 44 → 44 | 132 → 135 |
| `qwen4-ungarbled1` | 44 → 44 | 128 → 130 |
| `qwen4-ungarbled2` | 34 → 34 | 112 → 113 |
| `qwen3.6-35b-a3b` | 11 → 11 | – |
| `gemma4-26b-a4b` | 17 → 17 | – |
| `gemma4-31b` | 24 → 24 | – |
| `qwen3.8-27b` | 11 → 11 | – |
| `mistral-small-4-119b` | 22 → 22 | – |
| `mistral-small-3.2-24b` | 26 → 26 | – |
| `ministral-3-14b` | 38 → 39 | – |
| `llama-4-scout` | 9 → 9 | – |
| `gemma4-31b-par4` | 21 → 21 | – |
| `qwen3-4b` | 12 → 12 | 31 → 31 |
| `gemma3-12b` | 7 → 7 | 10 → 10 |

Rows of the benchmark's author (qwen4-langleak-fix, alone or stacked):

| row | ranked, of 180 | full, of 540 |
|---|---:|---:|
| `qwen4-fix-preview` | 21 → 21 | 68 → 68 |
| `qwen4-fix-second` | 17 → 19 | 64 → 66 |
| `qwen4-fix-v1` | 32 → 34 | 76 → 81 |
| `qwen4-fix-preview+lpf31` | 5 → 5 | 15 → 15 |
| `qwen4-fix-second+lpf31` | 9 → 9 | 28 → 28 |
| `qwen4-fix-v1+lpf31` | 7 → 7 | 22 → 22 |
| `qwen4-fix-v1+lpf32` | 7 → 7 | 23 → 23 |
| `qwen4-fix-preview+ungarbled1` | 12 → 12 | 40 → 42 |
| `qwen4-fix-preview+lpf31+guard` | 0 → 0 | 2 → 2 |
| `qwen4-fix-second+lpf31+guard` | 2 → 2 | 10 → 10 |
| `qwen4-merged-v1-f16` | 27 → 29 | – |
| `qwen4-strata-merged-v1-q8` | 35 → 36 | – |

The outside row `qwen4-strata-udq4km-ext` moves from 89 to 92.

Changed (no change to any score)
- The fixes of the benchmark's author (field `author_row` in `results/leaderboard_rows.json`: qwen4-langleak-fix,
  alone or stacked with another fix; 12 rows) are no longer ranked on the Fixes board. They sit in a collapsed block
  of their own under it (`fixes_author` in `leaderboard.json`, column `author_row` in the CSV), without ranks, and
  are left out of the charts and of the comparison boards (Engines, Sampling, Drafters, Quants): the Engines board
  compared the author's merged build as F16 on llama.cpp with Q8_0 on Strata, a pair that also differs in storage
  type; it now holds only the stock pair (the same UD-IQ4_XS file on both engines). The FAQ of the README, the page and llms.txt list every public fix measured here in
  one neutral list instead of recommending the author's adapter. The fix project is finished.

Added (no change to any score, rank or stamp)
- Fix rows carry `tuned_on_public_prompts` (yes / no / unknown, as the submitter declared it; `picked_on_main_set`
  counts as yes; a fix row without it is "unknown").
- `eval/marks.py` and the field `marks` of fix rows in `leaderboard.json` (columns `marks`, `marks_against` in the
  CSV, "Marks" on the Fixes board): median size per answer, non-Latin answers not flagged script-level with a
  capitalised Latin word, the Japanese kanji share, Latin-language answers with a capital inside a word, and the
  names kept in the name controls, each against a stock row of the same model. Printed only past the largest range
  over two-seed slices of the six-seed stock rows (same engine, quant, drafter, sampling and thinking), a step wider
  for another setup. A mark is not a verdict. One current row has a mark.
- Optional `quality` (top-1 agreement, mean KL, code that parses) in `leaderboard.json`, the CSV and the Fixes board.
- README: "Rows are self-reported" in Status, a section "Gaming the benchmark", the verified tier as planned work.
  SUBMITTING.md: what a fix row should declare.

## 0.3.2

Added (no stamped file changes: stamp-2 rows are the same as in 0.3.1; stamp-1 rows of 0.3.1 are taken as before)
- `langleak-bench submit <folder>`: runs `check` (with `--model` and `--server`) or takes the `.meta.json` it wrote,
  refuses a result that changed after `check`, shows the two files, the target folder and the description, asks
  (`--yes` without a terminal, `--dry-run` sends nothing), and opens a pull request on the Hugging Face dataset
  `Baguvics/langleak-bench-results` that adds `submissions/<name>/<name>.jsonl` and `.meta.json`. Standard library
  only: the preupload and commit endpoints of the Hub API, files inline (a ranked file is under 1 MB). The token
  (`HF_TOKEN`, or the file `hf auth login` writes) goes only into the Authorization header. Without a token the
  description goes to `<name>.submit.md` and the browser route is printed.
- `check` keeps taking stamp-1 rows of 0.3.1 (`STAMP1_SAME_REQUEST` lists 0.3.1 next to the current version, so a
  version bump drops no earlier version).
- After a run the command prints the `submit` line for the leaderboard (or, after a quick run, the ranked command
  first).
- README, SUBMITTING.md, the leaderboard page, the Space card and the dataset card show `submit` next to the quick
  start. Tests: `test_submit` against a stand-in for the two Hub endpoints.

## 0.3.1

Changed (stamped files: a new version)
- `eval/code_check.py` takes the common indent of a code block away before parsing (`textwrap.dedent`; part of
  rule `code_block`, so tables scored with the rules of 0.1.0 keep them). Of the 2,314 code answers under
  `results/` exactly one changes, from "does not parse" to "ok": the unchanged Qwen4 model, `c_code_el`, seed
  564064. Its control count is 182/186 where 0.2.0 and 0.3.0 printed 181/186 (front page, Qwen4 page; tables
  refilled, the notes on the false alarm say it is corrected). No leak count changes.
- The report printer moved from `eval/detect.py` to `eval/report.py` (same output on the published files; a
  `check=` parameter replaces the command's patch of the detector). `eval/detect.py`: two docstring corrections.
- Stamp 2 is the default (`LANGLEAK_STAMP=1` for the old one). `check` takes a file whose request hash equals this
  version's; a stamp-1 row of 0.2.0, 0.3.0 or 0.3.1 counts as asked the same way when its prompts hash is this
  version's (same seed rule and request body). A different score hash is a note: the rows are scored with this
  detector. `results/MANIFEST.json` holds `stamp2`, `stamp1_to_stamp2` and `request` per answer file (17 files map;
  the 54 stamped 0.1.0 files, made under other token limits, do not).

- A tool control that the server could not take because it could not parse the model's tool call (HTTP 5xx whose
  message says the output does not match the expected tool-call format; Llama 4 Scout on llama.cpp b13119 gave
  "does not match the expected peg-native format") is n/a, like a refused one: not answered, not a leak. The rows
  are written with `refused_by_server` and `tools_unparsed`; `score` and `check` read old files that hold them as
  failed requests the same way. Only tool controls and only 5xx with such a message; other server errors stay
  failures. `check` takes the file without `--no-tools`, warns, and writes `tools_unparsed` into the description.
  The Scout file scores 9 / 9 / 10 of 180 with tool controls n/a (12).
- The run record writes the proxy address of a rented GPU server (`proxy.runpod.net`, `trycloudflare.com`, ngrok,
  loca.lt) as "rented server (address removed)"; `check` does the same to older records and warns about any other
  public host.
- The leaderboard counts rows of the same requests as comparable (`same requests`); with the rule above the Scout
  row is complete and joins the main board when the page is built again.

Added
- `--parallel N`: N requests at a time after the timing requests; rows keyed by prompt and seed as before, so a
  run continues and nests as it does one at a time. N is in the run record and in `summary.json`; the run prints
  that the server needs N slots. On the stand-in server the quick tier took 7.7 s one at a time and 2.1 s with 4.
- A run that reuses answers says "reusing K answers from <folder>; give another --name for a new configuration".

## 0.3.0

The benchmark as a package with one command. Prompts, seeds, token limits and detector are those of 0.2.0.

Added
- `langleak-bench` (PyPI name `langleak-bench`; `uvx langleak-bench --base-url URL --quick`). The bare command asks
  and scores; `run`, `score` and `check` do one step each. `check` is `eval/check_submission.py`.
- Tiers by seed over all 90 prompts of the main set: quick (1 seed, 121 requests), ranked (2 seeds, 242, the
  default), full (6 seeds, 726). They nest: a bigger tier in the same folder asks only what is missing.
- Timing: the first requests of each kind are asked first and timed; the expected time is printed, and above about
  20 minutes the command asks before it goes on (`--yes` does not ask; without a terminal it goes on).
- Server recognition from `/v1/models` and version endpoints: llama.cpp, Strata, vLLM, Ollama, LM Studio (aliases
  and image models in the list are skipped). llama.cpp and Strata get the fields of the published rows (`top_k`,
  `min_p`, `cache_prompt` off, thinking off through `chat_template_kwargs`); other servers get standard fields only. `--server llama|openai` chooses. The fields sent
  are printed and recorded. Answers that come back with reasoning are reported during the run and in the summary.
- `--standard-sampling` / `--llama-sampling`: the sampling policy for ranked rows (standard fields only, thinking
  off) or the request of the published rows (also `top_k`, `min_p`). The default stays the published request until
  one comparison run of the unchanged Qwen4 model under the policy is done (`LLAMA_SAMPLING_DEFAULT` in
  `langleak_bench/cli.py`).
- Strata: a looping answer may be asked again inside the server (its reasoning recovery, at temperature >= 1.0 and
  presence penalty >= 1.5) when that is switched on; such rows say so in their notes.
- The model name and the label of the row default to the model the server lists; a local file path is cut to its
  file name.
- `summary.json`: counts with n and an exact 95% range (Clopper-Pearson) for the three columns (`script`, `words`,
  `thread`), `cut`, `broken`, controls by group (passed, n, n/a), `per_language`, `bench`, `tier`, `set`,
  `complete` (false with `--langs` or missing requests), `model`, `server`, `thinking`, `sampling_sent`. There is no
  single leak rate.
- `REPORT.md`, the detector's full report, counts a control that asks for code with the parse check, as the
  tables, `summary.json` and the block do.
- A short block at the end, pure ASCII: counts with ranges, controls as k/n, version, tier, thinking state, the
  server and the fields sent.
- A server that refuses tool calls (vLLM started without `--enable-auto-tool-choice --tool-call-parser ...` answers
  HTTP 400): the tool controls are "n/a", not failed; the run prints why and how to turn tools on, and
  `eval/check_submission.py` refuses such a file unless `--no-tools` is given. With tools turned on, the same command
  asks only those controls; a skipped control answered later counts once.
- One setting per result file: a run into a folder whose answers were asked with other options (sampling, server
  mode, thinking switch, system prompt, `--extra`, model) stops before the first request; `check` refuses a file
  whose rows or run records differ in them.
- The run record keeps only the file name of a model given as a path, also in `request_example` (and `check`
  cleans that field in run records of `eval/run_any.py`).
- `--base-url` defaults to `http://127.0.0.1:8080`. The block says when a file was made with another version of
  the benchmark, and "sent: not recorded" for files without that field.
- Every request (the server probe too) sends `User-Agent: langleak-bench/<version>`: Cloudflare in front of a
  rented pod refuses the default Python agent with HTTP 403 "error code: 1010", which the error message now explains.
- Output in `./langleak-results/<name>/` in the current folder (`--out DIR`: `DIR/<name>/`, one folder per name). The run file writes loopback and private hosts as
  `local`.
- `langleak_bench/stamp.py`: a second form of the stamp that hashes what decides the request (prompts file, seeds,
  the fixed fields of the request body of each server mode; not the sampling presets, which each row records in
  `sent`) and what decides the score (the detector files), without the version number and the code of the runners. Off unless `LANGLEAK_STAMP=2`.
- `tests/test_cli.py` against the stand-in server, and two workflows: `tests.yml` (tests from the checkout and from
  the built wheel, Linux and Windows) and `publish.yml` (PyPI by Trusted Publishing on a version tag).
- `eval/mock_server.py`: answers GET like llama.cpp, Strata, vLLM, Ollama or LM Studio; a mode that sends reasoning unless
  thinking is switched off; a log of the request bodies.

Unchanged
- `eval/run_any.py`, `eval/run_eval.py`, `eval/detect.py` and the other scripts; the command builds the same
  request as `eval/run_any.py` for the same options (tested request by request). `eval/run_any.py --quick` keeps its
  old meaning (two prompts per language).

Known
- Under the default stamp, files of 0.3.0 and of 0.2.0 differ in the version field only; `eval/check_submission.py`
  of one version does not take files of the other. Rows are scored again from their text, so the tables are not
  affected.
- Tried with llama.cpp, Ollama and LM Studio (a 4B model, quick tier), Strata (Qwen4-35B-A3B, ranked tier) and vLLM.
  vLLM 0.35 was tried with the quick tier on a rented pod: without its tool options it refuses tool requests (now
  n/a, see above). No hosted API was tried. How vLLM, Ollama and LM Studio switch thinking off is not assumed: use a model
  without thinking or send the server's switch with `--extra`.

## 0.2.0

A revised detector and runner after an independent audit, token limits 1,000 / 3,300 / 2,100 (were 500 / 1,100 /
700), and a table across models with three columns. See [Version 0.2.0](#version-020) below.

## 0.1.0

First release: 15 languages, 90 prompts, 31 controls, the detector, the first model measured (Qwen4-35B-A3B).

## Older version notes

These stood in the README until 0.6.0 and are kept word for word.

### Version 0.4.1

- New rows (a batch of 40: 37 under a selection rule written before the list was drawn, 3 added outside it) and the tools that print them;
  see the CHANGELOG and [results/wave-2026-12-14](results/wave-2026-12-14/README.md).
  The prompts, seeds, runner and detector are unchanged, so every row of 0.2.0 to 0.4.0 stays comparable and none of
  its numbers moves; only `eval/tables.py`, which the package ships, gained table modes; the version is raised for that reason.

### Version 0.4.0

- **A new rule, `english_word`, for German, French and Spanish**: a lowercase common English word that the
  language's own word list lacks counts as an English word ("kleine controlled Explosion", "les humans"). Until
  0.3.2 only about 200 English function words were counted in these languages, while Russian was judged on any
  lowercase Latin word. The rule, its checks on text written by people and its known errors are under
  [The detector: rules and limits](METHOD.md#the-detector-rules-and-limits).
- Every published row was scored again from its stored answers: 17 of 40 rows move on the ranked tier, by 0 to 5
  answers of 180, and five more only on the six-seed tier.
  The CHANGELOG lists every row's old and new number, the author's own rows apart from the others.
  `LANGLEAK_OFF=english_word` reproduces 0.3.2.
- The prompts, seeds and runner did not change, so rows of 0.2.0 to 0.3.2 are still asked the same way and are
  scored with this detector. The board of 0.3.2 is kept at
  [archive/0.3.2](https://baguvics.github.io/langleak-bench/archive/0.3.2/).
- The next change of the detector rules comes no sooner than eight weeks after this one, unless a bug is found.

### Version 0.3.2

- `langleak-bench submit <folder>` sends a checked row: it runs `check` (or takes the `.meta.json` that `check`
  wrote for the file as it is now), shows what would go out, asks, and opens a pull request on the results dataset
  with the answer file and its description. Standard library only; the Hugging Face token goes only into the
  header of the two requests. Without a token it prints the browser route. Nothing changes in the prompts, the
  requests or the detector: stamp-2 rows are the same as in 0.3.1, and stamp-1 rows of 0.3.1 are taken as
  before.
- After a run the command prints how the row gets onto the leaderboard.

### Version 0.3.1

- The stamp of a row is now stamp 2 (`langleak_bench/stamp.py`): a hash of what decides the request (the prompts
  file, the seeds, the fixed fields of the request body) and a hash of what decides the score (the detector files),
  without the version number and the code of the runners. `check` takes a file whose request hash is this
  version's and scores it here; stamp-1 rows of 0.2.0, 0.3.0 and 0.3.1 with this prompts file count as asked the
  same way, which `results/MANIFEST.json` records (`stamp1_to_stamp2`, and `request` for every answer file). So the
  published 0.2.0 files pass `check` again. `LANGLEAK_STAMP=1` writes the old stamp.
- The code check takes the common indent of a block away before parsing. Of the 2,314 code answers under
  `results/` one changes: the unchanged Qwen4 model, `c_code_el` seed 564064, now parses; its control count is
  182/186 instead of 181/186. No leak number changes.
- `--parallel N` asks N requests at a time (the server needs N slots), and a run that reuses answers of its
  folder says so.
- The report that `eval/detect.py` prints is in `eval/report.py`, so that `eval/detect.py` holds only what decides
  a score.

### Version 0.3.0

The benchmark as a package: `uvx langleak-bench --base-url ... --quick`. The prompts, the seeds, the token limits
and the detector are those of 0.2.0, and so is every request for the same options. The tiers are new (quick, ranked,
full by the number of seeds) and so are `summary.json` and the block. The stamp still holds the version number
and the hashes of the runner files, so a file of 0.3.0 and one of 0.2.0 carry different stamps although nothing
that decides a request or a score changed; `eval/check_submission.py` therefore takes 0.3.0 files only, and the
published 0.2.0 files can no longer go through `check` with a 0.3.0 checkout. Rows of 0.2.0 and of 0.3.0 may still
stand in one table: what makes rows comparable is equal `prompts` and `detector` hashes in their stamps (and the
same request settings, which every row records in `sent`), and these are equal between the two versions; the block
of `langleak-bench score` says so for a 0.2.0 file. A form of the stamp that hashes only what decides the request
and the score is in `langleak_bench/stamp.py`, switched off (`LANGLEAK_STAMP=2`); do not make rows with it yet:
`check` of 0.3.0 refuses them (0.3.1 made it the default). [CHANGELOG.md](CHANGELOG.md) lists the changes.

### Version 0.2.0

Made after an independent audit of the benchmark (2026-12-09): a revised detector and runner, higher token
limits, and a table across models with three columns.

Tables of answer files made under an older version keep the rules of that version (`"rules_off"` in
`eval/tables.json`), so they print what was published; `python -X utf8 eval/tables.py <set> --current-rules`
scores the same files with the present rules, and every such table says under its heading which rules scored
it. The Qwen4 page is the record of 0.1.0; the numbers on this page are those of 0.2.0 unless a sentence names
0.1.0. To print the numbers of 0.1.0 from one of its files with the detector itself, put `LANGLEAK_OFF=all` in
front: `LANGLEAK_OFF=all python -X utf8 eval/detect.py results/qwen4-35b-a3b/main/stock.jsonl` (263 answers;
without it the present rules give 269 for the same file; in PowerShell set `$env:LANGLEAK_OFF = "all"` first).
The 15 six-seed rows of the page were asked again under 0.2.0
([what changed](results/qwen4-35b-a3b/README.md#version-020-the-six-seed-table-asked-again)): of the 10,521
answers that had ended by themselves under the old limits, 10,506 came back identical character for character,
text and tool calls (the unchanged model: 700 of 701), and the answers that had been cut are longer.

- **Token limits 1,000 / 3,300 / 2,100** (short prompts, long prompts, controls) in place of 500 / 1,100 / 700.
  The old limits cut answers of a model whose tokeniser is poor for a language (Greek at 5.7 tokens per word in one
  of the calibration models), and two thirds of the answers to the controls that ask for code. The new ones are the
  tokens that the longest answer of any measured model needs under the costliest tokeniser of the Qwen 3, Qwen4,
  Gemma and Llama 3 families, plus 10%; [`eval/audit/LIMITS.md`](eval/audit/LIMITS.md) has the numbers. Tokenisers
  that split a script into bytes need more and are not covered. The same limits are in `eval/prompts_code.json`,
  `eval/prompts_hard.json` and `eval/prompts_tools.json`; the two sealed files keep the old ones, their hashes
  are published. The answer files of the hard, code, tool, Latin and external sets on the Qwen4 page were made
  under the old limits.
- **Cut answers are counted and said out loud.** The table across models, the paired table and the code table have a column "Cut" (answers that ended at the
  token limit). A control that asks for code and was cut is not scored (rule `ctl_cut`; a looping answer still fails).
  The runners print a banner when more than 2% of the answers of a kind are cut, `eval/run_any.py` records the
  counts in the run record, and `eval/check_submission.py` puts them among the warnings of the row.
- **A table across models has three columns** (a set with `"cross"` in `eval/tables.json`), and the second orders
  the rows (`"order": "words"`): *script-level, wrong language or broken* (a character of another script, a glued
  word, an answer that is as a whole in another language, an empty or looping answer; no word list is involved),
  then *plus foreign
  words*, then the *thread rule* of the Qwen4 page, kept for continuity. In the second column a capitalised or
  all-capitals Latin word between two native words counts only when it is a common word of English, French,
  German or Spanish ("Such", "MUCH", "Votre") and not a name or an acronym ("Rayleigh", "iPhone", "USB"); the
  thread rule counts both, the strict rule neither. The list is `common_words.txt`
  (made by `eval/make_common_words.py` from the OpenSubtitles word counts of hermitdave/FrequencyWords; that one
  file is under CC-BY-SA-4.0, as its header says). The table also gives leaking fragments per 1,000 words, since
  tokens are not comparable between tokenisers.
- **Rows under 5% are read.** For such a row every flagged answer is read, the verdicts are committed next to the
  result file (`<name>.labels.json`, which also says who read them), and the table prints "flagged / confirmed".
  The five Qwen4 rows that are under 5% were read by an AI assistant, not by speakers of the languages.
- **A reference row of text written by people** (`results/reference/`: 325 pieces of Wikipedia articles on the
  six topics in the 15 languages, CC BY-SA 4.0) is scored by the same code, from the file in the repository: no
  model is asked, and it costs a submitter nothing. Nothing in it is a leak, and yet the
  three columns flag 3.7%, 16.3% and 20.0% of the pieces. Almost all of it is foreign text that the authors put
  there on purpose: the original title of a tale or the English term in brackets, counted as a Latin run (16
  pieces) or as lowercase Latin words in a language written without spaces (21), names and acronyms (12, thread
  rule only), characters of another script or a large share of Latin letters (12, the first column), "The" in an
  English title (2). The list of common words adds two pieces. So the row is not a
  noise floor for chat answers: it shows that the detector counts foreign text and cannot tell a quotation from a
  leak, and that an answer which quotes terms in the original will be flagged.

The rules added after 0.1.0, before the limits changed:

- Every rule added after 0.1.0 has a name (`RULES` in `eval/detect.py`) and can be switched off:
  `LANGLEAK_OFF=wrong_lang,latin_run python -X utf8 eval/tables.py`, or `LANGLEAK_OFF=all` for the rules of
  0.1.0. With all of them off the scorer gives the numbers of 0.1.0 row by row.
- New columns: **wrong language** (the answer as a whole is in another language: the share of the language's own
  script, kana for Japanese, letters and function words for languages that share a script, Simplified against
  Traditional forms) and **Latin run** (a run of Latin-script words, or one at the edge of a line, in a language of
  another script). Both count under the thread rule and the strict rule.
- Fewer false alarms: a short Latin gloss in brackets after a word, e-mail addresses and file names, units and
  names of mathematical functions, a Hebrew or Arabic prefix written onto a name, English list words inside
  hyphenated compounds.
- Broken answers: a stretch of 20 to 600 characters repeated four times is a loop; a short loop must cover 15% of
  the answer or 300 characters.
- Controls: the language controls check the language, a tool argument in a foreign script fails, hyphen variants
  of a brand pass, and the tool controls are "n/a" for a model that was run with `--no-tools`, or when the server refused tool calls or
  could not parse the model's tool call (HTTP 5xx about the tool-call format, as llama.cpp does for some models).
- The detector imports no package: the Simplified and Traditional character table is the file `han_forms.txt`.
  0.1.0 used OpenCC when it was installed and a code-page test when not, which gave different counts.
- The stamp also records `han_forms.txt`, `eval/code_check.py`, `common_words.txt` and the runner files; `eval/tables.py`,
  `eval/intervals.py` and `eval/check_submission.py` take every number from one function (`detect.verdict`).
- `eval/validate_rules.py` and `eval/audit/VALIDATION.md`: how the revised rules were checked, what they still
  miss and what they flag wrongly. On the two sealed sets, which were scored with them only after the rules were
  frozen, 23 of 49 newly flagged answers hold a real leak; most of the others come from one prompt where the model
  adds a second version of a message in English.
