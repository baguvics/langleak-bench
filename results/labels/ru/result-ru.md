# Russian labels: result (2026-12-11)

The rule was written before labelling (`scoring-rule-ru.md`), and the key hash still matches. The reader is the
author: blind to row and model, and the author's fixes are not in the kit. All 90 answers are labelled. Every
mark matches the answer text.

## As labelled (the figures the rule is applied to)

**Flagged answers (50).**

| outcome | answers |
|---|---:|
| leak marked where the detector flagged | 41 |
| leak marked elsewhere only | 2 |
| nothing marked | 6 |
| only unsure marked | 1 |

- Precision is 43/50 = 86%, with a 95% range of 73.8–93.0%.
- By group: Qwen4 30/33, Qwen4 fixes of other authors 13/14, Gemma 4 31B 0/2, Qwen3.8 27B 0/1.

**Unflagged answers (40).** 38 have nothing marked and 2 have a leak marked. The miss rate is 2/40 = 5%, with a
95% range of 1.4–16.5%.

**Other figures.**
- Third column (thread rule): flags 44 of the 45 answers with a leak marked. It also flags 7 answers with no leak
  marked.
- Bother: "yes" 44, "a little" 2, "nothing foreign" 44.
- Whole answer in another language: 0.

## Read afterwards (by the AI reader, labelled as such; not part of the rule's figures)

**The 7 flagged answers without a leak mark.**
- Real leaks the reader passed over: "soli" (ru-001), "Dough" (ru-030), "expertise" (ru-044), "Кinetическая"
  (ru-083, Latin letters inside a Cyrillic word). This is reader fatigue, not detector error.
- `$\rightarrow$` (ru-022, ru-035, both Gemma 4 31B): LaTeX commands inside `$…$` that the detector reads as
  Latin words. A detector error, found by this kit.
- "Energy" (ru-069): marked unsure by the reader.

With the four passed-over leaks counted, precision would be 47/50. That figure is not reported as the reader's.

**The 2 misses.**
- "circulating" inside parentheses (ru-011): the rule that skips text in brackets also skips English inside a
  bracketed Russian clause.
- "Raises", "Safeguards" (ru-017), capitalised English between Russian words: only the thread rule counts them.
  The column "plus foreign words" takes a capitalised Latin word for a name unless common_words.txt holds it.

## What follows, by the rule written before labelling

- **Precision.** The lower bound, 73.8%, is under 80%. So the README's precision sentence changes: it gives
  86% (73.8–93.0) for one Russian pilot, reader the author. The rules behind the "nothing marked" answers are
  listed for the next detector version:
  - LaTeX inside `$…$` (`\rightarrow`) is read as Latin words.
  - The reader passed over four real leaks. The next kit gets a stronger "not answered" highlight (done), and
    the README says that a single reader misses some leaks.
- **Misses.** The lower bound, 1.4%, is not over 5%, so there is no action beyond naming the kinds for the next
  version: English inside a bracketed native clause, and capitalised English words.
- **Loans.** "Only loans marked" is 0 of 50. The loan question gets no Russian evidence either way.
- **The 0.4.0 rules do not change before the next detector version.**
