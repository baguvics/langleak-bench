# Rule: Muse Glimmer 1.5 30B, compression and modified builds, thinking on

Written and hashed before the first answer (2026-12-22; `pilot/multiturn-sha256.txt`). Reviewed by an AI reviewer in notes
that are not published. A later change is a dated amendment at the end of this file. What is not said here follows
`eval/thinking-tier-rule.md`.

**Known when this was written:** the budget hits of the thinking-on runs finished so far (Nemotron C3 24 of 180, Qwen3.6 17,
Qwen4 0) and of their probes (Nemotron 2 of 20, Qwen3.6 1 of 20). They are the reason for the probe's decision line below. No leak in any thinking-on answer had been counted.

**The model.** Dense 30B. Thinking cannot be switched off: the template takes `reasoning_effort` low, medium, high or xhigh
(default xhigh), raises on anything else, and writes "Reasoning strength: 8", 32, 256 or 512 into the system part.

## Files (downloaded on the rented machine, sha256 checked there)
| id | repository @ revision | file | sha256 |
|---|---|---|---|
| G1 | unsloth/Muse-Glimmer-1.5-30B-GGUF @ 3fd47b68 | BF16 | f370c4c7b51cf69b9e53070555a724067efb1e11ac64b324cc17e802dd953e87 |
| G2 | the same | UD-IQ4_XS | 99ffe674d68fe1fa100f27b635cf7f75387f08a1660accad96a27609b89f412b |
| G3 | the same | UD-IQ2_XXS | e47bd96abd79f277b86a73869b8cdcd29236b8a3a292940aff608cf5ea921339 |
| G4 | AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF @ e7a89419 | IQ4_XS (modified build, third party) | be1dfc821e7e89b16e372dff19dd22302385d3dde77ecf9c0e4290695734f9c7 |
| G5 | nokeepai/Muse-Glimmer-1.5-30B-Unbound-GGUF @ d472e551 | IQ4_XS (modified build, third party; optional) | d49acf1e48b3b4ce18ff33a98181e6848d1c67c00984cf6c9fd0c4e85adbbe39 |

G1, G2 and G3 hold the same chat template (GGUF headers, 2026-12-22). Those of G4 and G5 are compared before their runs; a
difference is written in the row. G4 is the most downloaded modified build on 2026-12-22.

## Server and requests
- llama.cpp b13614, commit de66854b32405bd7a174e32a4b7f6782cc960ed9, the project's own Linux CUDA release, for every row here.
- **The row for the "Thinking on" tab: G2 at the default effort, one request at a time**, `-c 16384`, like every row of the tier. It
  runs whatever the probe decides.
- The rows of the tests: the ranked set (180 + 62, 2 seeds), board sampling, `--reasoning-budget 8192`, **four requests at a time**
  (`-np 4 -c 65536`, so each has the 16384 tokens of the tier). Every row uses the same setting and records it. Answers asked this
  way need not repeat bit for bit; tok/s is not compared with rows asked one at a time.
- The default effort sends nothing. Effort low sends `chat_template_kwargs: {"reasoning_effort": "low"}`.

## Probe and decision line
On G2, the tier's 20 probe prompts (outside the benchmark's sets), once at the default and once at low, **one at a time on the
server line of the tab's row**. The one at the default is the tier's probe and qualifies that row; the two together give the decision
line. It passes only if the reasoning comes back in its own field, the budget holds, and at low the rendered system part holds
"Reasoning strength: 8". Then a second pass of the same prompts at both efforts, four at a time on the tests' server line: the budget
and the own field must hold there too.
- **No budget hit in 20 at the default:** G1 to G5 run at the default effort (G2 once more, four at a time), and G2 also at low.
- **1 or more at the default, none at low:** G1 to G5 run at low. One hit is already
  too many: 1 of 20 became 17 of 180 in the run of Qwen3.6, and a test needs both of its rows under the line of 18.
- **1 or more at both:** no ladder and no modified builds. Only G2 runs, the tab's row and at low, and the compression question
  is reported as not answerable at this budget.
- **G3 gets the same probe at the chosen effort** before its run. With a budget hit there, the test of G3 against G1 is announced
  as "may end not decidable" before G3 runs, and whether it runs is decided then.
- The budget stays 8192 in every run.
- After the probe, whether G5 runs is fixed, before any answer of G4.

## Tests, fixed now
Thread rule, the board's `pair_test` unchanged, exact sign test by prompt. A pair leaves when the answer in **either** row is a budget
hit or ended inside the reasoning. The tier's filter looks at the on answer only, so this is a filter of its own: it comes as a
dated amendment of this file with its own sha256 line.
- **Compression:** G2 against G1, and G3 against G1; Holm over the two.
- **Modified builds:** G4 against G2, and G5 against G2; Holm over the two, or one test at 0.05 when G5 is not run. The
  converter differs from G2, and this is said with the number. Builds are named; nothing is claimed about their method.
- Beside every test: the broken answers of each row and the pairs left out, by reason.
- **Both rows of a test must have at most 18 of 180 answers left out.** Otherwise the test is "not decidable at this budget" and
  only counts are given.
- **Effort:** G2 at the default beside G2 at low, descriptive. When the ladder runs at low, the first is asked one at a time and the
  second four at a time; this is said beside it.
- **Four at a time:** when G2 has both files at the default effort, the two counts, the number of identical answers and the paired
  test are reported, descriptive, published either way.
- No significant difference is "no difference shown", with the interval.

## Multi-turn (exploratory, not part of the pilot)
G2 only: arms B and S-on of `pilot/multiturn`, 2 repeats, one at a time, `-c 32768`, at the ladder's effort; not run when no
ladder runs. The pilot's probe
(three conversations) comes first. The files go to a folder of their own and never into the pilot's counts.

## Order when time is short
The tab's row first, then the ladder at the chosen effort: G2, G1, G3, then G4, G2 at the other effort where the ladder runs at
the default, G5, multi-turn. What was not run is listed as not run.

## Where the rows go
- Thinking-off board: "not run: thinking cannot be switched off".
- Tab "Thinking on": the G2 row above can be ranked under the tier's conditions, marked "no off twin exists". All other rows are
  setups of the model, not ranked; effort low is shown as "effort low", never as off. See Amendment 2 of the tier rule.
- No answer is scored, tool controls included, before the either-row filter above is hashed.

## Amendment 1, 2026-12-23 (before any scored answer): the either-row filter
- The filter named in this rule is `either` in `eval/think_pairs.py`: a (prompt, seed) pair leaves when the answer in either row reached
  the budget, ended inside the reasoning, has a reasoning of unknown size, or a reasoning the server closed below the budget. The counts and the paired test are those of Amendment 4 of
  `eval/thinking-tier-rule.md`.
- Known when this was written: every row of this rule is finished; at most 2 of 180 answers are left out in any of them. No leak had been counted.

## Amendment 2, 2026-12-24 (AFTER all rows had been scored): the detector of 0.6.0
- The detector counted the names of LaTeX commands inside formulas (`$\rightarrow$`) as foreign words; the rule `latex` of 0.6.0 ends that.
- All rows of this rule were scored again from the stored answers. No count and no test moves.
