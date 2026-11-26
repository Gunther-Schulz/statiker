# Proposal: a radical change batch for statiker (2026-11-06)

Desk: opus session of 2026-11-06. The operator asked this question:
"based only on the options for change we have in front of us, with
nothing holding back, what would you change?" Context: the operator
judges iterations too slow in practice, and beat-the-books (the main
test bed) is dead (LEDGER, superseded line of this date). This file
is a PROPOSAL. Nothing here is decided until the operator says so.
Observed facts carry their command or file. Everything else is
marked derived.

## Measured state

- SKILL.md: 2080 lines, 18,369 words, 118,715 bytes, 1978
  operational lines by the Verify awk (`wc`, run 2026-11-06). Scripts:
  5282 lines (`statiker_record.py` 3620, `statiker_git.py` 1491).
- EGM comparand (`~/dev/reference/elephant-goldfish-model`): seven
  skills of 67 to 427 lines each, plus ten agent files of 30 to 101
  lines. `tests/unit/test_skill_load_limits.py` fails any skill body
  over 24,000 bytes, with the message "move details into an
  explicitly read reference". Statiker's single body is about 5x
  that limit.
- Run endings since the per-unit gate: one ran out of budget
  (2026-09-25), one is suspended (bt-68, now dead with its project),
  and one went around the gate by declared deviation (bt-77, D27).
  No run has reached the gate's own end state (OBSERVATIONS
  2026-11-06).

## Changes, in priority order

1. **Stop rule: a stakes-scaled severity bar.** At seed, the run
   records a severity bar scaled to its exposure. The closing gate
   then reads "no design finding at or above the bar", instead of "no
   design-amending disposition at all". Findings below the bar still
   take a disposition (fix without a new round, export, or accept as a
   risk) and never sustain a round. The attacker grades severity
   against a rubric fixed at seed, and the desk may contest a grade
   with evidence but never downgrade it. Contested or accepted
   findings are SETTLED and do not reopen when a later attacker
   raises them again. Fixed findings reopen at the same scope. One
   clean round closes the design, not EGM's two.
   Derived basis: bt-68's A4 returned only MINOR findings while the
   gate stayed shut (tracker line 178). bt-77 needed D22 to stop.
   The page's existing "declining max-severity is convergence" reaches
   record findings only (SKILL.md ~1476).
2. **Paraphrase-back in the attack return.** The attacker first
   restates the design and the intent. The desk checks that summary
   against the RECORDED intent and R-lines. Findings that rest on a
   wrong summary are contested as misreads. This is part of the stop
   fix, because a finding about a design that does not exist is noise
   that holds a round open.
3. **Split by READER, not by branch (the EGM shape).** The desk page
   keeps the forcing points, the gates, and the dispositions. The
   attacker, implementer and verifier instructions move to role files
   that the lane reads itself, and the desk's brief passes the file's
   path. A brief check can then verify that the path is present.
   Derived: the 2026-09-15 split NO
   (docs/audits/2026-09-15-phase0-split-question-analysis.md) tested a
   desk-loaded core plus branch references. A grep of it for
   subagent, role-file and per-role terms finds no test of a split by
   reader. Its central worry was a rule behind a pointer the desk may
   skip. That worry is weaker when the reader is a lane whose whole
   job is that file. Not verified by a full read.
4. **Tools write the grammar; the page stops teaching it.** Record
   lines are composed by tool verbs (for example `record add finding
   …`), and every verdict prints its next action. A grammar paragraph
   leaves the page once a tool writes and validates that form. This is
   st-83 done wholesale instead of one dry-run-gated instrument at a
   time. Target: an EGM-style byte limit enforced by a test.
5. **Process: one redesign batch under a suspended mint ceremony.**
   For this batch, per-mint ceremony is replaced by red-first tests
   per change plus ONE fresh-context review of the whole batch before
   the pin moves. The suspended ceremony is the incident-provenance
   bar, the nine-tenet record per mint, and the C4b reading per
   repair. Those floors stay: red-first instruments, one review before
   any real run, and pre-registration of any comparison.
6. **Test bed without beat-the-books.** First an offline replay of the
   three recorded trackers under change 1, with its stop-point
   predictions registered before the replay. Then a live run on a
   replacement project the operator names.

## Costs and risks (derived)

- Change 1 can let real defects below the bar through. The verify
  phase and the one-review floor are the net. A dishonest severity
  grade is the attack surface, and change 1's no-downgrade rule
  answers it.
- Changes 3 and 4 are a large rewrite, and a large rewrite is fresh
  attack surface. Lap A of the compression pass overran its targets
  14 of 15 times (CLAUDE.md, aggregate-justified programs). A sample
  probe comes first: one role file and one grammar paragraph moved,
  measured, then the rest.
- Change 5 overrides operator-settled conventions (birth-class
  discipline, C4b, the tenet check). It needs the operator's
  first-hand word and an end condition: the batch's release.

## Candidates raised after the GO (weigh at st-99 start, not decided)

- **A design-blind acceptance oracle** (from a public comment on EGM,
  dev-notes/egm-comparison-2026-11-06.md). Before the attack, a fresh
  lane that sees the intent and the requirement head but NOT the design
  writes the acceptance checks. The attacker then grades the design
  against them, and verify reuses them. This targets the case a cold
  read misses: a wrong assumption the design shares with its author.
  It is the corpus parentage rule (expectations derived from the
  definition, never from the artifact) moved before the design.
  Cost: one extra lane per run.
- **One attack round by default** (syv playbook, executing-plans §4;
  dev-notes/syv-playbook-comparison-2026-11-06.md). After round 1,
  each repair carries its own red-first test. A re-attack happens only
  when a repair changes the design's shape: a new unit, a new
  mechanism, or an amended requirement. This is the radical end of
  change 1. Weigh it in the replay: would the late rounds of the three
  trackers have found anything that the repairs' own tests could not?
- **A "declined to judge" slot in the attack return.** The attacker
  lists what it set aside, with a reason, and the desk dispositions
  each line.
- **A "cost if wrong" slot on D-lines** (cheap / moderate / expensive),
  as the input that change 1's stakes-scaled bar reads.
- **Severity re-grade with a written reason.** The desk may re-grade a
  finding up or down only with a user-impact reason recorded in the
  tracker, where verify can attack it. Never silently. This is the
  middle ground between EGM (no downgrade) and the playbook (severity
  is advice).

## Open question raised by the operator, 2026-11-06: is statiker still worth building?

Desk recommendation, not decided. Before st-99 builds anything, run a
pre-registered three-arm comparison on one real task: (a) statiker;
(b) the syv playbook's executing-plans or work-autonomously with its
single fresh review, plus the operator corpus; (c) a bare session plus
the corpus. The criteria are fixed before any arm runs: defects shipped
and then corrected, cost in turns and tokens, and operator interactions.
Basis: the control arm (dev-notes/control-arm-hotfix-2026-08-26.md)
found that the corpus alone bought verification at the effect site and
the record's form, and that what it did not buy was "a second reader".
Both EGM and the playbook now provide a second reader. If arm (b)
matches (a) on defects at lower cost, st-99 shrinks to what (b) lacks
(the executed attack, the record), or statiker stops. Blocked on the
same test project as st-100.
- Constraint (operator 2026-11-06: "simple tasks dont expose the
  power, thats the problem"). The comparison task must be HARD:
  several units, a money or irreversible path, and at least one
  defect that needs a discriminating instrument. Record support: in
  the control arm the bare session was faster on small units and
  worse on the one hard unit (write-on-change: 10 commits, 3
  corrections, "cost roughly a day").
- A test bed that needs no live project (desk proposal): replay HARD
  historical tasks from the beat-the-books git history, whose defects
  are already known from later corrections. Each arm starts at the
  commit before the task, with the same task text. The criterion
  counts which of the known defects each arm catches before shipping.
  First candidate: the write-on-change unit (7d22fdcb..0d166689). The
  limit: Azuro is offline, so no arm can verify at the effect site.
  The replay grades design and code defects only.
- Arm correction (operator 2026-11-06: built-in design rounds are what
  is unique, and a tool without them or a good alternative is not an
  alternative). Checked at the sources on 2026-11-06:
  - The syv playbook has NO iterated design rounds. brainstorming runs
    one fresh "builder check" that lists open questions on the spec
    (builder-check-prompt.md). writing-plans is a self-review. The
    fresh review in executing-plans comes AFTER the code.
  - EGM HAS iterated fresh-context design rounds before code
    (egm-review, egm-review-loop, up to 5 rounds). They are
    document-only and read-only: no executed probes, no pinned commit.
  So arm (b) becomes EGM's review loop plus implementation under the
  corpus. The playbook drops out as an arm. The st-99 candidate "one
  attack round by default" keeps the attack itself. It only cuts the
  repeat rounds that a repair's own tests can carry.
- DROPPED (operator 2026-11-06: "iteration on design thats the key for
  our tool"): the candidate "one attack round by default". st-99 keeps
  iterated design rounds and fixes only how they END (change 1). The
  replay gets one more question that measures the claim: per recorded
  tracker, how many of the defects found in rounds 2 and later were
  real, judged by later corrections or by verify, and how many were
  noise.
- REVISED (operator 2026-11-06: "in the past all our artificial tests
  failed to show any differences, it is in real work on complex apps
  where it shows, and it is hard to build a benchmark for such a
  thing"). The re-run replay of historical tasks is an artificial test
  too: no live system, no stakes, no verification at the effect site.
  It is demoted, and it no longer decides anything. Two pieces stay:
  - **The tracker READING.** Count which findings from rounds 2 and
    later in the three REAL recorded runs proved real (a later
    correction or verify confirmed them) and which were noise. This is
    an analysis of real work, not a test.
  - **The worth-it comparison becomes a SHADOW ARM inside real runs**
    (desk proposal). At each attack round of a real statiker run, one
    extra cheap lane also reviews the same locked design EGM-style:
    read-only, with no execution. The harvest records which of the
    executed attack's real findings the read-only review also found,
    and which it missed. This measures, on real complex work and
    without a benchmark, what the executed iterated attack buys over
    the closest competitor. Cost: one lane per round. Precedent and
    warning: st-31's shadow V2 leg fired its trigger on 2026-09-25 and
    nobody ran it, so the shadow lane goes into the attack dispatch
    itself and does not depend on anyone remembering it.
- **Measuring the operator's mechanism without a counterfactual**
  (desk proposal, 2026-11-06). Operator: "the broader the one-shot
  surface the less fleshed out each part becomes". That predicts
  something measurable on real work. Implementation is barred from
  making design decisions, so an under-fleshed unit shows up as GAP
  reports during implementation (`D<n> [AUTO-ACCEPTED] unit U<k>
  gap:`). The prediction: gaps per unit RISE with the number of units
  when the design gets one round, and stay flat when it gets iterated
  rounds. Graded from records by a fresh-context grader against a
  criterion registered first, never by the desk or the operator.
  - Data on hand, MEASURED 2026-11-06 by grep over the btb trackers:
    2026-09-25 shows 1 gap line, 6 resolved rounds, 6 units. This
    grep is the positive control: it finds a known gap line. bt-68 and
    bt-77 show 0, as they must: neither implemented in-run (one was
    suspended in design, the other is a decomposition).
  - Too thin as it stands. But `.clippy/runs/` holds 268 files from
    the clippy era, all real work, written in an older grammar. Mining
    them for gaps and later corrections per unit against round counts
    is the largest real-work dataset available.
- **Optional pre-run design discussion** (operator idea, 2026-11-07,
  verbatim: "a discussion round so both operator and ai can discuss
  some design if that's wished before statiker starts, to a level of
  detail the operator decides. Missing detail then will be filled by
  the statiker rounds"). Today the operator's words enter only as the
  requirement head at seed and as late `INTENT:` lines (SKILL.md ~568).
  No step lets the operator set the DEPTH. Desk design sketch, not
  decided:
  - The discussion's result lands in the requirement head as
    operator-decided design points, each one marked as the operator's.
  - Everything not covered there is explicitly the rounds' to decide.
  - The attack does not re-litigate an operator-decided point as a
    choice. It may attack the point's consequences and must surface
    any conflict between two such points, or between such a point and
    the intent.
  - With no discussion, the run starts exactly as today.

## Revision 2026-11-07, after the goal was clarified

The goal is restated in PLAN.md, 2026-11-06/07: autonomous A-to-Z
building, best quality right away, any app, iterated design as the
core. Against that goal:

- **Change 1 is REFRAMED.** The stop rule no longer scales a severity
  bar by stakes, and "accept as a risk" is no longer a default for
  findings below the bar. Both read as lower quality for smaller apps.
  The new reading separates STOP ITERATING from STOP FIXING:
  - A further round runs only when the last round's repairs CHANGED
    THE DESIGN'S STRUCTURE (a new unit, mechanism, interface, or an
    amended requirement), or when a finding at Important or above is
    still unrepaired.
  - Every other finding is FIXED without a new round, each fix with
    its own red-first test, and verify checks it.
  - Contested findings stay settled. The final round still covers the
    whole design.
  - The rule is computable from the record, so no operator act is
    needed at the end.
- **Prediction to register before the tracker reading (derived, not
  yet checked):** under the reframed rule, all three recorded runs
  would have ended without an operator act. bt-68 at A4 (one MINOR
  finding per unit, local fixes). bt-77 at A2 (its D27: the repairs
  reuse existing mechanisms). 2026-09-25 once its round-born units were
  exported at birth by the intake rule. If the reading refutes this for
  any run, change 1 is still wrong.
- **DROPPED: the three-arm worth-it comparison, and its "or statiker
  stops" branch.** Neither competitor matches the goal: EGM keeps a
  human at the design seam, and the playbook has no design rounds. The
  question left is what executing the attack adds over a read-only
  review. The shadow lane answers it on real work.
- **DEMOTED: the "cost if wrong" slot on D-lines.** It was the input to
  the stakes bar, and the stakes bar is gone. It stays as plain
  information for severity grading.
- **NEW candidate: compatibility with team pipelines** (operator, "we
  should make statiker compatible with such an approach … we can serve
  all use cases"). Autonomy stays the default. A team can then:
  - put a human seat back at any forcing point, design approval
    included;
  - receive the work as a pull request carrying the design record;
  - let statiker's verify call its CI and staging checks;
  - keep deploy and rollout in its own pipeline.
  Attended mode and the held outward acts already cover part of this.
  The rest is a profile, not new machinery.

## Revision 2026-11-26: method and order changed (operator GO)

Desk: fable session of 2026-11-26, asked for a fresh read. The
operator's decision, verbatim: "ok lets do all this". This revision
supersedes the ORDER and the METHOD of changes 1, 3 and 4 above. It
is the build desk's starting brief. Design details below are the
desk's to settle. The four directions are decided.

Observed on 2026-11-26:
- `wc -c plugin/skills/statiker/SKILL.md` prints 118715. Section
  sizes by heading: the record 480 lines, route vocabulary 142, the
  attack 441.
- `statiker_record.py` registers the subcommands `closure`, `filter`,
  `pinned`, `verify-gate`, `tripwire`, `quote` and a looped group
  (lines 3581 to 3602). A grep for file writes finds stdout and one
  `--out` file. NOT verified by a full read: that no verb writes a
  record line. The build desk checks this first.
- SKILL.md lines 1398 and 1413 name a round "over the whole design".
- Suite: 750 passed.

Everything below is derived, not measured.

1. **METHOD: rebuild from the core, do not refactor down.** The old
   page stays whole at tag `pre-radical-2026-11-06`. A new page is
   written from the value core the economics lens names (the forcing
   point that makes the fresh round happen, the round, a record
   sufficient for the round and a successor), under a byte limit
   enforced by a test from the first commit. An old clause returns
   only when its failure recurs on the new page. Precedent: the
   operator corpus shrink of 2026-11-02 (tag
   `corpus-pre-shrink-2026-11-02`). Reason: lap A of the compression
   pass overran 14 of 15 rewrite targets, because editing a fire-born
   clause keeps its reason alive.
   Change 3 above (role files per reader) is the new page's shape,
   not a separate step.
2. **ORDER: the record becomes tool-written data FIRST.** Tool verbs
   write structured record entries and validate them at the write.
   The tracker a human reads is rendered from that data. The page
   then teaches no grammar. This comes before the stop rule, because
   a stop rule over the prose grammar needs new record forms, and
   new record forms are the class that drew the review blockers.
   Open for the desk: the storage form, and how a resumed run reads
   an old prose tracker (the no-migration rule of the trial stands,
   so the default is that old trackers are not resumed).
3. **SUPERSEDED the same day (operator, 2026-11-26: "yes").** The
   tracker reading refuted the delta-only rule below: under it each
   of the three recorded runs ships at least one real Important defect
   that verify never caught (dev-notes/2026-11-26-st99-tracker-reading-
   preregistration.md, Results). The rule the rebuild builds instead:
   - every round attacks the whole design;
   - a further round runs only while the last round returned an
     Important finding backed by an executed probe or a fully cited
     trace (the trace is the route for a design-stage defect with
     nothing runnable yet);
   - every finding below Important is fixed with its own red-first
     test and never sustains a round;
   - contested findings stay settled; paraphrase-back stays.
   Run speed comes from smaller units at seed, not from cutting
   rounds. The superseded text follows, kept for the record.

   **(superseded) STOP RULE: whole design once, then only the delta.**
   - Round 1 attacks the whole design.
   - Each later round attacks only what the repairs changed, plus the
     interfaces of what changed.
   - A further round runs only on a finding at Important or above
     that carries an executed probe.
   - Every other finding is fixed with its own red-first test.
   - Whole-design coverage after round 1 belongs to verify.
   This REPLACES two sentences of the 2026-11-07 revision: "The final
   round still covers the whole design", and the desk's own judgment
   of whether its repair "changed the design's structure". The first
   recreates the non-convergence, because a fresh attacker reading a
   whole design always samples something new. The second has the
   desk grading its own repair.
   Open for the desk: a design-stage defect with nothing runnable yet
   cannot carry an executed probe, so it needs a second route into a
   further round. Settled findings and paraphrase-back stay as in
   change 1 and change 2.
4. **TEST BED: the new version's first real run is its field test.**
   The rebuild itself is NOT run under statiker 0.2.105. That version
   has the stop defect, and a run on it would end on an operator act
   again. The rebuild is built by an opus desk under the
   refactor-period rules (red-first tests, suite green, one
   fresh-context review before the first real run). Which project
   takes that first run stays the operator's decision (st-100). Desk
   preference: the lifecycle repo, fit not yet checked.

5. **REVIEWS: none during the build, one at the very end.** Operator,
   2026-11-26, verbatim: "i tink we should skip teh review rounds or
   only havea one at the very end". Desk reading: this concerns the
   reviews of the BUILD, not the attack rounds inside statiker runs.
   Of the two options the desk takes the second: no review while the
   rebuild is in flight, and ONE fresh-context review over the
   finished whole, before the first real run. That equals the
   refactor period's floor (CLAUDE.md, REFACTOR PERIOD, floor (b)),
   so no rule changes. Skipping it entirely would move defect
   discovery into the first real run.

What stays from the earlier text: the tracker reading of the three
recorded runs with its registered prediction, the sample probe before
the full build, the shadow read-only lane inside real runs, and the
candidates listed after the GO.
