# Qwen3.8-Flash-Next 125B: where the runs departed from the rule (written 2026-12-21, after the runs, before publication)

`../rule.md` is left as it was hashed. This note states how the runs differed from its wording and what each
difference means. It was checked in a review that is not published.

1. **Hardware of the 4-bit row.** The rule names one rented A100 SXM 80 GB (community).
   - The first such host failed CUDA initialisation (`cuInit` error 802) before any benchmark answer, and was
     released.
   - The run used one rented RTX PRO 6000 96 GB (secure) instead, with llama.cpp built on it from the same commit
     db7654fe6 (CUDA, sm_120).
   - No answer from the A100 host exists, so nothing was dropped.
2. **The thinking probe of the 4-bit row.** The rule puts a 20-answer probe first.
   - On the rented GPU the benchmark ran in one pass, and reasoning was checked on the whole run afterwards: 0 of 242
     answers.
   - The launch line there was
     `llama-server -m <UD-Q4_K_XL shard 1> --fit on -c 16384 --host 127.0.0.1 --port 8199 --jinja --no-webui`, the
     wave's line.
3. **How the desktop rows were started.** The rule says "started from Task Scheduler".
   - Both desktop rows were started from a batch file by the maintainer, with the desktop app closed to free memory.
   - The batch file ran the same runner and the same 20-answer guard (0 of 20 in each row).
   - Both runs finished whole, which is what the Task Scheduler clause protected.
4. **The n-gram table of UD-IQ1_M.** The rule expected the UD-Q2_0 table shard to be re-stamped for UD-IQ1_M.
   - The Hugging Face hash of the UD-IQ1_M shard 3 equals the hash of the UD-Q2_0 shard 3 (05716382…): the two files are
     identical.
   - The UD-IQ1_M folder held a hard link to the untouched UD-Q2_0 shard, whose whole-file sha256 equals the hash Hugging
     Face lists. That is the rule's own acceptance test, and nothing was rewritten.
   - The UD-Q4_K_XL table shard is a different file (another hash, 5de8b5db…) and was not compared byte by byte.
5. **Speed.** The site's speed column is measured at the start of a run.
   - On the desktop the n-gram table is read lazily from NVMe and is cold at that moment (12.7 and 11.5 tok/s).
   - The medians over answers of 100+ tokens (26.8 and 28.9 tok/s) are given beside them, labelled as such.
