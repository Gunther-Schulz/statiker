# st-99 step 5 — review dispositions (2026-11-26)

Reviewer: opus-st99-review, fresh context, read-only worktree at
1e4706b, delta since tag `pre-radical-2026-11-06` (plugin/, 10 files).
Report: 7 parts, 2 critical, 8 important, 8 minor, plus a verdict
enumeration and a not-checked list. Suite at review: 818 passed, 0
skipped. Desk: opus build desk, session 563cabc3.

Common cause of C1, C2, I1, I2, I3 and M2: the page tells the desk to
do what `next` says, and `next` texts or the gates behind them still
encode the old page's routes. The repair puts each rule where the
desk's literal route meets it: in the gate where it is computable, in
`next` where it is a route.

Every finding is ACCEPTED unless marked otherwise. Repairs land
red-first. Lanes: A = statiker_record.py + statiker_emit.py + their
tests and tools/test_contract.py; B = statiker_store.py + its test;
C = statiker_git.py + its test; D = desk, page and role files.

| id | disposition | repair | lane |
|---|---|---|---|
| C1 | accept | `closure --unit` on a unit carrying `unit U<k> irreversible: <effect>` and no `unit U<k> irreversible go: <operator words>` line returns new verdict UNIT_IRREVERSIBLE (route surface); unit-start blocks on it. Store gains `label --kind irreversible-go`. Page: unattended, hold the unit for the close; attended, the operator's go recorded verbatim. | A, B, D |
| C2 | accept | `closure` returns CLOSURE_ABSENT (field `owed_findings`) while the closing round carries a live critical/important design finding with probe or trace evidence, read from the rendered field suffix: the same predicate as round-gate, so the two gates agree. Checked before the unconverged hold. ZERO_DELTA_UNCONVERGED's next names round-gate's DESIGN_CLOSED as the precondition. | A |
| I1 | accept | DESIGN_CLOSED's next: record CONVERGED per unit, set phase implement, dispatch units through closure --unit, fix below-bar findings red-first. | B |
| I2 | accept | ROUND_OWED's next names the re-lock; route repair-from-verdict. | B |
| I3 | accept | Page: a run ending without PASSED writes `status --status FAILED` before the close pin. LOCK_GATE_HOLDS's next names the close case. | A, D |
| I4 | accept | No new evidence value. attacker.md: an unmeasured verdict is returned with evidence `judgment` and the word `unmeasured` in its claim. Page: before the round closes, the desk measures every unmeasured Important design finding (a leg) and records what the measurement returned. | D |
| I5 | accept | round-gate's `open_below_bar` covers accepted design and shadow findings below the bar from EVERY round, on both ROUND_OWED and DESIGN_CLOSED. | B |
| I6 | accept | implementer.md and verifier.md: the red state is the red run's pasted output plus the test and start sha (re-runnable against the start commit). The committed-red-arm form is removed: unit-commit's start check makes a second unit commit impossible. | D |
| I7 | accept | `seal-path` creates the parent directories of the paths it prints (inside the seal namespace only). | C |
| I8 | accept | The post-closure read returns in the verify brief: closure's `post_closure` population travels, and verifier.md asks of each entry whether a unit- or record-scoped line decides a design question. | D |
| M1 | accept | Page: the round's close line and every basis cite standing findings only; a settled finding is cited by its evidence, never its id. | D |
| M2 | accept | LOCK_COMMITTED / LOCK_COMMITTED_EXTRAS next texts cover the close pin. | A |
| M3 | accept | Page: on DESIGN_CLOSED, `status --status in-progress --phase implement` (also in I1's next). | B, D |
| M4 | accept | Page: verify copy by `worktree-add`, removed after the V-line; the desk checks the verifier's resolution pair before the result counts. WORKTREE_ADDED's next made role-neutral. | A, D |
| M5 | accept | Page: a hold is released by a new line under the hold's own id with a non-AUTO-ACCEPTED tag (`add --id D<n> --tag COMMITTED --unit U<k> --body "cleared: <reason>"`), the form closure reads (statiker_record.py:2522-2526). Gap lines never hold. | D |
| M6 | accept | `preflight` also checks the tracker's sibling `.jsonl` for git-ignore and returns PREFLIGHT_UNPINNABLE_TRACKER naming it. | C |
| M7 | accept | implementer.md: `next` texts are addressed to the desk; for the implementer every verdict outside the listed ones means stop and report. | D |
| M8 | accept | Page: shadow findings alone never make a round BIT. | D |
| thin: LOCK_CHECK_DROPS | accept | Page gives the drop's record form. | D |
| thin: PREFLIGHT_OK | accept | next drops the containment clause the page never declares. | A |

Not-checked list, dispositioned: dispatch-forms.md, evidence.md,
defaults/models, trend/sustain/tripwire, attended mode, repair loops
after ISSUES FOUND, parallel waves and collisions, SKILL_VERSION_HOLD
— outside the delta or unchanged by it, carried to the first real
run's harvest. The not-checked old-page sections: the review read by
section; its own enumeration found I8, and the first real run is the
field test (st-99 step 5 floor, CLAUDE.md refactor period).

No further review round after this repair lap: the refactor period
(CLAUDE.md, operator decision 2026-11-06) suspends review rounds after
repair laps and keeps one fresh-context review of the whole delta
before a real run, which this review is. The repairs carry their own
red-first tests and the whole suite green per change. The desk notes
that C1 and C2 add machine-read semantics (a verdict, a closure
predicate); that is the class the checkpoint rule would review once
the period ends.

## Added after the repair lanes (2026-11-26)

- Lane C gap, I7 follow-on: a seal-path mkdir failure (OSError) halts
  with USAGE_ERROR, whose `next` reads "fix the invocation"; no verdict
  fits a filesystem failure. DROPPED: the failure can only occur inside
  statiker's own XDG state namespace, the verdict line carries the
  error text, and minting a verdict for it buys nothing a run needs
  now. Re-open on its first occurrence in a run.
- Battery follow-on of I7: tools/test_contract.py's battery ran every
  row under HOME=/nonexistent, so seal-path's new directory creation
  failed there and SEAL_PATH went undriven. Fixed by the desk at
  4c847e0 (writable HOME inside the battery's temp root).
