# Scoring rule for the Russian labels (written before labelling)

Kit `ru-20261211-fd50eb45`. The key file `key-ru.json` has sha256 a33c72a425f23f6b32288e208ae72de11dd0e0ffb40e4b709e230db08823dac3. The reader (the benchmark's author) does not open the
key until the labels are in.

**Who reads.** The reader is the author of the benchmark and of the detector. He is blind to the row and the
model, but knows what the detector looks for. The labels are a pilot for one language, named as such. They are
used for the detector's precision and misses, and never for a count per row or per fix. The answers of the
author's fixes are not in the kit.

**What is counted.** The script is `eval/label_kit.py --score`.
- Flagged answers (column "plus foreign words"), in five groups:
  - a leak marked where the detector flagged;
  - a leak marked elsewhere only;
  - only loans marked;
  - only unsure marked;
  - nothing marked.
- Unflagged answers: leak / loan only / unsure only / nothing.
- The third column (the thread rule) against "a leak marked".
- "Would the foreign text bother you", and "whole answer in another language".
- "Only loans marked" is reported on its own line and never folded into "no leak": it answers the loan-term
  question.

**What follows from the result.**
- **Precision of the flags.** Precision = (leak where flagged + leak elsewhere) / flagged answers labelled. It is
  reported with a 95% interval and per model group, because the flagged half is drawn over groups and is not the
  board's mix.
  - If the lower bound is under 80%, the README's sentence on precision is changed, and the rules behind the
    "nothing marked" answers are listed for the next detector version.
  - At 80% or more, the README gets the figure and nothing else changes.
- **Misses.** Misses = unflagged answers with a leak marked, out of 40, with the interval. "0 of 40" is reported
  as "under about 9%".
  - A miss rate whose lower bound is over 5% names the kind of text that was missed, for the next version.
- **Loans.** If "only loans marked" is 10% or more of the flagged answers, the loan question (multi-word English
  terms) goes to the next detector version, together with the labels of other languages; nothing changes in 0.4.x.
- **No change before the next detector version.** Whatever the result, the 0.4.0 rules are not changed before the
  next detector version (the eight-week line).

**Limits to state with the result.**
- The 90 answers come from 6 requests and 12 request-and-seed cells; they are not 90 independent texts.
- The unflagged half is matched to the flagged half by request only as far as the pool allows. Long answers of
  the unchanged model are mostly flagged, so the unflagged half still leans short: mean 1,237 characters against
  1,659.
