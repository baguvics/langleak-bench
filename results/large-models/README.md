# Large-model track

[rule.md](rule.md) sets out the rule; it was hashed in [sha256.txt](sha256.txt) and pushed before any benchmark answer of a large model. It
covers models whose smallest 4-bit GGUF cannot run on the reference desktop (RTX 5070 Ti 16 GB, 32 GB RAM, NVMe)
without paging weights from disk: at most two per release, starting with the models the 0.4.1 listing walk skipped
for size. [sweep-qwen38fn.ps1](sweep-qwen38fn.ps1) and [sweep-results.csv](sweep-results.csv) hold the speed sweep run
before any benchmark answer. It measured timings only, and no setting changed.

## Qwen3.8-Flash-Next 125B (release 0.4.3)

All three rows use unsloth/Qwen3.8-Flash-Next-GGUF at revision f5d175de2cf7f720d45d6064019a81fcf056e986. Each shard's
sha256 equals the hash Hugging Face lists at that revision ([qwen38fn/weights-sha256.txt](qwen38fn/weights-sha256.txt)).

The shared setup:
- llama.cpp commit db7654fe6 (b13015), launched as `llama-server --fit on -c 16384 --jinja --no-webui`;
- KV f16, no drafter;
- thinking off through `chat_template_kwargs`, with the llama.cpp sampling fields;
- ranked tier, 2 seeds, benchmark 0.4.2.

| Row | Where | Flagged or broken of 180 | Strict | Broken | Controls | tok/s at start | Median tok/s |
|---|---|---:|---:|---:|---:|---:|---:|
| UD-Q4_K_XL (board row) | rented RTX PRO 6000 96 GB, the same commit built there | 22 | 18 | 0 | 59/62 | not measured | 111.9 |
| UD-Q2_0 | reference desktop, weights paged from NVMe | 20 | 16 | 0 | 61/62 | 12.7 | 26.8 |
| UD-IQ1_M (descriptive) | reference desktop | 22 | 18 | 0 | 60/62 | 11.5 | 28.9 |

No answer of the three rows held reasoning, and none was cut by the token limit. Pairs against UD-Q4_K_XL by prompt
(eval/tables.py `compare()`) are descriptive only. The rows ran on two machines, and the rule keeps the second quant
outside any test.
- UD-Q2_0: 8 prompts fewer, 8 more; difference -1.1 points (-6.1 to +3.9).
- UD-IQ1_M: 5 fewer, 5 more; difference 0 (-3.9 to +4.4).

Run notes are in [qwen38fn/departures-2026-12-18.md](qwen38fn/departures-2026-12-18.md): where the runs departed from
the rule's wording, written after the runs and before publication. `rule.md` is left as it was hashed.
