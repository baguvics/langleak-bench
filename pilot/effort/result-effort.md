# Effort run result (Qwen4-35B-A3B, reasoning effort off / low / high / xhigh)

Scored by score_effort.py under effort-rule.md. Detector: langleak-bench 0.4.0 eval/detect.py (sha256 18780d2aafb9..., the hash stamped in every row), column "words" (a foreign word or character), final answer only. The off arm ran on 2026-12-16; low, high and xhigh on 2026-12-17 after a pause (interruption-note-2026-12-16.md).

## H1: off vs high (540 pairs, same prompt and seed)

**Effort changes leaks:** off 263, high 197 of 539 pairs; discordant 57 high-only against 123 off-only; exact McNemar p = 9.69e-07.

By prompt (sign test of rule v3, added after the result was known): 43 prompts fewer, 21 more, p = 0.0081; change -12.2 points (95% range -17.8 to -6.9). Column "script" (no word list) by prompt: 41 fewer, 18 more, p = 0.0038.

Pairs left out: 1 (0 broken in either arm, 1 with the high answer longer than A).

## Secondary (reported, not judged): each level against off

| level | pairs kept | off leaks | level leaks | level-only | off-only | McNemar p | prompts fewer / more | sign test p (by prompt) | left out |
|---|---|---|---|---|---|---|---|---|---|
| low | 539 | 263 | 221 | 70 | 112 | 0.00228 | 40 / 26 | 0.11 | 1 |
| high | 539 | 263 | 197 | 57 | 123 | 9.69e-07 | 43 / 21 | 0.0081 | 1 |
| xhigh | 538 | 262 | 175 | 49 | 136 | 1.17e-10 | 47 / 16 | 0.00012 | 2 |

## Per arm

| arm | leak items | broken | causes | loops (detector) | answer cut at limit | median reasoning tokens | max reasoning tokens | leaks among not broken |
|---|---|---|---|---|---|---|---|---|
| off | 540 | 0 | - | 2 | 2 | 0 | 0 | 264 of 540 |
| low | 540 | 1 | {'ended inside thinking': 1} | 0 | 0 | 121 | 1812 | 221 of 539 |
| high | 540 | 0 | - | 1 | 1 | 694 | 4941 | 198 of 540 |
| xhigh | 540 | 0 | - | 1 | 1 | 844 | 5752 | 177 of 540 |

Answers longer than A per arm: {'off': 1, 'low': 0, 'high': 1, 'xhigh': 2}.

Loops are counted by the detector's broken_reason and stay inside the "words" column, as on the board; the rule's "broken" is only a missing or empty final answer.

## Off vs high by language (secondary)

| lang | off | high |
|---|---|---|
| ar | 16 | 17 |
| de | 15 | 4 |
| el | 33 | 25 |
| es | 2 | 1 |
| fr | 6 | 3 |
| he | 16 | 13 |
| hi | 17 | 9 |
| hu | 12 | 14 |
| ja | 21 | 9 |
| ko | 26 | 17 |
| ru | 21 | 17 |
| th | 33 | 30 |
| uk | 15 | 9 |
| zh | 0 | 2 |
| zh-Hant | 30 | 27 |
