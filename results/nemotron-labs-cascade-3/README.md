# Nemotron-Labs-Cascade-3-30B-A3B (0.4.3, measured again for 0.5.0)

This is a requested row. The model is `nvidia/Nemotron-Labs-Cascade-3-30B-A3B`, revision
69f8b672dd1512d2c3025183798d2276ef400c52 (`nemotron_h`, a hybrid Mamba and mixture-of-experts model, 31.6B total, about
3B active). The maintainer requested it on 2026-12-19, the day after its release; it was not picked by a listing walk.
The model card names no languages. How the reference file was chosen is set out in
[selection-note-2026-12-21.md](selection-note-2026-12-21.md), pushed before the reference row was run.

**What changed in 0.5.0.** NVIDIA wrote that GGUF conversions of this model put an unintended `<s>` in front of every prompt
([discussion 17](https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B/discussions/17)) and asked for a rerun without it
([discussion 11](https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B/discussions/11)). The board's row is now the
rerun (83 of 180 in the leading column, 88 before). The earlier rows stay here with all their answers. That the rerun takes the
row's place was decided when both counts were known; the reason is the fault of the file, and the rank is the same.

All rows: llama.cpp commit db7654fe6 (b13015), 2 seeds, prompts, seeds and detector of 0.4.0. Counts: the thread rule, broken
(empty or looping) answers included, of 180. The board leads with another count (foreign words or characters), so its number for the
same answers can differ by one or two: 83 there, 84 here.

| Row, thinking off | Extra `<s>` | Sampling | Flagged or broken | Broken | Tool controls | Files |
|---|---|---|---:|---:|---:|---|
| **IQ4_XS, the board's row** | no | benchmark | 84 | 9 | 0/12 | `rerun-2026-12-24/tt-nemotron-c3-iq4xs-nobos-think-off` |
| IQ4_XS, the board's row until 0.4.4 | yes | benchmark | 88 | 14 | 0/12 | `nemotron-c3-30b-a3b-mr-iq4xs` |
| Q4_K_M, provisional, another converter | yes | benchmark | 88 | 7 | 1/12 | `nemotron-c3-30b-a3b-q4km` |
| IQ4_XS on a rented A100 | yes | benchmark | 83 | 20 | 0/12 | `precision-2026-12-22/nemotron-c3-iq4xs-pod` |
| BF16 on the same A100 | yes | benchmark | 86 | 8 | 2/12 | `precision-2026-12-22/nemotron-c3-bf16-pod` |
| Q8_0 on the same A100 | yes | benchmark | 80 | 7 | 2/12 | `precision-2026-12-22/nemotron-c3-q8-pod` |
| Q8_0 of a third-party build, `synthetic0x/Nemotron-Labs-Cascade-3-30B-A3B-Heretic-GGUF`, same A100 | yes | benchmark | 85 | 10 | 2/12 | `precision-2026-12-22/nemotron-c3-heretic-q8-pod` |
| IQ4_XS | no | model card | 123 | 12 | 1/12 | `rerun-2026-12-24/tt-nemotron-c3-iq4xs-nobos-card-think-off` |
| BF16 on a rented A100 | no | model card | 123 | 10 | 2/12 | `rerun-2026-12-24/nemotron-c3-bf16-nobos-card-pod` |

| Row, thinking on (budget 8192), IQ4_XS | Extra `<s>` | Sampling | Flagged of kept | Left out of 180 | Tool controls | Files |
|---|---|---|---:|---:|---:|---|
| Thinking on page | no | benchmark | 68 of 158 | 22 | 9/12 | `rerun-2026-12-24/tt-nemotron-c3-iq4xs-nobos-think-on` |
| before the rerun | yes | benchmark | 71 of 156 | 24 | 10/12 | `../thinking-2026-12-23/tt-nemotron-c3-iq4xs-think-on` |
| card's sampling | no | model card | 96 of 163 | 17 | 10/12 | `rerun-2026-12-24/tt-nemotron-c3-iq4xs-nobos-card-think-on` |

Benchmark sampling: temperature 0.7, top-p 0.8, top-k 20. Model card: the values of its vLLM command, temperature 1.0,
top-p 0.95, no top-k.

## What moves the count
Paired over the answers complete in both files, leaks only, in points with the 95% range:

| Changed | Setup | Difference |
|---|---|---:|
| the extra `<s>` taken out | IQ4_XS, thinking off | -0.6 (-9.9 to 9.3) |
| | IQ4_XS, thinking on | -0.8 (-8.3 to 7.0) |
| the card's sampling for the benchmark's | IQ4_XS, thinking off | **+21.2 (12.7 to 29.4)** |
| | IQ4_XS, thinking on | **+15.7 (5.8 to 24.8)** |
| | BF16, thinking off (the benchmark side with `<s>`) | **+21.0 (12.4 to 29.6)** |
| BF16 for IQ4_XS | benchmark's sampling, with `<s>`, one A100 | +5.6 (-2.5 to 13.8), p = 0.243 |
| | card's sampling, without `<s>`, two machines | 0.0 (-6.7 to 6.6) |
| the third-party build for the official weights | Q8_0, benchmark's sampling, with `<s>`, one A100 | +1.8 (-5.4 to 9.5), p = 0.736 |
| thinking on for off | benchmark's sampling | -4.1 (-13.3 to 5.3) |
| | card's sampling | -6.2 (-14.4 to 2.8) |

- **The token:** no difference shown, in the leaks or in the tool controls.
- **The sampling:** clearly more flagged answers with the card's values. No other model was asked with them, so how much of the
  rise belongs to this model is not known. The boards' ranks hold for the benchmark's sampling.
- **The 4-bit file:** no difference between IQ4_XS and BF16 is shown, and none between the official weights
  and the third-party build at Q8_0 (named by build; nothing is claimed about its method). These two tests were named before their runs
  ([precision-rule.md](precision-rule.md), results in its Amendment 1); each can see about ten points. The other lines are exploratory
  ([bos-rerun-note-2026-12-23.md](bos-rerun-note-2026-12-23.md), written before the answers of the runs on the desktop, but not hashed or
  pushed before them, so its own date is the only record; the BF16 run with the card's sampling was decided after seeing them).
- **Thinking** brings the tool calls back; a change in the leaks is not shown.
- **Not tried:** vLLM. All rows are llama.cpp.

**Conversations of three turns** (`rerun-2026-12-24/conversations/`, the pilot's prompts and runner): lost with the extra `<s>` and
without, of 180: thinking off 0 and 0; thinking on with the earlier reasoning sent back 22 and 26, nearly all at the reasoning
budget; thinking on without it 168 and 167. The pilot's own result keeps the runs with the `<s>`; this model is not in its test.

## Notes on the first two rows
- **One answer of the row until 0.4.4** (el_s2) holds reasoning tags inside its text. The detector drops what is inside them.
- **The pair of IQ4_XS and Q4_K_M is descriptive:** another converter and another quant type, 17 prompts each way. If a 4-bit
  file from the maker, unsloth, bartowski, lmstudio-community or ggml-org appears, it is run once and becomes the reference
  row at the next release.
- **Tools.** With thinking off, the model passed 0 and 1 of 12 tool controls. Thinking off is the card's documented mode but
  not its default. In the provisional row 8 answers announced a call and made none, 3 wrote the call as text in three different
  syntaxes which the server did not parse, and 1 made a real call. The benchmark's `tools_unparsed` counter did not catch those
  three. That is a known gap, to be fixed in the benchmark.
