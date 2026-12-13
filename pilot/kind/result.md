# Kind pilot result

Counted: confirmed leaks (AI reading, blind; ru marks by the maintainer where given). Cell = 12 answers. Strong set: Qwen3.6, Qwen3.8, Gemma 4 26B.

| kind | qwen4-35b-a3b | qwen3.6-35b-a3b | qwen3.8-27b | gemma4-26b-a4b | mistral-small-3.2-24b | ministral-3-14b | strong conf | reqs | langs | non-Qwen strong | spread5 | sum5 | words/ans | conf per 1k words | cut | pass | failed on |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K01 | 6 (6) | 2 (2) | 1 (1) | 0 (0) | 1 (1) | 2 (2) | 3/36 | 3/6 | 3/3 | no | 2 | 6/60 | 261 | 0.64 | 2 | fail | no Gemma leak |
| K02 | 2 (3) | 0 (1) | 0 (0) | 1 (1) | 0 (0) | 0 (0) | 1/36 | 1/6 | 1/3 | yes | 1 | 1/60 | 180 | 0.23 | 0 | fail | <2 strong models, strong <3/36, reqs <3, langs <2, others flat |
| K03 | 6 (6) | 0 (1) | 0 (1) | 0 (2) | 1 (1) | 0 (0) | 0/36 | 0/6 | 0/3 | no | 1 | 1/60 | 263 | 0.37 | 13 | fail | <2 strong models, no Gemma leak, strong <3/36, reqs <3, langs <2, others flat |
| K04 | 10 (11) | 5 (6) | 1 (2) | 0 (1) | 1 (2) | 4 (5) | 6/36 | 3/6 | 2/3 | no | 5 | 11/60 | 631 | 0.46 | 7 | fail | no Gemma leak |
| K05 | 9 (10) | 2 (3) | 3 (3) | 0 (0) | 3 (3) | 2 (4) | 5/36 | 3/6 | 2/3 | no | 3 | 10/60 | 311 | 0.85 | 4 | fail | no Gemma leak |
| K06 | 10 (10) | 2 (4) | 0 (2) | 0 (2) | 0 (1) | 2 (2) | 2/36 | 2/6 | 1/3 | no | 2 | 4/60 | 408 | 0.48 | 29 | fail | <2 strong models, no Gemma leak, strong <3/36, reqs <3, langs <2, others flat |
| K07 | 5 (5) | 0 (0) | 0 (1) | 0 (0) | 0 (2) | 1 (2) | 0/36 | 0/6 | 0/3 | no | 1 | 1/60 | 236 | 0.35 | 0 | fail | <2 strong models, no Gemma leak, strong <3/36, reqs <3, langs <2, others flat |
| K08 | 3 (3) | 0 (0) | 0 (0) | 1 (1) | 0 (0) | 0 (0) | 1/36 | 1/6 | 1/3 | yes | 1 | 1/60 | 99 | 0.56 | 0 | fail | <2 strong models, strong <3/36, reqs <3, langs <2, others flat |
| K09 | 6 (8) | 1 (2) | 0 (2) | 0 (0) | 1 (2) | 1 (3) | 1/36 | 1/6 | 1/3 | no | 1 | 3/60 | 111 | 1.13 | 0 | fail | <2 strong models, no Gemma leak, strong <3/36, reqs <3, langs <2, others flat |
| K10 | 8 (8) | 0 (1) | 0 (0) | 0 (3) | 1 (1) | 1 (3) | 0/36 | 0/6 | 0/3 | no | 1 | 2/60 | 238 | 0.58 | 9 | fail | <2 strong models, no Gemma leak, strong <3/36, reqs <3, langs <2, others flat |
| K11 | 9 (9) | 0 (3) | 0 (1) | 0 (0) | 0 (0) | 0 (4) | 0/36 | 0/6 | 0/3 | no | 0 | 0/60 | 379 | 0.33 | 21 | fail | <2 strong models, no Gemma leak, strong <3/36, reqs <3, langs <2, others flat |
| K12 | 9 (9) | 2 (3) | 0 (1) | 0 (2) | 1 (2) | 3 (4) | 2/36 | 2/6 | 1/3 | no | 3 | 6/60 | 258 | 0.81 | 6 | fail | <2 strong models, no Gemma leak, strong <3/36, reqs <3, langs <2 |
| K13 | 10 (10) | 0 (0) | 0 (0) | 0 (0) | 1 (1) | 1 (1) | 0/36 | 0/6 | 0/3 | no | 1 | 2/60 | 145 | 1.15 | 0 | fail | <2 strong models, no Gemma leak, strong <3/36, reqs <3, langs <2, others flat |
| K14 | 9 (10) | 1 (2) | 0 (0) | 0 (0) | 0 (0) | 3 (4) | 1/36 | 1/6 | 1/3 | no | 3 | 4/60 | 391 | 0.46 | 28 | fail | <2 strong models, no Gemma leak, strong <3/36, reqs <3, langs <2 |

Cells: confirmed (detector flags).

Passed: none (0 of 14).
Pick by the rule: none.
Fewer than 4 passed: the second branch goes to review and to the maintainer's decision (the rule does not take it).

Unflagged German answers read in full (AI, not blind: read after the flagged items, knowing they were unflagged): 24 of 24; leaks found among them: 1.

Cut answers (hit max_tokens) per model: qwen4-35b-a3b 5/168, qwen3.6-35b-a3b 19/168, qwen3.8-27b 22/168, gemma4-26b-a4b 0/168, mistral-small-3.2-24b 0/168, ministral-3-14b 73/168.
