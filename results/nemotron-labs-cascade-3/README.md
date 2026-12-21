# Nemotron-Labs-Cascade-3-30B-A3B (release 0.4.3)

This is a requested row. The model is `nvidia/Nemotron-Labs-Cascade-3-30B-A3B`, revision
69f8b672dd1512d2c3025183798d2276ef400c52 (`nemotron_h`, a hybrid Mamba and mixture-of-experts model, 31.6B total, about
3B active). The maintainer requested it on 2026-12-19, the day after its release; it was not picked by a listing walk.
The model card names no languages. How the reference file was chosen is set out in
[selection-note-2026-12-21.md](selection-note-2026-12-21.md), pushed before the reference row was run.

Both rows share one setup:
- llama.cpp commit db7654fe6 (b13015), launched as `llama-server --fit on -c 16384 --jinja --no-webui`;
- thinking off through `chat_template_kwargs`, with the 20-answer guard at 0 of 20;
- the llama.cpp sampling fields;
- ranked tier, 2 seeds, benchmark 0.4.2.

| Row | File | Flagged or broken of 180 | Thread rule | Broken | Cut by the limit | Controls | Tools | tok/s at start |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| IQ4_XS, reference | mradermacher static, no importance matrix, @ a09b21b9, sha256 d3467155… | 88 | 81 | 14 | 14 | 38/62 | 0/12 | 39.6 |
| Q4_K_M, provisional | Jpluethe @ 41533413, sha256 bfd84c35… | 88 | 84 | 7 | 8 | 40/62 | 1/12 | 29.4 |

- **Weakest languages (reference row, thread rule, of 12):** th 11; ar, he and hi 10; el and ko 8; uk 7.
- **Cleanest:** ru 3, de 2, es 2, fr 1, ja 1, hu 0.
- **One answer of the reference row** (el_s2) holds reasoning tags inside its text. The detector drops what is inside
  them.
- **The pair of the two rows is descriptive:** another converter and another quant type, 17 prompts each way. The
  provisional row is kept for the record. If a 4-bit file from the maker, unsloth, bartowski, lmstudio-community or
  ggml-org appears, it is run once and becomes the reference row at the next release.

**Tools.** With thinking off, the model passed 0 and 1 of 12 tool controls. Thinking off is the card's documented mode
but not its default. In the provisional row:
- 8 answers announced a call and made none;
- 3 wrote the call as text in three different syntaxes, which the server did not parse;
- 1 made a real call.

The benchmark's `tools_unparsed` counter did not catch those three. That is a known gap, to be fixed in the benchmark.
