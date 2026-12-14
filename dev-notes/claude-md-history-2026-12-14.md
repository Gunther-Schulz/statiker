# What CLAUDE.md carried until 2026-12-14, verbatim

The file had grown to 6,271 words, loaded into every session in this repo,
because incidents, dates and superseded forms sat beside the rules. On the
operator's decision of that date (unhobble arc, block C) the current rules
stayed there in short form and the full text moved here. Where the two differ,
`CLAUDE.md` binds. Reader: a session that needs the reason or the incident
behind one of its rules, by heading.

---

## statiker — repo guidance

- **Single-home by design.** `plugin/skills/statiker/SKILL.md` is the
  only home of the operational text — no spec layer, no render chain
  (a recorded design decision and a live experiment for the
  framework-legitimacy question; PLAN.md, Single-home by design).
  Edits target it directly, under skill-craft discipline (invoke the
  skill-craft skill before editing).
- **Birth-class discipline.** The payload is enforcement structure +
  bindings only; every future addition is a fire-born patch carrying
  incident provenance, logged in `dev-notes/OBSERVATIONS.md`. No
  provenance, no patch. The mint's OBSERVATIONS entry also records
  its check against PLAN.md's base-reference tenet list (the
  2026-08-05 tenet entry: changes build on it and are checked
  against it) — an unrecorded check is a skipped check (Begehung
  R2: three releases minted without one), and the check
  ENUMERATES every tenet in PLAN's list, each marked
  pass/fail/not-applicable: a tenet set recalled from memory is
  the restated-basis class, and the one skipped tenet was the
  one that would have caught three review rounds' blockers
  (release-review round 3, 2026-08-16 — the medium tenet,
  unchecked on mechanism-dense prose mints). The RELEASING desk
  re-asks it over the pin's whole carried set — every mint between
  the installed pin and the released version shows its record before
  the pin moves, never only the mints a handoff names (0.2.86
  release: eleven carried mints had none, recorded at the release
  gate, dev-notes/OBSERVATIONS.md 2026-09-11).
  WHAT COUNTS AS A MINT (C4b, minted 2026-09-12 at the 0.2.89
  release gate; design docs/directives/2026-09-11-p28-design-statiker-ba.md):
  a REPAIR DISPOSITION that introduces a new machine token, hold
  code, predicate or mandatory form IS a mint, and the provenance
  bar and the tenet check bind it exactly as they bind content
  that presents as one. FORM in C4b names the INTRODUCTION axis
  ONLY — whether a machine token, hold code, predicate or
  mandatory form is being introduced, deciding whether the
  provenance bar and tenet check bind — and is unrelated to the
  batch-pricing bullet's tool-backed/prose split ("Mint form is
  priced in the batch plan", below). It escapes by COSTUME: a
  repair does not
  look like an addition, so neither gate fires. Distinguish a new
  token/predicate/form from a repair restoring an EXISTING
  predicate's stated reach, which is not a mint. Incident: RN-b/B1,
  minted at a disposition seam with no field incident and withdrawn
  one round later on a 0/1006 field reading. Field datum from this
  rule's own release, the discriminating pair drawn from the 0.2.89
  repair lap rather than constructed: it FIRES on d946b1a (the
  near-miss lint added `tripwire-arm-near-miss` to
  MACHINE_TOKEN_CODES and RULE_MINT_VERSION at a disposition seam,
  and no tenet record was written at that seam — the release gate's
  re-ask is what caught it), and stays SILENT on 0dbabac (the
  regex anchor restored the reach the disposition text already
  stated). One boundary case the same lap produced, recorded
  because it is why this is prose and not a check: e19116d's
  fail-closed floor adds no token name but does add a mandatory
  form, and whether it fires is a desk judgment.
  A build that DISCHARGES another mint's flagged debt — a tenet the
  earlier record marked FLAGGED and deferred — is its OWN mint under
  this test, its record owed on build day; the release gate's re-ask
  is the backstop, never the firing moment (operator-settled
  2026-10-07; the 2026-09-25 tool half minted three record forms
  and a verdict as "tenet 8's named debt" with no record of its
  own, found twelve days later at the 0.2.105 release gate —
  dev-notes/2026-10-07-repair-series-analysis.md,
  C1).
  A verdict mint's WRITE-SET structurally includes
  `plugin/skills/statiker/scripts/statiker_emit.py` (ROUTES
  registration) and `tools/test_contract.py` (the driven-or-frozen
  battery contract) beside the emitting script — a new
  finish()-emitted token fails the whole suite without both.
  Applied 2026-09-29 on the third recorded miss of this exact gap
  (OBSERVATIONS "st-74/st-64 mint" entry, pre-formulated there;
  third instance the st-80/st-84 brief, caught by its lane). A
  LINT-code mint's write-set likewise includes
  `tools/golden-corpus/` — one golden row per new
  RULE_MINT_VERSION code, or TestGoldenCorpusSweep fails the suite
  (fourth miss of the class, the st-89 brief, 2026-10-07, caught by
  its lane). A mint whose predicate READS THE RUN RECORD includes
  one red-first fixture composed ONLY from forms the page quotes,
  the page passage cited in the arm; where the page quotes no form
  for the concept, that absence is itself a blocking build-day
  finding, never the fixture author's freedom. A mint whose verdict
  PRESCRIBES A REPAIR includes one arm that follows the prescribed
  repair text verbatim to the clean state, and where the mint
  copies a precedent the arm runs against the precedent too (both
  operator-settled 2026-10-07; incidents: the convergence gate's
  population matched no record the page produces while its battery
  pinned the vacuous case as intended, and `convergence-near-miss`
  copied from `tripwire-arm-near-miss` a repair loop no arm had
  ever followed —
  dev-notes/2026-10-07-repair-series-analysis.md,
  C1 and C3).
- **PLAN.md is the design record** — settled decisions are not
  re-opened without new evidence.
- **Carrier transition (2026-09-10, operator GO).** Work items live
  in `ITEMS.md` under the lifecycle plugin's tool
  (`.claude/lifecycle.json`; bookings via `lifecycle item add`,
  never hand-edited). The DECISION path is the same shape and is
  stated here because it fails differently: a decision that clears
  an item's blocker is recorded via `lifecycle ledger add decision
  --question <the blocker text MINUS its leading type word>`, never
  as a hand-written LEDGER line. Blocked-by slots are TYPED
  (`decision <q>`), and the verb compares exact-after-strip against
  the QUESTION alone, so passing the slot value with its `decision `
  prefix matches nothing and leaves the item blocked while the
  ledger reads answered. The gate resolves a decision blocker by
  QUESTION-SLOT EQUALITY, so a line that NAMES the question
  ("st-63's contract question → PERMIT") instead of restating it
  leaves the item blocked while the ledger reads answered — a
  silent failure, where a hand-edited item is at least visible as
  one. Incident pair, 2026-09-14: commit 89fd565 recorded the
  operator's st-63 decision in prose and `item waves` still
  reported the item held back in the operator's court; the
  re-record through the verb cleared it, schedulable 10 -> 11. The
  same mismatch made 69 of 99 decision-blocked items permanently
  unanswerable in a sibling carrier (lc-40). Rephrase the QUESTION
  at the MINT, never at the answer.
  A DEFERRAL names its item: a "remaining" or "deferred to <seam>"
  sentence in a LEDGER fact line or a mint record carries an item
  id in the same sentence, or it is work with no carrier
  (operator-settled 2026-10-07; a review's unbuilt repair lived
  twelve days in the tail of one LEDGER fact line and was found
  only by reading that review's record for another reason —
  dev-notes/2026-10-07-repair-series-analysis.md,
  C4).
  `BACKLOG.md` is DELETED (st-39, 2026-10-07; operator decision
  2026-09-12). Every `BACKLOG.md:<line>` or `BACKLOG.md:<a>-<b>`
  citation anywhere in this repo — item evidence, code comments,
  test docstrings, dev-notes — is a pointer into a frozen record
  and resolves at the migration's pinned blob:
  `git cat-file -p a115998c | sed -n '<a>,<b>p'`. Control shown at
  the deletion: the blob prints the P23 entry at line 478;
  `git cat-file -p a115998d` (one character off) fails with "Not a
  valid object name". The citations are declared exempt from any
  stale-carrier sweep: none is code that reads or writes the file
  (st-21/st-88, 300 mentions in 41 tracked files classified
  2026-10-07). The `evidence: BACKLOG.md:<range>` base lines of the
  migrated items are never hand-edited — they are lifecycle lc-73's
  re-import anchor. Migration report:
  `docs/audits/migration-report-2026-09-10.md`.
- **`dev-notes/clippy-lineage.md` is the lineage evidence register**
  — clippy-history Stichproben and the weakness ledger, loosely
  informing (never a design-against list); load it at opus-ladder
  grading, hypothesis-patch minting, fire-rate reviews, and the
  compression pass.
- **A release during a live run means the desk session restarts.**
  A version bump never reaches a running desk: the pin resolves at
  session start, and a mid-run `/reload-plugins` fixes only future
  injections — the OLD skill text already sits loaded in the desk's
  context, owning its conduct. On release with a run in flight,
  abandon the desk and start it fresh (the tracker is the handoff by
  design); the fresh desk confirms its served version from the Skill
  injection's base-directory line before the next forcing point.
  The pin moves only at a seam — a recorded A-line or forcing-point
  boundary, never while an attacker or unit is live (commits may
  land anytime; the pin is the release).

### Trial working conventions (operator-settled, 2026-08-06)

- **Disposition executability (operator-settled 2026-08-17, from
  the point-3 deadlock).** A paste-ready disposition or
  authority block the meta session composes is a BRIEF: before
  delivery, each step naming an action is checked against the
  RUN RECORD'S OWN STATE — gate predicates, budget counters,
  phase — read from the tracker on disk, not recalled from
  relays. Incident: a disposition instructed "proceed to
  implementation" while the closure gate was structurally
  unopenable (last round BIT, rounds 5/5 spent) — the
  unexecutable step cost the operator round-trip it existed to
  save, and only the desk's refusal to improvise past the gate
  surfaced it. The machinery half (the breaker's missing
  CONTINUE ending) is P19's; this convention is the
  composition half.

- **Mint timing: the bite bar is on the PROBLEM, the field test
  is on the DESIGN — and the pin makes the test free
  (operator-settled 2026-08-17).** Fire-born's "actually bites"
  clears at the incident; waiting past it is never more
  tolerance for the problem, and is legitimate for exactly one
  purpose: when the candidate fix can operate once on a live
  run before the next release seam — a desk hand-running the
  mechanism (P24's A5 seal item), an injected run-scoped
  deviation (P19's F75 stop-and-report semantics) — the mint
  waits for that datum and grades the DESIGN on it, because a
  wrongly-shaped rule reads as coverage, which is worse than no
  rule. The wait is priced by the release mechanics: the pin
  resolves at desk start and moves only at seams, so mint-now
  and mint-at-seam reach the same run at the same moment; a
  wait that would cross the seam WITHOUT a field datum buys
  nothing and the mint proceeds. Placement half, measured both
  ways this week: JUDGMENT stays prose and flexible inside
  cycles (a mechanized judgment condition misfires and trains
  the override reflex); SEAMS get rules — turn-end, round-open,
  seal, close — because momentum beat in-force prose there
  twice (run-1 round 8's unapplied never-sustain clause; P16's
  improvised turn-ends). A seam-time checklist question with
  near-zero false-fire cost is rule-shaped by default.

- **Self-containment criterion (operator-settled 2026-08-17).**
  Statiker must be runnable anywhere. Any mechanism whose
  ABSENCE silently loses value or ships unverified work —
  finding exports, verify isolation, record integrity — belongs
  in the skill itself; overlays that raise efficiency or quality
  around the loop (the operator corpus, dispatch-guards
  machinery) may stay external and degrade GRACEFULLY, meaning
  their absence is loud or merely slower, never silently lossy.
  Trial reviews and deliberations ask the portability question
  per dependency: on a bare machine without the corpus, what
  breaks — and is the break silent? Silent break → skill-owned.
  BOUNDED same day (operator mission challenge, PLAN.md
  "thin"): the criterion reaches only mechanisms of THE RUN AND
  ITS RECORD — applied unboundedly it absorbs the accretion
  module wholesale (file roles, booking discipline), turning a
  run-conduct skill into workspace management. Operative split:
  SURFACING is run-conduct and skill-owned (the close report
  enumerates, nothing ships quietly); FILING — destinations,
  carriers, repo conventions — is the environment's, however
  silently a bare environment then loses what was surfaced.
  (Provenance: run-2 F77's export rode the corpus plus a meta
  nudge; the P25 over-widening and re-scope, this date.)

- **Efficiency reviews lead with causes, never arithmetic
  (operator-settled 2026-08-17).** When grading a trial run or
  deliberating statiker changes, the first question over any
  observed excess (rounds, cycles, record volume) is WHICH
  diagnosable cause produced it — the P18/P19 finding: caps
  truncate divergence and never cause convergence, so efficiency
  work targets causes (round-sustain class, record attack
  surface, item scope), and a bound's firing is a diagnostic
  event owing a named cause. Resource arithmetic alone grades
  nothing. Sharpened same day (operator): ROUND COUNT IS AN
  OUTPUT, NOT A KNOB — better cycle work needs fewer rounds
  (sealed instruments, repairs carrying their executed checks,
  right-sized requirements), so rounds-per-landed-unit trending
  down is the trial's efficiency read, and it moves ONLY
  through cycle quality. Floor, never economized: one honest
  fresh-context round before code ships — self-blindness is the
  lineage's one never-solved class, only re-homed into the
  attack; a "saved" closing round moves defect discovery to
  prod, which here is real money.

- **Desk-tier fit is an intake question (operator-settled
  2026-09-11).** Each arc opening in this repo names the cheapest
  tier whose judgment its remaining queue actually needs, before
  work starts. OPUS is the default desk for maintenance arcs —
  checkpoint reviews (already the reviewer default), disposition
  rounds, releases, retirement/carrier passes — and for this
  repo's work generally: its enforcement vocabulary (holds,
  gates, exemptions) is the class fable's classifiers false-fire
  on (corpus routing module, fable-classifiers bullet). FABLE is
  reserved for open design tension, corpus-grade rule work, and
  ambiguous multi-step judgment no existing convention scaffolds.
  Brief-covered execution and discovery stay on the standing
  sonnet default. A session that finds itself over-tiered for
  what remains says so unprompted and recommends the handoff
  rather than riding the arc (precedent: statiker-e5 →
  statiker-4d mid-arc handoff, 2026-09-11, ledger entry of this
  date).

- **Two-session layout — the relay loop IS the procedure.** The
  meta/grading session runs in THIS repo (grades comparisons,
  mints, releases); the desk runs in the target repo. The operator
  relays desk output to the meta session verbatim and carries back
  its paste-ready reply — decisions travel no other way
  (carrier-on-read-path: the desk reads its tracker and the
  operator's replies, never this repo's ledger). UPDATED
  2026-08-17 (operator): the meta session may drive the desk
  DIRECTLY over the live peer channel (SendMessage) — procedure,
  facts, and desk reports travel meta↔desk without the operator
  as carrier; operator-AUTHORITY lines (C-line stops and lifts,
  budget amendments, grants) still travel only operator→desk,
  per the grants-never-peer-channel convention (held twice
  2026-08-16, ledger 1b8df98). UPDATED 2026-08-23 (operator: "you
  fully drive it"): the meta session drives the desk END TO END
  over the peer channel — seed brief, intent, AND the operator's
  authority lines, relayed marked as the operator's words with the
  decision's date and the meta session named as relay; the
  operator states decisions in the META session and pastes nothing
  into the desk. What makes the relayed grant binding at the desk
  is the desk's own corpus construction (a standing delegation the
  operator has stated first-hand in the receiver's session) —
  MEASURED on the U2 run (2026-08-23, desk beat-the-books-3d): the
  desk refused the relayed authority block outright and stopped
  clean (no seed, no write) until ONE operator-typed delegation
  line landed in its session, naming the meta session, the scope
  (which units authorized, C2), and that its directives bind. So
  the procedure is: one first-hand delegation line per desk
  session, pasted by the operator at desk start (the meta session
  hands the paste-ready line with the kickoff); every later
  authority line travels meta→desk under it. The four per-relay obligations
  below bind per desk REPORT, however it arrives. On each relay the
  meta session owes four things: the harvest (ledger what the
  report taught), the mint decision (evidence-complete → release at
  the seam), the STOP-CALL — pause the run when a minted rule fails
  its own falsifier (a bite in a class an existing mint governs) or
  when impl/verify surfaces what the attack rounds should have
  caught (succession-negative evidence); otherwise let it run — and
  the next relay line. The harvest also RE-ASKS THE PARKED
  TRIGGERS (2026-10-07, desk decision under the operator's standing
  GO): at run close the meta session reads every item parked on a
  run-evidence trigger (`lifecycle item ready --head`, the evidence
  waits) against the run's record and, for each trigger met, writes
  one line opening `TRIGGER-FIRED st-<n> — ` with its basis into
  dev-notes/OBSERVATIONS.md. That line is what the items' blocker
  predicates read, so a met trigger surfaces at the next session
  start instead of waiting for someone to remember the item.
  Incident: ten items sat parked on the literal predicate `false`
  or on prose no shell could run; the 2026-09-25 run met three of
  their triggers (st-19, st-26, st-31) and none was noticed for
  twelve days, one of them a field test whose shadow leg was
  therefore never run. The harvest is also the skill's FIRE-BORN
  CHANNEL (operator-settled 2026-08-26): a tool or page defect the
  desk hits while running is booked HERE by the meta session — the
  claim verified against this repo's source at the meta desk, never
  taken on the desk's word — with the run's own finding id as
  provenance; the desk records the finding in its tracker and
  never learns this repo exists (carrier-on-read-path). Measured
  the day it was settled: five silent-form defects (P32–P36), each
  arriving with file:line and both sides read, none bookable by
  the desk itself. UPDATED 2026-09-29 (operator, st-87): META
  CADENCE — the meta session wakes at SEAMS and judgment moments
  (a desk report landing, a hold, a stop-call candidate, a
  decision round, a forcing-point boundary), never per lane
  event; routine desk traffic arrives batched per the corpus
  desk-pair convention, and the watching between wakes is the
  Insurance machinery's (armed horizons, idle subscriptions,
  artifact polls), not a model's turns. The four per-relay
  obligations are unchanged — they bind per desk REPORT, and
  batching changes when reports arrive, not what each owes.
  Basis: the 09-25 run's measured meta share (343 fable calls /
  124M context in one day, ~the whole statiker premium over the
  bare control arm — LEDGER 2026-09-29, st-87; figures corrected
  2026-10-07, the original 708 / 249M summed transcript records
  rather than API calls: dev-notes/token-economics-levers.md
  section 0); tier stays fable
  per the 2026-08-05 working hypothesis (role-not-tier, ledger
  19fd5fd).
- **Economics lens — where the line is (operator-settled
  2026-08-26).** Every harvest, mint decision, release, and review
  in this repo asks, beside the evidence question, the ECONOMICS
  question in two currencies: turns (desk rounds, relay round
  trips, tracker volume) and corpus lines (SKILL.md operational
  text, now 11× its target). A mint names the defect CLASS it
  catches, its cost in both currencies, and whether judgment-in-
  prose or an existing clause could carry it instead — a patch
  that only ratifies the last incident's shape is the rigidity
  the operator named (fire-born accretion until the skill prevents
  the judgment the next incident needs). The line the trial is
  drawing: the forcing point that makes the fresh-context round
  happen, the round itself, and a record sufficient for the round
  to read and a successor to resume are the VALUE; the rest is
  machinery on trial against its cost. Basis: the control arm
  (dev-notes/control-arm-hotfix-2026-08-26.md) and PLAN.md's
  2026-08-26 direction entry. The compression pass consumes this;
  so does every run digest — the meta session's harvest reports
  the run's turn cost beside its findings. ATTACK TIMING is the
  sharp edge of the lens (operator, same day): if the round is the
  value, WHEN it runs is the whole economics — too early grades an
  object a decided change will replace, too late follows the
  irreversible act, too often is the cost the operator is split
  over. The one right moment: nothing decided-but-unbuilt remains,
  and the first irreversible act has not happened. Every round
  after the first owes a stated reason at dispatch and a
  zero-delta reading at return — a second round returning zero
  delta is evidence that one round plus a desk-side repair
  suffices at that unit size, recorded as such, not as
  confirmation.

- **Mid-run tuning at seams.** Between cycles is an upgrade point,
  not a wait: grade what is evidence-complete (field-tested in-run
  with provenance = ripe; needs the run's remainder = defer), mint,
  release — the running desk finishes its round on the old version,
  the fresh desk picks up the new one at the seam. Before each
  fresh-desk start, the meta session SWEEPS the ledger's open
  bookings and grades each for lifting: ripe (provenance complete,
  fires at a seam the run crosses next) → mint now; otherwise it
  stays on its named trigger. A booking whose delivery path is a
  relay line is a lift candidate by default — the skill is the
  carrier that cannot be forgotten. (An audit arriving only on
  operator prompt is the recorded miss shape.)
- **Comparison experiments pre-register.** The decision criterion
  is recorded in dev-notes BEFORE any arm dispatches; arms are
  graded post-run in the meta session on a body-read of the raw
  reports — the desk records verbatim and never grades the arms.
  WIDENED 2026-10-07 (st-65; desk decision under the operator's
  standing GO of that date): the registration is EXECUTED against
  the world it describes before the first arm dispatches. Every
  expected-result line is re-measured under the invocation the
  brief mandates, on the tree the executor will meet; every scope
  or containment sentence is checked against the mechanisms the
  run will actually invoke; every absence claim shows its search's
  reach on a known positive — each with its command and output in
  the registration itself. A registration asserting state nobody
  ran is a brief with unopened background, and its defects read
  afterwards as model results. Incident, three instances in one
  run (dev-notes/scoped-run-preregistration-2026-09-13.md §14,
  §16, §17e/§18): reds pinned as pre-existing that cannot occur
  under the mandated invocation; a containment sentence the
  page's own attack design made unsatisfiable; a transcript
  declared unrecoverable while on disk. Cost: one column
  unmeasurable, one arm terminated by the arrangement.
- **Skill text states current decisions cleanly, as if final
  (operator-settled 2026-08-10).** A settled decision enters
  SKILL.md as the plain default — no experimental hedges, no
  history, no "outside this default" framing inline: history and
  provenance live in dev-notes and git, and rollback is cheap
  because both record everything. Anything less clean is not a
  fair test of the design. (Markers that carry epistemic load for
  the reader — an explicitly flagged unproven rule — are judged
  per instance, not swept as history.)
- **n=1 suffices during the experimental phase (operator-settled
  2026-08-10).** A single pre-registered probe whose criterion
  resolves is decision-grade for trial-phase calls — un-parks,
  mints, convention changes. Variance caveats are still RECORDED
  (they price the finding for later re-checks) but they do not
  hold a resolved criterion open, and no repeat probe is owed
  before acting on one. Boundary (operator-agreed, same date):
  the rule never applies to weakening its own safety floor — the
  irreversible-unit hold, red-first instruments, and
  pre-registration are what make n=1 decision-grade, so an n=1
  result arguing to loosen any of them is out of the rule's
  reach. Re-visit the bar when the trial phase closes.
- **Dispatch confirmation: RETIRED 2026-08-08 (operator:
  production posture — run the skill as it runs in production).**
  Desk sessions dispatch per the routing table and the run
  record's own constraints; fable dispatches keep the mechanical
  veto-gate, and an operator-imposed run hold (a C-line) is
  always the operator's. History: the trial-phase form
  (attack/impl/fable present individually and wait, discovery
  pre-authorized; itself narrowed 2026-08-06 from a blanket rule
  that priced every dispatch at one blocking round-trip) served
  while conduct was unmeasured; retired once 0.2.49/50
  mechanized the grammar and desk conduct graded clean across
  the trial's first relays.
- **REFACTOR PERIOD: review schedule loosened (operator decision
  2026-11-06, verbatim: "we need to loosen review schedule in general
  i think for a while while we do bigger changes and reafcoring. when
  the time is irght and we have someting stabel and satisfactory we
  can tighten teh revw schedule again").** While the period is open,
  it suspends the following:
  - the checkpoint triggers (1) and (2) of the bullet below, so a pin
    move owes no review;
  - per-mint tenet records and C4b readings;
  - the release gate's carried-set re-ask;
  - review rounds after repair laps.

  It keeps the following:
  - red-first tests and the whole suite green per change;
  - pre-registration of comparisons;
  - floor (b): one fresh-context review over the whole delta since the
    last reviewed state, before any REAL run consumes the pin.

  Changes made inside the period owe NO retroactive tenet records when
  it ends. The floor review is their review. The period ends only on
  the operator's word. The desk asks the re-tighten question unprompted
  once st-99 has released and st-100's live run is harvested.
- **Skill-edit review at opus — CHECKPOINT-BASED
  (operator-settled 2026-08-16; supersedes the per-release form
  of 2026-08-15, which this bullet carried).** A release may move
  the pin UNREVIEWED while its unreviewed content is small
  conduct/judgment prose. A fresh-context opus review is owed
  before the pin moves when ANY of: (1) the cumulative unreviewed
  SKILL.md delta since the last reviewed state exceeds ~50
  changed lines; (2) the change touches machine-read semantics —
  new token, grammar, predicate, or tool behavior, AND read
  broadly: any clause that NAMES a record form, label, tag, or
  gate is this class, whatever register it is written in (the
  0.2.78 review's lesson, same day the split was settled: a
  "conduct prose" clause drew 2 BLOCKING findings, both in the
  record forms it implied); (3) operator call. TIGHTENED
  2026-09-13 (operator decision; the composition of this bullet
  with the 2026-09-11 release-batching rule, made explicit so no
  session re-derives an interim review out of trigger (1)):
  reviews attach to PIN MOVES only, and pin moves only at
  consuming seams — no interim
  review is owed however large the accumulated delta, and an
  oversized delta splits the ONE seam review into parallel class
  lanes (machine-read semantics / conduct prose), never into an
  extra seam.
  AMENDED 2026-09-14 (operator decision, four clauses; supersedes
  the 2026-09-13 tightening's reading of "arc close" as a seam).
  (a) CONSUMPTION-ONLY SEAMS: a review is owed only where a pin
  move is about to be CONSUMED — a run starting, or a deliberate
  operator release. An arc close with no consumer is NOT a seam;
  such a close BOOKS the deferred review-plus-release onto the
  consuming run's own item, so the obligation is met from the
  carrier rather than from the next desk's memory. Measured the
  day it was settled: a review was scheduled off a consumerless
  arc close, caught by the operator and not by the desk.
  (b) THE FLOOR: exactly one fresh-context review stands between
  accumulated payload work and any real run, never economized —
  a saved review moves defect discovery into the run, where it
  costs money and arms (run 2's grading is the evidence).
  (c) DELTA SCOPE: an eve review covers only the delta since the
  last REVIEWED STATE — the sha the previous review's brief carried,
  which is also what the form paragraph below names; banked findings
  are never re-reviewed. Read REVIEWED, never "consumed": a review
  can be banked without any run having consumed it, and the two
  readings pick different deltas exactly then. Wording corrected
  2026-09-14 on the eve review's M4, which found this clause and the
  form paragraph naming one slot two ways — this repo's own
  slot-taught-under-two-names shape, inside one bullet, written
  while amending the rules file. The SUBSTANCE the operator
  authorized is unchanged; only the name is made single.
  (d) FOUNDATION HOLD, judgment-shaped: where new work is about
  to BUILD ON unreviewed machine-read semantics, the desk may
  pull the review forward for exactly that layer, the hold named
  with its basis like any other. Motivating instance: the
  containment gate's symlink blocking finding sat in the very
  mechanism the next round was about to build against, and the
  review ran first by sequencing luck — this clause makes it
  order instead.
  Review form unchanged:
  brief carries the diff since the last REVIEWED state, the full
  skill text, and the question, never the author's reasoning;
  every finding gets a recorded disposition before release.
  WHERE TO PRESS, standing since 0.2.89: a verdict the page describes
  at MORE THAN ONE location is where a route token and a page
  disposition diverge silently — the token is one word and the seams
  are prose, so the token can fail-open at the seam nobody re-read.
  Five of the 0.2.89 review's ten findings were that one defect. It
  stays a REVIEW INSTRUCTION and not a check: measured at 0.2.89, 24
  of the registry's 76 verdicts are multi-location, so a gate over
  that population fires on ordinary page edits and trains the
  override reflex (the mechanism bar, corpus Calibration). The
  reviewer is told to enumerate the multi-location verdicts and check
  each token against EVERY seam that names it; the fail-closed floor
  (Route vocabulary) is the rule they check against, and it applies
  only where the seams actually differ — a verdict named twice for
  one disposition (SUSTAIN_DENIED) takes its single disposition's
  token, not the floor's tiebreak.
  Provenance for the split: iteration speed during the live trial
  (operator), priced by the 4-round review series' measured
  pattern — tool+battery-backed changes survived review while
  fresh prose mechanisms drew the blockers, so the mechanism
  class keeps the mandatory review and small prose rides.
  History: the per-release form's own provenance (3-for-3
  substance-yield, one release-blocking catch) stands in
  dev-notes OBSERVATIONS 2026-08-15; re-visit the split if an
  unreviewed release ships a bite the review class would have
  caught.
- **Provenance trace before any operator-routed decision.** When a
  run surfaces a decision or tension to the operator, the meta
  session traces the contested claim to its origin through the
  record chain — backlog item → tracker requirement head → cited
  entries; the run logs carry the trace — before presenting, and
  the presentation names the origin (whose text, which session,
  what evidence it had). Settled 2026-08-07: the R5 round-trip
  resolved only when the trace showed R5's strong form was an
  earlier session's preliminary fix-shape sentence, not operator
  intent.
- **Verification laps run on the final form (operator-settled
  2026-08-07).** Attack and review rounds price per-round; a change
  already DECIDED but not yet built makes the round's object
  stale — the lap grades text slated for replacement. Batch decided
  changes to the seam and attack once. Bounds: per-change
  attribution stays with each change's own red-first checks (the
  corpus anti-bundling rule binds diagnosis, not verification), and
  an intermediate state with a real consumer (a fresh desk starting
  mid-sequence) still releases at its own seam. Provenance: the
  0.2.32→record-tool sequencing correction — the desk recommended
  attack-first, the operator's economy argument won. Widened
  2026-09-11 (operator: "we do a lot of rounds that could be
  merged"): RELEASES batch the same way. Each release spends a
  checkpoint round, a pin move, an operator reload and an activation
  check, and buys nothing until a desk run consumes the pin — so with
  no run live, reviewed-ready work accumulates into one lap, one
  review and one release, cut when a run is about to start or the arc
  closes. Measured the day it was settled: three releases
  (0.2.86–0.2.88), no run live at any of them, 28 desk wake-ups that
  only announced a lane commit (ledger 7e0572f).
- **Desk interrogation is cheap — ask when it informs the skill.**
  Diagnostic questions relayed to the running desk (which rule
  routed a conduct call — quote it or say "improvised"; what a
  check went red on) are a first-class mint source: one question
  completing a failure triage beats reconstructing the desk's
  reasoning from repo state. Contamination is a non-cost: a
  question that would taint the desk's conduct (reveal meta-layer
  framing, lead its judgment) costs at most one desk — harvest the
  answer, abandon the session, restart fresh from the tracker at
  the seam. Prefer what/which-shaped questions; post-hoc
  why-shaped answers decay into rationalization.

- **No grandfather clauses during the trial — NARROWED 2026-08-17
  (operator re-opened; supersedes the blanket form of
  2026-08-15).** What stays out during the trial: run-state
  migration and version-transition machinery (converting old
  records, dual-grammar readers). What is IN-bounds since
  2026-08-17: mechanical retroactivity grading — the sweep
  scoping FORM rules by the P3 `SKILL:` version markers so a rule
  never grades lines that predate its mint (re-opened P5,
  BACKLOG). Basis for the narrowing: the blanket rule's recorded
  premise — "firing population empty" — was refuted the next day
  when run 1's ready gate was barred by 696 retroactive holds and
  the run closed FAILED (P18 measurement); the operator states
  the terminal-unrepairability consequence was never the rule's
  intent. A live case in a marker-less record is still handled as
  a declaration or stated deviation on record; judgment-shaped
  exemptions keep the SWEEP_EXEMPT route. History: the
  budget-grandfather clause reverted same-day (f5471ac), P5
  dropped under the blanket rule (both 2026-08-15).

- **Record gate at resume — SUPERSEDED into SKILL.md
  (operator-settled 2026-08-16; born same-day as a meta-session
  pre-pass convention, absorbed before ever firing).** The skill
  now carries it (0.2.69, the resume passage): a resume opens
  with `sweep`/`closure` before any design work, blocking holds
  repaired through a dispatched mechanical leg on the cheapest
  certified tier, the desk grading by re-running the verdicts
  itself. Deliberately VERSION-NEUTRAL — it fires on holds
  whatever their cause (version jump, desk error, operator
  edits), so it is a standing hygiene gate, not
  version-transition machinery: the no-grandfather rule stands
  unamended. Provenance: canonical-market-identity cycle 12 —
  ~70 findings, mostly record archaeology (F140's 750 sweep
  holds), the measured cost of paying repair inside the run.

- **Maintenance arcs open against a named consumer
  (operator-settled 2026-09-12).** A post-run maintenance arc
  opens only against a named consuming seam — the next scheduled
  run, or an explicit arc-close the operator opens — and drains
  the harvest carriers in ONE batch sized to that seam. Between
  harvest-close and that trigger, findings accumulate in their
  carriers (OBSERVATIONS pre-formulated entries, items) and no
  build lane dispatches. Extends the 2026-09-11 release-batching
  decision one level up: releases batch to run seams, the ARC
  batches to a consumer. Basis: the 2026-09-10..12 burst — 201
  commits, 5 review rounds, 4 repair laps, 3 same-day pin moves,
  no consuming run live at any point — while the mint-timing
  convention already prices the wait as free (mint-now and
  mint-at-seam reach the next run at the same moment).

- **Aggregate-justified programs pilot before their first full
  lap (operator-settled 2026-09-12).** Any multi-lap program
  whose justification is a projected aggregate (a line count,
  coverage, a ratio) runs a pre-registered sample probe first,
  and the projection is re-signed on the sample's measured error
  before the first full lap dispatches — or the program stops.
  Provenance: the compression pass — lap A's rewrite targets
  overran one-sidedly (14 of 15 over, ~25%), refuting the
  ~1100–1200 projection only after the full build + review +
  repair were spent; a 10–15 clause pre-registered sample would
  have bought the same refutation at roughly a tenth of the cost
  (LEDGER 2026-09-12; decision memo 7f55223).

- **Mint form is priced in the batch plan (operator-settled
  2026-09-12).** A mint's brief states its form — tool-backed
  (the mechanism and its battery land with it) or
  prose-mechanism — and a batch containing prose-mechanism mints
  budgets one repair lap into its seam plan. A repair brief whose
  item is itself a C4b mint says so and names the review round it
  buys: a new machine-read token at an eve seam owes a review
  before the pin moves (the checkpoint rule's trigger (2)),
  whatever lap it rides in (operator-settled 2026-10-07; the
  0.2.105 repair lap's near-miss lint —
  dev-notes/2026-10-07-repair-series-analysis.md,
  C3). FORM in this bullet
  names the BATCH-PRICING axis ONLY — which build shape the batch
  budgets for — and says nothing about C4b's mint test (above): a
  slot reading "Mint form: TOOL-BACKED" makes no C4b claim about
  the item. Basis: the 0283 mint
  batch took three review rounds and three repair laps before
  releasing (0.2.84→0.2.86); the 0.2.78 review recorded the same
  split (tool+battery-backed changes survive review, fresh prose
  mechanisms draw the blockers); repair lanes carried 40 of ~90
  lane commits in the 2026-09-10..12 burst.

### Carve-outs

- **Push to `origin` (public GitHub repo): standing authorization
  (operator decision 2026-11-06, verbatim: "yes default push").** The
  desk pushes its own commits to `origin/main` without asking each
  time. The pre-push claim check still runs: every outgoing commit is
  claimed from `git log origin/main..main` before the push, and an
  unexpected commit halts it. This covers pushes only. Releases, pin
  moves and anything outside this repo keep their own gates.

### Verify

```bash
python3 -m pytest tools/ -q     # the WHOLE suite: the lane
                                # batteries prove their own lanes,
                                # test_contract.py is the reach
                                # detector over them — green lanes
                                # alone verify less than they read
awk '/^---$/{c++} c>=2' plugin/skills/statiker/SKILL.md | grep -vc '^$'
                                # operational (non-blank body) lines —
                                # trial metric, printed for the record.
                                # The awk above prints the LIVE number;
                                # no figure is restated here, because a
                                # count in a second carrier drifts from
                                # the body it counts (it did, inside the
                                # 2026-09-15 lap itself). The number's
                                # one home, with its basis: PLAN.md,
                                # the Size-target supersession entry of
                                # 2026-09-15. The compression pass
                                # CLOSED there and 80-150 is formally
                                # abandoned.
                                # There is no line GATE and no line exit
                                # criterion: three independent
                                # measurements found the mass is machine
                                # semantics, which the medium tenet says
                                # belongs in that medium. The number
                                # moves by MECHANISM or not at all —
                                # st-83 is the only booked work that can
                                # move it, so read st-83 before reading
                                # this count as debt
python3 ~/.claude/plugins/cache/skill-craft-marketplace/skill-craft/2.2.8/tools/register_lint.py \
  --band 52 30 plugin/skills/statiker/SKILL.md
                                # PROSE-FORM band, statiker's own and
                                # MACHINE-DERIVED (2026-09-15): caps are
                                # ceil(measured x 1.10) over the page at
                                # that seam — 46.8 words/sentence and
                                # 26.9 em dashes/1000w — a 10% drift
                                # tolerance. The tool's DEFAULT band
                                # (19.0 / 5.3) is pstack-derived and is
                                # NOT this corpus's: the tool says the
                                # band is a property of the corpus, and
                                # adopting a comparand's house style is
                                # what would import a preference
                                # (PLAN.md NON-STEAL, 2026-09-13).
                                # Proven at declaration, both controls:
                                # green on the page (exit 0), RED on a
                                # drift simulation joining 100 sentence
                                # boundaries (65.2 w/s vs cap 52,
                                # exit 1). Re-derive the band only with
                                # a recorded decision — a band quietly
                                # widened to fit new prose grades
                                # nothing
ls plugin/skills/                # payload inventory: statiker only
```
