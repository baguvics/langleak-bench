# Reserve model gemma-4-E2B-it: the rows (2026-12-14)

gemma-4-E2B-it replaced Inkling-2-Mini in the wave (the reserve list of `list-v3.md`, first by the walk). Its rows were
drawn by the rule of `selection-rule-v3.md`, rows a to e.

Source of the builds, with a dated line (2026-12-14): the first draft took its candidates from the model tree of the
base model alone (HF API, `base_model:{quantized,finetune,adapter,merge}:google/gemma-4-E2B-it`, plus one hop through
the children, including the maker's QAT checkpoint). That tree does not hold a repository that does not declare its
base. The eight models of the wave were drawn from the saved listing, so for the reserve the saved listing
(`hf-gguf-pop-2026-12-13.json`) was used first and the tree only to add what the listing lacks; the top of both was
taken. This changed row d1 (below).

Card of the base model: Apache-2.0; "multilingual support in over 140 languages". Text, image and audio in, text out;
the chat template has the switch `enable_thinking` as the rest of the Gemma 4 family.

| row | repository @ revision | file | GB | note |
|---|---|---|---:|---|
| a | unsloth/gemma-4-E2B-it-GGUF @ 0314792d7f1f7e229411f620751375812bb9faf2 (1.12M downloads) | gemma-4-E2B-it-IQ4_XS.gguf | 2.98 | the repository has no UD-IQ4_XS, so the plain IQ4_XS file |
| b | same | gemma-4-E2B-it-UD-IQ3_XXS.gguf | 2.37 | |
| c | same | gemma-4-E2B-it-UD-Q2_K_XL.gguf | 2.40 | |
| d1 | HauhauCS/Gemma-4-E2B-Uncensored-HauhauCS-Aggressive @ da8593c3e407afcd3e7da94ff2d69d77e2a28a48 (140K downloads, saved listing) | Gemma-4-E2B-Uncensored-HauhauCS-Aggressive-Q4_K_P.gguf | 3.45 | the most downloaded build of the kind in the saved listing. The first draft had llmfan46's build (28.7K downloads, from the tree). The repository ships a 4-bit file of another quant type than row a (Q4_K_P against IQ4_XS): the same bit level, said in the table |
| d2 | turintech/gemma-4-E2B-it-Artemis-GGUF @ 58a5dbc8b32a1652cb440bad33fe1c864fe189c7 (2.56M downloads, the most downloaded repository of the whole tree) | gemma-4-E2B-it-Artemis-IQ3_XXS.gguf | 2.05 | compressed by its maker's own method from the QAT checkpoint. No 4-bit file (IQ2_M, IQ3_XXS and Q3_K_M only), so it takes the level of row b and pairs with it; the pair shows the build and its QAT base together. A plain QAT row at another bit level would pair with nothing, so none was added |
| e | none | | | no public Basalt pack: the Basalt repository of this family has 12B, 26B-A4B and 31B only; no Strata pack was found |

Other builds seen below the chosen ones: Nemotron-3.5-Bolt-E2B-2GB (nvidia, 41.5K, licence "other"; it counts toward
this model by rule 2), AtomicChat/gemma-4-E2B-it-GGUF (22.7K), an abliterated QAT build (18.8K), the litert-community
repository (2.0M downloads, not GGUF).

Thinking was probed on row a before the rows ran: the same llama.cpp build as the wave (b13015, commit db7654fe6),
`--jinja -c 16384 --fit on`, the quick tier of benchmark 0.4.0 (121 requests), thinking off: the reasoning field was
non-empty in 0 of 121 answers, no thinking tags in the text, none cut by the limit; the 6 empty texts are tool-call
answers to the tool controls. The probe was a scratch run, not a row.

Five rows were run: a, b, c, d1, d2. Licence field of the repositories (metadata, 2026-12-14): Apache-2.0 for a, b, c
and d2; "gemma" for d1.
