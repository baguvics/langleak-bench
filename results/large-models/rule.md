# Large-model track: rule (written before any benchmark answer of a large model)

Reviewed before hashing in notes that are not published ("Review 2", "CA" refer to them); "the maintainer" is the author of the benchmark.

The maintainer's decision (2026-12-18): besides the wave's models, add 1-2 large models per release that people run on
strong desktops. The wave's 25 tok/s floor stays for wave rows; this track has a time budget instead.

## Class and selection
- **Class:** an official model whose smallest 4-bit GGUF cannot run on the reference machine (RTX 5070 Ti 16 GB,
  31 GB RAM, NVMe) without paging weights from disk.
- **Selection:** the models of this class that a saved listing walk skipped for size, in the walk's order, at most two
  per release. The first is Qwen3.8-Flash-Next 125B: the 0.4.1 walk skipped it for size at places 5 and 7 of the saved
  listing ("not run: smallest GGUF 66.4 GB").
- **What changed since "not run":** stock llama.cpp now pages MoE weights from NVMe, and the 28.8 GB per-layer n-gram
  table is read lazily (the load log shows `per_layer_token_embd.weight ... lazy read enabled`).

## Setup, frozen before the first answer
- **File:** unsloth/Qwen3.8-Flash-Next-GGUF, revision f5d175de2cf7f720d45d6064019a81fcf056e986, folder UD-Q2_0, three
  shards; sha256 of each shard checked against the hash Hugging Face lists at that revision before the run.
- **Engine and flags:** the wave's llama-server (b13015, db7654fe6) with the wave's line
  `--fit on -c 16384 --jinja --no-webui`; KV f16; no drafter (MTP is not verified in this build). The speed sweep
  (`sweep-qwen38fn.ps1`, no benchmark prompt, timings only) may change placement and speed flags only, and only if a
  configuration is at least 1.5 times faster than the wave's line; in the sweep so far the wave's line is fastest
  (about 19-21 tok/s against 17-18 and 13-15).
- **Thinking off:** the model thinks by default. A probe of 20 answers with the thinking switch sent comes first; if
  any reasoning shows, the model is listed "not run (thinking cannot be switched off)", as Inkling-2-Mini was. A row
  whose run has started is published whatever its number.
- Ranked tier, t07 sampling with the llama.cpp fields, as every board row. Started from Task Scheduler, without the
  sweep's watchdog.
- **Time budget:** the run must finish within 12 hours (the ranked tier is about 87,000 generated tokens, so about
  2 tok/s); the speed is published with the row. It is a budget, not a condition of validity.
- **Second quant (descriptive):** UD-IQ1_M of the same revision, run the same way, if space allows; the pair is
  descriptive, outside any k. Its n-gram shard is re-stamped from the UD-Q2_0 copy (byte-equal except two split-header
  bytes by range compare) and accepted only if its whole-file sha256 equals the hash Hugging Face lists for the IQ1_M
  shard at the pinned revision; otherwise the real shard is downloaded. The UD-Q2_0 row uses its own untouched shard.

## Placement
- Decided by the maintainer (2026-12-18): a separate block "large models at 2-bit", without a rank, until a 4-bit
  row of the model exists (Review 2 CA). All 15 main-board rows are 4-bit today.

## 4-bit row on a rented GPU (added 2026-12-18 before any answer)
- The maintainer approved one rented run: UD-Q4_K_XL of the same revision (four shards, sha256 checked against the
  hashes Hugging Face lists), on one RunPod A100 SXM 80 GB (community), llama.cpp built on the pod from the same commit
  db7654fe6 (CUDA), the wave's line `--fit on -c 16384 --jinja --no-webui`, KV f16, no drafter; benchmark installed
  from PyPI (`langleak-bench` 0.4.2), `--tier ranked --server llama`, same sampling as every row. The same 20-answer
  thinking probe comes first. Engine build is the same commit; the hardware is named in the row (as the H200 rows).
- With a 4-bit row in hand, the 4-bit row may go to the main board under the board's normal rules; the 2-bit rows sit
  next to it in the model's table.

## Text next to the row
> This row is a 2-bit file, the largest that runs on the reference desktop (16 GB VRAM, 32 GB RAM, weights paged
> from NVMe). It is not the model at 4-bit or higher. In this benchmark, of seven models measured at both 4-bit
> and 2-bit, one had about three times the flagged answers at 2-bit (Gemma 4 E2B, 46 against 14 of 178) and six
> showed no difference at this size. Rows at larger quants are welcome through `langleak-bench submit`.

## Note
Where an expert is computed and how fast does not change the model's distribution; CPU and GPU kernels round
differently, so single answers can differ token by token, as between engine builds.
