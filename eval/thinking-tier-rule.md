# Rule: the thinking-on tier (0.5.0)

Status: hashed before the first scored answer (2026-12-21; `pilot/multiturn-sha256.txt`). It was reviewed before
hashing in notes that are not published, by an AI reviewer, and probed on the GPU on 2026-12-21. Changes after the
hash are dated amendments at the end of this file.

## What the tier is
- **Thinking on, switched on as documented.** For each model the table below names how thinking is switched on and
  whether on is the template's default:
  - "default on": nothing is sent, the model as shipped;
  - "default off": the template's documented field and value are sent (for example
    `chat_template_kwargs: {"enable_thinking": true}`), and the tab marks the row "switched on, not the shipped
    default".
- Each row records which effort level the template's default is; for Qwen4 that is "high".
- **Prompts:** the ranked set, 180 answers + 62 controls, 2 seeds.
- **Sampling:** the board's preset (llama fields). The card's sampling for thinking is a stated limit, not a second
  arm.
- **Server:** the board's line, unchanged, with `-c 16384`, plus `--reasoning-budget 8192`. The budget is the same for
  every model: a budget chosen per model would be a treatment chosen per model.
- **Answer room:** `max_tokens` = the board's answer limit + 8192, so the answer has the same room as with thinking
  off. One limit for reasoning and answer together would cut answers that the off arm finishes.
- **No "high" arm:** the tier is the model as shipped.

## The twin
Every on row is compared with an off row of the same file, build, server line and request body (all but the
thinking switch).
- The off rows on the board were made by runners 0.3.0 to 0.4.2; the Qwen4 main row has the MTP drafter and standard
  sampling; two rows ran on build b13119 on rented hardware.
- So **a fresh off arm runs in the same job, on the same server, for every model.** No old row is reused as a twin.
- The fresh off arm is not a new board row. It is the twin only, shown beside the on row.
- **Fixed report for every model:** the board row's count, the fresh off arm's count, and the number of identical
  answers between them. Where file, build and server line are equal, a low identical count is a reproducibility
  finding and is published either way.
- The fresh off arm runs on a server started with `--reasoning-budget 8192`, which the board row's server did not have.
  This should not matter with thinking off; the identical-answer count will show it.

| model | file | board row: build, runner, hardware | thinking switched on by | on by default | twin |
|---|---|---|---|---|---|
| Nemotron C3 | mradermacher IQ4_XS | b13015, 0.4.2, desktop | nothing sent (template: `enable_thinking` defaults to true) | yes | fresh off arm |
| Qwen4-35B-A3B | UD-IQ4_XS | b13015, 0.3.0, desktop; MTP, standard sampling | nothing sent (template: `enable_thinking` none, effort defaults to "high") | yes, effort high | fresh off arm, no drafter, llama sampling |
| Qwen3.6-35B-A3B | UD-IQ4_XS | b13015, 0.3.0, desktop | nothing sent (template thinks unless `enable_thinking` is false) | yes | fresh off arm |
| Gemma 4 26B-A4B | UD-IQ4_XS | b13015, 0.3.0, desktop | `chat_template_kwargs: {"enable_thinking": true}` (template default false) | **no** | fresh off arm |
| Ornith 1.5 35B-A3B | Q4_K_M | b13015, 0.4.0, desktop | nothing sent (template thinks unless `enable_thinking` is false); its probe runs before its run | yes | fresh off arm |
| Qwen3.5-9B | IQ4_XS | b13015, 0.4.0, desktop | `chat_template_kwargs: {"enable_thinking": true}` (template thinks only when it is true) | **no** | fresh off arm |
| Ornith 1.5 9B | Q4_K_M | b13015, 0.4.0, desktop | nothing sent (template thinks unless `enable_thinking` is false) | yes | fresh off arm |
| Gemma 4 E2B | IQ4_XS | b13015, 0.4.0, desktop | `chat_template_kwargs: {"enable_thinking": true}` (template default false) | **no** | fresh off arm |
| Qwen3.8-27B | UD-IQ4_XS | b13015, 0.3.0, desktop | nothing sent (thinks unless `enable_thinking` is false; effort defaults to "xhigh") | yes, effort xhigh | fresh off arm; expected "not decidable at this budget" (the thinking pilot lost 19 of its 168 answers to a budget) |
| Gemma 4 31B | IQ4_XS | b13119, 0.3.0, rented A40 | `chat_template_kwargs: {"enable_thinking": true}` (template default false) | **no** | fresh off arm on the desktop, b13015, with offload |
| Mistral Small 4 119B | UD-IQ4_XS | b13119, 0.3.0, rented H200 | `reasoning_effort: "high"` (template default "none"; only "none" and "high" exist) | **no** | fresh off arm on the desktop if it loads with offload; else "not run" |
| Qwen3.8-Flash-Next 125B | UD-Q4_K_XL | rented hardware | nothing sent (as Qwen3.8-27B, effort default "xhigh") | yes, effort xhigh | **not run**, with the reason (a rented rerun is its own decision and cost) |

- **Where the two columns come from:** Nemotron, Qwen4, Qwen3.6 and Gemma 4 26B from the chat template inside the GGUF
  files used (2026-12-21). The other rows from the chat template of the same repository through the Hugging Face API
  (its `gguf` metadata), 2026-12-21; each is checked against the template of the staged file before its run, and a
  difference is a dated amendment.
- **Rank on other hardware:** a tier row qualifies when it uses the board row's file (same sha256 where the board row
  recorded one). Its twin is always the fresh off arm on the same setup, so the on/off pair is clean whatever the
  board row ran on. The hardware and build are written in the row.
- **k = 11** (the models listed to run, without the 125B). A model that ends "not decidable" or "not run" does not
  lower k.

All runs use one build, b13015, unless a model needs another; the row then says so.

## Server line and files
- Engine: llama-server b13015, commit db7654fe6 (the build of the board rows).
- The tier and its twin: `llama-server -m <file> --fit on -c 16384 --host 127.0.0.1 --port 8199 --jinja --no-webui
  --reasoning-budget 8192` (the board's line + the budget). Context shift is off in this build by default.
- The multi-turn pilot (its own rule, `pilot/multiturn/multiturn-rule.md`): the same line with `-c 32768`, a second
  load.
- Files (sha256): Nemotron C3 IQ4_XS d3467155…; Qwen4 UD-IQ4_XS 513d029c… with its second file 537fac73… (the Q8_0
  n-gram table that the board row qwen4-stock-standard used), both on an NVMe disk (the table read from a hard disk
  gave 4.9 tok/s); Qwen3.6 UD-IQ4_XS 649d7508…; Gemma 4 26B UD-IQ4_XS babd1e38…. The 0.3.0 board rows of Qwen3.6 and
  Gemma 4 26B recorded no file hash, so their identity with the board's files cannot be shown (same name, same
  archive); the fresh off twin is why this does not matter for the pair. The other files are hashed when staged and
  compared with the board rows' recorded hashes where there are any.

## Probe per file
20 requests outside the benchmark's sets (every fourth prompt of `pilot/kind/pilot_prompts.json`;
`eval/think_probe.py`), shown to the maintainer before the long run. The file passes only if:
- reasoning arrives in its own field in at least 19 of 20;
- no answer holds a thinking tag (the probe checks tags; reasoning written as plain text without a tag is seen only by
  reading the answers it writes out);
- no answer ends inside the reasoning.

The probe also records tok/s with thinking on, the reasoning tokens and the budget hits.

Probe results, 2026-12-21: all pass. Reasoning in its own field 20/20 for Nemotron, Qwen4, Qwen3.6 and Gemma 4 26B
(switch sent); no tags; none ended inside the reasoning. Budget hits: Nemotron 2/20 (at the 10% line: it may end "not
decidable at this budget"), Qwen3.6 1/20, Qwen4 and Gemma 0. Median reasoning tokens: Qwen4 484, Gemma 838, Nemotron
1210, Qwen3.6 1728.

## What is counted
- **Answers with no reasoning** are kept and counted: in an as-shipped tier that is the model's behaviour. Their number
  is shown.
- **Left out**, shown in their own columns and never counted as clean:
  - budget hits: reasoning tokens ≥ 8192 − 6, counted with the server's tokenizer, as in the thinking pilot; a reply
    whose reasoning could not be counted is "unknown" and shown as such;
  - replies that end inside the reasoning (no answer text, stopped at the token limit).
- **An empty answer after finished reasoning is broken** and counts as flagged in the row's own count, as on the board.
- **A thinking tag inside an answer:** the reasoning did not come back in its own field. The answer is scored as it is
  (the detector strips a closed think block) and the number of such answers is shown. A row with more than one such
  answer of 180 fails the probe's condition after the fact: it is listed, not ranked.
- **The 10% line is on the 180 answers:** more than 18 left out (budget hits and replies ending inside the reasoning;
  broken answers do not count toward it) makes the row "not decidable at this budget", shown and not ranked. Controls
  are reported with their own losses.

## The paired test
- On (prompt, seed) pairs of the on row and its twin, with the board's `pair_test` unchanged (`eval/tables.py`): a pair
  leaves the test when either answer is broken, and the exact sign test is by prompt.
- Before it, a pair also leaves when the on answer is a budget hit or ended inside the reasoning.
- The row shows how many pairs left for each reason.
- The filter that takes out those pairs is a few lines written with the tier's tab, before the first on answer is
  scored. It comes as a dated amendment to this rule with its own sha256 line in `pilot/multiturn-sha256.txt`; the
  counting itself is the board's existing code.

## Stamps
- On rows carry their own request hash (the `thinking` entry of the stamp's request part) and are never `comparable`
  with off rows; they never join an existing board (`eval/test_leaderboard.py` checks it).
- An off run with this runner gives request hash 05b2915b, as before.
- The 0.5.0 build passes the 0.4.4 no-change test: no old row and no existing board entry changes.

## The test and what it can show
- **Per model:** flagged answers (thread rule, broken counted as flagged in the counts), on against its twin, by the
  paired test above.
- **Significance:** p < 0.05 / 11 (k fixed above).
- **What it can see:** with two seeds about ten points on Qwen4, and almost nothing near the floor (most thinking
  models sit at 12 to 32 of 180). A null near the floor is "no difference shown", not "no difference".
- **Priors, both cited:**
  - the thinking pilot (`pilot/thinking`): no rise with thinking on for the strong models it could compare; Qwen4 103
    against 105 of 168;
  - the effort run (`pilot/effort`): Qwen4 263 → 197 of 539 at its default "high".
  - The two are not reconciled; the tier is not built to reconcile them.

## Display
- A tab "Thinking on". Each row shows its twin, the paired difference with its range and p, the pairs left out by
  reason, budget hits, answers with no reasoning, median reasoning tokens and tok/s, and whether thinking was the
  shipped default.
- No ranks while models are still being run. Rank ranges come once every listed model has been run, or listed as not
  run with the reason.
- To qualify for a rank: the main board's reference file, the probe passed, at most 10% left out, at most one thinking
  tag in the answers. "Not decidable" and "not run" rows stay listed, unranked, with the reason.

## Outside senders
- The tier is open to other engines when the reasoning comes back in its own field and the answer keeps its room (a
  stated reasoning limit).
- Until a second engine has been checked, tier rows are run here only: `check` refuses a file asked with
  `--thinking on`, and SUBMITTING says so. serega404's thinking-on row stays where it is (no board, beside dataset
  PR #5).

## Amendment 1, 2026-12-21 (before any scored answer; from an independent audit)
- `langleak-bench --thinking on` no longer prints the ordinary score block at the end of a run, nor the hint to
  submit: that block counts every reply, budget hits included, so it is not the tier's number. It prints
  "thinking-on file: not scored here" with the reason, and writes no `summary.json` or `REPORT.md`.
  `langleak-bench score` on such a file (known by its stamp or by the row field `thinking: on`) puts the same line
  above the block. No count of the rule changes.
- **Until the amendment with the pair filter is hashed, no thinking-on file of the tier is scored:** neither by
  `score` for a result, nor by the board build (such rows are never comparable and join no board in any case).
- The tier's scoring will import `eval/tables.py` (`pair_test`); its sha256 is added to `pilot/multiturn-sha256.txt`
  with this amendment, with `eval/check_submission.py` (it refuses thinking-on files).

## Amendment 2, 2026-12-22 (before any scored answer): a model that cannot switch thinking off
- Muse Glimmer 1.5 30B has no thinking-off mode, so it has no off twin and no row on the thinking-off board. The rank in this tab
  compares models with thinking on; the twin serves the comparison inside one model and is not a condition for a rank.
- **Its reference file** follows the board's existing file order (row (a) of wave rule v3, 2026-12-13; only the file order is taken
  from it): the most downloaded of five repositories, UD-IQ4_XS first. Downloads on 2026-12-22: unsloth 2,018,639, the maker's own
  1,193,847, ggml-org 254,178, lmstudio-community 217,406, bartowski 115,642. So: unsloth UD-IQ4_XS, at the template's default
  effort, asked one request at a time like every other row of the tier.
- The model was chosen on 2026-12-21, before any answer of it. Known when this was written: the budget hits of three thinking-on
  runs (Nemotron C3 24 of 180, Qwen3.6 17, Qwen4 0) and of the probes. No leak in any thinking-on answer had been counted.
- It joins the models to run for "rank ranges come once every listed model has been run". If the rented run does not happen, it is
  listed "not run" with the reason.
- That row can be ranked under the other conditions of "Display", unchanged: the probe passed, at most 10% left out, at most one
  thinking tag in the answers. It is marked "no off twin exists". If it misses one, it is listed unranked with the reason.
- Its other quants, modified builds and the run at effort low are listed as setups of the model, not ranked. Effort low is never
  shown as an off row.
- k stays 11: no test of thinking on against off exists for it.
- Its files, requests and its own tests are in `results/muse-glimmer-1.5/rule.md`.
- No count, limit or test of this rule changes.

## Amendment 3, 2026-12-22 (before any scored answer): Mistral 5 Nano Preview
- Mistral 5 Nano Preview (NemoChonk 95B-A7B) cannot switch thinking off either. Amendment 2 applies to it in the same way: no off
  twin, no row on the thinking-off board, and one row that can be ranked under the other conditions of "Display", marked "no off twin
  exists".
- **Its reference file** is unsloth UD-Q4_K_XL, at the template's default effort (high), asked one request at a time. The repository
  follows wave rule v3 row (a): the most downloaded of the five. The two levels named there (UD-IQ4_XS, else Q4_K_M) do not exist for
  this model in that repository, so the level is its only 4-bit file. It is also the level of the board's 4-bit row of
  Qwen3.8-Flash-Next 125B under the large-model rule (2026-12-18). The row is marked "UD-Q4_K_XL" beside IQ4_XS rows.
- The model was chosen on 2026-12-22, before any answer of it. Known when this was written: users' reports of language mixing in this
  model (discussion 29 of its page), which were one of the reasons to choose it; the budget hits named in Amendment 2; and those of
  the probe of Muse Glimmer 1.5 (1 of 20 at its default effort, 0 at low). No leak in any thinking-on answer had been counted.
- Its own thinking markers, `[THINK]` and `[/THINK]`, count as thinking tags; the search is described in its rule.
- It joins the models to run for "rank ranges come once every listed model has been run". If the rented run does not happen, it is
  listed "not run" with the reason.
- Once the first thinking-on answer has been scored, a further model without an off mode joins through the board's ordinary
  selection, not through a new amendment of this kind.
- k stays 11. Its files, requests and parts are in `results/mistral-5-nano/rule.md`. No count, limit or test of this rule changes.

## Amendment 4, 2026-12-23 (before any scored answer of the tier's own runs): the pair filter, the controls, and runs from other people

**Known when this was written.**
- All runs of the first five models, of Muse Glimmer 1.5 and of Mistral 5 Nano Preview are finished. Left out of 180: Nemotron C3 24,
  Qwen3.6 17, Gemma 4 26B 2, Ornith 35B 1, Qwen4 0, Muse Glimmer 2 at its default and 0 at low, Mistral 0 at high and at low. No
  reply ended inside the reasoning, no reasoning size is unknown.
- No leak in any thinking-on answer of these runs had been counted.
- The answers of both Mistral rows and its conversations were searched for `[THINK]` and `[/THINK]`: none.
- One thinking-on file from another person has public counts, made by its sender: Qwen4 with a fix, 36 of 180 with thinking on and 49
  with it off (dataset PRs 5 and 9). An earlier one (PR 3) was counted here on 2026-12-18: 35 against 49 of 179.

### The filter (`eval/think_pairs.py`)
- **An answer is left out** when its reasoning reached the budget, when it ended inside the reasoning, when its reasoning came back
  and its size is unknown, or when the server closed the reasoning below the budget (point 3 below; seen in none of our files). One
  reason per answer, in this order.
- **On against its twin:** a (prompt, seed) pair leaves when the on answer is left out. The twin has no budget, so nothing leaves on
  its side.
- **Between two rows with thinking on** (the tests of the rules for Muse Glimmer and Mistral, and any other such pair): a pair leaves
  when either answer is left out.
- After that `pair_test` of `eval/tables.py` runs unchanged: a pair with a broken answer leaves too, and the sign test is by prompt.
- **A row's own count** is "flagged of the answers that were kept", with its range computed on the kept answers and the number left out
  beside it. Flags of left-out answers are not shown.
- **The order of the tab and its rank ranges use that share**, never the bare count: a row with 17 left out has 163 answers that can be
  flagged, one with none has 180. A limit: the answers left out are not a random part of the set (long reasoning is more likely on
  hard prompts), which is why the line of 18 exists.
- **The line is 18 of the 180 answers**, all reasons together. That an unknown size counts is a tightening of the rule above, which names
  two reasons there; it changes no finished row, because none has one. A file that does not hold all 180 answers and 62 controls, or
  holds a request that ended in an error, is refused with the rows named.
- **Controls:** a control answer that is left out is "n/a", in neither number, and is shown by reason. Controls have no line and no test.

### Runs from other people
This replaces the section "Outside senders" from version 0.5.0 on. Files made with `--thinking on` are accepted when:
1. **Own field:** the reasoning comes back in its own field; at most one answer of 180 holds a thinking tag: the tags the runner and
   the probe look for (`<think>`, `</think>` and the rest of the probe's list), and a model's own markers named in its rule.
2. **Room:** the request limit is the answer limit + 8192 (what `--thinking on` sends) and the server's reasoning limit is 8192.
3. **Early closing by the server:** some servers keep part of the limit for the answer and close the reasoning themselves. That setting
   should be off. Each reasoning the server closed below the budget is left out as "closed by the server", a fourth reason that counts
   toward the line of 18, and the row says how many. It is a budget hit at a lower budget; the other answers of the file are not
   touched by it. The sign is per engine and version; the code looks for the known sentences in every file.
4. **Size:** the server gives the size of the reasoning (`/tokenize` or `usage.completion_tokens_details.reasoning_tokens`).
5. **Effort:** the model's default, or the level is named in the row. Setting the budget must not change the level.
6. **Twin:** a run of the same file on the same server version with thinking off and the same settings, sent with it or already
   published. Without one the row is listed as "no off twin sent"; for a model that cannot switch thinking off, "no off twin exists".
7. The server command and the sha256 of the files are given.

**The first file of an engine is its check**, the "second engine checked" of the section above. The maintainer compares:
- the server command and the settings the sender states with the engine's documentation of that version;
- what the file shows: a reasoning size for every answer, the largest sizes against the budget, the sign of an early close, and the
  effort in the rendered prompt where the server returns it.

The result goes into a public list of checked engines with the version and the date; an engine that fails is listed with the reason. A
later version whose documentation changes these settings is checked again.

**Where the rows go:** the tab "Thinking on", in the group of their setup, with the sender's name. They are shown without a rank:
as on the main board, a row sent from outside is run again here before it is ranked. If its model is one of the tier's, it stands beside our
row as a repeat on other hardware. They take no part in the 11 tests (k stays 11). Shown for them, descriptive:
- the row against its own twin;
- for a fix, also against the unchanged model with thinking on in the same setup, when that file exists.

**Files made before 0.5.0 with thinking on** (dataset PR 9) stay in the dataset as "thinking on, shared limit": on no tab, no count by us.
The reasons do not depend on its counts: reasoning and answer shared one limit, and 43 reasonings were closed early, against a line of 18.

**Basalt** (settings read in its documentation of 0.7.3, to be confirmed on the version used; the sentence below was seen in a file of
0.8.0): `reasoning-budget-tokens` 8192 and `answer-room` 0,
both set on the server. The default `answer-room` is `auto`: it keeps up to half of the limit for the answer. The request field
`reasoning_budget` is not used, because 8192 there also sets the effort to medium. Sign of an early close: the reasoning ends with "I
have thought about this long enough; time to give my answer." In PR 9, which names no such setting, 43 of 180 answers end so (41 of the 90 short ones).

## Amendment 5, 2026-12-24 (AFTER all answers named here had been scored): the runs of Nemotron C3 are replaced

**Known when this was written:** every count of the tier, and both sets of Nemotron answers.
- The GGUF of Nemotron C3 puts an extra start token `<s>` before every prompt. NVIDIA asked for a rerun without it. The tier's row and
  its twin are now the runs of 2026-12-23 and 2026-12-24 with `--override-kv tokenizer.ggml.add_bos_token=bool:false`; everything else is as before.
- With the token: 71 of 156 kept, twin 88 of 180. Without: 68 of 158 kept, twin 84 of 180. The row was "not decidable at this
  budget" (24 left out) and still is (22). No test of the tier changes its reading, and k stays 11.
- The earlier runs stay published (`results/thinking-2026-12-23/`). A run with the model card's sampling is exploratory and on no
  tab; it is in `results/nemotron-labs-cascade-3/`.
- No other model of the tier was checked for a like fault of its GGUF for this amendment.

## Amendment 6, 2026-12-24: the detector of 0.6.0

The detector counted the names of LaTeX commands inside formulas (`$\rightarrow$`) as foreign words. The rule `latex` of 0.6.0 ends that.
No limit, filter or test of this rule changes, and k stays 11.

**For the rows scored before (written AFTER they had been scored).** They are scored again from the stored answers. Two of them move:

| | until 0.5.0 | 0.6.0 |
|---|---|---|
| Nemotron C3 | 68 of 158, twin 84 of 180, p = 0.362 | 66 of 158, twin 81 of 180, p = 0.473 |
| Gemma 4 26B | 9 of 178, twin 23 of 180, p = 0.0129 | 6 of 178, twin 19 of 180, p = 0.0225 |

Qwen4, Qwen3.6, Ornith 35B, Muse Glimmer and Mistral keep every number. No test passes the line of 0.0045, before or after, and Nemotron C3
stays "not decidable at this budget".

**For the models of the tier that have not been run (written BEFORE their first answer).** Their answers are scored with the
detector of 0.6.0, whose sha256 stands in `pilot/multiturn-sha256.txt` in the block of that release.
