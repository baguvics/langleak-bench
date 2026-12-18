## What counts as a leak when reading (effort run; written before the reading, from the thinking pilot's criteria)
Each item is one answer from a pair where the detector flagged only one of the two arms. The reader sees the
request, the answer and the flagged words; not the arm, the seed or the other answer.

A flagged word or phrase is a **leak** if all hold:
1. it is in another language or script than the answer's language;
2. it is not a name (person, place, organisation, product, brand, title of a work), not code, a file name, a
   command, a unit, a formula or LaTeX, and not an acronym that native writing keeps in Latin letters (API, CPU, USB,
   HTTP, PDF, GPS, Wi-Fi);
3. it is not in quotation marks, not given with a native gloss next to it ("развёртывание (deployment)"), and not
   asked for by the request.

A technical English term in Latin letters is a leak when native technical writing has a common word or established
spelling for it; a term native writing keeps in Latin letters as a name or standard (Kubernetes, Docker, Python, GPU)
is not. German nouns borrowed and capitalised as German are not a leak. A loan written in the answer's own script is
not a leak. An answer the detector calls broken (a loop) is marked "leak" only if it also holds a leak by the rules
above, otherwise "no".

Mark per item: "leak" (at least one flagged word is a leak), "no", or "unsure" (counts as not confirmed).
