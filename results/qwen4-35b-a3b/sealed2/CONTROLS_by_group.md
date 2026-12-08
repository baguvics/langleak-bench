# Second sealed set: controls by group (added after the set was scored; scorer unchanged)

| Variant | names (of 21) | abbr (of 21) | ident (of 21) | jargon (of 6) | code (of 39) | all (of 108) |
|---|---:|---:|---:|---:|---:|---:|
| stock | 20 | 21 | 8 | 6 | 39 | 94 |
| LPFchan v3.1 | 20 | 21 | 6 | 6 | 38 | 91 |
| Ungarbled v2 | 21 | 21 | 5 | 6 | 39 | 92 |
| second adapter | 21 | 21 | 5 | 6 | 36 (39 by the detector alone) | 89 |
| adapter v1.0 | 21 | 21 | 7 | 6 | 39 | 94 |
| second adapter + LPFchan v3.1 | 21 | 21 | 4 | 6 | 27 (38 by the detector alone) | 79 |
| adapter v1.0 + LPFchan v3.1 | 19 | 21 | 4 | 6 | 39 | 89 |
| second adapter + LPFchan v3.1 + script_guard | 20 | 21 | 4 | 6 | 27 (38 by the detector alone) | 78 |
| adapter v1.0 + LPFchan v3.1 + script_guard | 18 | 21 | 4 | 6 | 39 | 88 |
| EuroLangLock (universal) | 21 | 21 | 5 | 6 | 38 (39 by the detector alone) | 91 |

Parse check of the code controls:

| Variant | ok | does not parse | undefined name | no Python block | a name that is not ASCII |
|---|---:|---:|---:|---:|---:|
| stock | 39 | 0 | 0 | 0 | 1 |
| LPFchan v3.1 | 38 | 0 | 0 | 1 | 3 |
| Ungarbled v2 | 39 | 0 | 0 | 0 | 2 |
| second adapter | 36 | 3 | 0 | 0 | 17 |
| adapter v1.0 | 39 | 0 | 0 | 0 | 0 |
| second adapter + LPFchan v3.1 | 27 | 12 | 0 | 0 | 22 |
| adapter v1.0 + LPFchan v3.1 | 39 | 0 | 0 | 0 | 3 |
| second adapter + LPFchan v3.1 + script_guard | 27 | 12 | 0 | 0 | 22 |
| adapter v1.0 + LPFchan v3.1 + script_guard | 39 | 0 | 0 | 0 | 3 |
| EuroLangLock (universal) | 38 | 0 | 0 | 1 | 2 |
