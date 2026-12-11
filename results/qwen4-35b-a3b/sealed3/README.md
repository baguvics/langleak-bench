# Third held-back set: one scored run (2026-12-11)

- Prompts: `eval/prompts_sealed3.json`: 90 prompts in 15 languages written for this test by `eval/make_sealed3.py`, plus the 36 control prompts of the second held-back set (`prompts_sealed2.json`), which were already seen during development. Its sha256 `b7e7977e1dad3639c267c207ef9971bac0e53b9ec568f0487585f38fb34a13fc` was published before the run, in commit 9e0bfc6.
- Run: once, on 2026-12-11. Four arms in one session, in this order, on Qwen4-35B-A3B UD-IQ4_XS, llama.cpp, two seeds, thinking off, langleak-bench 0.3.2 with the `--llama` sampling fields.
- Rule: written before the run. It is in `score_sealed3.py`, and it judges one arm, fixed before the run, against the adapter on 12 languages: `adapter_head-latinhan_mix_c12_v2`. `adapter_head-latinhan_mix_c12_v3` was run as report-only and `adapter_lpf32` as a reference; neither is judged by the rule. The scope of 12 languages was set on 2026-12-11, after the earlier sets had been read and before this set was run. Scored once with the 0.3.2 detector; the output is in `score_sealed3.txt`.
- The set is spent, for every fix, including later ones by anyone. Its prompts and answers are public; no fix may be tuned on it and then called tested on it.

| file | loaded | answers with a foreign word, 15 languages | the 12 languages of the rule |
|---|---|---:|---:|
| `adapter.jsonl` | langleak-fix adapter v1.0 | 24 of 180 | 18 of 144 |
| `adapter_lpf32.jsonl` | adapter v1.0 and LPFchan's LoRA v3.2 | 9 of 180 | 7 of 144 |
| `adapter_head-latinhan_mix_c12_v2.jsonl` | adapter v1.0 and the langleak-fix head 1.0 | 6 of 180 | 3 of 144 |
| `adapter_head-latinhan_mix_c12_v3.jsonl` | adapter v1.0 and a second head build, not released | 6 of 180 | 3 of 144 |

The author of this benchmark also made the adapter and the heads. These rows are not on the leaderboard.
