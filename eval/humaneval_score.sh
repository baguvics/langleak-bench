#!/bin/sh
# Score HumanEval+ answers written by eval/humaneval_gen.py with the EvalPlus evaluator.
#
# THIS RUNS MODEL-WRITTEN CODE. Use a throwaway container or VM, never a machine you care about.
#
#   pip install evalplus==0.3.1
#   sh humaneval_score.sh HumanEvalPlus-v0.1.10.jsonl work stock.jsonl lora_orpo.jsonl
#
# The first argument is the unpacked dataset file, the same one the answers were generated from; the
# evaluator is pointed at it instead of downloading its own copy. For each answers file NAME.jsonl the
# work directory gets
#   NAME-sanitized.jsonl               the code EvalPlus extracted from each answer
#   NAME-sanitized_eval_results.json   per task: base and plus status
# Files are scored one after another. PARALLEL sets the number of worker processes (default 4).
# Summarise the results on any machine with eval/humaneval_report.py; that step runs no model code.
set -eu
DATA=$1
OUT=$2
shift 2
HUMANEVAL_OVERRIDE_PATH=$(readlink -f "$DATA")
export HUMANEVAL_OVERRIDE_PATH
mkdir -p "$OUT"
for f in "$@"; do
  n=$(basename "$f" .jsonl)
  [ "$(readlink -f "$f")" = "$(readlink -f "$OUT/$n.jsonl")" ] || cp "$f" "$OUT/$n.jsonl"
  # the evaluator reuses an old results file when it finds one
  rm -f "$OUT/$n-sanitized.jsonl" "$OUT/$n-sanitized_eval_results.json"
  evalplus.sanitize --samples "$OUT/$n.jsonl" > "$OUT/$n.sanitize.log" 2>&1
  evalplus.evaluate --dataset humaneval --samples "$OUT/$n-sanitized.jsonl" --parallel "${PARALLEL:-4}" \
      > "$OUT/$n.evaluate.log" 2>&1
  echo "== $n"
  grep -A1 -E "^humaneval" "$OUT/$n.evaluate.log" || tail -5 "$OUT/$n.evaluate.log"
done
echo SCORE-DONE
