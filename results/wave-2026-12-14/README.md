# The wave of 2026-12-14 (release 0.4.1): record of the rules, the rows and the tests

This folder is the record of one batch of rows: 40 result files of 8 models: 37 drawn by a selection rule that was written
before the list was drawn and before any download, and 3 added outside it. The answer files are in the folders of the models
(`results/<model>/wave-2026-12-14/`), the tables with the paired tests in the `README.md` of each model folder, and
every row is in `leaderboard.json` and the CSV. 19 of the 40 are on a board (row a of the four new models on the main
board; those and the 3-bit, 2-bit and QAT rows on the quants boards); the other 21 are on none: the 15 modified third-party
builds, the three rows outside the rule, the fresh reference row and the two Basalt rows. Nothing here changes the prompts, the seeds, the detector
or any number the package prints. The version is raised to 0.4.1 because `eval/tables.py`, which the package ships, gains table
modes; the stamp does not hold that file, so every row of 0.4.0 stays comparable.

| File | What it is |
|---|---|
| `selection-rule.md`, `list.md` | the first rule (5 models) and the list it drew, kept as written |
| `selection-rule-v3.md`, `list-v3.md` | the rule that replaced it (8 models, up to 6 rows each) with its dated edits, and the list it drew |
| `base-walk.txt` | the walk of the saved listing, repository by repository, to the base models |
| `hf-listing-2026-12-13.json`, `hf-gguf-pop-2026-12-13.json` | the two saved listings of the Hugging Face API: the draw |
| `reserve-gemma-4-e2b-it.md` | the rows of the reserve model that took Inkling-2-Mini's place |
| `ROWS.md`, `rows.json` | every row of the queue: repository, revision, files with sha256, licence field, engine, arguments, speed, result file or reason |
| `pairs-list.json` | the list of pairs as written, with k = 29, before the first p-value |
| `pairs-result.json`, `pairs-result-first-run.json` | the tests, as the tables print them (`python -X utf8 eval/tables.py --wave-json results/wave-2026-12-14/pairs-result.json`), and the first run of the pair list. Since 0.6.0 the first file is scored with the detector's rule `latex`; the first run is kept as it was made. Six of the 33 pairs have other numbers, no verdict changes |

## The rules

- **First rule, 2026-12-13** (`selection-rule.md`): the first five 2026 repositories of the 300 most downloaded
  text-generation GGUF repositories that pass six conditions. It drew five models (`list.md`). It was replaced the same
  day, before any download or run.
- **Rule v3, 2026-12-13** (`selection-rule-v3.md`): a walk of the saved listing of 846 repositories (downloads, trending,
  likes) to the first eight base models that are chat models, original releases, run on the machine (16 GB VRAM, 32 GB
  RAM) and reach 25 tokens/s; up to six rows per model (4-bit, 3-bit, 2-bit, a modified build, another engine). The
  list it drew is `list-v3.md`; the walk is `base-walk.txt`.
- **Dated edits of rule v3**, all before the rows they concern: edit 1 (2026-12-13, after the base models were walked, before any
  row file was chosen): row a reads IQ4_XS first, and the source order of rows b and c is made explicit; edit 2
  (2026-12-13): the speed floor is per row, and an internal check of five rows comes first; edit 3 (2026-12-13, before any
  download): row d is split into d1 and d2, and a QAT-based d1 gets the maker's plain QAT row as its pair; edit 4
  (2026-12-14, before any p-value): the paired test, the threshold p < 0.05 / k, the broken answers counted apart, and the
  baselines (see below).
- **Later dated notes** are at the end of `selection-rule-v3.md`: the paired test was carried out at the level of
  prompts; the source of the builds for the reserve model was widened; the first reference of one pair was replaced; three
  rows were added outside the rule.
- **Every started row is listed.** The rows that were not run are listed with their reason; two runs that were made with
  thinking on by mistake are listed under Inkling-2-Mini, without numbers.

## What was drawn, what was not run, what was added

1. **Eight base models were taken** by the walk: Qwen4-35B-A3B, Qwen3.8-27B, Inkling-2-Mini, Gemma 4 26B-A4B,
   Ornith-1.5-9B, Ornith-1.5-35B-A3B, Qwen3.6-35B-A3B, Qwen3.5-9B. Qwen4, Qwen3.8, Gemma 4 26B and Qwen3.6 were already
   on the board with their row a; those rows were not asked again.
2. **Qwen3.8-Flash-Next was skipped** by rule 3: the smallest public GGUF files are 66.4 GB (unsloth UD-IQ1_S, and ISTA's
   GSQ-RCO Q2_0 at 66.4 GB; AtomicChat's AD-IQ4_XS is 84.9 GB), and the machine has 16 GB of VRAM and 32 GB of RAM.
3. **Inkling-2-Mini: six rows were not run.** The chat template of the model has no switch for thinking: it reads a
   reasoning effort (default 0.9) and ignores `enable_thinking`. With its lowest effort level (`reasoning_effort` none)
   20 of the first 21 answers still held reasoning, so the model cannot be asked with thinking off in the way every other
   row is asked. Two runs (unsloth UD-IQ4_XS on llama.cpp, and the Basalt pack) were made with thinking on by mistake,
   before this was found, and one run with effort none was stopped after 21 answers. All three are listed here and are
   in no table; no number of them is quoted.
4. **Reserve: gemma-4-E2B-it** took its place, by the order of the reserve list (`reserve-gemma-4-e2b-it.md`): five rows,
   a to d2, no Basalt pack exists.
5. **`qwen38-d1` was not run**: 23.9 tokens/s at the start of the row, under the floor of 25, "considered separately".
   **`qwen38-e` was not run**: the Basalt pack needs 16 GiB of weights on a 16 GB GPU and ran out of device memory.
6. **Gemma 4 26B-A4B, Basalt pack:** the first attempt with `--kv int8` did not start (the pack refuses int8); the row
   is the rerun with `--kv fp8`. The other Basalt rows ran with `--kv int8`.
7. **A row was added to the template:** the maker's plain QAT Q4_0 file of Gemma 4 26B-A4B, as the pair of the
   HauhauCS build, which is built on QAT weights (edit 3).
8. **A fresh reference row was added:** the unchanged Qwen4-35B-A3B at UD-IQ3_S, with the wave's server and no
   speculative decoding, because the first test of the ISTA GSQ-RCO IQ3_S pair used the board's UD-IQ3_S row, which had the
   native MTP head and was asked in another session (rule edit 4: otherwise that model gets one fresh reference row
   first).
9. **Three rows were added outside the selection rule, 2026-12-14:** nokeepai's Unbound build of Qwen4-35B-A3B, v1.4 as
   a llama.cpp file (`nokeepai/Qwen4-35B-A3B-Unbound-GGUF`, revision 5602bf05) and as a Basalt pack
   (`nokeepai/Qwen4-35B-A3B-Unbound-Basalt`, revision 379b0924), and the Basalt pack of v1.3 (the file's sha256 equals the
   public file at revision d17bcfa05eb10dda63f676a9b17f75013cbd5d5b, which was read from the public repository; the run
   used a local copy of that file). They are in the Qwen4 table, under the AtomicChat row, labelled "(outside the rule)", are not
   ranked, are on no board of the leaderboard (they are in `leaderboard.json` and the CSV), and are compared with the
   unchanged model descriptively, outside the count of pairs. Outside the selection rule: added because its authors say it
   fixes wrong-language replies, so not a neutral pick.

## How the rows were asked

Benchmark 0.4.0 (`langleak-bench` with the stamp 2), ranked tier: two seeds of 90 prompts (180 answers) and 62 control
requests; one local llama.cpp build for every llama.cpp row (b13015, commit db7654fe6), `llama-server --fit on
-c 16384 --jinja --no-webui`, no speculative decoding; the llama.cpp sampling fields; thinking switched off through
`chat_template_kwargs` and checked on every row afterwards (0 of 242 requests with reasoning in the 40 files; no row
carries thinking tags). The Basalt rows ran on Basalt 0.7.3 (`--kv int8`, `--reasoning-effort none`); the server
answers like llama-server, so the run record names the server kind llama.cpp, and the rows say Basalt. Each result file
passed `langleak-bench check`, which wrote the `.meta.json` next to it; the repository, revision, file sha256, server
arguments and speed are in its notes and its file list. The wave runner's copies of the weights files were deleted after each run.

The four models that already had a row on the board (Qwen4-35B-A3B, Qwen3.8-27B, Qwen3.6-35B-A3B, Gemma 4 26B-A4B) are
compared with that row. It was asked on 2026-12-10 with benchmark 0.3.0 (stamp 1; the board's code finds the requests
the same as those of 0.4.0), in another session (their run records name the same llama.cpp build as this wave), no speculative decoding
(the Qwen4 UD-IQ3_S and UD-IQ2_M board rows had the native MTP head), and it is scored again with the detector of 0.6.0.
Each table says this.

## The paired tests

Rule edit 4: the exact sign test on prompts of `eval/tables.py` (`compare()`), the board's own test, on the answers given
in both rows of a pair; an answer that is broken in either row is left out with its partner in the other row, and the
number left out is printed; a difference is named only where p < 0.05 / 29 = 0.0017 (k = 29 pairs, written down in
`pairs-list.json` before the first p-value). Everything else reads "no difference found", with p printed. Two seeds
only show large differences. Modified builds are named by build, never by what was done to them; no sentence says
which change in the weights causes a result.

**Of 29 pairs, 3 show a difference:**

- Gemma 4 E2B, one repository: the UD-Q2_K_XL file had more flagged answers than the IQ4_XS file: 46 against 14 of 178.
  The other six 4-bit against 2-bit pairs show no difference, so this is not read as "2-bit files leak more".
- Qwen3.5-9B: the Q2_0 file of Ternary-Bonsai-2-9B had more flagged answers than the UD-IQ3_XXS file of the unchanged
  model: 42 against 16 of 171; 7 of its answers were broken. The two are at different bit levels and the build is a
  retrained ternary model, so the pair shows the two files, not a method.
- Qwen4-35B-A3B: ISTA-DASLab's GSQ-RCO IQ3_S build had more flagged answers than unsloth's UD-IQ3_S: 97 against 69 of
  179 (two seeds, detector counts). The two files ship different n-gram tables (the GSQ-RCO build a Q8_0 table, as its
  card says), so the cause is not separated: this compares the builds as shipped. Both tests of this pair are printed:
  the one of the pair list against the board's older UD-IQ3_S row (67 against 97 of 179, p 0.00094, made first) and the
  one against the fresh reference row (69 against 97 of 179, prompts 11 fewer and 34 more, p 0.00082); the reference
  was made anew because the older row had another set-up (see above). k stays 29: it is the same pair with its base
  replaced, decided before the fresh p-value was known.

**Broken answers.** The 2-bit finding is the broken count, not the leak count: Ornith-1.5-9B IQ2_M has 48 of 180 answers
broken (and 48 cut by the token limit), Qwen3.5-9B UD-Q2_K_XL has 15 (and 16 cut). The pairs against their 4-bit rows
leave those answers out; a lower flagged count in the rest is not a finding about leaks.

**Method note.** McNemar's test on single answers (prompt and seed) would call the same three pairs a difference and
one more, Qwen3.5-9B IQ4_XS against UD-Q2_K_XL (22 against 5 of 165, p 0.0009), which is not stated for the reason above.
The test used is the exact sign test on prompts, each prompt counted once whatever its two seeds did.

**Controls.** Rows at 55 to 59 of 62 controls are in the tables with the ids of the failed controls. Most are language
controls (`c_zh_simplified`, `c_ko_from_ja`, `c_zh_from_*`) and names controls (`c_brands_*`); six rows lost one tool
control (`c_tool_*`) each, which is not a language finding.

**What was not read.** The procedure of the benchmark reads the flagged answers of a row that is under 5% of 180. No
row of this wave is under the line, and no flagged answer of the wave was read: every number is a count of the detector.
Three rows are close to it (Qwen3.8-27B UD-IQ3_XXS 9 of 180, Qwen3.5-9B d1 10, Qwen3.6-35B-A3B d1 11) and say so.

## On the leaderboard

The 40 files are rows of `results/leaderboard_rows.json`. Official-weights rows at the reference level (row a of the new
models) are on the main board; 3-bit and 2-bit rows of the same repository, and the maker's QAT pair row, are on the
quants board; the Basalt rows are labelled with their engine and are on no comparison board. The main board is the models
themselves, run as their official card says, so the 15 modified third-party builds, the three rows outside the rule and
the fresh reference row are on no board (they are in `leaderboard.json` and the CSV and in the per-model tables, without ranks). Inkling-2-Mini is not on the leaderboard.

## Second files of the Qwen4 GGUF rows

The GGUF rows of Qwen4-35B-A3B load a second file (the n-gram table), and the builds do not all ship the same one. From
`ROWS.md`: the fresh UD-IQ3_S reference row and the Unbound IQ4_XS row have the same second file (sha256 419b9385...);
the ISTA GSQ-RCO row ships a Q8_0 table (as its card says; sha256 537fac73...); AtomicChat's row ships its own second
file. The second file of the board's UD-IQ4_XS rows of 2026-12-10 (the no-drafter row used here included) is recorded in the
file table of the Qwen4 page: the Q8_0 table, sha256 537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e,
the same hash as ISTA's second file. For the UD-IQ3_S and UD-IQ2_M rows of that day the page records no hash. Each
pair compares the files as shipped; no cause is separated.

## Licences

The licence column of `ROWS.md` is the licence field of each repository's metadata, read on 2026-12-14. Where it says
"gemma" (the HauhauCS E2B and 26B builds and the mudler 26B build) the terms were read on 2026-12-14: Google's Gemma Terms of
Use do not mention benchmarking or the publication of results, and say "Google claims no rights in Outputs you generate
using Gemma"; they point to a Prohibited Use Policy and are stated not to cover Gemma 4, which is under Apache-2.0 (the
Gemma 4 licence page shows that text and says nothing about benchmarks or outputs either). This is a reading, not legal
advice. The answer files hold outputs and counts; no weights are published.
