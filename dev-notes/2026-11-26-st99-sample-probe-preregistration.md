# st-99 step 2 — sample probe, pre-registered (2026-11-26)

Desk: opus build desk, session 0f21da35, operator GO first-hand in
that session. Written BEFORE any probe code or role-file text exists.
The rule this serves: CLAUDE.md, "Aggregate-justified programs pilot
before their first full lap". The projection below is re-signed on
the sample's measured error, or the rebuild stops for the operator.

## What the probe builds

1. **One record form, tool-written.** A new script
   `plugin/skills/statiker/scripts/statiker_store.py`. The record is an
   append-only JSONL file. Verbs validate every entry AT THE WRITE. A
   `render` verb writes the markdown tracker a human reads. The form
   moved is the tag-first ENTRY (F/D/R/A/V lines, SKILL.md "The
   record", lines 599-731 at 2ce8f63). Render emits today's grammar,
   so `statiker_record.py lint/sweep/closure` keep working over the
   rendered tracker while the rest of the rebuild is built. The old
   scripts are not touched.
2. **One role file.** `plugin/skills/statiker/references/roles/attacker.md`,
   the attacker's own instructions, written from the value core plus
   the decided changes (paraphrase-back, severity, executed probe,
   delta scope, settled findings). The lane reads it itself; the brief
   passes its path.

## Baseline (measured 2026-11-26, `sed -n <range>p SKILL.md | wc -c`)

- Entry grammar the verb replaces (599-741): 8,329 bytes.
- Attack section (1085-1525): 25,099 bytes. Of it, the attacker-facing
  verbatim block (1181-1208) is the part the attacker reads today.
- Whole page: 118,715 bytes. Lint codes: 32 (`RULE_MINT_VERSION`).

## Predictions (each graded after, pass/fail stated)

- **P1, page text for writing entries:** the new page needs at most
  800 bytes to tell the desk how to write an entry (the verb name and
  where its help lives; the verdict carries the next action). That is
  under 10% of the 8,329 it replaces.
- **P2, lint classes made unreachable:** for entries written by the
  verb, these six lint codes cannot occur: `entry-form`,
  `entry-near-miss`, `tag-enum`, `tag-literal-in-body`,
  `basis-missing`, `scope-near-miss`. Check: one red-first fixture per
  code. Each feeds the malformed input to the verb, which must refuse
  it or store it so that the rendered tracker lints clean. In
  addition, a rendered tracker built through the verbs from a
  realistic sequence lints LINT_CLEAN under today's `lint`.
- **P3, role file size:** `attacker.md` is at most 5,000 bytes
  (predicted ~4,000) and covers every obligation listed in
  "Attacker obligations" below.
- **P4, the bridge holds:** `closure` over the rendered tracker gives
  the same verdict as over the same entries written by hand in
  today's grammar. One pair: an open design (CLOSURE_LIVE or its
  sibling) and a closed one.

## Attacker obligations the role file must carry (coverage list)

Drawn from SKILL.md "The attack" at 2ce8f63 plus the decided changes:
(a) read-only, work only inside the given worktree, leave no file
outside it; (b) paraphrase-back of intent and design first; (c) evidence
matched to the verdict's reach: an executed probe for anything runnable,
a full cited trace for design prose, an unmatched verdict marked
unmeasured; (d) probe input drawn from the source the mechanism faces;
(e) attack the fit to the requirement, the decomposition (faithful and
professionally complete), simplicity, and blast radius; (f) scope: the
declared units or the repair delta plus its interfaces, nothing else;
(g) settled findings are not re-raised without evidence of a different
kind; (h) per finding: class (design / record), severity on the fixed
rubric, evidence kind; (i) per unit in scope: findings or an explicit
zero; (j) a declined-to-judge list with reasons.

## Projection to re-sign after the probe

New page (desk only) at most 24,000 bytes (EGM's test limit), role
files outside it. The two samples give the ratios: P1 (grammar text
kept / replaced) and P3 (attacker text / attack section). If either
sample overruns its prediction by more than 25%, the 24,000 projection
is re-derived from the measured ratios before the rebuild continues,
and the operator sees the new figure.

## Results (graded 2026-11-26, after the build; predictions above unchanged)

Built: `scripts/statiker_store.py`, `tools/test_statiker_store.py`
(21 tests), `references/roles/attacker.md`. Old scripts untouched.
Full suite 771 passed (750 before plus the 21).

- **P1 PASS.** The page paragraph that replaces the entry grammar is
  555 bytes (`wc -c`), under the 800 predicted: 6.7% of the 8,329 it
  replaces. Text, for the new page:

  > **Writing the record.** Nobody edits the record or the tracker by
  > hand. Every entry goes through `scripts/statiker_store.py`
  > (`--help` lists the verbs): `init` at seed, `require` per derived
  > requirement, `cycle` per cycle, `add` per finding, decision,
  > amendment, attack round or verify verdict, `status` for Status and
  > Phase. A status change is a new `add` under the entry's `--id`.
  > Every verdict names the next action in `next`; REFUSED lists each
  > problem with its fix, and nothing was written. `render` writes the
  > tracker before any gate, lock or read.

- **P2 PASS.** Six pairs, one per code. Each hand-written line draws
  its code from today's `lint` (instrument live), and the same content
  through the verbs is refused (`tag-enum`, `basis-missing`,
  `scope-near-miss`) or renders to a LINT_CLEAN tracker (`entry-form`,
  `entry-near-miss`, `tag-literal-in-body`). A realistic two-cycle
  sequence and an intent built to break the head both lint clean.
  The protections were each disabled once (8 mutations: defang,
  intent indent, tag check, scope check, basis check, auto cycle
  heading, seq validation, bracketed tag in render): every mutation
  turned at least one test red, and the original was restored
  byte-identical (`diff -q`).
- **P3 PASS on size, coverage self-graded.** `attacker.md` is 3,560
  bytes (cap 5,000, predicted ~4,000). It carries obligations (a) to
  (j). The coverage grade is the author's own read; it rides into the
  one fresh-context review at the end (the refactor-period floor).
  Dropped on purpose under the rebuild rule (returns on recurrence):
  "a closure names what the guarded input meets on the NEW path".
- **P4 PASS.** `closure` gives the same verdict over the rendered and
  the hand-written tracker: CLOSURE_ABSENT for the open design,
  CLOSURE_LIVE for the closed one. Reach: the open-design pair cannot
  tell a swallowed head from a live one (both read ABSENT); the
  closed pair can, and went red under the auto-heading mutation.

**Projection.** No sample overran, so under the registered rule the
24,000-byte projection stands and the rebuild continues. Its reach,
stated: both samples measure text that LEAVES the desk's page (grammar
to a tool, attacker text to a role file). Neither measures how far the
desk's own conduct text shrinks (the attack section's freeze, seal,
convergence and narrowing machinery, implementation, verify), which is
most of the remaining bytes. The first full lap meets that question.

**Open, carried to the build.** `tools/test_contract.py` binds verdict
names to SKILL.md for the two old scripts only (lines 57-60), so the
new script's verdicts are checked by its own battery
(`TestVerdictContract`: route in the shared vocabulary, non-empty
`next`). At cut-over, the contract test is rewritten to that shape.
