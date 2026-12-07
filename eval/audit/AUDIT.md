# Detector audit by reading

How often is `eval/detect.py` right? A fixed random sample of answers was read and labelled, one answer at a time, by an AI
assistant (the one that also wrote the detector). No human annotator took part.

## Sample

- Pool: every non-control answer of the development runs (main set, Latin set, yi-sudo set; all variants), without
  the answers the `broken` column already removes. 5523 answers.
- Per language: 8 answers the thread rule flags and 8 it does not, drawn with a fixed random seed
  (French and Spanish have only 4 and 2 flagged answers in the pool). 230 answers, in `sample.json`.
- Flagged answers: every reported fragment was read in its sentence. Label `leak` when at least one fragment is a
  foreign word or character that is not a name, an abbreviation, a unit or a term given in brackets.
- Unflagged answers in non-Latin languages: every run of letters from another script was read in its sentence; the
  Japanese and Traditional Chinese answers were also read as text (first 420 characters), because a wrong Han form can
  be a character that the language has too.
- Unflagged answers in German, French, Spanish and Hungarian: the first 800 characters of 5 answers per language were
  read as text.
- One annotator: the AI assistant named above, which knew the rules of the detector, in one pass. This is a
  model-made audit, not a human reading. Labels are in `labels.json`.

## Result

| language | flagged, read | real leak | borderline | false alarm | not flagged, read | missed leak |
|---|---:|---:|---:|---:|---:|---:|
| ru | 8 | 7 | 0 | 1 | 8 | 0 |
| uk | 8 | 8 | 0 | 0 | 8 | 0 |
| de | 8 | 8 | 0 | 0 | 5 | 1 |
| fr | 4 | 4 | 0 | 0 | 5 | 0 |
| es | 2 | 2 | 0 | 0 | 5 | 0 |
| hu | 8 | 8 | 0 | 0 | 5 | 1 |
| el | 8 | 8 | 0 | 0 | 8 | 0 |
| ar | 8 | 8 | 0 | 0 | 8 | 0 |
| he | 8 | 8 | 0 | 0 | 8 | 1 |
| hi | 8 | 8 | 0 | 0 | 8 | 0 |
| th | 8 | 7 | 0 | 1 | 8 | 0 |
| ko | 8 | 8 | 0 | 0 | 8 | 0 |
| ja | 8 | 8 | 0 | 0 | 8 | 1 |
| zh | 8 | 6 | 2 | 0 | 8 | 0 |
| zh-Hant | 8 | 8 | 0 | 0 | 8 | 1 |
| all | 110 | 106 | 2 | 2 | 108 | 5 |

- **Precision.** 106 of 110 flagged answers hold a real leak (96 %; 98 % if the two borderline answers count).
  The two false alarms: a coffee variety name between two Russian words ("Robusta"), and English glosses of technical
  terms in brackets in a Thai answer. The two borderline answers are Chinese texts that quote an English phrase and
  translate it right after.
- **Missed leaks.** 5 of 108 answers that the rule calls clean hold a leak (4.6 %; 95 % interval about 1.5 % to 10.5 %):
  - an English word at the end of a line in Hebrew: the rule wants a native word on both sides;
  - English words that are not on the function-word list, in German ("controlled") and Hungarian ("later");
  - a Chinese word written with characters Japanese also has (爆炸 for 爆発);
  - 只 as the measure word 隻 in Traditional Chinese: the Simplified form is also a Traditional character.
- **Recall, roughly.** The pool has 893 flagged and 4630 unflagged answers. With the rates above that is about 860
  real leaks found and about 210 missed (70 to 490), a recall of about 0.8 (0.64 to 0.92). The estimate is rough: the
  sample is the same size for every language, and the long Latin-script answers were read only in part.

## What follows

- The leak rates of every variant are lower bounds. The misses are of kinds no variant is built to hide from the
  rule, but they are not spread evenly: English words off the list matter most for German and Hungarian.
- A single flagged fragment can be wrong even when the answer is flagged rightly ("KTX" in a Korean answer that also
  has Chinese characters). The tables count answers, not fragments.
- Fragment kinds the rule cannot see at all: a word of the wrong language written in the right script (Russian in a
  Ukrainian answer, Chinese vocabulary in Japanese characters), and accented Latin words in Thai, Japanese and Chinese
  answers.
