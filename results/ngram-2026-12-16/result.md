# Qwen4 n-gram experiment: result (rule draft 2, k = 10, line 0.005)

Ranked tier (seeds 1 and 2, 180 answers per row), thread column, eval/tables.pair_test of langleak-bench 0.4.1 (a broken answer in either row leaves its prompt-seed out; exact two-sided sign test on prompts).

## Rows (descriptive)

| row | leaks (thread) of answers | broken (loops) | controls |
|---|---|---|---|
| x-iq4xs-iq4nl | 85 of 180 | 0 | code 10/10, language 30/30, names 9/10, tools 11/12 |
| x-iq4xs-q51 | 78 of 180 | 1 | code 10/10, language 30/30, names 10/10, tools 12/12 |
| x-iq4xs-q80 | 84 of 180 | 0 | code 10/10, language 30/30, names 10/10, tools 11/12 |
| x-iq4xs-bf16 | 81 of 180 | 0 | code 10/10, language 30/30, names 10/10, tools 11/12 |
| x-iq3s-q80 | 69 of 180 | 1 | code 10/10, language 30/30, names 10/10, tools 12/12 |
| x-iq2m-q80 | 70 of 180 | 0 | code 10/10, language 30/30, names 10/10, tools 12/12 |
| qwen4-b-ref | 70 of 180 | 0 | code 10/10, language 30/30, names 10/10, tools 12/12 |
| qwen4-d2 | 98 of 180 | 1 | code 10/10, language 29/30, names 10/10, tools 12/12 |

## The ten tests

| # | set | base | row | pairs | base leaks | row leaks | prompts fewer / more | p | answers fixed / new | change, pts (95%) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | A | x-iq4xs-q80 | x-iq3s-q80 | 179 (-1 broken) | 83 | 68 | 28 / 15 | 0.066 | 42 / 27 | -8.4 (-17.2..0.6) | no difference detected on these answers |
| 2 | A | x-iq3s-q80 | x-iq2m-q80 | 179 (-1 broken) | 68 | 69 | 19 / 21 | 0.87 | 28 / 29 | +0.6 (-7.9..9.0) | no difference detected on these answers |
| 3 | A | x-iq4xs-q80 | x-iq2m-q80 | 180 (-0 broken) | 84 | 70 | 24 / 13 | 0.099 | 32 / 18 | -7.8 (-15.0..0.0) | no difference detected on these answers |
| 4 | A | x-iq3s-q80 | qwen4-d2 | 178 (-2 broken) | 67 | 96 | 6 / 30 | 7e-5 | 11 / 40 | +16.3 (8.5..23.6) | a difference |
| 5 | B | x-iq4xs-iq4nl | x-iq4xs-q51 | 179 (-1 broken) | 84 | 77 | 21 / 17 | 0.63 | 33 / 26 | -3.9 (-11.8..4.5) | no difference detected on these answers |
| 6 | B | x-iq4xs-q51 | x-iq4xs-q80 | 179 (-1 broken) | 77 | 83 | 19 / 24 | 0.54 | 23 / 29 | +3.4 (-5.1..11.2) | no difference detected on these answers |
| 7 | B | x-iq4xs-q80 | x-iq4xs-bf16 | 180 (-0 broken) | 84 | 81 | 23 / 19 | 0.64 | 33 / 30 | -1.7 (-10.6..6.7) | no difference detected on these answers |
| 8 | B | x-iq4xs-iq4nl | x-iq4xs-bf16 | 180 (-0 broken) | 85 | 81 | 19 / 17 | 0.87 | 29 / 25 | -2.2 (-9.4..5.0) | no difference detected on these answers |
| 9 | B | qwen4-b-ref | x-iq3s-q80 | 179 (-1 broken) | 70 | 68 | 21 / 19 | 0.87 | 26 / 24 | -1.1 (-8.4..6.7) | no difference detected on these answers |
| 10 | B | x-iq4xs-iq4nl | x-iq4xs-q80 | 180 (-0 broken) | 85 | 84 | 20 / 23 | 0.76 | 28 / 27 | -0.6 (-9.4..7.8) | no difference detected on these answers |
