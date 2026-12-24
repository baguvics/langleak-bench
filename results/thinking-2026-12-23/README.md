# Thinking-on tier, the runs of 2026-12-21 and 2026-12-22

Five models on one desktop (RTX 5070 Ti, llama-server b13015), each asked twice on the same server: with thinking on
(`*-think-on.jsonl`) and with thinking off (`*-think-off.jsonl`, the twin). The ranked set: 180 answers and 62 controls
per file. `*.run.json` is the run record: server, request settings, stamps, counts.

Rule, fixed before the first scored answer: [eval/thinking-tier-rule.md](../../eval/thinking-tier-rule.md). Numbers:
the tab "Thinking on" of the leaderboard page, built by `eval/thinking_board.py` from
[results/thinking_rows.json](../thinking_rows.json). The two Nemotron files were asked with an extra start token that the
model's GGUF puts before every prompt; the page shows the rerun without it
([results/nemotron-labs-cascade-3](../nemotron-labs-cascade-3/README.md)), and these stay for the comparison. These files are on no board of the thinking-off leaderboard.
