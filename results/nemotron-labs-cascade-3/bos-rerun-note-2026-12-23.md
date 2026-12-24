# Rerun without the stray start token, 2026-12-23 (written before its first answer)

NVIDIA wrote that GGUF conversions of Nemotron-Labs-Cascade-3-30B-A3B put an unintended `<s>` in front of every chat prompt
(https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B/discussions/17) and asked for a rerun
(https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B/discussions/11). The file used here has
`tokenizer.ggml.add_bos_token = true`; llama-tokenize shows token 1 in front of `<|im_start|>`.

- Same file (mradermacher IQ4_XS, sha256 d3467155...), same llama-server build (b13015-db7654fe6), same command, prompts, seeds and
  sampling. The one change: `--override-kv tokenizer.ggml.add_bos_token=bool:false`.
- Runs: thinking off and thinking on (242 requests each), then the conversations of three turns, arms B, C, D, S-on, S-off, 2 repeats.
- Compared, old against new, on the same prompts and seeds: flagged answers by the thread rule (`tables.pair_test`), with thinking on
  over the answers kept in both; tool controls and the other controls; answers left out; conversations lost per arm. The comparison
  is outside every k of the rules: a p is given as a description, no line is claimed.
- Both sets of answers are published whatever comes out. The old rows are not deleted.

## Added 2026-12-24, about 03:00, before the first answer of these two runs
- The same file without the stray token, with the model card's sampling instead of the benchmark's: temperature 1.0, top_p 0.95, top_k off
  (-1), min_p 0. Thinking off and on, 242 requests each. Exploratory, on no board: every ranked row keeps the benchmark's sampling.
- Compared with the runs above (no stray token, benchmark sampling), in the same way and with the same limits.
