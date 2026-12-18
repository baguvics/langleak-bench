# Qwen4 experiment: the quant or the n-gram table? Rule draft 2

Written 2026-12-14, before any answer of the experiment.

> Published copy (2026-12-18): local drive paths and the names of internal review notes were removed, so this
> file's sha256 differs from the one recorded on 2026-12-16 before the first answer (a0e865b6…, recorded locally, not
> in a public commit). Nothing else was changed.
The experiment sits outside selection rule v3 and outside its k = 29.

## Question

Qwen4-35B-A3B ships every GGUF quant as two files: the weights, and a per-layer n-gram
table (`per_layer_token_embd.weight`, 20.5B values) in `-00002-of-00002`. The 0.4.1 pair
"UD-IQ3_S 69 -> ISTA GSQ-RCO IQ3_S 97 of 179" compares builds as shipped, and the two
builds load different tables (unsloth's IQ4_NL table vs ISTA's Q8_0 table). The pair
cannot say which of the two moves the leak count. This experiment holds one part fixed
and changes the other.

## What unsloth's own README says (rev 3260a77d, engram/README.md)

- The table exists at four precisions: IQ4_NL, Q5_1, Q8_0, BF16.
- Every quant from UD-IQ1_S to UD-Q4_K_XL bundles the IQ4_NL table: the file with
  sha256 419b9385 is that table. So "stock table" and "IQ4_NL table" are one row, not two.
- The Q5_K quants bundle the Q5_1 table, the Q6_K/Q8_K quants the Q8_0 table (537fac73,
  the same bytes ISTA ships in ngram/).
- A table from engram/ differs from a bundled second file only in three split-header
  integers; `set_split.py` stamps it as file 2 of 2.

## Files (one repo revision, one engine build)

Repo `unsloth/Qwen4-35B-A3B-GGUF` at revision 3260a77d6f04ad2a5b227b1915b6a1d148140fad.
Engine: the wave's llama-server, build 13015 (commit db7654fe6), the wave's arguments
(`--fit on -c 16384 --jinja`), thinking off, ranked tier (180 answers + 62 controls).

Weights (first file):
| quant | file | sha256 |
|---|---|---|
| UD-IQ4_XS | UD-IQ4_XS/...-00001-of-00002.gguf | 9ac1d6d2... (full hash recorded at download) |
| UD-IQ3_S | UD-IQ3_S/...-00001-of-00002.gguf | f90fbe8b2910dab37fb5302320f68282c760370834011f3b914f07641f02380b |
| UD-IQ2_M | UD-IQ2_M/...-00001-of-00002.gguf | 8d1e8959... (full hash recorded at download) |

Tables (second file, always as `-00002-of-00002` of the quant, the way the wave ran ISTA):
| table | taken from | sha256 |
|---|---|---|
| IQ4_NL | UD-IQ4_XS/...-00002-of-00002.gguf (bundled) | 419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4 |
| Q5_1 | UD-Q5_K_S/...-00002-of-00002.gguf (bundled) | 936673997e4764f0... (full hash at download) |
| Q8_0 | UD-Q6_K/...-00002-of-00002.gguf (bundled; same bytes as ISTA ngram Q8_0) | 537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e |
| BF16 | engram/Qwen4-35B-A3B-engram-BF16.gguf_file, stamped 2 of 2 with unsloth's set_split.py | a58ad32b... before stamping; the stamped hash is recorded before the first answer |

Note: the board's old Qwen4 rows and the effort run use UD-IQ4_XS 513d029c. The HF tree API
shows 513d029c at revisions 93903a4a, 85a51187 and 00b08184 and 9ac1d6d2 from 400b9113 on
(the "Official Qwen4 MTP update" commits of 2026-12-07); UD-IQ3_S likewise 63ad2e3c -> f90fbe8b. This experiment uses
the current file 9ac1d6d2 for all rows so that every quant comes from one revision.
The two are different files; no row of this experiment is compared with 513d029c rows.
The board's UD-IQ4_XS rows (87 to 90 of 180) used 513d029c; the difference from the new
UD-IQ4_XS rows is not tested and is not read as an effect of the 2026-12-07 update. The
513d029c file stays in the E: archive (the effort run is defined on it); before
the effort run's staged copy is deleted, the archive copy's hash is checked.

## Rows

New (6):
| id | weights | table | set |
|---|---|---|---|
| x-iq4xs-iq4nl | UD-IQ4_XS | IQ4_NL (stock) | B |
| x-iq4xs-q51 | UD-IQ4_XS | Q5_1 | B |
| x-iq4xs-q80 | UD-IQ4_XS | Q8_0 | A and B |
| x-iq4xs-bf16 | UD-IQ4_XS | BF16 | B |
| x-iq3s-q80 | UD-IQ3_S | Q8_0 | A |
| x-iq2m-q80 | UD-IQ2_M | Q8_0 | A |

Reused as they are (same build, arguments, requests and scoring; run 2026-12-14):
| id | weights | table | result |
|---|---|---|---|
| qwen4-b-ref | UD-IQ3_S f90fbe8b (rev 3260a77d) | IQ4_NL (stock) | 70/180 |
| qwen4-d2 | ISTA GSQ-RCO IQ3_S 4177fa74 (rev 5ad37d06) | Q8_0 537fac73 | 97/179 (1 broken) |

## Tests, fixed now (k = 10, threshold 0.05 / 10 = 0.005)

Method as rule v3 edit 4: exact two-sided sign test on prompts (`tables.compare`),
broken answers left out of the pair, on the thread column of the 0.4.1 tables (ranked tier,
180 answers). k stays 10 if a row is not run; the pairs that lose a row are listed as not tested.

Set A, table fixed at Q8_0, quant changes:
1. x-iq4xs-q80 vs x-iq3s-q80
2. x-iq3s-q80 vs x-iq2m-q80
3. x-iq4xs-q80 vs x-iq2m-q80
4. x-iq3s-q80 vs qwen4-d2 (same table, same bit width, unsloth UD vs ISTA GSQ-RCO)

Set B, weights fixed, table changes:
5. x-iq4xs-iq4nl vs x-iq4xs-q51
6. x-iq4xs-q51 vs x-iq4xs-q80
7. x-iq4xs-q80 vs x-iq4xs-bf16
8. x-iq4xs-iq4nl vs x-iq4xs-bf16
9. qwen4-b-ref vs x-iq3s-q80 (IQ3_S weights, IQ4_NL vs Q8_0 table)
10. x-iq4xs-iq4nl vs x-iq4xs-q80 (IQ4_XS weights: the file as shipped vs the table of the board's Qwen4 rows)

Pairs 4 and 9 were fixed knowing their reused ends (70 and 97); the unknown is the new row x-iq3s-q80.

No other pair is tested. Other numbers in the write-up are descriptive and say so.

## Run rules

- Before the first answer: sha256 of this rule, queue-ngram.json and the runner, written down
  with the time (a public hash commit only with the maintainer's yes).
- Per row, before its first answer: sha256 of both staged files into the row's meta
  `files`; from the server's load log the type and size of `per_layer_token_embd.weight` and the
  number of layers `--fit on` put on the GPU. A row whose table type is not the intended one is
  stopped and reported.
- Controls are reported for every row.
- Optional, declared now, no test: qwen4-b-ref asked once more in the same session, to
  report how many of its 180 answers are identical to the earlier run and its count. Runs only
  with the maintainer's yes (about 15 minutes).

- Guard as in the wave: a row with any reasoning in the first 20 answers is held.
- Speed is recorded for every row. No 25 tok/s floor (rows go on no board), but a row
  under 5 tok/s on its speed check is not run and is reported as not run.
- Files are staged on C: (NVMe) for the run, as in the wave; E: keeps the archive.
- All six new rows run in one session, in the order of the table above, with nothing else
  on the GPU. Exception, stated in the write-up: pairs 4 and 9 compare a new row with a row
  run earlier on 2026-12-14 (same build, arguments, requests and scoring).
- The runner is wave.py with queue-ngram.json and a 5 tok/s floor for these rows (the
  wave's own floor stays 25); BF16's stamped hash is the one checked at staging.

## What gets said, whatever the result

- Results go to the site's tab "Qwen4: what moves it" and to the dataset, with these
  files and this rule; no row goes on the main board.
- A pair under 0.005 is "a difference"; a pair over it is "no difference detected on
  these 180 answers", never "no effect". With two seeds a step of less than
  about 20 answers will usually not pass the line.
- Pairs 4 and 9 share the row x-iq3s-q80 and their ends are known (70, 97). They are not a
  test between table and weights: if the new row lands in the middle, neither step passes
  although the whole did. For both steps the change is printed with its 95% range, and the
  sentence is: "of the N answers between the two builds, a lie on the table step and b on the
  weights step; step X is under the line / neither step alone is". A step that passes is said
  to go "with the weights file" (pair 4: the files differ in more than the quant method:
  calibration, tensor choice, possibly the official weights' revision) or "with the table"
  (pair 9), never "with the quant method". One quant, one model, one engine: the write-up does
  not generalise beyond Qwen4-35B-A3B on llama.cpp.
- The 0.4.1 sentence on the ISTA pair stays; the experiment's result is added next to it.

## Prep record (2026-12-14 17:46 UTC+1, no answer yet)
All archive files checked against the HF sha256 (local log): UD-IQ4_XS 9ac1d6d2, UD-IQ3_S f90fbe8b, UD-IQ2_M 8d1e8959, tables IQ4_NL 419b9385, Q5_1 93667399, Q8_0 537fac73, BF16 a58ad32b.
BF16 stamped 2 of 2 with unsloth set_split.py: sha256 2cf77ce1e61964fd7f6ed9e2e8a478f2ee01ecb8a1ec0a589946b824c73cefc0. It is NOT equal to ISTA's ngram BF16 (7acac59c...); the two files differ somewhere (header or data, not checked). The experiment uses the unsloth file; the difference is stated, no claim that the two BF16 tables are the same.
Rows staged locally; nothing started; GPU not used.

## Changes before the first answer (2026-12-16, maintainer's go to run; no answer yet)
- Order: x-iq4xs-bf16 moves to the end (C: has 28 GB free after other work; BF16 needs ~62 GB staged plus a 10 GB margin). The other five rows keep the table's order. If C: cannot hold the BF16 row when its turn comes, it is reported as not run for space, k stays 10, pairs 7 and 8 listed as not tested.
- Table check as built: before each row, the runner reads the type and size of per_layer_token_embd.weight from the staged second file (gguf-py, llama.cpp-contrib) and hashes both staged files; a wrong type or hash fails the row before the server starts. This llama-server build does not print the layer split at its default log level, so VRAM used after load is recorded instead of the layer count.
- The optional repeat of qwen4-b-ref is not run (not asked for).
- Runner: wave.py with WAVE_QUEUE=queue-ngram.json (per-row speed_floor 5, table_type); guard.py follows the same queue file.
