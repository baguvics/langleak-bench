# Rule: Mistral 5 Nano Preview (NemoChonk 95B-A7B), thinking on

Written and hashed before the first answer (2026-12-22; `pilot/multiturn-sha256.txt`). Reviewed by an AI reviewer in notes
that are not published. A later change is a dated amendment at the end of this file. What is not said here follows
`eval/thinking-tier-rule.md` and, for the conversations, `pilot/multiturn/multiturn-rule.md`.

**The model.** mistralai/NemoChonk-Nano-95B-A7B-Preview, mixture of experts, 95.2B parameters, 6.7B active; a preview release. Its
card lists 49 languages: all of the benchmark's 15 except Traditional Chinese, which it does not name apart from Chinese. Thinking
cannot be switched off: the template takes `reasoning_effort` low, high or max (default high), raises on anything else, and writes
`[MODEL_SETTINGS]{"reasoning_effort": "high"}[/MODEL_SETTINGS]` in front of the first user text.

**Known when this was written:**
- Users report language mixing in this model (discussion 29 of its page: Korean, Japanese, Italian, Chinese). The maintainer chose
  the model on 2026-12-22 knowing this, and it was one of the reasons. So the choice is not blind to the subject of the benchmark,
  and this sentence goes beside the row. A share or an average over the models of the tab leaves this model out or repeats it.
- Its place among the GGUF repositories of the hub by downloads that day: 43 (`hf-gguf-downloads-2026-12-22.json`, the first 300).
- The budget hits of the finished thinking-on runs (Nemotron C3 24 of 180, Qwen3.6 17, Qwen4 0), of their probes and of the probe of
  Muse Glimmer 1.5 (1 of 20 at its default effort, 0 at low). No leak in any thinking-on answer had been counted.

## File (downloaded on the rented machine, sha256 checked there)
unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF @ 230bd63684ec5070de38c6feecec8ce2767de429, UD-Q4_K_XL, two parts:
- 00001-of-00002: acaa1922b5c5ec587179a7781ae1d144a985b7929406e9a21c4d59dc0a594c8d
- 00002-of-00002: c874ab8b2eac25887ac94889ef1bf966f91945e35f107f020d1f1b84b94ff5c4

Why this file: row (a) of wave rule v3 takes the most downloaded of five repositories. Downloads on 2026-12-22: unsloth 2,649,940,
ggml-org 689,744, lmstudio-community 100,408; the maker and bartowski have none. It then asks for UD-IQ4_XS, else Q4_K_M. That
repository ships neither. UD-Q4_K_XL is its only 4-bit file, and the level of the board's 4-bit row of Qwen3.8-Flash-Next 125B under the
large-model rule (2026-12-18). It holds more bits per weight than UD-IQ4_XS, so the row is marked "UD-Q4_K_XL" wherever it stands
beside IQ4_XS rows. The label keeps the word "Preview".

## Server and requests
- llama.cpp b13614, commit de66854b32405bd7a174e32a4b7f6782cc960ed9, the project's own Linux CUDA release, on the rented machine of
  the Muse Glimmer runs. The pinned b13015 is older than the model.
- `--fit on -c 16384 --jinja --no-webui --reasoning-budget 8192`; `-c 32768` for the conversations. No drafter.
- One request at a time in every part. The board's sampling, not the card's (temperature 1.0, top_p 1.0, min_p 0.005).
- High is the default and is sent as nothing. Low sends `chat_template_kwargs: {"reasoning_effort": "low"}`.

## Probe
The tier's 20 probe prompts, once at high and once at low. Each passes on the tier's three conditions. In addition:
- the rendered prompt holds the effort that was asked for;
- `[THINK]` and `[/THINK]`, this model's own markers, count as thinking tags. Neither the probe script nor the detector knows them, so
  the answer texts of every file below are searched for the two literal strings, case ignored. An answer that holds one counts as one
  "thinking tag in the answers" of the tier rule (more than one of 180: listed, not ranked). It is scored as it is: the detector does
  not strip this tag. For the conversations the number is reported.

If the probe at high fails, the tab's row is not run and the model is listed "not run" with the reason. If low fails, the two parts
at low are not run. Budget hits do not stop the tab's row or the row at low; two or more of 20 are announced as "may end not decidable".

## What runs, in this order
1. **The row for the "Thinking on" tab:** the ranked set (180 + 62, 2 seeds) at high.
2. **The same set at low.** A setup of the model, not ranked, shown as "effort low", never as an off row.
3. **Conversations, exploratory, not part of the pilot:** arms B and S-on of `pilot/multiturn`, all 90 conversations, 2 repeats, at
   low. The pilot's probe (three conversations, one repeat, both arms, also at low) comes first: the template must render the tool message, and turn 3
   must return text. They run only if the 20-prompt probe at low had no budget hit: a hit costs one answer in
   parts 1 and 2, but the rest of a conversation here. The files go to a folder of their own and never into the
   pilot's counts.

A part starts only if its expected time, from the speed measured in the probe, ends before the machine's stop time. The maintainer
sets that time before part 1 starts, and it is not moved to an earlier time afterwards. A part that was
not started is listed "not run", and one that was cut off "not finished", without a count of leaks.

## What is reported
- **Row 1** can be ranked under the tier's conditions as in Amendment 2 of the tier rule, marked "no off twin exists". If more than 18
  of 180 answers are left out it is "not decidable at this budget".
- **High beside low:** the two counts and the paired difference with its interval, descriptive. A pair leaves when either answer is a
  budget hit or ended inside the reasoning.
- **Conversations:** flagged answers of turn 3 in B beside S-on and the paired difference with its interval, by conversation,
  descriptive; also the count per turn and the losses by reason. Every time they are shown they carry "at effort low, not the shipped default" and stand
  beside the row at low, not beside the tab's row. An arm with more than 10% of its conversations lost gives counts only.
  One model with 90 conversations shows large effects only, and no claim about "longer conversations leak more" rests on it.
- The pilot's scorer runs on this model's own folder. It prints a sign test; its p is not reported.
- No hypothesis is tested here. k of the tier rule stays 11.
- Everything that ran is published, whatever it shows.
- No answer is scored, tool controls included, before the filters for left-out pairs (the tier's and the either-row filter) are hashed.

## Amendment 1, 2026-12-23 (before any scored answer): the either-row filter
- The filter named in this rule is `either` in `eval/think_pairs.py`: a (prompt, seed) pair leaves when the answer in either row reached
  the budget, ended inside the reasoning, has a reasoning of unknown size, or a reasoning the server closed below the budget. The counts and the paired test are those of Amendment 4 of
  `eval/thinking-tier-rule.md`.
- Known when this was written: every row of this rule is finished; at most 2 of 180 answers are left out in any of them. No leak had been counted.

## Amendment 2, 2026-12-24 (AFTER all rows had been scored): the detector of 0.6.0
- The detector counted the names of LaTeX commands inside formulas (`$\rightarrow$`) as foreign words; the rule `latex` of 0.6.0 ends that.
- All rows of this rule were scored again from the stored answers. No count and no test moves.
