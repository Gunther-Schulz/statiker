# statiker — repo guidance

Incidents, dates and earlier forms behind these rules:
`dev-notes/claude-md-history-2026-12-14.md`, same headings.

## The payload

- **Single home.** `plugin/skills/statiker/SKILL.md` is the only home of
  the operational text: no spec layer, no render chain. Edit it
  directly, after reading skill-craft's SKILL.md in its repo (the
  plugin is switched off since 2026-12-27).
- **PLAN.md is the design record.** Settled decisions are not re-opened
  without new evidence.
- **Skill text states current decisions plainly**, as if final: no
  hedges, no history. Those live in dev-notes and git.
- **The payload is enforcement structure and bindings.** New rule text
  enters at the second occurrence of its failure class and names the
  text it replaces, except for irreversible or outward harm (operator
  decision 2026-12-14). Its entry in `dev-notes/OBSERVATIONS.md` names
  the incidents and marks every tenet in PLAN.md's base-reference list
  pass, fail or not applicable, read from the list and never recalled.
- **What counts as new:** any new machine token, hold code, predicate or
  mandatory form, also when it arrives as a repair. Restoring the stated
  reach of an existing predicate does not.
- **What a new verdict or lint code takes with it:** registration in
  `scripts/statiker_emit.py`, the contract in `tools/test_contract.py`,
  and for a lint code one row in `tools/golden-corpus/`. A predicate
  that reads the run record gets a red-first fixture built only from
  forms the page quotes. A verdict that prescribes a repair gets a test
  that follows that repair to the clean state.
- **Self-containment.** statiker runs on a bare machine. A mechanism of
  the run and its record whose absence would fail SILENTLY belongs in
  the skill. Where things are filed afterwards is the environment's
  business.
- **No version migration.** Old run records are not converted. Form
  rules are scoped by the `SKILL:` version markers, so a rule never
  grades lines older than itself.

## Reviews and releases

- **Refactor period (operator decision 2026-11-06): the review schedule
  is loosened** until the operator ends it. Suspended: review before
  every pin move, per-change tenet records, the release gate's re-ask,
  rounds after repairs. Kept: red-first tests and the whole suite green
  per change, pre-registered comparisons, and ONE fresh-context review
  over the whole delta before a REAL run consumes the pin. Ask the
  operator about tightening again once st-100's live run is harvested.
- **Outside it: one fresh-context Opus review at a seam that is about to
  be consumed** (a run starting, or a release the operator asks for),
  over the delta since the last REVIEWED state, when that delta exceeds
  about 50 lines of SKILL.md or touches anything machine-read. The
  brief carries the diff, the skill text and the question. Every finding
  gets a recorded disposition. An oversized delta is split into parallel
  lanes, never into an extra review. An arc that closes without a
  consumer books the review onto the run that will need it.
- **Where reviewers press:** a verdict the page describes in more than
  one place, checked against every place that names it.
- **Batch.** Decided changes land before a review looks at them, and
  releases wait for a run that will use them. Maintenance arcs open only
  against such a run, or when the operator opens one.
- **A release during a live run restarts the desk session**: the skill
  text in its context is the old one. The pin moves only at a seam,
  never while an attacker or a unit is live.
- **A multi-lap program justified by a projected total** is piloted on a
  pre-registered sample first, and stops if the sample refutes it.

## Runs

- **Two sessions.** The meta session here grades, changes the skill and
  releases; the desk runs in the target repo and never reads this
  repo's ledger. The meta session drives the desk directly. The desk
  accepts relayed authority only after ONE line typed by the operator in
  the desk's own session, naming the meta session and the scope.
- **On each desk report** the meta session books what it taught, decides
  whether something enters the skill, decides whether to stop the run (a
  bite in a class an existing rule governs, or a late stage finding what
  the attack should have), and sends the next line. It wakes at reports
  and decisions, not at every lane event.
- **At run close** it reads every item parked on run evidence against
  the record and writes `TRIGGER-FIRED st-<n> — <basis>` into
  `dev-notes/OBSERVATIONS.md` for each trigger met; the items' blockers
  read that line.
- **A desk's tool or page defect** is verified against the source here
  before it is booked, under the run's own finding id.
- **A disposition handed to a desk is a brief**: check each step against
  the run record on disk before sending it.
- **Before routing a decision to the operator**, trace the contested
  claim to its origin and name it.
- **Ask the desk** what rule it followed or what a check went red on
  ("what" and "which", not "why"). If the question taints the desk,
  restart it from the tracker.
- **Between cycles** is the time to change the skill. A fix that can be
  tried once by hand on the live run before the next seam is tried
  first.

## Judging the skill

- **Two currencies: turns and lines of SKILL.md.** The value is the
  fresh-context round, the forcing point that makes it happen, and a
  record a successor can resume from. Everything else is on trial
  against its cost.
- **Find the cause of excess rounds before proposing a cap.** Rounds are
  an output. Never economized: one honest fresh-context round before
  code ships, run when nothing decided is still unbuilt and nothing
  irreversible has happened. Each further round states its reason.
- **Comparisons are pre-registered** in `dev-notes/`: the criterion
  before any arm runs, and every expected result, scope and absence
  claim executed first, with its output. Arms are graded here, never by
  the desk.
- **One pre-registered probe decides** during the trial, its variance
  noted, except to loosen a safety floor: the irreversible-unit hold,
  red-first instruments, pre-registration.

## Carriers

- `ITEMS.md` is plain markdown (the lifecycle tool was retired 2026-12-20). An answer that clears a blocker is recorded as a decision line in `LEDGER.md` quoting the blocker text, or the item stays blocked. Anything "deferred" names its item id in
  the same sentence.
- `BACKLOG.md` is deleted; its line citations resolve with
  `git cat-file -p a115998c | sed -n '<a>,<b>p'`. The items'
  `evidence: BACKLOG.md:` lines are never hand-edited.
- `dev-notes/clippy-lineage.md` is the evidence register of the
  predecessor; open it when weighing a new rule or a compression pass.
- The desk model here is Opus: this repo's vocabulary trips Fable's
  classifiers. Fable is for open design questions, Sonnet for work a
  brief covers.

## Carve-outs

- **Push to `origin` (public GitHub repo): standing authorization
  (operator decision 2026-11-06, verbatim: "yes default push").** The
  desk pushes to `origin/main` without asking, after reading
  `git log origin/main..main`; an unexpected commit halts it. This
  covers pushes only. Releases, pin
  moves and anything outside this repo keep their own gates.

## Verify

```bash
python3 -m pytest tools/ -q     # the WHOLE suite; test_contract.py is
                                # the reach detector over the batteries
awk '/^---$/{c++} c>=2' plugin/skills/statiker/SKILL.md | grep -vc '^$'
                                # body lines, a trial metric: no gate
python3 ~/dev/Gunther-Schulz/skill-craft/plugin/tools/register_lint.py \
  --band 52 30 plugin/skills/statiker/SKILL.md
                                # statiker's own prose band; re-derived
                                # only with a recorded decision
ls plugin/skills/                # payload inventory: statiker only
```
