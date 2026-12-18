# Effort run: interruption rule (dated note beside the hashed rule, 2026-12-16, before any answer of the new run)

> Published copy (2026-12-18): local folder names and the name of an internal review note were removed; no hash
> was recorded for this note.

Written before the first answer of the restarted run, after review. It does not change effort-rule.md or
run_effort.py, whose sha256 were pushed in 54ddd0b.

- The 2026-12-14 start (251 answers of the 'off' arm) was set aside (not published) and is not scored; the result says so.
- The restarted run asks the four arms off, low, high, xhigh in one session, in that order.
- An arm that finished stands. An arm that is interrupted (crash, app update, power) is asked again from zero:
  its partial answers are moved aside and not scored, never resumed by the CLI.
- If 'off' or 'high' cannot be finished, there is no H1 test and the chain stops; later arms are not run.
- The result states where and when the session broke, if it did.

## Session break (2026-12-16 17:36)
- The maintainer stopped the run at 17:36 (a pause, not a crash). Arm 'off' finished at 17:16 (726 answers, rc 0) and stands.
- Arm 'low' was interrupted at 133 answers; they were set aside (not published), not scored.
- The run continues later in a second session from 'low', asked from zero; the result states the break.

## Second session (2026-12-17 12:37)
- Resumed 2026-12-17 12:35 by Task Scheduler (effort_chain3.py): arms low, high, xhigh from zero; 'off' from the first session stands.
