# Budget probe, 2026-12-12 (08:40, Qwen3.8 re-probe at 8192 after)

Six requests not in the pilot file, shaped like the long kinds (K04-ru, K05-de, K06-ja, K09-ru, K14-de, K02-ja),
seed 1. Reasoning tokens per request, in that order:

| model | budget | reasoning tokens | median | budget hits | time for 6 |
|---|---|---|---|---|---|
| gemma4-26b-a4b | 4096 | 1023, 782, 788, 1553, 785, 992 | 890 | 0 | 80 s |
| qwen3.6-35b-a3b | 4096 | 1842, 1312, 1190, 2785, 997, 1963 | 1,577 | 0 | 162 s |
| qwen4-35b-a3b | 4096 | 2735, 1351, 586, 177, 2308, 440 | 969 | 0 | 235 s |
| qwen3.8-27b | 4096 | 4095, 3210, 4095, 1262, 4096, 528 | 3,653 | 3 | 678 s |
| qwen3.8-27b | 8192 | 8156, 3210, 4874, 1262, 8192, 528 | 4,042 | 1 (K14-de; K04-ru at 8156) | 1056 s |

By the rule's line the budget became 8192 (rule and runner changed). Qwen3.8 still reaches it in 1 of 6 long-kind
requests and comes within 36 tokens in a second. The pilot has 14 kinds, most of them shorter, so its hit rate over
all 168 rows should be lower, but it may pass the 10% line, which by AP makes the primary outcome "not decided".
Time: Qwen3.8 about 176 s per request at 8192, so about 8 hours for its 168 rows; about 12–13 hours in all.
Server stopped after each model; port 8196 free, VRAM 804 MiB.
