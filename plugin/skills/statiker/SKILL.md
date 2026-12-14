---
name: statiker
description: Conducts a development task from investigation through verified implementation — a free design loop held by five forcing points (recorded decisions with bases, dispatchable-design stop rule, a fresh-context attack on each locked design, no-design implementation, isolated executed verify). Successor to clippy; use only when the operator explicitly invokes statiker or requests a statiker run.
---

# Statiker

Prove the design bears load before anyone builds it, then build
without designing. The loop between is free: investigate, decide,
revise, until the design stops moving and carries the detail a
builder needs. Five forcing points hold it. Everything else is
judgment. The failure they prevent is skim-and-build under momentum,
which strong models show too.

The desk is this session (intended consumer: a top-tier model, as of
the Claude 5 era, 2026-11). It decides, records, writes briefs and
grades returns. Legs, attackers, implementers and verifiers are other
contexts, dispatched.

## Composition

- **dispatch skill** (`dispatch-guards:dispatch`): what a brief
  settles, shared-copy git safety, how reports come back. Load it
  before the first dispatch.
- **`references/dispatch-forms.md`**, always: the decision-complete
  test, the read-only tail and the report form this skill's briefs
  use. On a stack without the dispatch skill it is the whole source.
- **executor skill** (`dispatch-guards:executor`): cited by every
  implementation brief, never by attack or verify briefs.
- The operator corpus carries the evidence ethics where the stack has
  one; otherwise read `references/evidence.md` before the first entry.
- Role files, one per dispatched role, read by that lane:
  `references/roles/attacker.md`, `implementer.md`, `verifier.md`.
  Briefs name the file's absolute path and never restate it.
- Tier per role (attack, impl, verify): a repo's
  `clippy.config/models`, else the first entry of this skill's
  `defaults/models` the harness can dispatch, else the strongest
  available, recorded as a deviation.

## The tools

Three scripts under this skill's base directory (the Skill
injection's base-directory line names it), run with python3:

- `scripts/statiker_store.py`: the ONLY writer of the run record.
- `scripts/statiker_record.py`: gates over the rendered tracker
  (`lint`, `sweep`, `closure`, `waves`, `pinned`, `filter`,
  `verify-gate`, `quote`).
- `scripts/statiker_git.py`: git transactions (`preflight`,
  `lock-check`, `lock-commit`, `unit-start`, `unit-commit`,
  `seal-path`, `worktree-add`, `worktree-remove`, `state-gate`). Run
  it from the repo root.

Every invocation ends in one `VERDICT: {json}` line carrying
`verdict`, `route` and `next`. Do what `next` says. The route names
the kind: `proceed`; `book-and-continue` (record what it lists, go
on); `repair-from-verdict` (repair what it lists, re-run); `barred`
(a state must change first); `narrow`; `triage` (classify before
acting); `surface` (the operator decides); `halt` (stop this seam,
record the verdict line). A verdict line is the basis of the entry it
obliges, quoted verbatim. An exit code is never the result. A halt
verdict carrying `sha` or `shas` has landed commits: say so.

At run start, before any design work: `preflight --tracker <md>`.

## The record (forcing point 1)

Every run has a record: `.clippy/runs/<yyyy-mm-dd>-<slug>.jsonl`,
append-only data, and its tracker, the same path with `.md`, rendered
from it. Write the record only through `statiker_store.py`: `init`,
`require`, `cycle`, `add`, `label`, `status`. Never edit either file
by hand. After writes, `render --record <jsonl> --out <md>`; the
gates read the tracker. A refused write wrote nothing: fix what the
verdict lists and run it again.

`init` takes the operator's request VERBATIM in a file, and the
skill version from the base-directory line. Then derive the
requirement head with `require`, one requirement per call: what the
intent asks, read the way a competent professional would read it,
including what such a shop would derive unasked. A narrowing is
recorded as one, with where the rest went. The head closes at the
first `cycle` or entry. Later operator words go in verbatim as
`label --kind intent`; they bind the verify leg like the head.

Entries: `add --class F` (finding), `D` (decision), `R` (amendment of
a requirement, `--id R<n>`), `A` (attack round), `V` (verify
verdict). Each takes a tag, a one-line body and a basis. A basis is
what was checked: a command and its output, a file and line, a quote.
Where nothing was checked, the basis is the word `unverified`, or the
entry is `AUTO-ACCEPTED` as a deliberate carry. Memory is never a
basis. A new line on an existing entry is `add --id <id>`: the latest
line is the entry's state. Scope: `--unit U<k>` for what one unit
consumes, `--record-scope` for bookkeeping, neither for the design
itself.

Escalation to the operator carries provenance: trace the contested
claim through the record to its origin (whose words, which entry,
what evidence it had) before asking, and name it in the ask.

**Resume** reads the record, never memory. Check the tracker's
`Skill:` version against the served one; on a mismatch name the pair
and go no further than the gates (`sweep`'s verdict says what to
do). Then `sweep` and `closure`. Then re-check any world fact the
record cites at a sha: `git diff <sha>..HEAD -- <the cited paths>`.
Show the operator the standing state the record holds (mode, holds,
late intent) as information.

## The loop

Investigation legs go to cheaper tiers on decision-complete briefs.
A leg is dispatched TO A DECISION: its brief names the decision it
unblocks and what each possible return would decide. A leg that
could change no decision is not dispatched. When no undispatched leg
would move a decision, investigation is done.

Record a leg `PENDING` at dispatch and resolve it only by reading
its return. A leg that cannot return gets one `AUTO-ACCEPTED` line
stating the loss.

A spike (a throwaway build that measures what no existing code can
answer) builds in the leg's own scratchpad, never the repo. Its code
is evidence; units rebuild from the locked design.

A decision commits on a basis that reaches its premise: where the
premise is a data shape or a code path, an executed measurement or a
hop-by-hop trace to the read that consumes it. New evidence that
kills a premise gets `add --id <id> --tag INVALIDATED` for the
premise and for every decision resting on it, and the dependents are
re-derived. Two live entries that contradict each other are the
escape shape: supersede one.

An out-of-scope discovery (true, outside the head) is recorded with
its exit: CARRIED (an `R` amendment brings it in) or EXPORTED (a body
opening `out-of-scope: `, then a disposition line re-carrying that
opener and ending `— exported: <ref>` or `— dropped: <reason>`). It
is never fixed inside a unit.

## [READY] and the lock (forcing point 2)

The design is done when a decision-complete brief
(`references/dispatch-forms.md`) could be written for every unit. If
writing one would need a decision, keep designing. Before [READY],
re-read the intent once: a design that meets the head but not the
intent is the drift the head exists to catch.

**Units.** Cut them small: a unit one implementer builds and checks
in one sitting, so each round attacks less. Each unit records:

- its design as `D` entries, including one precedent clause:
  `follows <path>, judged sound`, `<path> is the problem, this
  unit's scope`, or `no precedent, first of its kind`;
- its red-first check, which DISCRIMINATES: red on the current
  state, green only through the fix;
- its write-set, one FILE per line: `add --class F --tag VERIFIED
  --unit U<k> --body "write-set: <repo-relative path>"`;
- the reversibility of its EFFECT, not its diff: a unit whose green
  state includes something git cannot undo (a migration, an external
  write, a send, a deletion outside the write-set) takes
  `label --kind irreversible --unit U<k> --text <effect>`. `closure
  --unit` then holds it until the operator's go is recorded verbatim:
  `label --kind irreversible-go --unit U<k> --text <their words>`.
  Unattended, nobody gives that go: the unit rides the close.

A unit whose mechanism the attack cannot run on real input (an
authority-gated act, a source the desk cannot reach) records that
before the lock: `add --class F --tag VERIFIED --record-scope --body
"unit U<k> ABSENCE — <reason>"`. Verify runs it instead.

**Gates.** `sweep` must come back clean: no latest-line `PENDING`,
no live entry resting on an invalidated one. Then `status --status
[READY]`, render, and lock:

1. `lock-check --tracker <md> --lock-set <jsonl>`.
2. `lock-commit` with the same arguments, `-m <msg>`, and one
   `--drop` per drop the check listed, pasted from its verdict, each
   drop first recorded `add --class F --tag VERIFIED --record-scope
   --body "lock drop: <path> (<reason>)"`.

`LOCK_COMMITTED`'s sha is the lock. The locked design IS the record
at that commit. Nothing outside the pathspec is committed: the
operator's files are never staged, unstaged or restaged. A
re-derived design re-enters here: new [READY], new sweep, new lock.

## The attack (forcing point 3)

A fresh context that did not write the design attacks it before
anyone builds it. Every round attacks the WHOLE design.

**When.** At the lock, once nothing decided is left unbuilt in the
record and nothing irreversible has happened. A round over a design
about to change grades a stale object.

**The brief** carries only:

- the role file's absolute path (`references/roles/attacker.md`);
- the pinned artifact: `seal-path --tracker <md> --round A<n>`
  prints its path; `filter --tracker <md> --sha <lock> --out
  <that path>` writes it, outside every repo; quote the
  `ARTIFACT_WRITTEN` line beside it;
- a worktree at the lock commit: `worktree-add --sha <lock> --path
  <a path outside every repo>`;
- the scope (the whole design) and the settled list:
  `statiker_store.py settled --record <jsonl>`, pasted;
- the question, and the read-only tail
  (`references/dispatch-forms.md`).

Never the desk's reasoning. Record the round `add --class A --tag
DISPATCHED`. The attacker works in its own worktree, so recording
may go on while it runs; `lint` flags such entries `freeze-breach`
until the round's close line lands, which clears it.

**Shadow lane.** Each round also dispatches one read-only reviewer on
the same artifact, its brief saying SHADOW (documents only, no
execution). Its findings are recorded `--kind shadow` and never
sustain a round. They show what execution buys.

**The return.**

1. Check the paraphrase-back against the record first. A finding
   resting on a misreading is recorded `INVALIDATED --settled`, basis
   `misread: <which part>`.
2. Record each finding: `add --class F --tag PENDING --round A<n>
   --severity <s> --evidence <e> --kind design|record|shadow --body
   <claim> --basis <the attacker's evidence, quoted>`. The severity
   is the attacker's; contest it, never downgrade it. A finding
   returned `UNMEASURED:` that would be Important or Critical is
   measured by the desk (a leg) before it is recorded, and recorded
   with the evidence the measurement returned.
3. Resolve each: `VERIFIED` (accepted), or contested with `add --id
   F<n> --tag INVALIDATED --settled` and a basis of a DIFFERENT kind
   than the attacker's (a probe answers a trace, a trace answers a
   judgment). Settled findings travel to every later round and are
   not raised again without new evidence. A basis cites standing
   findings; a settled one is cited by its evidence, never its id.
4. Once both lanes have returned and every finding is resolved,
   close the round: `add --class A --id A<n> --tag BIT` if an
   attacker finding stands (shadow findings alone never make it BIT),
   else `ZERO-DELTA`; `VOID` if the round cannot count (wrong
   artifact, dead lane). Findings belong before this line: a live
   scopeless entry after it voids the closure.
5. `worktree-remove --path <worktree>` once its questions are asked.

**Stop rule.** `statiker_store.py round-gate --record <jsonl>`.
`ROUND_OWED`: an Important or Critical design finding backed by an
executed probe or a fully cited trace stands; repair it, re-lock,
attack the whole design again. `DESIGN_CLOSED`: no such finding;
record each unit `add --class F --tag VERIFIED --record-scope --body
"unit U<k> CONVERGED at A<n>"` (a unit with an ABSENCE entry needs
none), set `status --status in-progress --phase implement`, and fix
each `open_below_bar` finding (every round's) with its own red-first
test, recorded as a `--unit U<k>` decision (never scopeless, which
would reopen the design). `ROUNDS_SPENT`: the budget is gone
with such a finding open; stop and report. Run speed comes from
smaller units, never from fewer rounds.

## Implementation (forcing point 4)

No design decisions. Before dispatching a unit, `closure --tracker
<md> --unit U<k>` must return `UNIT_DISPATCHABLE`; its verdict lists
the amendments that travel. `waves` groups units sharing a write-set
path: members of a group run in sequence, groups may run in
parallel.

The unit brief carries: the role file's absolute path
(`references/roles/implementer.md`), the executor skill, the unit's
design quoted from the record, its red-first check, the travelling
amendments, the lock sha, and the two git-tool lines with absolute
paths:

- `unit-start --tracker <md> --unit U<k>`
- `unit-commit --tracker <md> --unit U<k> --start-sha <from the
  start verdict> -m <msg>`

On return, record the landing: `label --kind landed --unit U<k>
--sha <sha>` (or `--already-present`). A return that did not land
is an F-line `--record-scope` quoting the verdict line, plus a hold:
`add --class D --tag AUTO-ACCEPTED --unit U<k> --body "held:
<reason>"`. A hold is released by a new line under its own id: `add
--id D<n> --tag COMMITTED --unit U<k> --body "cleared: <reason>"`.

Triage a reported gap on arrival. Unit-local: record the decision
`D` `AUTO-ACCEPTED --unit U<k> --body "gap: <decision>"` and
re-dispatch the unit; siblings run on. A gap that kills a locked
premise: the premise's scopeless `INVALIDATED` line, which voids the
closure; stop the siblings resting on it, re-enter the design once.

## Verify (forcing point 5)

When every unit has landed or is held, and `sweep` and `closure` come
back clean: dispatch one verifier on an isolated copy at a recorded
sha (`worktree-add --sha <sha> --path <outside every repo>`). Record
`add --class F --tag VERIFIED --record-scope --body "verify leg reads
at <sha>"` and `status --phase verify`.

The brief carries: the role file's absolute path
(`references/roles/verifier.md`), the tracker, the copy's path and
sha, the repaired findings, the ABSENCE units, `closure`'s
`post_closure` entries, the by-product paths the repo's checks write
(to the file `seal-path --tracker <md> --round verify` prints, before
dispatch), and the read-only tail (`references/dispatch-forms.md`).
Never the desk's reasoning.

On return, in the same turn: check the verifier's resolution pair (a
path inside the copy, the original outside it; otherwise the leg
graded the wrong tree and re-runs), `verify-gate --tracker <md> --sha
<the recorded sha>`, then the V-line: `add --class V --tag PASSED`
(every R-line met, or its non-exercise carried as a named
`AUTO-ACCEPTED`) or `--tag "ISSUES FOUND"`. Remove only the by-product
paths the paths file lists as absent before, then the copy
(`worktree-remove`).

Classify each issue before any repair; the class sets the route:
WORK (re-dispatch the unit), DESIGN (the premise's scopeless
`INVALIDATED`, closure voids, re-design and re-attack), REQUIREMENT
(an `R` amendment, then a fresh read), INSTRUMENT (the check was
wrong; invalidate the V-line's evidence). The next verify leg
re-runs what the repairs touched; a DESIGN repair re-runs it all.

## Modes and budget

Unattended is the default: the recorded recommendation advances the
run, and the close is the operator's one touchpoint. `init --mode
attended` makes the desk present the record and recommendation at
[READY] with one prompt: "(y) advances per the recommendation".
Design decisions are never posed as choices. An operator appearing
mid-run takes over on one recorded line; the run never silently
returns to unattended.

The budget at `init` (`cycles / rounds / verify`) is a declared
bound. A bound reached is a stop-and-report: what was reached, the
cause, and what remains. A run that ends without PASSED (a bound
reached, `ROUNDS_SPENT`, a halted lock, the operator's call) writes
`status --status FAILED` before its close. A turn ends only on a
stopped run: a dispatch awaiting return with no other desk work
owed, a hold the desk cannot clear, an operator decision, or the
close.

## Close

At the verdict that ends the run (PASSED, FAILED, or the operator's
call): `status --status COMPLETE` over a PASSED verdict; otherwise
`status --status FAILED`, written before the pin, because the lock
gate holds on open `PENDING` entries under any other status and those
entries belong in the close report, unrepaired. Render, then pin:
`lock-commit --tracker <md> --lock-set <jsonl> -m <msg>`. Deliver
the close report:

- the verdict and its evidence;
- every R amendment (what shipped against the letter asked);
- every `AUTO-ACCEPTED` entry and every held unit;
- every entry still `PENDING`;
- per attack round, the design findings each lane found (attack,
  shadow) and which stood;
- out-of-scope findings with their exits, instruments built and used
  more than once, world facts a successor would otherwise re-derive;
- what was NOT verified; deviations; candidate lessons.

Enumerate by id with a prose summary, never by copying entry lines.

A defect in this skill or its tools met during the run is a mint
source: record it in the close with the run's finding id, for the
skill's source repo (github.com/Gunther-Schulz/statiker).
