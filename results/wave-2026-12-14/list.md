# Wave list drawn by selection-rule.md from hf-listing-2026-12-13.json

Rules 1-5, in download order (passers kept, the first few rejections noted):
- ornith-ai/Ornith-1.5-9B-GGUF: PASS (maker, Q4_K_M 5.8 GB, MIT; card names no languages)
- ornith-ai/Ornith-1.5-35B-A3B-GGUF: out, 4-bit over 10 GB
- ornith-ai/Ornith-1.0-9B-GGUF: PASS (maker, Q4_K_M 5.6 GB, MIT; an earlier release, a different base model)
- OsaurusAI/Diplodocus-preview-GGUF: out, a fine-tune of IFM/K2-Horizon-7B
- prism-ml/Ternary-Bonsai-2.5-27B, -2-27B: out, no 4-bit file (ternary)
- unsloth/Ornith-1.5-122B, ornith-ai/Ornith-1.5-397B, Ornith-1.0-35B: out, size
- XHToken/Spark-X2.6-4B-GGUF: PASS (maker, Q4_K_M 3.5 GB, Apache-2.0; card: en, zh)
- AtomicChat/Qwen3.8-Flash-Next-GGUF: out, not maker or usual quantiser
- unsloth/GLM-5.3-Flash-GGUF: out, size
- openbmb/MiniCPM5-2B-GGUF: PASS (maker, Q4_K_M 1.6 GB, Apache-2.0; card: en, zh)
- unsloth/LFM2.5-24B-A2B-GGUF: out, size; InternScience/Sage-A1.5: out, 21.7 GB; OTel-2.0: fine-tune
- unsloth/NVIDIA-Nemotron-3.5-Bolt-E4B-GGUF: PASS (UD-Q4_K_XL 5.1 GB, licence openmdw-1.1 to read; card: 34
  languages incl. ru, de, ja)

Five: Ornith 1.5 9B, Ornith 1.0 9B, Spark-X2.6 4B, MiniCPM5 2B, Nemotron 3.5 Bolt E4B. About 22 GB.
Rule 6 (licence text, thinking switch, loads on db7654fe6, one request read by eye) is checked after download;
a model failing it is replaced by the next passer.
Note: the earlier draft's Gemma 4 E4B / 12B and LFM2.5 1.2B were a pick, not this rule; Google's Gemma 4 small
repos are not in the text-generation listing at all.
