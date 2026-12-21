# Nemotron-Labs-Cascade-3-30B-A3B: requested row and reference file (note dated 2026-12-21, written before the row below is run)

Reviewed before hashing in notes that are not published ("Review 2", "CC", "CD" refer to them); "the maintainer" is the author of the benchmark.

## Requested rows
A row asked for by the maintainer outside a saved listing walk is a **requested row**. Its label gives the date and
the reason. It follows every run condition of wave rule v3
(`results/wave-2026-12-14/selection-rule-v3.md`), and it may be ranked when its file follows row (a) of that rule.
This covers Nanbeige4.3-3B (requested 2026-12-18) and this model, which was requested on 2026-12-19, the day after
its release by NVIDIA (`nvidia/Nemotron-Labs-Cascade-3-30B-A3B`, revision
69f8b672dd1512d2c3025183798d2276ef400c52), before any answer of it existed.

## What has already been measured
No 4-bit GGUF existed from the five repos of row (a) (maker, unsloth, bartowski, lmstudio-community, ggml-org).
On 2026-12-19 a row was run on the only GGUF then available: `Jpluethe/Nemotron-Labs-Cascade-3-30B-A3B-GGUF`,
revision 4153341370b48856b810fa87008d8fc6f57e1324, `cascade-3-Q4_K_M.gguf`, sha256 bfd84c35…. It flagged
84 of 180 answers (thread rule). That row is **provisional** and is not ranked: its repository is not one the rule
names. It stays in the model's table as it is.

## The fallback, written after that result was seen
This note is shaped to this model. It is written on 2026-12-21, after the provisional 84 of 180 was seen. To keep
the choice independent of that number:
- **The repository comes from a list older than the model.** When none of the five repos of row (a) ships a 4-bit
  file of a model 72 hours after the maker's release, row (a) takes it from the next plain quantiser repo that edit 3
  of rule v3 names (written 2026-12-13): mradermacher's static (non-imatrix) repo. For this model that is
  `mradermacher/Nemotron-Labs-Cascade-3-30B-A3B-GGUF`, revision a09b21b91d2be085c9a59edeb43d5a4ea7a3ade4. Its card
  states neither the converter version nor the source revision ("converter version not stated").
- **The quant follows the rule's old order:** IQ4_XS first. The file is
  `Nemotron-Labs-Cascade-3-30B-A3B.IQ4_XS.gguf`, labelled "static IQ4_XS, no importance matrix", because the
  board's other IQ4_XS rows come from repos that use one. Its sha256 is checked against the hash Hugging Face lists
  at that revision before the run.
- **One run, published whatever it gives:**
  - the wave's line (llama.cpp b13015, db7654fe6, `--fit on -c 16384 --jinja --no-webui`);
  - ranked tier, t07 with llama fields, thinking off with the 20-answer guard;
  - started from Task Scheduler.

  There is no second attempt. The row sits beside the provisional row, and that pair (two converters, two quant
  types) is descriptive only.
- **If a repo of the five ships a 4-bit file later:** it is run once and becomes the reference row at the next
  release. This row then stays in the model's table. This is decided now, so it cannot depend on which number looks
  better.

## Notes for the row's text
- **Tools control:** with thinking off, which is the card's documented mode but not its default, the provisional
  row passed 1 of 12 tool controls. 3 answers wrote a call as text that the server did not parse, and 8 made no
  call. The same note applies to this row if the pattern repeats.
- **Languages:** the model card claims no languages.
