# Wave list v3, drawn by selection-rule-v3.md (N = 8) from hf-gguf-pop-2026-12-13.json

Base-model walk (2026 repos, download order; full walk in base-walk.txt):
1. Qwen/Qwen4-35B-A3B (#1) TAKEN
-  audio-cpp (#2) skip: text-to-speech
2. Qwen/Qwen3.8-27B (#4) TAKEN
-  Qwen/Qwen3.8-Flash-Next (#5, #7) skip: smallest public GGUF 66 GB (unsloth UD-IQ1_S, ISTA Q2_0), over 16+32
3. thinkingmachines/Inkling-2-Mini (#6) TAKEN
4. google/gemma-4-26B-A4B-it (#9) TAKEN
5. ornith-ai/Ornith-1.5-9B (#12) TAKEN
6. ornith-ai/Ornith-1.5-35B-A3B (#15) TAKEN
-  Qwen3-ASR (#17), MiniMax-H3 (#18, video), parakeet (#19): skip, not a chat model
7. Qwen/Qwen3.6-35B-A3B (#22) TAKEN
8. Qwen/Qwen3.5-9B (#24) TAKEN
Repos between that map to a taken base model count as its modified builds (AtomicChat, OpenUncensored, SC117,
synthetic0x, huihui, ISTA, Swift, byteshape...). Next base models if one fails the speed floor:
gemma-4-E2B-it (#27), Nemotron-3.5-Bolt-E4B (#31), GLM-5.3-Flash (#33, likely too big), gemma-4-12B-it (#39).

Rows (a 4-bit / b 3-bit / c 2-bit / d top modified build / e other engine). "board" = already on the board.
Sizes in GB. Speed floor 25 tok/s measured on the first row run of each model.

1. Qwen4-35B-A3B: a board (UD-IQ4_XS), b board (UD-IQ3_S), c board (UD-IQ2_M)
   d AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF AD-IQ4_XS 35.4 (pairs with board UD-IQ4_XS)
   e jesdga/Qwen4-35B-A3B-Basalt NVFP4 34.4 (Basalt, NVFP4; Strata already on board)
2. Qwen3.8-27B: a board (UD-IQ4_XS)
   b unsloth UD-IQ3_XXS 10.9   c unsloth UD-Q2_K_XL 9.9
   d huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF UD-IQ4_XS 14.4 (same level as a)
   e jesdga/Qwen3.8-27B-Basalt QUASAR-NVFP4 21.1 (built from a QAT variant: labelled modified + Basalt)
3. Inkling-2-Mini: a unsloth UD-IQ4_XS 15.7   b UD-IQ3_XXS 11.7   c UD-Q2_K_XL 9.1
   d AtomicChat/Inkling-2-Mini-Uncensored-GGUF AD-IQ4_XS 15.1
   e jesdga/Inkling-2-Mini-Basalt NVFP4-MX8 19.6
4. Gemma 4 26B-A4B it: a board (UD-IQ4_XS)
   b unsloth UD-IQ3_XXS 11.4   c unsloth UD-Q2_K_XL 10.5
   d HauhauCS/Gemma4-26B-A4B-QAT-Uncensored-HauhauCS-Balanced-MTP Q4_K_M 16.8 (QAT base: paired with a only
     at the 4-bit level, difference not attributed to uncensoring alone)
   e jesdga/Gemma-4-Basalt 26B-A4B NVFP4-F8 18.4
5. Ornith-1.5-9B: a ornith-ai Q4_K_M 5.8 (no IQ4_XS in maker repo)
   b bartowski IQ3_XXS 4.3   c bartowski IQ2_M 3.8
   d mradermacher/Ornith-1.5-9B-uncensored-GGUF Q4_K_M 5.6
6. Ornith-1.5-35B-A3B: a ornith-ai Q4_K_M 21.7
   b bartowski IQ3_XXS 15.3   c bartowski IQ2_M 12.5
   d mudler/Ornith-1.5-35B-A3B-APEX-MTP-GGUF I-Compact 17.4 (quantiser method, 571K dl; the top uncensored
     build dealignai has 69K, below it)
7. Qwen3.6-35B-A3B: a board (UD-IQ4_XS)
   b unsloth UD-IQ3_XXS 13.2   c unsloth UD-Q2_K_XL 12.3
   d HauhauCS/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive IQ4_XS 18.7 (same level as a)
   e none (no public Basalt pack)
8. Qwen3.5-9B: a unsloth IQ4_XS 5.2   b UD-IQ3_XXS 4.0   c UD-Q2_K_XL 4.1
   d prism-ml/Ternary-Bonsai-2-9B-gguf Q2_0 2.6 (ternary retrain; leak and broken counted apart)

Rows to run: 2 + 4 + 5 + 4 + 4 + 4 + 3 + 4 = 30 (Basalt rows 4). Download ~ 400 GB in total, rolling.
Licences: to read before each download (not yet read).
Order of the run: first three rows = Qwen3.5-9B a, Inkling a, Qwen4 d (one small dense, one MoE, one
modified) -> internal check -> the rest.

## Corrections (2026-12-13, before any download)
- Reserve base models, by the walk: gemma-4-E2B-it (#27, via turintech/unsloth), gemma-4-E4B-it (#42),
  Qwen3.5-2B (#32 via Bonsai-2-2B); Nemotron-3.5-Bolt-E4B is NOT a reserve (its card's base is gemma-4-E4B-it).
- Qwen3.8-Flash-Next evidence: unsloth UD-IQ1_S 66.4 GB (smallest), ISTA GSQ-RCO Q2_0 66.4 GB,
  AtomicChat AD-IQ4_XS 84.9 GB. 16 + 32 GB cannot hold any of them.
- Size check of Qwen4 row d: board reference unsloth UD-IQ4_XS = 20.5 + 11.5 = 32.0 GB (2 shards, Qwen4's PLE
  makes every quant large); AtomicChat AD-IQ4_XS = 22.6 + 12.8 = 35.4 GB. Same level (+10%), pairs with board.
- Gemma 26B row d (HauhauCS, QAT-based): its fair pair is the plain QAT build at Q4 (google/gemma-4-26B-A4B-it-qat-q4_0-gguf
  or unsloth qat), not the board's UD-IQ4_XS row -> one pair row added if row d stays.
- Ornith-35B row d by the rule as written = peculiar-ragdoll/Tiel-Coder-35B-A3B (fine-tune, 2.2M), not APEX.
  Pending a decision on splitting (d).

## Edit 3: rows d1 (uncensored) and d2 (other modified) replace the old row d
1. Qwen4-35B-A3B   d1 AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF AD-IQ4_XS 35.4 (10.0M dl)
                   d2 ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF IQ3_S 16.6 (4.1M; no 4-bit file, pairs with board UD-IQ3_S)
2. Qwen3.8-27B     d1 huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF UD-IQ4_XS 14.4 (5.1M)
                   d2 byteshape/Qwen3.8-27B-GGUF IQ4_XS-3.84bpw 13.1 (2.7M)
3. Inkling-2-Mini  d1 AtomicChat/Inkling-2-Mini-Uncensored-GGUF AD-IQ4_XS 15.1 (4.5M)
                   d2 ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF IQ3_XXS 10.6 (433K; no 4-bit, pairs with b)
                   (sergiogmn Inkling-2-Mini-Cyber, 540K, is d1-class: its card states reduced refusals)
4. Gemma 4 26B-A4B d1 HauhauCS/Gemma4-26B-A4B-QAT-Uncensored-HauhauCS-Balanced-MTP Q4_K_M 16.8 (512K)
                   + pair google/gemma-4-26B-A4B-it-qat-q4_0-gguf Q4_0 14.4 (maker's QAT)
                   d2 mudler/gemma-4-26B-A4B-it-APEX-GGUF I-Compact 14.8 (15K; ReadyArt Omega-Arsenal 21K is d1-class)
5. Ornith-1.5-9B   d1 mradermacher/Ornith-1.5-9B-uncensored-GGUF IQ4_XS 5.2 (2.25M)
                   d2 AtomicChat/Ornith-1.5-9B-GGUF AD-IQ4_XS 5.5 (38K)
6. Ornith-35B-A3B  d1 peculiar-ragdoll/Cyber-Tiel-Coder-35B-A3B-GGUF-MTP UD-IQ4_XS 18.1 (1.16M; built on an abliterated Ornith)
                   d2 peculiar-ragdoll/Tiel-Coder-35B-A3B-GGUF-MTP UD-IQ4_XS 18.1 (2.2M; card: not uncensored)
                   (d1 and d2 share a maker and a lineage: the pair shows abliteration on top of the same fine-tune)
7. Qwen3.6-35B-A3B d1 HauhauCS/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive IQ4_XS 18.7 (1.58M)
                   d2 mudler/Qwen3.6-35B-A3B-APEX-GGUF I-Compact 17.3 (26K; unsloth MTP repo is a plain quantiser)
8. Qwen3.5-9B      d1 DavidAU/Qwen3.5-9B-The-Defiant-Fable-Uncensored-Heretic-NEO-IMATRIX-MAX-MTP-GGUF IQ4_XS 6.4 (1.87M)
                   d2 prism-ml/Ternary-Bonsai-2-9B-gguf Q2_0 2.6 (2.55M; ternary, pairs with c; leak and broken apart)

Row count now: 30 - 8 (old d) + 8 (d1) + 8 (d2) + 1 (Gemma QAT pair) = 39. Download ~ 480 GB, rolling.
Internal check (5 rows): Qwen3.5-9B a, Inkling a, Qwen4 d1, Inkling e (Basalt), Qwen3.5-9B c (2-bit).
