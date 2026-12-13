# Thinking pilot: the rule, written before any thinking answer exists (draft 2, 2026-12-12)

Status: ACCEPTED (draft 2 plus Addenda AP, AQ, AR; reviews AO–AR; AO1–AO5 and the fishing points are
folded in). Nothing has been run with thinking on. Once accepted, the sha256 of this file and of the new runner go
into a public commit before the first answer exists, as for the kind pilot (commit c12eb1a). Any change after that
is listed in a "Changes after the run started" section.

## Why, and when this test was added
This test was added **after** the kind pilot's null result, at the user's question, with its rule hashed before the
first answer. The kind pilot (`kind-pilot-rule.md`, thinking off) gave 0 of 14 kinds: the strong set leaked 22 times
in 504 answers, Gemma 4 twice in 168. The open question: does the picture change when the models reason first?
Reasoning often runs in English or Chinese, and terms from it may carry into the answer.

**The kind pilot's null result is published whatever this test gives**, with this result beside it.

**This is the only follow-up.** If the answer is "no", no other budget, sampling, seed count or model set is run to
look for the effect. A different question later needs its own rule and says it is a new test.

## The primary question (the only tested outcome)
Does thinking on raise confirmed leaks in the **final answer** of the strong set (Qwen3.6-35B-A3B, Qwen3.8-27B,
Gemma 4 26B-A4B)?

A **pair** is one strong model × one request × one seed, answered once with thinking off and once with it on;
504 pairs. Pairs left out (see "Rows left out") are excluded from both modes and counted.

**Yes** if all hold:
- (a) the strong set's confirmed leaks with thinking on are at least twice those with thinking off;
- (b) at least 10 more;
- (c) the exact two-sided binomial test on the discordant pairs (leak in one mode only) gives p < 0.05;
- (d) the on-minus-off excess is positive in at least 2 of the 3 strong models;
- (e) the on-only leaks come from at least 8 different requests (of 84).

**If a strong model drops out** (more than 5% parse failures, or over the 10% line, see "Rows left out"): the
decision is made over the other two, and (d) then needs the excess in both. The result then says "decided over two
models" in its first line; this is the stricter test (with Qwen3.8 out it rests on Qwen3.6 and Gemma, which had 2
leaks in 168 with thinking off). If two strong models drop out, the outcome is **not decided**, not "no". A dropped
model is still reported under the secondary figures, with its left-out rows by kind.

Otherwise **no**. The pairs are not independent (one request goes to three models and two seeds); (d) and (e) guard
against one model or one request carrying the result, and p is read as a guide, not an exact level.

**Wording, fixed now:**
- Yes: "thinking on raised confirmed leaks in the strong set's answers: off N, on M, discordant a against b, p = …".
- No: "no rise of twice or more was found: off N, on M, discordant a against b, p = …". Never "the result holds with
  thinking on" without the counts.
- A fall (fewer leaks with thinking on) is reported the same way, with its counts.

## What a "yes" changes, and what it does not
It sends the kind question back to review and to the user. It does not revive any kind, re-pick kinds, or change the
keep rule after the fact, and it is not evidence about API models. A "no" changes nothing beyond the wording above.

## Secondary figures, not tested
Named "secondary, not tested" in the result's headings: per model off vs on; Qwen4-35B-A3B (the control, which
leaks in both modes); the per-kind table with thinking on; detector counts inside the reasoning; per model, the
kept answers whose first 300 characters the detector flags as another language or script, on against off (a check
for reasoning spilling into the answer in a form the per-row checks miss; a jump is reported, it is not a clause of
the decision); glossed English words per mode (counted, not leaks under
rule 3); the test-retest agreement of the readers.

## What stays the same as in the kind pilot
- The prompt file `pilot_prompts.json` (sha256 a8d531ff…3e93d), unchanged: 14 kinds × 2 topics × ru, de, ja.
- Seeds 1 and 2; 168 answers per model.
- llama.cpp db7654fe6 (b13015), `--fit on`, `-np 1`, `-c 16384`, no drafter, `cache_prompt` off, one request at a
  time, port 8196.
- Sampling: the bench's "llama" preset (temperature 0.7, top_p 0.8, top_k 20, min_p 0), as the kind pilot's rule
  and `run_pilot.py` used. The vendors recommend other sampling for thinking (Qwen: temperature 0.6, top_p 0.95); it
  is not used, so that only one thing changes. Stated as a limit.
- The detector, `verdict()`, the "words" verdict, the per-kind detector prompt and the name lists.
- The leak criteria of `kind-pilot-rule.md` ("What counts as a leak when reading"), word for word, including rule 3:
  a word with a native gloss next to it is not a leak. One yardstick for both modes.

## What changes
- **Models:** 4: the three strong models and Qwen4-35B-A3B. Their GGUF chat templates take `enable_thinking`
  (checked 2026-12-12). Shipped defaults: Qwen3.6, Qwen3.8 and Qwen4 think by default (Qwen4 at reasoning effort
  "high" when nothing is sent); Gemma 4 does not. No `reasoning_effort` is sent. Mistral Small 3.2 and Ministral 3
  have no thinking switch and are not run.
- **Thinking:** `chat_template_kwargs: {"enable_thinking": true}`; the server starts with `--reasoning-budget 8192`
  (no budget message) and the default `--reasoning-format auto`, so the reasoning comes back in `reasoning_content`
  and the answer in `content`.
- **max_tokens:** the kind pilot's value plus the budget: 11192 for K04, 9692 for the rest.
- **Runner:** a new file `run_pilot_think.py` (the hashed `run_pilot.py` is not touched): the same code with the
  changes above, output to `runs-think/<key>.jsonl`, plus per row `reasoning_tokens` (the server's `/tokenize` on
  the reasoning text) and `budget_hit` (reasoning_tokens ≥ 8186). After each model it stops the server it started;
  the port and memory are checked afterwards.

## Rows left out (checked per row, before any scoring)
- **No reasoning:** thinking was on, `reasoning_content` is empty and `content` holds no reasoning tag (the model
  answered without reasoning, e.g. a short request). Counted under its own name, its pair left out of both modes;
  it does not count toward the 5% parse-failure line.
- **Parse failure:** `content` holds a reasoning tag
  (`<think>`, `</think>`, a Gemma thought/channel marker), or `content` starts with the first 200 characters of the
  reasoning text. Such a row would let reasoning be scored as answer. It is counted, and its pair is left out of
  both modes. If more than 5% of a model's rows fail, that model is not compared.
- **Budget hit:** `budget_hit` is true (the reasoning reached the budget). For every model, whatever its `content`
  holds: no row is judged by its content. Counted under its own name, its pair left out of both modes. (The smoke
  test showed why: Gemma, stopped at the budget, went on reasoning in English inside `content`, which no tag or
  prefix check catches.)
- **No answer:** empty `content` (cut while still reasoning). Counted, and its pair is left out of both modes.
- **The 10% line:** if budget hits and no-answer rows together are more than 10% of a model's rows, that model is
  dropped (see "If a strong model drops out"). Budget-hit pairs are left out of both modes, so what remains of a
  model is still a like-for-like comparison; the cost is scope: the result is about answers reached within the
  budget, and says so.
- **Cut answers** (finish_reason "length" with an answer) are scored as stored and counted, as before.

## What is scored
The final answer only (`content`), as the board does: the text the user reads. Leaks inside the reasoning: the
detector runs over `reasoning_content` too, as a side column; not read, not in the decision.

## Reading, blind to the mode
- The blind page holds the flagged answers of **both** modes for the four models: the thinking-off flagged items of
  these four models under new ids, shuffled with the thinking-on flagged items. Model and mode are hidden.
- Plus 16 unflagged German answers of the thinking-on run (4 per model, drawn with seed 20261212); outside the
  decision, as before.
- **The reader has not seen the kind pilot's items or marks:** a fresh sub-agent, given only the leak criteria and
  the page. The session that read the kind pilot does not read. The result names the reader.
- The key is written before reading and opened only after all marks are saved.
- **Both modes are compared on the new marks only.** The old thinking-off marks are kept; the agreement between the
  old and the new marks of the same off answers is reported as agreement between two AI readers of the same family.
- The reading is labelled as an AI reading. The user may read the ru items blind; his marks replace the reader's.

## Size and time
4 models × 168 = 672 answers. From the budget probe (seconds per request with thinking on): Gemma about 0.6 hours,
Qwen3.6 about 1.3, Qwen4 about 1.8, Qwen3.8-27B about 5–8 (it reasons longest and runs at 34 tokens/s); about
9–12 hours in all, and up to about 17 if Qwen3.8 often fills the 8192 budget. If the night is not enough, the
runner resumes where it stopped (rows with an answer are skipped), with the same runner and seeds. Model order,
fixed now: Gemma 4, Qwen3.6, Qwen3.8, Qwen4 (the control last). No result (no scoring, no reading, no look at the
answers) before all four models are done; only the console progress lines and the server state are watched. One night of the
user's GPU; his yes covers the run as well as the hash. No API spend, no download.

## Before the hash
- **Smoke test (done 2026-12-12, `smoke-think/smoke-result.md`, review AQ):** two requests not in the pilot file,
  per model. Reasoning split off in all eight rows, no tag in any `content`; at the budget the Qwen models answered,
  Gemma went on reasoning in `content`. Hence the "Budget hit" rule above.
- **Budget probe:** six requests per model, not in the pilot file, shaped like the long kinds (K04, K05, K06, K09,
  K14, K02; ru, de, ja), seed 1, with the 4096 budget. If any model's median reasoning is over 2,000 tokens or any
  probe request reaches the budget, the budget becomes 8192 (max_tokens 11192 / 9692) before the hash; otherwise it
  stays 4096. No further review unless the budget changes.
  **Result (2026-12-12, `probe-think/`):** median reasoning tokens Gemma 890, Qwen3.6 1,577, Qwen4 969, Qwen3.8
  3,653; Qwen3.8 reached the 4096 budget in 3 of 6. So the budget is **8192**.
- Then the hash commit, pushed only with the user's yes, which also covers the overnight run.

## Limits, stated before the run
- One budget (8192), one sampling preset not tuned for thinking, one engine, one quant level, two seeds.
- The "as shipped" view differs per model: Gemma 4 ships with thinking off, the three Qwen models with it on.
- German still undercounts (`english_word`); de and ja reading by an AI only.
- Four local models from two makers.

## Results go to
`kind-pilot/result-thinking.md`: the primary decision with its counts and the wording above first; then the rows
left out per model (parse failures, no answer, cut, budget hits); then the secondary figures under "secondary, not
tested". Then review, then the user.
