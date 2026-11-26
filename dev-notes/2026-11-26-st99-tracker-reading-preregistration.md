# st-99 step 3 — tracker reading under the new stop rule, pre-registered (2026-11-26)

Desk: opus build desk, session 0f21da35. Written after reading ONLY the
resolved A-line summaries and V-lines of the three trackers (grep of
`^- A<n> [BIT|ZERO-DELTA|VOID]` and `^- V<n>`), before any finding body
was read. A fresh-context grader reads the trackers against the rule
and criterion below. It does not see this file's predictions; the desk
compares afterwards.

Trackers (beat-the-books/.clippy/runs/):
- `2026-09-25-prod-data-growth.md` (141,103 bytes; resolved rounds
  A2-A7, A1 voided before dispatch; V1 ISSUES FOUND, V2 PASSED; COMPLETE)
- `2026-10-07-drain-effect-alarms.md` (bt-68; 159,001 bytes; A1-A4 BIT,
  rounds budget spent, both units unconverged; no implementation)
- `2026-10-21-azuro-feed-port.md` (bt-77; 129,184 bytes; decomposition
  run; A1-A2 BIT, stopped by declared deviation D22; V1-V3; COMPLETE)

## The rule being replayed (Revision 2026-11-26, point 3)

1. Round 1 attacks the whole design.
2. Each later round attacks only what the repairs changed, plus the
   interfaces of what changed.
3. A further round runs only on a finding at Important or above that
   carries an executed probe. Proposed second route, graded separately
   (route B): or that carries a contradiction between two record
   entries, cited by id and quoted.
4. Every other finding is fixed with its own red-first test; whole-design
   coverage after round 1 belongs to verify.

Severity mapping for the replay: the trackers' MAJOR / blocker /
design-substance-with-consequence maps to Important or above; MINOR and
record-class findings map below it. The grader states each mapping it
makes.

## Criterion (what the grader reports per run)

- **Stop point**: the first round after which rule 3 dispatches nothing
  (route A alone, and route A+B).
- **Out-of-delta findings**: for every design finding in rounds 2 and
  later, whether it sits in the previous round's repair delta or its
  interfaces (in scope under rule 2) or on unchanged ground (it would
  not have been found by a round under the new rule).
- **Real or noise**: for those findings, whether later evidence shows
  them real (a verify V-line, an implementation gap report, a fix
  commit in beat-the-books after the run touching the named code) or
  noise (contested, invalidated, never acted on with no consequence),
  or not determinable.
- **Kill count**: findings that are real AND would have been cut off by
  the rule (out of delta, or after the stop point) AND were not caught
  later by verify. The rule is wrong if this count is above zero for
  any run whose cut-off finding was Important or above.

## Predictions

- **bt-77 (azuro)**: stops after A2 on route A and on A+B, with no
  operator act and no D22-style deviation. Kill count 0.
- **bt-68 (drain-effect)**: stops after A4, which carries no MAJOR.
  At least two of the three later-round MAJORs (F43, F58 and any other)
  sit in the previous round's repair delta. Real-or-noise is mostly not
  determinable, since the run never implemented. Kill count 0 among
  determinable findings.
- **2026-09-25 (prod-data-growth)**: stops no later than A5 on route
  A. A5's U4 alarm-threshold findings (F83) sit on ground A4's repairs
  did not change, so a delta round would not have raised them. Kill
  count at most 1, and V1 caught any it misses.
- **Across the three**: route B changes no stop point.

The 2026-11-07 prediction in the proposal file graded an earlier rule
(the "structural repair" reading); this file replaces it for the
2026-11-26 rule.
