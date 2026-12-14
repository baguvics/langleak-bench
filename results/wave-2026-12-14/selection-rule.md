# Wave selection rule (written 2026-12-13 before the list is drawn)

Listing: HF API, text-generation models with the gguf filter, sorted by downloads, top 300, saved as
`hf-listing-2026-12-13.json` before the rule is applied.

Take, in download order, the first five repositories that meet all of:
1. created in 2026 (current models, not 2024-2025 ones);
2. the repository belongs to the model's maker, or to unsloth, bartowski, lmstudio-community or ggml-org
   (the usual quantisers); one repository per base model (the first in download order);
3. an instruct/chat base model, not a fine-tune, merge, distill, "uncensored", abliterated, or speed/quant
   variant of another model (names like Distill, Artemis, Turbo, OBLITERATED, Heretic, GSQ, NVFP4, Strata are out);
4. not a model already on the board (Qwen4-35B-A3B, Qwen3.6-35B-A3B, Qwen3.8-27B, Gemma 4 26B-A4B, Gemma 4 31B,
   Mistral Small 4 / 3.2, Ministral 3 14B, Llama 4 Scout, Qwen3-4B, Gemma 3 12B);
5. a 4-bit file (Q4_K_M, Q4_0/QAT, IQ4_XS) under 10 GB;
6. after the list is drawn: the licence allows publishing outputs and benchmarking (read on the card); the
   model has a thinking switch off or does not think; it loads on llama.cpp db7654fe6. A model failing 6 is
   replaced by the next one that meets 1-5.
