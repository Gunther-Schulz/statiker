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

## Results (graded 2026-11-26; predictions above unchanged)

Grader: opus, fresh context, blind to this file, read-only
(opus-st99-tracker-reading, six-part report). The desk re-opened the
deciding claims at their sources before booking:
- drain-effect-alarms.md:148, F58: MAJOR, executed on Postgres 17, "RAISED CheckViolationError".
- drain-effect-alarms.md:173, the A4 dispatch line: "of A3's six design findings one sat on a desk repair (F59) and five on cycle 1 ground no round had bitten".
- azuro-feed-port.md:132, F36: "F24's handicap clause is false as stated".
- beat-the-books 6e2aee18: the fix, "the signed line in parentheses".

**Predictions: REFUTED.**
- bt-77: predicted stop after A2. The rule DISPATCHES A3, because A2's findings carry executed probes (F35, F36, F37, F38). The real run stopped on an operator act (D22). Kill count 1 (F36), under the clause reading of the delta.
- bt-68: the predicted stop after A4 holds under the lenient probe reading. Under the strict reading the run stops after A1, because the MAJORs F29 and F30 rest on traces. Kill count 1 (F58: real, on unchanged ground, never verified).
- 2026-09-25: the stop lands at A4 (strict) or A5 (lenient), consistent with "no later than A5". But the kill count is 2-3 (F66f and F83 S3, plus F83 S1 under the strict reading), not "at most 1 and caught by V1".
- Route B: changes no stop point, as predicted, but for a different reason: no finding in any tracker quotes record text. bt-68's F29/F30 cite ids only.

**The rule fails the registered criterion.** Under the clause reading of the delta, the kill count is above zero for an Important finding in all three runs, whichever probe reading is used. It passes only under the lenient probe reading plus a unit-grain delta, and there rule 2 restricts almost nothing: in bt-68 and bt-77 every unit was re-issued after every round.

**The finding that matters more.** 46 design findings from round 2 on: 25 real, 1 noise, 20 not determinable. Most of the undeterminable ones belong to exported units that were never built. bt-77, whose items were all built, has 11 of 12 real. The premise behind point 3, that later rounds sample noise from a design that is already sound, is not supported. Later rounds found real defects, including ones round 1 wrongly affirmed (F36 over F24) and ones on ground no earlier round had covered (bt-68 A3, five of six). Verify does not cover that ground: bt-77's verifies graded the export, and bt-68 never reached verify.

**Ambiguities in the rule text** (grader, part 6): who must run the probe and what it must show; delta grain (clause vs unit); "interfaces" undefined; whether R-amendments and narrowings count as delta; rounds the rule does not govern (a tool-forced round, rounds after a narrowing, findings exported into items, the rule against an operator-derived closing policy).

**Limits.** "Real" for F66f rests on an operator re-decision (F81), and for F75 on a prod count; neither was on the evidence list. Every "verify would probably catch it" in the report is inferred and unverified. The grader's reads of bt-77's D13-D27 were cut at about 420 characters.

**Consequence for st-99.** Point 3 of the 2026-11-26 revision (delta-only rounds after round 1) is refuted on the record. It is an operator decision, so its reversal goes to the operator before the stop rule is built.
