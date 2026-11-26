# st-99 step 4 — rebuild plan (2026-11-26)

Desk: opus build desk, session 0f21da35. Consumer: the desk that
builds step 4 (a fresh opus session resumes from this file, the
investigation record and ITEMS.md st-99). Decided by the operator:
the four directions of the proposal's Revision 2026-11-26, with point 3
replaced the same day (LEDGER decision a3c1812). Everything in "Desk
decisions" below is the desk's, stated with its basis. The operator's
word overrides.

## Inputs, read first

- ITEMS.md st-99, latest amended-requirement and amended-done-criterion.
- dev-notes/2026-11-06-radical-change-proposal.md, Revision 2026-11-26
  (point 3 is the superseding block at its head).
- dev-notes/2026-11-26-st99-sample-probe-preregistration.md (Results).
- dev-notes/2026-11-26-st99-tracker-reading-preregistration.md (Results).
- plugin/skills/statiker/scripts/statiker_store.py and
  tools/test_statiker_store.py (the record core, built).
- plugin/skills/statiker/references/roles/attacker.md (built).
- The old page stays whole at tag `pre-radical-2026-11-06`. Read a
  section of it only to check what a forcing point must still do; an
  old clause returns only when its failure recurs on the new page.

## Measured state (2026-11-26, `sed -n <range>p SKILL.md | wc -c` at 2ce8f63)

Old page 118,715 bytes: head and tools 1-262 ~17 KB; the record 33 KB;
the loop 4.5 KB; [READY] and lock 15 KB; the attack 25 KB;
implementation 16 KB; verify 8 KB; close 5.5 KB; fire-born 1.3 KB.

## Target shape and byte budget

The new page is the DESK's page only, at most 24,000 bytes, enforced
by a test from its first commit. Per section (targets, not limits; the
total is the limit):

| Section | Holds | Budget |
|---|---|---|
| Head, composition | what statiker is; the five forcing points; dependencies | 1,500 |
| Tools | three scripts, one line each; every verdict carries `route` and `next` | 1,500 |
| The record (FP1) | written only through statiker_store.py (the 555-byte paragraph, sample probe Results); requirement head from intent plus professional standard; operator words verbatim; escalation provenance-gated; resume reads the record | 2,500 |
| The loop | legs dispatched to a decision; spikes; out-of-scope exports; supersession | 2,000 |
| [READY] and lock (FP2) | decision-complete design; units with write-sets; reversibility of effect; smaller units at seed (the decomposition gate); the lock | 3,000 |
| The attack (FP3), desk side | timing (nothing decided-but-unbuilt, nothing irreversible yet); the brief (role-file path, pinned artifact, worktree, scope, settled list); the append freeze; the return (paraphrase-back check, classify, record); the stop rule; the shadow read-only lane | 4,000 |
| Implementation (FP4) | role file `implementer.md`; no design decisions; gaps reported; unit commits through the git tool | 3,000 |
| Verify (FP5) | role file `verifier.md`; isolated, executed, against the head and late INTENT lines | 2,500 |
| Modes and budget | attended/unattended; the declared bound; stop-and-report | 1,000 |
| Close | the verdict; exports; the run's mint sources | 1,500 |
| | | **22,500** |

Role files, each at most 6,000 bytes, read by their lane:
`attacker.md` (built), `implementer.md`, `verifier.md`. A mechanical
record-repair leg needs no role file in the new record: the verbs make
those repairs unnecessary.

## Desk decisions

- **D1 storage**: append-only JSONL, verbs validate at write, `render`
  emits the existing grammar. Built (491ddb8). Basis: sample probe, P2
  and P4.
- **D2 no migration**: old prose trackers are not resumed. A run in
  flight at cut-over finishes on the old pin. Basis: the trial's
  no-migration rule (CLAUDE.md, no grandfather clauses).
- **D3 gates during the build**: `lint`, `sweep`, `closure`, `waves`,
  `trend`, `tripwire` keep reading the RENDERED tracker. A gate moves
  onto the JSONL only when the new page needs a fact the rendered
  grammar cannot carry. Basis: P4 showed the bridge holds; porting
  every gate is the refactor-down the method forbids.
- **D4 the stop rule is a store verb**: `statiker_store.py round-gate
  --record P` reads the latest resolved round's findings from the data
  and returns ROUND_OWED (an Important finding with evidence `probe` or
  `trace` and no recorded repair) or DESIGN_CLOSED. It replaces
  `sustain` for new records. Basis: point 3 as replaced; "computable
  from the record, so no operator act is needed at the end" (proposal,
  2026-11-07).
- **D5 finding fields**: `add --class F` takes optional `--round A<n>`,
  `--severity critical|important|minor`, `--evidence
  probe|trace|contradiction|judgment`, and `--kind design|record`.
  All four are REQUIRED when `--round` is given (an attack finding),
  refused otherwise. Render places them in the body as plain words, so
  the old grammar still parses. Basis: attacker.md's return form; D4
  reads them.
- **D6 settled findings**: a finding the desk contests is recorded
  `--tag INVALIDATED` with `--settled` and a basis of a different kind.
  `statiker_store.py settled --record P` prints the list the next
  round's brief carries. Basis: proposal change 1 ("contested findings
  stay settled").
- **D7 misreads**: a finding resting on a wrong paraphrase-back is
  recorded INVALIDATED with `--settled` and basis `misread: <which
  part of the paraphrase>`. No new mechanism. Basis: proposal change 2.
- **D8 shadow lane**: each attack round dispatches one extra read-only
  reviewer (document-only, no execution) on the same artifact. Its
  findings are recorded `--kind shadow` and never sustain a round.
  The close counts which design findings each lane found. Basis:
  proposal, "the worth-it comparison becomes a SHADOW ARM"; it goes
  into the attack dispatch itself so nobody has to remember it.
- **D9 cut-over is one commit**: the new SKILL.md, the rewritten
  `tools/test_contract.py`, and the page byte-limit test land
  together. The new contract: every verdict any script emits is
  registered with a route in the shared vocabulary and a non-empty
  `next`. The page no longer has to name verdicts. Basis: OPEN line in
  the investigation record; test_contract.py:57-60 binds only the two
  old scripts today.
- **D10 the old scripts' verdicts get `next`**: `statiker_git.py` and
  `statiker_record.py` `finish()` add `next` from a table beside
  ROUTES in statiker_emit.py. Required by D9's contract.

Added 2026-11-26 by the build desk (session 563cabc3), while
drafting the page:

- **D4 refined** (brief of step 1): repair state does not gate a
  round, because the further round attacks the repaired design; this
  replaces D4's "and no recorded repair". Verdict order:
  ROUND_IN_FLIGHT (barred), NO_ROUND_YET, ROUNDS_SPENT (round budget
  spent with a qualifying finding open; surface), ROUND_OWED,
  DESIGN_CLOSED. Only `--kind design` findings qualify; `record` and
  `shadow` never sustain (D8; corpus: bookkeeping findings never
  sustain a round).
- **D11 no append freeze**: the old page froze record appends while
  an attacker was live, because an append could leak into the
  attacker's own record read. The new attacker reads a worktree at
  the lock commit and the artifact `filter` cuts at the lock sha, so
  no append reaches it. The freeze and its queue file are dropped.
  Returns if a leak is observed.
- **D12 label verb** (step 1b): the gates read label lines no store
  verb writes yet: `INTENT: ` (late operator words), `unit U<k>
  irreversible: <effect>`, `CONTAINMENT: <path>`, and the indented
  landing annotation `  unit U<k> landed: <sha>` that sweep's
  `landing-missing` hold looks for (statiker_record.py:640-641,
  :2045). `statiker_store.py label --kind intent|irreversible|
  containment|landed` writes them; render places them in event
  order, `landed` indented after a blank line. Also: `add
  --record-scope` accepts a body opening exactly `unit U<k> ABSENCE
  — `, the ABSENCE form the closure reads (today refused by
  SCOPE_OPENER_RE). Same write-set as step 1, so it runs after step
  1 lands.
- **Draft page**: `~/.local/state/claude/st99/SKILL.new.md`, 16,197
  bytes, register lint clean (band 52/30). Parked outside the tree
  until step 4's cut-over commit, because in the tree it turns the
  old contract test red for every parallel lane.

## Build order (each step red-first, suite green)

1. D5, D6, D4 in statiker_store.py with tests. Brief-coverable once
   this file is read: a sonnet lane, write-set the store script and its
   test file.
2. `implementer.md` and `verifier.md` (desk, inline: judgment).
3. D10 (`next` for the old scripts' verdicts). Brief-coverable:
   sonnet lane, write-set statiker_emit.py and both old scripts' tests.
   Disjoint from step 1, so it runs in parallel.
4. The new SKILL.md, the page byte-limit test, and the test_contract
   rewrite, in one commit (D9). Desk, inline.
5. The suite green, the byte test green, then step 5 of the
   done-criterion: ONE fresh-context review of the whole delta since
   tag `pre-radical-2026-11-06`, every finding dispositioned, before
   the first real run consumes the pin.

## Version and pin

Manifest at 0.3.0 since 073d8b1. The payload guard compares the
committed manifest against the INSTALLED copy (its own output at
491ddb8: "installed 0.2.105, committed 0.3.0 — Hold: pin is the
release"), and the probe's payload commit passed after the bump, so
later payload commits in this batch need no further bump. The pin
stays at 0.2.105 until the review in step 5.
