# Wave rule v3 (written 2026-12-13 before the list is drawn)

Replaces `selection-rule.md` (5 models) before any download or run; both rules and both listings are published.

Listing: `hf-gguf-pop-2026-12-13.json` (HF API, gguf filter, top 400 by downloads + trending + likes; saved
before this rule). Order = repo downloads, highest first, repos created in 2026 only.

## Base models: N = 8
Walk the listing in download order. Map each repo to its base model (card `base_model`, else the repo itself).
Take the first 8 base models that meet all of:
1. a chat / instruct language model (text or image-text-to-text); not audio, TTS, ASR, image or video generation;
2. an original release by its maker, not a model made by changing another model's weights (further training,
   merge, distill, abliteration, pruning); such repos count toward their base model instead;
3. runs on the machine: RTX 5070 Ti 16 GB VRAM + 32 GB RAM, no paging, with some public GGUF of it;
4. speed floor: 25 tokens/s generation, measured on the first row of the model (see below). A model under the
   floor is listed as "not run (N tok/s), considered separately" and the next base model takes its place.
Every repo skipped on the way gets a one-line reason in `list-v3.md`.

## Rows per base model (template, up to 5)
a. reference 4-bit, from the most downloaded quantiser repo of the model (maker, unsloth, bartowski,
   lmstudio-community, ggml-org): UD-IQ4_XS / IQ4_XS (the board's existing reference level), else Q4_K_M;
b. one 3-bit: UD-IQ3_XXS, else IQ3_XXS, else Q3_K_M; from the repo of (a), else the next quantiser repo in
   download order that ships one;
c. one 2-bit: UD-Q2_K_XL, else IQ2_M, else Q2_K; same source order as (b);
(edit 2026-12-13, made after the base models were walked but before any row file was chosen: (a) first read
"Q4_K_M first"; changed to IQ4_XS first so the new rows pair with the board's reference rows; (b)/(c) source
order made explicit because the maker repos of Ornith ship no 3- or 2-bit files.)
d. the most downloaded modified third-party build (uncensored, abliterated, quantiser-method like GSQ-RCO,
   fine-tune) that is a GGUF, at the 4-bit level if it has one; labelled with the repo name and
   "modified weights, third party"; compared only to row (a) or a row at the same quant level;
e. other engines (Strata, Basalt) only where a public pack of that model exists; the row names engine and
   format, and no sentence calls a difference an engine effect.
A row already on the board is not re-run. A quant level the repo does not ship is skipped, not replaced.

## Run conditions
- one llama.cpp build for every llama.cpp row; thinking off, checked on every answer;
- ranked tier: 2 seeds x 90 + 62 controls; leak and broken counted apart (2-bit and ternary rows);
- each row stores repo, revision sha, file name, file sha256 (GGUF is deleted after the run);
- licence read before download; a licence that forbids benchmarking or publishing outputs drops the row;
- the first 3 rows are checked internally before the rest run; every started row is listed in the release,
  failures included;
- per-model tables, no ranks inside them, a difference stated only where the paired test shows one;
- one release (0.4.1) at the end. Downloads and the release each need the maintainer's yes.

## Edit 2 (2026-12-13, before any download)
- Speed floor is per row, not per model: a row under 25 tok/s is listed "not run (N tok/s), considered
  separately". A base model is replaced by the next one only if its reference row (a) is under the floor.
- Internal check before the rest runs: five rows (one small dense, one MoE, one modified, one Basalt, one 2-bit).

## Edit 3 (2026-12-13, before any download): row (d) split
d1. the most downloaded UNCENSORED GGUF build of the base model: its card states that refusals were removed or
    reduced (uncensored, abliterated, heretic, "reduced refusal"); the name alone does not decide;
d2. the most downloaded OTHER modified GGUF build: fine-tune, merge, distill, ternary retrain, or a quantiser's
    own method (GSQ-RCO, APEX, byteshape, AtomicChat AD); plain quantiser repos (unsloth, bartowski,
    lmstudio-community, ggml-org, mradermacher plain, maker's own QAT) are not modified builds.
Both at the 4-bit level (IQ4_XS first, else Q4_K_M; for APEX the "I-Compact" file); a repo without a 4-bit
file gives the level of row (b) so it pairs with (b). A QAT-based d1 also gets the maker's plain QAT 4-bit as
its pair row. Source of downloads: HF model tree of the base model (one extra hop through safetensors children),
plus the saved listing; checked 2026-12-13.

## Edit 4 (2026-12-14, before any paired test is computed)
- Test: exact McNemar per pair (two-sided), on prompts answered in both rows of the pair.
- A difference is stated only where p < 0.05 / k, k = the number of pairs tested in this release (Bonferroni);
  k is fixed when the pair list is written, before the first p-value.
- Broken answers are counted apart from leaks; a prompt where either answer of the pair is broken is left out
  of that pair's test, and the number left out is printed beside it.
- A pair against an old board row is tested only if the board code shows both rows had the same requests;
  otherwise that model gets one fresh reference row first.
- Modified builds are named by build ("this build had more/fewer flagged answers than the reference"), never by
  what was done to it. Gemma 26B d1 pairs with the plain QAT row.

## Notes added after the runs (dated; the text above is as written, only labels of internal reviews and personal references were removed)
- 2026-12-14, on edit 4: "exact McNemar" was carried out at the level of prompts, as the exact sign test on prompts that
  `eval/tables.py` (`compare()`) uses for every table of the repository: each prompt counts once, whatever its two seeds
  did. McNemar on single answers (prompt and seed) would call the same three pairs a difference and one more (Qwen3.5-9B,
  IQ4_XS against UD-Q2_K_XL: 22 against 5 flagged answers of 165, p 0.0009), which is not stated because 15 broken
  answers were left out of that pair. k = 29 was written down before the first p-value (`pairs-list.json`).
- 2026-12-14, on edit 3: the source of the builds for the reserve model gemma-4-E2B-it was widened. The saved listing
  was used first and the model tree of the base model only to add what the listing lacks, and the top of both was taken;
  the first draft had used the tree alone and chose a repository with fewer downloads than one in the saved listing.
- 2026-12-14, on the pair of a replaced base: the first pair of Qwen4 ISTA GSQ-RCO IQ3_S used the board's UD-IQ3_S row
  of 2026-12-10 as its reference. That row had another set-up (native MTP head, another session), so one fresh reference
  row of the unchanged model was asked (rule edit 4: "otherwise that model gets one fresh reference row first"). The same
  pair with the new base replaces the first one in the count (k stays 29); the first test is kept in `pairs-result.json`.
- 2026-12-14: three rows were added outside the rule (Unbound, see the record).
