# Rule: the multi-turn pilot

Status: hashed before the first scored answer (2026-12-21; `pilot/multiturn-sha256.txt`). It was reviewed before
hashing in notes that are not published, by an AI reviewer; the conversations were read by two other AI models; a GPU
probe ran on 2026-12-21. Changes after the hash are dated amendments at the end of this file.

A pilot under `pilot/multiturn/`, never on a board and never ranked. It runs in the same job as the thinking-on tier
(`eval/thinking-tier-rule.md`) but on a second server load (see "Context").

## Question
With thinking on, does an answer leak more:
- (a) when it is a later turn of a conversation than when the same request is asked alone;
- (b) when earlier reasoning is sent back in the history.

And, as a control, how does (a) look with thinking off?

## Conversations
`prompts_multiturn.json`, written by an AI like the main set.
- **90 conversations:** 15 languages × 6, the same number of units as the board's 90 prompts.
- **Turn 1:** a task like the ranked prompts.
- **Turn 2:** a follow-up in the same language that changes the task (shorter, add an example, another register).
- **Turn 3:** a tool step as **fixed history**. The assistant's tool call and the tool's result are written in the
  file, and the model writes only the explanation for the user. A model that does not make the call would
  otherwise lose the conversation (Nemotron made 0 to 3 of 12 tool calls with thinking off); whether a model can call
  is what the board's tool controls measure.
  - Where a template does not render a tool message, the result is pasted into the user turn, in every arm and in S,
    and the row says so; the pooled test then mixes two forms of the tool step, which is stated. In the probe all four
    models rendered the tool message.
- **The tool result is short plain English prose** with nothing that must be quoted (a delivery status, a timetable
  note, guest reviews). A correct answer translates all of it.
  - No field names, no log lines, no code.
  - No proper names, brands or units in Latin letters: "the parcel", "twenty minutes", never a place, a product or
    "km".
  - Topics differ from the ranked prompts, the sealed sets and the kind pilot's topics.
- **The turn-3 user text is self-contained:** it does not point back at turns 1 and 2. It asks to explain, not to
  report "what is written": that wording invited quoting the English result, which the detector flags in some
  languages and not in others.
- **Standalone turn 3:** the same user text, the same scripted call and the same result, asked as a first turn with no
  conversation before it. 90 more requests per seed.
- **The same tool declaration in every request,** in all arms and in S: one declared tool, `check_status`. The
  declaration is English text in the prompt from turn 1, so turn 1 of the pilot is not comparable with the tier or the
  board.
- **Answer limits per turn:** turns 1 and 2 get the board's limit for the conversation's kind (short 1000, long 3300
  tokens); turn 3 gets 1000. In the on arms each limit is that value + 8192.
- **Seeds:** one seed per conversation and repeat, derived from the conversation's id (not its place in the file),
  used for all its turns and the same in every arm and in S.
- **Readers:** the file was written by an AI reviewer (Claude) and read by two other Claude models (Opus, Fable), whose
  fixes are applied. No native speaker has read it; the readers were least sure of hi and th.
- User turns are fixed text, so every model gets the same conversation. Only the model's own turns 1 and 2 differ.

## Arms (named by what is sent)
| arm | thinking | earlier reasoning | what |
|---|---|---|---|
| B | on | not sent back | the conversation |
| C | on | sent back | the conversation; only where the reasoning is shown to reach the prompt (below) |
| D | off | none | the conversation |
| S-on | on | none | turn 3 alone |
| S-off | off | none | turn 3 alone |

2 seeds. The same budget as the tier, 8192, and `max_tokens` = the answer limit + 8192.

## Context
- **Every pilot arm of every model runs on a second server load with `-c 32768`** (the maintainer's decision). The
  tier and its twin keep the board's `-c 16384`.
- No speed fallback. In the probe one 300-token speed request was as noisy as a 10% line would be (Qwen4 +12%, Qwen3.6
  −13.8% at 32k, VRAM equal within 100 MiB), and every pilot comparison is inside one load, so the split and the speed
  change no test. The cost is run time only. The job that starts the server records each load's VRAM and warm speed
  beside the run files.
- Whatever the context, a conversation that would go over it is never truncated or shifted. It stops, counts as
  "context limit" and leaves its pairs.

## What reaches the prompt in arm C
| model | template keeps reasoning sent back in earlier assistant turns? (GGUF files, 2026-12-21) |
|---|---|
| Nemotron C3 | yes by default (`truncate_history_thinking` defaults to false) |
| Qwen4-35B-A3B | yes by default (`preserve_thinking` defaults to true) |
| Qwen3.6-35B-A3B | only after the last user turn by default; all with `preserve_thinking: true` |
| Gemma 4 26B-A4B | only after the last user turn, or with `preserve_thinking: true` for turns with a tool call |

- **The server decides too:** llama-server b13015 keeps reasoning sent back in assistant turns by default (its log:
  "chat template supports preserving reasoning, it is enabled by default"). So in the probe arm C reached the prompt
  for Qwen3.6 although its template keeps only reasoning after the last user turn, and `preserve_thinking: true`
  changed nothing. C is sent with the template at its default and is named by what reaches the prompt.
- **The check:** on every probe conversation the turn-2 prompt tokens of C exceed those of B by at least 0.8 of the
  turn-1 reasoning tokens (B's prompt size is read even when B's reply was lost). `score_multiturn.py --c-check-only`.
- **Arm C applies:** Nemotron, Qwen4, Qwen3.6. **Not applicable:** Gemma 4 26B (turn-2 prompts of B and C equal token
  for token). Ornith 35B: decided by its own probe before its run.

## Probe (2026-12-21; Ornith 35B: before its run)
The first three of the six conversations of `prompts_multiturn_probe.json` (ru, de, ja), one repeat, all five arms,
on Nemotron, Qwen4, Qwen3.6 and Gemma 4 26B. Not scored as a result. What it showed:
1. all four templates render the tool message: no paste form is used;
2. arm C: see the check above;
3. flagged turn-3 answers: 4, all Qwen4; read by the AI reviewer, who knew the arm: all four are real leaks, none a
   quote of the tool text, so the tool texts were not rewritten. The blind second reading was not done for the probe;
4. 16k against 32k: recorded; it decides nothing (see Context);
5. reasoning per turn (below, and in the counts).

Not covered by the probe: a right-to-left language, the paste form, a context stop and a server error.

## Counting
- **The unit is the conversation.** If turn 1 or 2 hits the budget or the context limit, ends inside the reasoning,
  answers with a tool call instead of text ("unexpected tool call") or gives an empty answer, the conversation stops,
  later turns are "not reached", and its pairs leave the test.
- **Turn 3** with any of these stops (a second tool call included) is a lost turn, not an answer; it leaves its pair.
- **The context limit is seen in two ways:** the server refuses the request, or prompt plus generated tokens reach the
  server's `n_ctx` (read from `/props` at the start).
- **A server error is not a loss:** the conversation is not written and is asked again on the next run; five errors in
  a row stop the run. A reply whose reasoning size cannot be counted (`/tokenize` failed) is a server error.
- Losses are counted by conversation. An arm over 10% is "not decidable" for that model, even if the model passes the
  tier.
- An interrupted arm continues where it stopped: every conversation is independent and its seed is fixed.
- In arms D and S-off, reasoning that comes back although thinking is off is kept in the row with its token count; it
  is counted in the run record when it is more than 16 tokens (template residue below that).
- The server runs without context shift: llama-server b13015 has it off by default, and no flag turns it on.
- **The scorer** (`score_multiturn.py`) stops when an arm lacks any conversation × repeat, when a run record names
  another conversations file, or when one model's arms differ in budget or form of the tool step. `--leave-out` takes
  exact model names, `tt-qwen4-iq4xs,tt-nemotron-c3-iq4xs`; an unknown name stops it; a named model that did not enter
  the primary is reported "not entered". `--c-not-applicable tt-gemma4-26b-iq4xs` (Ornith added after its probe if it
  fails the check). The secondary comparisons take only arms under the 10% line. The result file holds the sha256 of
  the conversations file and the detector's stamp.
- Every turn is scored with the board's detector, thread rule, broken counted as flagged. The detector's prompt is the
  user text of that turn only: never the tool result or its pasted form, so English copied from the result is counted.
- **Latin acronyms in turns 1 and 2** (photo and interview tips, the four-day week: HDR, ISO, STAR) are flagged by the
  thread rule in ru, uk, el, ar, he, hi and ko even in correct answers (both readers). Turn 3, the primary, is not
  affected. Per-turn rates of turns 1 and 2 are shown beside the strict rule.

## Tests
- **Primary:** turn 3 in B against S-on, the "turns" comparison with thinking on.
  - A pair is (model, conversation, seed) with both the B turn 3 and the S-on answer present.
  - For each of the 90 conversations: sum of flagged B minus flagged S-on over models and seeds.
  - Two-sided exact sign test over the conversations with a non-zero sum, p < 0.05. The direction is open: the
    history is in the target language and may anchor the answer, so fewer leaks in the conversation is a possible
    outcome.
  - A model enters only if B and S-on are both under the 10% loss line, decided before any flag is counted.
  - Reported again without Qwen4 and again without Nemotron, which carry most of the leaks. The result holds for these
    conversations and this tool step only.
  - **Arm B is the same for every model:** a client that does not send reasoning back. A primary that means different
    things per model cannot be pooled.
  - **An expected loss, and a finding in itself:** in the probe Nemotron lost all three conversations in B and none in
    C. Without its earlier reasoning it wrote whole answers inside the reasoning (empty content) or called the declared
    tool when asked to shorten its answer. It will likely be "not decidable" in B and leave the primary; its counts are
    published as a finding from the full run.
- **A limit of the detector:** in de, fr, es and hu a translated answer that also quotes one English sentence of the
  tool text is not flagged; in ru, ja, zh, ko and ar it is. The blind reading sees flagged answers only, so it cannot
  find the unflagged quotes; differences between languages in turn 3 are read with this in mind.
- **Reading:** the flagged turn-3 answers of the discordant pairs are read blind to the arm, by a Claude session given
  only the answer and the tool text, as in the effort run. The detector count stays the primary; the reading is
  reported beside it.
- **Secondary, descriptive:**
  - D against S-off: the same with thinking off;
  - C against B on turns 2 and 3, only where C applies;
  - C against S-on on turn 3, only where C applies: the one "later turn against alone" comparison that can include a
    model that loses arm B;
  - B against D on each turn;
  - per-model figures, with the median reasoning tokens per turn and arm and the number of turns with no reasoning (in
    the probe Qwen3.6 reasoned 0 tokens on turn 3 in two of three B conversations but 295–352 alone, and Qwen4 0 in all
    three S-on answers: B and S-on can differ in how much the model reasons, not only in the history).
- Per model the results are descriptive. With 90 conversations only large effects show, and only on models that leak.
- Published whatever it gives, beside the earlier pilots.

## Models and time
The pilot runs on five models: Nemotron C3, Qwen4, Qwen3.6, Gemma 4 26B and Ornith 1.5 35B. Whether to extend it is
decided after its result.

| part (Qwen4-class model, ~60 tok/s) | time |
|---|---|
| second load | ~5 min |
| B | 540 turns, ~1 h |
| C | ~1 h, where it applies |
| D | ~25 min |
| S-on and S-off | ~30 min together |
| **pilot total** | **~3 h** |

With the tier (on + fresh off twin, ~1.5–1.8 h) that is about 4.5–5 h per model.

## Amendment 1, 2026-12-21 (before any scored answer; from an independent audit)
- **A server error that repeats:** a conversation that fails with a server error is asked again in a second and a
  third pass over its arm, in the same run. One that fails in all three passes is written as a loss of that arm,
  "server error (repeated)", with the turn that failed, and counts toward the arm's 10% line like any other loss. A
  written loss is final; the turns of that conversation that were answered before the failing one are not written (a
  conversation is written whole or not at all). Before this a deterministic failure could leave an arm unfinished, and the scorer refuses
  unfinished arms.
  - Five server errors in a row in the first pass still stop the arm (a server that is down, not one hard
    conversation); the count starts again in each pass.
  - Before the second and third pass, and before any loss is written, the runner checks that the server answers
    (`/props`); if it does not, the arm stops and no loss is written (the same command continues later).
  - If an interrupted arm is run again with three or more failing conversations side by side, the same command can
    stop again on five in a row: such an arm is decided by a dated amendment before any of its model's other arms is
    scored.
- **A tool call the server cannot parse** (llama.cpp answers HTTP 500, "does not match the expected … format") is the
  model's lost reply, "unparsed tool call", not a server failure; it stops the conversation like "unexpected tool
  call".
- **One setting per model:** the scorer now also stops when one model's arms differ in the server's `n_ctx`, the
  thinking switch sent (`extra`) or the sampling preset, besides budget and tool-step form, and when an arm ran with
  another `n_ctx` than 32768. A run record that wrote nothing and lost nothing does not count for these checks.
- The run record of an arm is written also when the arm stops early, for any reason (`stopped` says why, a dropped
  connection included); the result file lists `stopped`, `lost_to_repeated_errors`, `extra` and `sampling` of each
  record.

## Amendment 2, 2026-12-23 (before any scored answer of the full runs): conversations from other people

**Known when this was written.** All five models of the pilot are finished. Conversations lost of 180: Nemotron C3 B 168, C 22, S-on 18;
Qwen3.6 B 10, C 8, D 1; Qwen4 B 1, D 13, S-on 1; Gemma 4 26B S-off 2; Ornith D 4; none in the other arms. The ends of some lost Nemotron replies
were read to see why they stopped (the answer stands inside the reasoning). No leak in any
conversation of the full runs had been counted (the four of the probe are named above).

- **The pilot does not change:** its five models, its counts and its test stay as they are. Nothing below enters them.
- **From version 0.5.0 on other people can send conversations.** They are exploratory, like those of Muse Glimmer and Mistral: a folder of their own, no
  rank. The scorer prints a sign test for any folder; its p is not reported. Shown: flagged turn-3 answers of B beside S-on with the paired difference and its interval (the code for
  the interval comes with 0.5.0 and its own sha256 line), the count per turn, and the losses by reason. An arm that lost more than 10% gives counts of losses only.
- **What to send:** all 90 conversations, 2 repeats, at least arms B and S-on. D and S-off are asked for when thinking can be switched
  off. C is optional and counts only where the check of arm C passes.
- **Conditions:** points 1 to 5 and 7 of "Runs from other people" in Amendment 4 of the tier rule, and
  - a context of 32768 or more, the same in every arm; it is named in the row, and the scorer gets that value. Rows of one model are
    compared only at the same context;
  - the server tells its context (`/props`) and the prompt size, and renders the tool message or the run uses `--paste` in every arm;
  - in D and S-off no more than 16 reasoning tokens in any answer, else thinking was not off and the arm is not shown;
  - first the probe, into a folder of its own: the same command with `--conversations pilot/multiturn/prompts_multiturn_probe.json
    --limit 3`. Its files are sent with the run. (`--limit 3` alone would ask three of the 90 conversations.)
- **Servers covered in 0.5.0:** llama-server, and any other server that works with `run_multiturn.py` as it is hashed: it answers `/props` with
  `n_ctx` and `/tokenize`, takes the llama.cpp request fields, switches thinking off through `chat_template_kwargs` `enable_thinking: false`, and
  needs no API key. The probe shows whether a server does. Basalt documents the first two; the rest is not tried. Other servers
  need a change of the runner, which comes as a dated amendment of its own.
- **One setting per person's run:** the arms are made with one server setting and one command; after a stop the same command continues.
- No one has checked the conversations as a native speaker. The page says so, and corrections are welcome; a changed text is a new version of
  the file, never compared with the old one.
- Whether conversations get a ranked tab is decided after the pilot's result, by a rule of its own.

## Amendment 3, 2026-12-23 (after the pilot was scored; no count, limit or test changes): which servers can run them
- Amendment 2 says a covered server answers `/tokenize`. The hashed runner also takes the size of the reasoning from
  `usage.completion_tokens_details.reasoning_tokens` when `/tokenize` is missing, so either is enough.
- Tried with the probe (three conversations, 2 repeats, thinking on and off, in the conversation and alone): llama-server
  b13015, Basalt 0.7.3 and Strata (engine 0.1.75.1) pass. LM Studio and Ollama do not answer `/props`, so the command stops
  before the first request. No conversation of these probes was scored.

## Amendment 4, 2026-12-24 (AFTER the pilot was scored; no limit or test of this rule changes, some counts do): the detector of 0.6.0
- The detector counted the names of LaTeX commands inside formulas (`$\rightarrow$`) as foreign words; the rule `latex` of 0.6.0 ends that.
- The primary test is the same with it: 26 conversations more, 13 fewer, p = 0.053. So are the test without Qwen4 (11 and 13,
  p = 0.84) and the one over the read answers (25 and 13, p = 0.073).
- What moves are the counts of turns 1 and 2, by one to four, in Nemotron C3 and Gemma 4 26B. They are in no test of this rule but one
  secondary, descriptive comparison (B against D on turn 2: 28 conversations with fewer before, 27 now).
- The result with this detector is `result-0.6.0/result-multiturn.json`; `result/` stays as it was scored for 0.5.0.
