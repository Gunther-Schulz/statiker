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
