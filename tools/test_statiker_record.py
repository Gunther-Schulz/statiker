#!/usr/bin/env python3
"""Red-first test suite for statiker_record.py — the record-grammar
machinery (tracker lint, [READY] sweep gate, closure predicate,
attack-artifact filter, defanged quote production) precipitated from
SKILL.md prose.

Each planted defect mirrors a record/instrument finding from draft
attacks 1-6 (provenance: dev-notes/OBSERVATIONS.md). The stats-reader
contract (enums, anchored vs unanchored greps) is anchored on the
clippy-stats source read 2026-08-07 (0.12.4).

Run: python3 tools/test_statiker_record.py
"""

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "plugin" / "skills" / "statiker" / "scripts" / "statiker_record.py"

VERDICT_PREFIX = "STATIKER-RECORD VERDICT: "

HEADER = """# Run: test
Status: in-progress
Phase: investigate-design
Skill: statiker 0.2.33

INTENT — do the thing.

## Cycle 1
"""

# P5: a header version at/after clause-unparsed's RULE_MINT_VERSION
# (0.2.43) — for fixtures that test the code's own detection/repair
# mechanics and must NOT be confounded by RETRO netting (a violation
# whose line predates its code's mint grades RETRO, never blocking).
HEADER_POST_CLAUSE_UNPARSED_MINT = HEADER.replace(
    "Skill: statiker 0.2.33", "Skill: statiker 0.2.43")


def tool(args, cwd=None, stdin_text=None):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], cwd=cwd,
        input=stdin_text, capture_output=True, text=True, timeout=60)


def tool_bytes(args, cwd=None, stdin_bytes=None):
    """The same invocation with NO text decoding — the only way to read
    what the process actually put on the wire (ES-9: verdict and quote
    output emit at the byte level; a text-mode reader re-spells the
    byte before the assertion can see it)."""
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], cwd=cwd,
        input=stdin_bytes, capture_output=True, timeout=60)


class RecordFixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        # the fixture dir is a git repo: the record tool halts on a
        # tracker outside the surrounding repo (attack-8 N1), and a
        # bare temp dir under the test-runner's repo cwd IS that shape
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.dir,
                       env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"},
                       capture_output=True, check=True)

    def tearDown(self):
        self._tmp.cleanup()

    def write_tracker(self, body, header=HEADER):
        p = self.dir / "t.md"
        p.write_text(header + body)
        return p

    def verdict(self, p):
        # a line ends at "\n" and nowhere else — the record's own rule
        # (split_lines in the script). Verdict lines carry the input's
        # characters verbatim (ensure_ascii=False), so str.splitlines()
        # severs the JSON at a U+2028, U+000C or U+0085 the tool
        # correctly kept: a reader defines a line as the tool does
        lines = [l for l in p.stdout.split("\n") if l.startswith(VERDICT_PREFIX)]
        self.assertEqual(
            len(lines), 1,
            f"expected one verdict line, stdout:\n{p.stdout}\nstderr:\n{p.stderr}")
        return json.loads(lines[0][len(VERDICT_PREFIX):])

    def lint(self, body, header=HEADER):
        return self.verdict(tool(
            ["lint", "--tracker", str(self.write_tracker(body, header))],
            cwd=self.dir))

    def sweep(self, body, header=HEADER):
        return self.verdict(tool(
            ["sweep", "--tracker", str(self.write_tracker(body, header))],
            cwd=self.dir))

    def closure(self, body, unit=None, header=HEADER):
        args = ["closure", "--tracker", str(self.write_tracker(body, header))]
        if unit:
            args += ["--unit", unit]
        return self.verdict(tool(args, cwd=self.dir))

    def waves(self, body, header=HEADER):
        return self.verdict(tool(
            ["waves", "--tracker", str(self.write_tracker(body, header))],
            cwd=self.dir))

    def trend(self, body, header=HEADER):
        return self.verdict(tool(
            ["trend", "--tracker", str(self.write_tracker(body, header))],
            cwd=self.dir))

    def sustain(self, body, header=HEADER):
        return self.verdict(tool(
            ["sustain", "--tracker", str(self.write_tracker(body, header))],
            cwd=self.dir))

    def tripwire(self, body, threshold=None, header=HEADER):
        args = ["tripwire", "--tracker", str(self.write_tracker(body, header))]
        if threshold is not None:
            args += ["--threshold", str(threshold)]
        return self.verdict(tool(args, cwd=self.dir))

    def violation_codes(self, v):
        return {viol["code"] for viol in v.get("violations", [])}

    def lineno_of(self, body, needle, header=HEADER):
        """The 1-based file line carrying `needle` — the number the
        tool reports in a violation and the number a `corrects line
        <n>` repair token must name."""
        lines = (header + body).split("\n")
        return next(i for i, l in enumerate(lines, 1) if needle in l)


# ---------------------------------------------------------------------- lint

class TestLint(RecordFixture):
    def test_clean_tracker(self):
        v = self.lint(
            "- F1 [VERIFIED] a fact — basis: cmd output\n"
            "- D1 [COMMITTED] a decision — basis: F1\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN")

    def test_status_missing_or_out_of_enum(self):
        v = self.lint("- F1 [VERIFIED] x — basis: y\n",
                      header="# Run: t\nStatus: ready\nPhase: implement\n\n")
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS")
        self.assertIn("status-enum", self.violation_codes(v))

    def test_ready_must_keep_brackets(self):
        # the stats reader admits only the bracketed form
        v = self.lint("- F1 [VERIFIED] x — basis: y\n",
                      header="# Run: t\nStatus: READY\nPhase: implement\n\n")
        self.assertIn("status-enum", self.violation_codes(v))

    def test_status_outside_admission_window(self):
        filler = "filler line\n" * 25
        v = self.lint("- F1 [VERIFIED] x — basis: y\n",
                      header="# Run: t\n" + filler +
                      "Status: in-progress\nPhase: verify\n\n")
        self.assertIn("admission-window", self.violation_codes(v))

    def test_phase_missing(self):
        v = self.lint("", header="# Run: t\nStatus: in-progress\n\n")
        self.assertIn("phase-enum", self.violation_codes(v))

    def test_invalid_tag_for_class(self):
        # [COMMITTED] is a D-tag; on an F-line it is out of enum
        v = self.lint("- F1 [COMMITTED] x — basis: y\n")
        self.assertIn("tag-enum", self.violation_codes(v))

    def test_annotated_tag_rejected(self):
        # tags are BARE enum values; annotations break literal greps
        v = self.lint("- F1 [VERIFIED, adopted] x — basis: y\n")
        self.assertIn("tag-enum", self.violation_codes(v))

    def test_malformed_entry_line(self):
        v = self.lint("- F1 (VERIFIED) x — basis: y\n")
        self.assertIn("entry-form", self.violation_codes(v))

    def test_bracketed_literal_in_entry_body(self):
        v = self.lint("- F1 [VERIFIED] the [PENDING] tag rides here — basis: y\n")
        self.assertIn("tag-literal-in-body", self.violation_codes(v))

    def test_bracketed_literal_in_prose_defang_miss(self):
        # unanchored stats greps count [AUTO-ACCEPTED] anywhere
        v = self.lint("> Superseded — A3 quotes\n"
                      "> the report said [AUTO-ACCEPTED] verbatim\n")
        self.assertIn("tag-literal-in-body", self.violation_codes(v))

    def test_superseded_block_bare_gt_blank(self):
        # a blank line inside the block must be a BARE '>'
        v = self.lint("> Superseded — A3 quotes\n"
                      "> first para\n"
                      "\n"
                      "> second para\n")
        self.assertIn("superseded-block-form", self.violation_codes(v))

    def test_missing_basis(self):
        v = self.lint("- F1 [VERIFIED] a fact with no basis slot\n")
        self.assertIn("basis-missing", self.violation_codes(v))

    def test_unindented_landing_annotation(self):
        v = self.lint("unit U1 landed: abc1234\n")
        self.assertIn("landing-indent", self.violation_codes(v))

    def test_indented_landing_annotation_clean(self):
        v = self.lint("- D1 [COMMITTED] x — basis: y\n"
                      "\n"
                      "  unit U1 landed: abc1234\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN")


# --------------------------------------------------------------------- sweep

class TestSweep(RecordFixture):
    def test_clean_sweep(self):
        v = self.sweep("- F1 [VERIFIED] x — basis: y\n"
                       "- D1 [COMMITTED] d — basis: F1\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")

    def test_latest_pending_holds(self):
        v = self.sweep("- F1 [PENDING] awaiting leg — basis: dispatched\n")
        self.assertEqual(v["verdict"], "SWEEP_HOLDS")
        self.assertIn("pending-latest", self.violation_codes(v))

    def test_pending_resolved_by_later_line_clean(self):
        v = self.sweep("- F1 [PENDING] awaiting leg — basis: dispatched\n"
                       "- F1 [VERIFIED] leg returned clean — basis: report\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")

    def test_killerless_dead_disposition_holds(self):
        # a dead disposition without its named killer holds the record
        v = self.sweep("- F2 [INVALIDATED] clause 2 dead — basis: F9\n")
        self.assertIn("killerless-dead", self.violation_codes(v))

    def test_prose_dead_without_clause_context_not_flagged(self):
        # attack-9: `\bdead\b` fired on ordinary prose, so an
        # invalidation whose body merely MENTIONS dead code held the
        # record from [READY]. The rule is clause-scoped (SKILL.md,
        # Stop rule: "a dead clause without its named killer").
        v = self.sweep("- F2 [INVALIDATED] the dead-letter queue design "
                       "never shipped — basis: F9\n"
                       "- F3 [INVALIDATED] the helper is dead code — "
                       "basis: F9\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")

    def test_clause_scoped_dead_without_killer_still_holds(self):
        # the control the repair must not eat
        v = self.sweep("- F2 [INVALIDATED] clause a dead — basis: F2\n")
        self.assertEqual(v["verdict"], "SWEEP_HOLDS")
        self.assertIn("killerless-dead", self.violation_codes(v))

    def test_clause_scoped_dead_with_killer_stays_clean(self):
        v = self.sweep("- F2 [INVALIDATED] clause a dead (superseded by "
                       "D4) — basis: F2\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")

    def test_dead_with_killer_clean(self):
        v = self.sweep("- F2 [INVALIDATED] clause 2 dead (path removed) — basis: F9\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")

    def test_basis_citing_invalidated_entry_holds(self):
        v = self.sweep("- F1 [VERIFIED] ground — basis: probe\n"
                       "- F1 [INVALIDATED] premise died — basis: F3\n"
                       "- F3 [VERIFIED] the killer — basis: probe\n"
                       "- D1 [COMMITTED] rests on dead ground — basis: F1\n")
        self.assertIn("basis-cites-invalidated", self.violation_codes(v))

    def test_clause_aggregation_union_latest_per_clause(self):
        # dispositions aggregate: union, latest line per CLAUSE
        v = self.sweep(
            "- F5 [VERIFIED] two-clause entry — basis: probe\n"
            "- F5 [INVALIDATED] clause 1 dead (killed by X); clause 2 "
            "restated-at-F8 — basis: F6\n"
            "- F5 [INVALIDATED] clause 2 dead (restatement failed) — basis: F8\n"
            "- F8 [INVALIDATED] restatement died (check failed) — basis: check\n")
        agg = v["clause_dispositions"]["F5"]
        self.assertIn("dead", agg["1"])
        self.assertIn("dead", agg["2"])  # latest line for clause 2 wins


class TestSweepExemption(RecordFixture):
    """P6 + release-review round 2 (H4/M1, 2026-08-16): a declared
    SWEEP_EXEMPT nets FORM-DEBT holds out of the blocking set. The
    declaration carries its operator-authorization citation as a
    MANDATORY grammar slot (M1), and the live-work class
    (pending-latest) and defang class (tag-literal-in-body) are never
    netted (H4/H6) — exemptible holds are form debt only."""

    CITE = " — basis: operator line quoted in D95"

    def test_cited_exemption_nets_form_debt(self):
        body = ("- F1 [VERIFIED] claim without ground\n"
                "- F2 [VERIFIED] second claim without ground\n")
        ceiling = self.lineno_of(body, "- F2 [VERIFIED]")
        baseline = self.sweep(body)
        self.assertEqual(baseline["verdict"], "SWEEP_HOLDS")
        self.assertIn("basis-missing", self.violation_codes(baseline))
        v = self.sweep(
            body + f"SWEEP_EXEMPT: basis-missing lines<={ceiling}{self.CITE}\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)
        self.assertEqual({h["code"] for h in v["exempt_holds"]},
                         {"basis-missing"})
        self.assertEqual(len(v["exempt_holds"]), 2)

    def test_citation_less_declaration_nets_nothing(self):
        # M1: the basis tail is a grammar slot, not decoration — an
        # exemption is operator authority, so citing nothing nets
        # nothing (fail-safe: the hold stays blocking)
        body = "- F1 [VERIFIED] claim without ground\n"
        v = self.sweep(body + "SWEEP_EXEMPT: basis-missing lines<=99\n")
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        self.assertEqual(v["exempt_holds"], [])

    def test_live_work_class_is_never_exemptible(self):
        # H4: pending-latest guards [READY], the closing [ZERO-DELTA],
        # and the Verify dispatch — a CITED declaration is still inert
        body = "- F1 [PENDING] awaiting leg — basis: dispatched\n"
        v = self.sweep(
            body + f"SWEEP_EXEMPT: pending-latest lines<=99{self.CITE}\n")
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        self.assertIn("pending-latest", self.violation_codes(v))
        self.assertEqual(v["exempt_holds"], [])

    def test_defang_class_is_never_exemptible(self):
        # H6 (round 1): an undefanged tag literal holds every later
        # sweep for the run's life — a cited declaration is inert
        body = ("- F1 [VERIFIED] the guard prints [PENDING] on a miss "
                "— basis: executed\n")
        baseline = self.sweep(body)
        self.assertEqual(baseline["verdict"], "SWEEP_HOLDS")
        self.assertIn("tag-literal-in-body", self.violation_codes(baseline))
        exempted = self.sweep(
            body
            + f"SWEEP_EXEMPT: tag-literal-in-body lines<=999{self.CITE}\n")
        self.assertEqual(exempted["verdict"], "SWEEP_HOLDS", exempted)
        self.assertIn("tag-literal-in-body", self.violation_codes(exempted))
        self.assertEqual(
            [h for h in exempted["exempt_holds"]
             if h["code"] == "tag-literal-in-body"], [])

    def test_undeclared_code_leaves_verdict_unchanged(self):
        body = "- F1 [VERIFIED] claim without ground\n"
        baseline = self.sweep(body)
        v = self.sweep(
            body + f"SWEEP_EXEMPT: killerless-dead lines<=99{self.CITE}\n")
        self.assertEqual(baseline["verdict"], "SWEEP_HOLDS")
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        self.assertIn("basis-missing", self.violation_codes(v))
        self.assertEqual(v["exempt_holds"], [])

    def test_violation_above_ceiling_blocks_in_both_arrangements(self):
        # the ceiling is frozen at declaration: a violation on a line
        # the exemption does not cover blocks whether or not an
        # UNRELATED-in-reach exemption for the same code is present
        body = ("- F1 [VERIFIED] low line, will be exempt\n"
                "- F2 [VERIFIED] high line, stays blocking\n")
        low_line = self.lineno_of(body, "- F1 [VERIFIED]")
        high_line = self.lineno_of(body, "- F2 [VERIFIED]")
        baseline = self.sweep(body)
        exempted = self.sweep(
            body
            + f"SWEEP_EXEMPT: basis-missing lines<={low_line}{self.CITE}\n")
        self.assertEqual(baseline["verdict"], "SWEEP_HOLDS")
        self.assertIn("basis-missing", self.violation_codes(baseline))
        self.assertEqual(exempted["verdict"], "SWEEP_HOLDS", exempted)
        self.assertIn(high_line,
                      {v["line"] for v in exempted["violations"]})
        self.assertEqual({h["line"] for h in exempted["exempt_holds"]},
                         {low_line})

    def test_coverage_clamps_at_the_declaring_line(self):
        # M5 (release review round 3): `lines<=99999` must not become
        # a STANDING exemption — content appended after the
        # declaration blocks untouched, whatever the ceiling says
        body = "- F1 [VERIFIED] old claim without ground\n"
        decl = f"SWEEP_EXEMPT: basis-missing lines<=99999{self.CITE}\n"
        after = "- F2 [VERIFIED] new claim without ground\n"
        full = body + decl + after
        f2_line = self.lineno_of(full, "- F2 [VERIFIED]")
        v = self.sweep(full)
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        self.assertIn(f2_line, {x["line"] for x in v["violations"]})
        self.assertEqual({h["code"] for h in v["exempt_holds"]},
                         {"basis-missing"})
        self.assertEqual(len(v["exempt_holds"]), 1)

    def test_single_line_exemption_form(self):
        body = "- F1 [VERIFIED] claim without ground\n"
        f1_line = self.lineno_of(body, "- F1 [VERIFIED]")
        v = self.sweep(
            body
            + f"SWEEP_EXEMPT: basis-missing line {f1_line}{self.CITE}\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)
        self.assertEqual({h["line"] for h in v["exempt_holds"]}, {f1_line})

    def test_sweep_exempt_line_parses_no_entry(self):
        # the label line, like INTENT:/SKILL:, must never itself read
        # as an entry-shaped near-miss
        v = self.sweep(f"SWEEP_EXEMPT: basis-missing lines<=5{self.CITE}\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)
        self.assertEqual(v["exempt_holds"], [])
        self.assertNotIn("entry-near-miss", self.violation_codes(v))


# ------------------------------------------------- st-71 (owner-less route)


class TestSt71OwnerLessClearingRoute(RecordFixture):
    """st-71: an undefanged tag literal on a line that parses NO entry
    (header, INTENT, bare prose) had no clearing route at all — the
    token was refused as unreachable and the tool's own message
    prescribed writing the literal in place, which an append-only
    record forbids. Terminal deadlock; it killed the scoped run's arm
    2 with its design locked and sound (OBSERVATIONS 2026-09-14).

    The route is now the EXISTING `corrects line <n>` form, extended
    to reach the owner-less line, and it clears ONLY on an actual
    defang: a pointer that names the line without carrying the
    defanged literal changes nothing. Arms 2 and 6 are that guard —
    a pointer-only clear would be the silencing `UNEXEMPTIBLE_CODES`
    exists to forbid, wearing a repair's costume.

    Arms 3 and 4 keep the exact shapes of the probe that decided this
    item (tools/st71_clearing_route_probe.py, arms G and F), so the
    incident is pinned in the battery rather than in memory."""

    # HEADER is 8 lines, so a body's first line is line 9.
    PROSE = "the guard prints [PENDING] on a miss, as the desk noted\n"

    def test_owner_less_literal_clears_on_a_defanging_correction(self):
        # THE RED ARM. Asserts the TERMINAL VERDICT, not merely the
        # absence of corrects-nothing: the clause's fall-through has
        # to land in the branch that actually clears.
        v = self.sweep(
            self.PROSE
            + "- F1 [VERIFIED] record: corrects line 9, the literal "
              "there reads pending — basis: executed\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)
        self.assertNotIn("tag-literal-in-body", self.violation_codes(v))
        self.assertNotIn("corrects-nothing", self.violation_codes(v))

    def test_owner_less_pointer_only_does_not_clear(self):
        # MUST NOT MOVE — the (b)-in-disguise guard. A token naming the
        # line but carrying no defanged literal is a wave-through.
        v = self.sweep(
            self.PROSE
            + "- F1 [VERIFIED] record: corrects line 9 — basis: the "
              "verdict at line 9\n")
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        self.assertIn("tag-literal-in-body", self.violation_codes(v))
        self.assertIn("corrects-nothing", self.violation_codes(v))

    def test_owner_less_literal_with_no_token_holds(self):
        # MUST NOT MOVE — probe arm G, the incident's own shape.
        v = self.sweep(
            self.PROSE
            + "- F1 [VERIFIED] unrelated finding — basis: executed\n")
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        self.assertIn("tag-literal-in-body", self.violation_codes(v))

    def test_owned_line_literal_still_clears(self):
        # MUST NOT MOVE — probe arm F. The owned route is untouched by
        # this change; `owner is not None` never reaches the clause.
        v = self.sweep(
            "- F1 [VERIFIED] the guard prints [PENDING] on a miss "
            "— basis: executed\n"
            + "- F1 [VERIFIED] record: corrects line 9 — basis: the "
              "tag-literal-in-body verdict at line 9\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)

    def test_token_at_a_line_carrying_no_violation_still_corrects_nothing(
            self):
        # MUST NOT MOVE — the nonexistent/non-violating target path is
        # evaluated upstream of repair_class and is not in the change
        # set.
        v = self.sweep(
            "- F1 [VERIFIED] an ordinary finding — basis: executed\n"
            + "- F1 [VERIFIED] record: corrects line 9 — basis: "
              "executed\n")
        self.assertIn("corrects-nothing", self.violation_codes(v))

    def test_a_correction_carrying_its_own_literal_does_not_clear(self):
        # MUST NOT MOVE — a "repair" that re-offends is not a repair,
        # and its own violation fires independently.
        v = self.sweep(
            self.PROSE
            + "- F1 [VERIFIED] record: corrects line 9, pending, but "
              "[VERIFIED] is written raw here — basis: executed\n")
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        self.assertIn("tag-literal-in-body", self.violation_codes(v))


# --------------------------------------------------------- P5 (epoch sweep)

HEADER_PRE_ALL_FORM_MINTS = HEADER.replace(
    "Skill: statiker 0.2.33", "Skill: statiker 0.2.10")


class TestP5EpochScopedSweep(RecordFixture):
    """BACKLOG P5 (re-opened): a FORM-code hold whose line predates
    its own code's mint (RULE_MINT_VERSION, backfilled from this
    repo's git history) grades RETRO — surfaced, never blocking; the
    same code above the mint's marker still blocks. SUBSTANCE codes
    (everything outside FORM_CODES_MINT_GATED) grade every line
    whatever its age — the over-forgiveness control. A marker-less
    record (no `Skill:` header line at all) gets no forgiveness."""

    def _two_epoch_body(self):
        return (
            "- F3 [PENDING] an old-epoch pending finding — "
            "basis: dispatched\n"
            "- F1 [VERIFIED] an old-epoch fact with no basis slot\n"
            "SKILL: statiker 0.2.50\n"
            "- F2 [VERIFIED] a new-epoch fact with no basis slot\n")

    def test_form_hold_below_the_marker_grades_retro(self):
        body = self._two_epoch_body()
        f1_line = self.lineno_of(body, "F1 [VERIFIED]",
                                 header=HEADER_PRE_ALL_FORM_MINTS)
        v = self.sweep(body, header=HEADER_PRE_ALL_FORM_MINTS)
        self.assertTrue(any(r["code"] == "basis-missing"
                            and r["line"] == f1_line
                            for r in v["retro_holds"]), v)
        self.assertFalse(any(x["code"] == "basis-missing"
                             and x["line"] == f1_line
                             for x in v["violations"]))

    def test_form_hold_above_the_marker_still_blocks(self):
        body = self._two_epoch_body()
        f2_line = self.lineno_of(body, "F2 [VERIFIED]",
                                 header=HEADER_PRE_ALL_FORM_MINTS)
        v = self.sweep(body, header=HEADER_PRE_ALL_FORM_MINTS)
        self.assertTrue(any(x["code"] == "basis-missing"
                            and x["line"] == f2_line
                            for x in v["violations"]), v)
        self.assertFalse(any(r["line"] == f2_line for r in v["retro_holds"]))
        self.assertEqual(v["verdict"], "SWEEP_HOLDS")

    def test_substance_hold_below_the_marker_still_blocks(self):
        # the over-forgiveness case: pending-latest is NOT a form code
        v = self.sweep(self._two_epoch_body(),
                       header=HEADER_PRE_ALL_FORM_MINTS)
        self.assertIn("pending-latest", self.violation_codes(v))
        self.assertFalse(any(r["code"] == "pending-latest"
                             for r in v["retro_holds"]))

    def test_marker_less_record_gets_no_forgiveness(self):
        header = ("# Run: t\nStatus: in-progress\nPhase: implement\n\n"
                  "## Cycle 1\n")
        v = self.sweep("- F1 [VERIFIED] a fact with no basis slot\n",
                       header=header)
        self.assertIn("basis-missing", self.violation_codes(v))
        self.assertEqual(v["retro_holds"], [])

    def test_exact_mint_version_line_still_blocks(self):
        # not-less-than is the boundary: a line under the code's own
        # mint version (never older) is never retro
        v = self.sweep("- F1 [VERIFIED] claim without ground\n")
        self.assertIn("basis-missing", self.violation_codes(v))
        self.assertEqual(v["retro_holds"], [])


class TestP35BasisMissingRepairIsAFixpoint(RecordFixture):
    """P35 (BACKLOG.md:129, F91): pasting a basis-missing hold's own
    PRESCRIBED repair text must terminate the hold, not move it one
    line down forever. REPAIR_BOOKKEEPING's literal form is `- <id>
    [<tag>] record: corrects line {n}` — no basis clause of its own —
    so the correcting line it prescribes was itself basis-missing,
    and pasted again would move the hold again, indefinitely."""

    def test_repair_text_applied_once_clears_the_hold(self):
        body = "- F2 [VERIFIED] a finding with no basis clause\n"
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_HOLDS")
        hits = [x for x in v["violations"] if x["code"] == "basis-missing"]
        self.assertEqual(len(hits), 1, v)
        n = hits[0]["line"]
        template = hits[0]["repair"].split("`")[1]
        repaired_line = (template.replace("<id>", "F2")
                                 .replace("<tag>", "VERIFIED"))
        body2 = body + repaired_line + "\n"
        v2 = self.sweep(body2)
        holds = [x for x in v2.get("violations", [])
                if x["code"] == "basis-missing"]
        self.assertEqual(holds, [],
                         "the prescribed repair, applied once, still left "
                         f"a basis-missing hold: {v2}")


# ------------------------------------------------------------------- closure

CLOSED = (
    "- D1 [COMMITTED] the design — basis: probe\n"
    "- A1 [DISPATCHED] round 1 — basis: brief\n"
    "- A1 [ZERO-DELTA] clean return — basis: report\n"
)


class TestClosure(RecordFixture):
    def test_live_closure(self):
        v = self.closure(CLOSED)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE")

    def test_no_zero_delta_is_absent(self):
        # P27: a [BIT] round alone is ABSENT only while its
        # disposition set still amends the design — a D-line change
        # follows here, keeping the design genuinely open
        v = self.closure("- A1 [DISPATCHED] round 1 — basis: brief\n"
                         "- A1 [BIT] two findings — basis: report\n"
                         "- D1 [INVALIDATED] the design changes — "
                         "basis: F1\n")
        self.assertEqual(v["verdict"], "CLOSURE_ABSENT")

    def test_scopeless_post_closure_line_voids(self):
        v = self.closure(CLOSED +
                         "- F9 [INVALIDATED] the premise died — basis: probe\n")
        self.assertEqual(v["verdict"], "CLOSURE_VOID")
        self.assertIn("F9", v["scopeless"][0]["line"])

    def test_record_scoped_line_keeps_closure(self):
        v = self.closure(CLOSED +
                         "- F9 [VERIFIED] record: collision on t.md — basis: verdict\n")
        self.assertEqual(v["verdict"], "CLOSURE_LIVE")

    def test_unit_scoped_line_reopens_only_that_unit(self):
        # E-B: UNIT_DISPATCHABLE now requires U1 to be a KNOWN unit —
        # a harmless dead line establishes it, [INVALIDATED] so it
        # never counts as an amendment of its own
        body = (CLOSED +
                "- R2 [AMENDED] unit U2 new letter — basis: gap report\n"
                "- D0 [INVALIDATED] unit U1 established (never "
                "dispatched) — basis: design\n")
        v2 = self.closure(body, unit="U2")
        self.assertEqual(v2["verdict"], "UNIT_DISPATCHABLE")
        self.assertTrue(any("R2" in a["line"] for a in v2["amendments"]))
        v1 = self.closure(body, unit="U1")
        self.assertEqual(v1["verdict"], "UNIT_DISPATCHABLE")
        self.assertEqual(v1["amendments"], [])

    def test_invalidated_amendment_travels_as_nothing(self):
        # live lines only: an id whose latest line is [INVALIDATED]
        body = (CLOSED +
                "- R2 [AMENDED] unit U2 new letter — basis: gap report\n"
                "- R2 [INVALIDATED] unit U2 superseded (check failed) — basis: F9\n")
        v = self.closure(body, unit="U2")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")
        self.assertEqual(v["amendments"], [])

    def test_held_unit_not_dispatchable(self):
        body = (CLOSED +
                "- F9 [VERIFIED] record: collision UNIT_COLLISION on x.txt — basis: verdict\n"
                "- D9 [AUTO-ACCEPTED] unit U2 held: x.txt — basis: F9\n")
        v = self.closure(body, unit="U2")
        self.assertEqual(v["verdict"], "UNIT_HELD")

    def test_resolved_hold_dispatchable_again(self):
        body = (CLOSED +
                "- F9 [VERIFIED] record: collision on x.txt — basis: verdict\n"
                "- D9 [AUTO-ACCEPTED] unit U2 held: x.txt — basis: F9\n"
                "- D9 [COMMITTED] unit U2 operator cleared x.txt — basis: reply\n")
        v = self.closure(body, unit="U2")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")

    def test_declared_write_set_rides_unit_dispatchable(self):
        # P2: the record's own declared write-set is the single source
        # the git tool's gate consult reads — the SAME read `waves`
        # computes over its own write_sets, reused not reimplemented.
        body = (CLOSED +
                "- F2 [VERIFIED] unit U2 write-set: a.txt — basis: design\n"
                "- F3 [VERIFIED] unit U2 write-set: b.txt — basis: design\n")
        v = self.closure(body, unit="U2")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")
        self.assertEqual(sorted(v["declared_write_set"]), ["a.txt", "b.txt"])

    def test_declared_write_set_empty_when_undeclared(self):
        # a KNOWN unit (scoped via the hold line) with no live
        # write-set F-line at all — the empty declaration itself is
        # what statiker_git.py's gate consult reads as "undeclared
        # unit cannot start"
        v = self.closure(CLOSED, unit="U1")
        self.assertEqual(v["verdict"], "UNIT_UNKNOWN")
        self.assertEqual(v["declared_write_set"], [])

    def test_declared_write_set_rides_unit_held(self):
        body = (CLOSED +
                "- F9 [VERIFIED] record: collision UNIT_COLLISION on x.txt — basis: verdict\n"
                "- F2 [VERIFIED] unit U2 write-set: x.txt — basis: design\n"
                "- D9 [AUTO-ACCEPTED] unit U2 held: x.txt — basis: F9\n")
        v = self.closure(body, unit="U2")
        self.assertEqual(v["verdict"], "UNIT_HELD")
        self.assertEqual(v["declared_write_set"], ["x.txt"])


class TestP25LeavingsGate(RecordFixture):
    """BACKLOG P25 (run-2 F77): an out-of-scope-graded finding blocks
    closure until dispositioned — a decision-graded export ref or a
    one-line recorded drop, either clears it; undispositioned it
    holds (CLOSURE_LEAVINGS_HOLD), never voids (the scopeless-VOID
    rule's exemption for the grade)."""

    def test_undispositioned_out_of_scope_finding_holds_closure(self):
        body = (CLOSED +
                "- F9 [VERIFIED] out-of-scope: spread CLV has never "
                "computed — basis: probe\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LEAVINGS_HOLD", v)
        self.assertEqual(len(v["undispositioned"]), 1)
        self.assertEqual(v["undispositioned"][0]["id"], "F9")

    def test_export_ref_clears_the_hold(self):
        body = (CLOSED +
                "- F9 [VERIFIED] out-of-scope: spread CLV has never "
                "computed — basis: probe\n"
                "- F9 [VERIFIED] out-of-scope: spread CLV has never "
                "computed — exported: target-repo BACKLOG.md#spread-clv "
                "— basis: probe\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_recorded_drop_clears_the_hold(self):
        body = (CLOSED +
                "- F9 [VERIFIED] out-of-scope: spread CLV has never "
                "computed — basis: probe\n"
                "- F9 [VERIFIED] record: out-of-scope F9 — dropped: not "
                "actionable this cycle — basis: operator\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_out_of_scope_line_post_closure_does_not_void(self):
        # exempt from the ordinary scopeless-VOID rule
        body = (CLOSED +
                "- F9 [VERIFIED] out-of-scope: found in passing — "
                "exported: target-repo BACKLOG.md#x — basis: probe\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_unit_query_also_holds_on_undispositioned_leavings(self):
        body = (CLOSED +
                "- F9 [VERIFIED] out-of-scope: found in passing — "
                "basis: probe\n"
                "- F2 [VERIFIED] unit U1 write-set: a.txt — basis: design\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_LEAVINGS_HOLD", v)

    def test_no_out_of_scope_grade_is_unaffected(self):
        v = self.closure(CLOSED)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_natural_scopeless_disposition_spelling_voids_the_closure(self):
        # R2 (checkpoint review): the trap SKILL.md's Close/leavings
        # passage now warns about — a disposition line that drops the
        # out-of-scope: opener (the natural phrasing) reads scopeless
        # and voids the WHOLE closure, never just re-holding the
        # leavings gate. Presence-of-warning + behavior pin: no code
        # change, this is existing (already correct) behavior.
        body = (CLOSED +
                "- F9 [VERIFIED] out-of-scope: spread CLV has never "
                "computed — basis: probe\n"
                "- F9 [VERIFIED] exported to target-repo "
                "BACKLOG.md#spread-clv — basis: probe\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_VOID", v)


class TestP27DesignConsequenceClosure(RecordFixture):
    """BACKLOG P27 (run-2 A6, F118): round sustain reads design
    CONSEQUENCE, not finding PRESENCE — a terminal [BIT] round whose
    disposition set amends no design entry (no D-class line follows
    it) grades the closure SATISFIED, same predicate as ZERO-DELTA
    from there; one design-amending disposition keeps it SHUT."""

    def test_bit_round_with_no_design_amending_disposition_satisfies(self):
        body = (
            "- D1 [COMMITTED] the design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] a family account corrected — basis: report\n"
            "- F2 [INVALIDATED] an exclusion rationale repaired — "
            "basis: report\n"
            "- A1 [BIT] two findings, none design-amending — "
            "basis: report\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_bit_round_with_design_amending_disposition_stays_shut(self):
        # the over-correction case
        body = (
            "- D1 [COMMITTED] the design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] a real design defect — basis: report\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- D1 [INVALIDATED] the design must change — basis: F1\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_ABSENT", v)
        self.assertEqual(v["design_amending"], ["D1"])

    def test_bit_round_still_in_flight_stays_absent(self):
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] a finding — basis: probe\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_ABSENT", v)

    def test_zero_delta_round_unaffected(self):
        v = self.closure(CLOSED)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_bit_round_dispatchable_for_unit_query_too(self):
        body = (
            "- D1 [COMMITTED] the design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] a family account corrected — basis: report\n"
            "- A1 [BIT] one finding, not design-amending — basis: report\n"
            "- F2 [VERIFIED] unit U1 write-set: a.txt — basis: design\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE", v)

    # ------------------------------------------------- R1 (checkpoint
    # review, P20xP27 deadlock): design_amending reads the D-line's
    # SCOPE, not mere presence.

    def test_bit_round_record_scoped_disposition_satisfies(self):
        # (a) a record:-opened D-line is bookkeeping — never bars
        # closure (red today: CLOSURE_ABSENT)
        body = (
            "- D1 [COMMITTED] the design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] record: a bookkeeping finding — "
            "basis: report\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- D2 [AUTO-ACCEPTED] record: disposition note — basis: F1\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_bit_round_scopeless_disposition_still_bars(self):
        # (b) the over-correction guard: a SCOPELESS D-line still
        # keeps closure shut (unaffected by the scope fix)
        body = (
            "- D1 [COMMITTED] the design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] record: a bookkeeping finding — "
            "basis: report\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- D2 [INVALIDATED] the design must change — basis: F1\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_ABSENT", v)
        self.assertEqual(v["design_amending"], ["D2"])

    def test_bit_round_unit_held_disposition_yields_unit_held_only(self):
        # (c) `unit U1 held:` yields UNIT_HELD for U1 only, siblings
        # dispatchable (red today: all barred — CLOSURE_ABSENT)
        body = (
            "- D1 [COMMITTED] the design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] record: a bookkeeping finding — "
            "basis: report\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- D2 [AUTO-ACCEPTED] unit U1 held: pending operator call "
            "— basis: F1\n"
            "- F2 [VERIFIED] unit U1 write-set: a.txt — basis: design\n"
            "- F3 [VERIFIED] unit U2 write-set: b.txt — basis: design\n")
        v_whole = self.closure(body)
        self.assertEqual(v_whole["verdict"], "CLOSURE_LIVE", v_whole)
        v_u1 = self.closure(body, unit="U1")
        self.assertEqual(v_u1["verdict"], "UNIT_HELD", v_u1)
        v_u2 = self.closure(body, unit="U2")
        self.assertEqual(v_u2["verdict"], "UNIT_DISPATCHABLE", v_u2)


class TestSt63SameIdSupersedeByRestatement(RecordFixture):
    """st-63 (F21/F22, lc-61; operator decision LEDGER.md 2026-09-14,
    commit 89fd565): a scopeless D-line appended by mistake after a
    terminal [BIT] A-line is correctable by a later SAME-ID restatement
    carrying a `record:`/`unit U<k>` scope — design_amending now reads
    latest-per-id, not per-line (red on the pre-fix tool: verified
    directly against arm 1's archived tracker, 44 entries,
    `.clippy/runs/2026-09-13-lc61-workflow-templates-home.md` in
    statiker-run-2026-09-13-lc61-arms/sonnet-ceiling, before this
    change — CLOSURE_ABSENT, design_amending ["D9","D10","D11","D12"];
    after — UNIT_DISPATCHABLE). The position scan is RETAINED across
    DISTINCT ids: a different id's restatement never resolves another
    id's entry, and only a new A-line resets that.

    Fixing this surfaced a SIBLING instance of the identical bug in the
    scopeless-post-closure CLOSURE_VOID gate a few lines below
    design_amending (same file, same function, same per-line-not-
    per-id shape) — without also resolving it there, design_amending's
    own fix could never actually clear closure (the archived tracker
    swapped CLOSURE_ABSENT for CLOSURE_VOID on the untouched sibling
    gate before that gate was fixed too). Both gates are covered here."""

    # ---------------------------------------------------- design_amending

    def test_same_id_restatement_resolves_scopeless_design_amending(self):
        body = (
            "- D1 [COMMITTED] the design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] a real design defect — basis: report\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- D2 [COMMITTED] the design must change — basis: F1\n"
            "- D2 [COMMITTED] record: restated (corrective scoping): "
            "the design must change — basis: F1\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_unrepaired_scopeless_design_amending_still_bars(self):
        # discriminating control: no restatement at all — unaffected
        body = (
            "- D1 [COMMITTED] the design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] a real design defect — basis: report\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- D2 [COMMITTED] the design must change — basis: F1\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_ABSENT", v)
        self.assertEqual(v["design_amending"], ["D2"])

    def test_cross_id_restatement_does_not_resolve_design_amending(self):
        # discriminating control: the position scan is retained across
        # DISTINCT ids — D3's restatement never resolves D2
        body = (
            "- D1 [COMMITTED] the design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] a real design defect — basis: report\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- D2 [COMMITTED] the design must change — basis: F1\n"
            "- D3 [COMMITTED] record: restated (cross-id, wrong id): "
            "the design must change — basis: F1\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_ABSENT", v)
        self.assertEqual(v["design_amending"], ["D2"])

    # ------------------------------------- sibling CLOSURE_VOID gate

    def test_same_id_restatement_resolves_closure_void_scopeless_line(self):
        body = (CLOSED +
                "- F9 [VERIFIED] a scopeless post-closure finding — "
                "basis: probe\n"
                "- F9 [VERIFIED] record: restated (corrective scoping): "
                "a scopeless post-closure finding — basis: probe\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_unrepaired_closure_void_scopeless_line_still_voids(self):
        # discriminating control: no restatement — same as the
        # pre-existing test_scopeless_post_closure_line_voids, restated
        # here with a live (non-INVALIDATED) tag for symmetry with the
        # repaired case above
        body = (CLOSED +
                "- F9 [VERIFIED] a scopeless post-closure finding — "
                "basis: probe\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_VOID", v)
        self.assertIn("F9", v["scopeless"][0]["line"])

    def test_cross_id_restatement_does_not_resolve_closure_void(self):
        # discriminating control: F10's restatement never resolves F9
        body = (CLOSED +
                "- F9 [VERIFIED] a scopeless post-closure finding — "
                "basis: probe\n"
                "- F10 [VERIFIED] record: restated (cross-id, wrong "
                "id): a scopeless post-closure finding — basis: probe\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_VOID", v)
        self.assertIn("F9", v["scopeless"][0]["line"])


# ------------- st-86: post-closure [INVALIDATED] voids, recovery named -----

class TestSt86PostClosureInvalidationVoidsAlways(RecordFixture):
    """st-86 (F104 incident shape): a post-closure [INVALIDATED] of an
    entry live at the closure voids whatever its scope and whatever
    follows it; the why names the recovery route (a NEW closing
    A-line). Void-always is what separates this branch from the
    scopeless branch, where a same-id scoped restatement resolves."""

    INVALIDATION = ("- D1 [INVALIDATED] unit U1 the design changes — "
                    "basis: probe\n")

    def test_unit_scoped_invalidation_voids_and_names_recovery(self):
        v = self.closure(CLOSED + self.INVALIDATION)
        self.assertEqual(v["verdict"], "CLOSURE_VOID", v)
        self.assertIn("NEW closing A-line", v["scopeless"][0]["why"])

    def test_same_id_live_restatement_does_not_restore_closure(self):
        # green-on-old pin: the branch has no `latest` guard today
        body = (CLOSED + self.INVALIDATION +
                "- D1 [COMMITTED] unit U1 restated design — "
                "basis: probe\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_VOID", v)
        self.assertIn("D1", v["scopeless"][0]["line"])

    def test_scopeless_line_resolved_by_same_id_restatement_stays_live(self):
        # control, existing behaviour (green-on-old): the scopeless
        # branch DOES resolve — the sibling the pin above separates from
        body = (CLOSED +
                "- F9 [VERIFIED] a scopeless post-closure finding — "
                "basis: probe\n"
                "- F9 [VERIFIED] record: restated (corrective scoping): "
                "a scopeless post-closure finding — basis: probe\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)


# ----------- st-66: closure emits the post-closure population -----------

class TestSt66PostClosureField(RecordFixture):
    """st-66: every closure verdict past the closing A-line carries
    `post_closure`, the unfiltered F/D/R lines appended after it, so
    verify's per-line statement is read from the tool, not from memory."""

    def test_record_scoped_post_closure_line_is_reported(self):
        # no current field reports a record-scoped line (it neither
        # voids nor is a unit amendment); RED on the old tool
        line = "- F9 [VERIFIED] record: collision on t.md — basis: verdict"
        body = CLOSED + line + "\n"
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)
        self.assertEqual(
            v["post_closure"],
            [{"line": "F9 [VERIFIED] record: collision on t.md",
              "lineno": self.lineno_of(body, "F9 [VERIFIED]")}])

    def test_no_post_closure_line_is_empty_list_verdict_unchanged(self):
        v = self.closure(CLOSED)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)
        self.assertEqual(v["post_closure"], [])

    def test_field_rides_the_void_verdict_too(self):
        v = self.closure(CLOSED +
                         "- F9 [INVALIDATED] the premise died — basis: probe\n")
        self.assertEqual(v["verdict"], "CLOSURE_VOID", v)
        self.assertEqual([e["line"].split()[0] for e in v["post_closure"]],
                         ["F9"])


# --------------------------------------------------------------------- waves

class TestWaves(RecordFixture):
    def test_three_units_two_disjoint_one_overlapping(self):
        # U1 and U3 share src/a.py (overlap, serialize); U2 is disjoint
        body = (
            "- F1 [VERIFIED] unit U1 write-set: src/a.py — basis: design\n"
            "- F2 [VERIFIED] unit U1 write-set: src/b.py — basis: design\n"
            "- F3 [VERIFIED] unit U2 write-set: src/c.py — basis: design\n"
            "- F4 [VERIFIED] unit U3 write-set: src/a.py — basis: design\n")
        v = self.waves(body)
        self.assertEqual(v["verdict"], "WAVES_COMPUTED")
        by_units = [w["units"] for w in v["waves"]]
        self.assertEqual(by_units, [["U1", "U3"], ["U2"]])
        overlap = next(w for w in v["waves"] if w["units"] == ["U1", "U3"])
        self.assertTrue(overlap["serialize"])
        parallel = next(w for w in v["waves"] if w["units"] == ["U2"])
        self.assertFalse(parallel["serialize"])
        self.assertEqual(v["unplannable"], [])

    def test_disjoint_wave_prints_the_caveat_not_a_scheduling_verdict(self):
        # P36 (BACKLOG.md:149, F98; widened R4/D39): "disjoint" is a
        # write-set answer, never a scheduling verdict — U2's pin
        # lived inside U20's created tree though the two were disjoint
        # write-sets. The printed line states the predicate and hands
        # ordering/execute-set collisions to the desk, reading the
        # D-lines; the old bare "parallel-eligible" label must not
        # appear at all.
        #
        # 0.2.84 T1: the assertions below pinned the caveat's rendered
        # PROSE as separate literal substrings — brittle to any
        # meaning-preserving reword. The caveat text is exported as
        # WAVES_DISJOINT_CAVEAT; this test imports it and asserts
        # presence, keeping only the must-not-appear check as a
        # literal (a prose change can never silently defeat that half).
        sys.path.insert(0, str(SCRIPT.parent))
        import statiker_record
        sys.path.remove(str(SCRIPT.parent))
        body = "- F1 [VERIFIED] unit U1 write-set: src/a.py — basis: d\n"
        p = tool(["waves", "--tracker", str(self.write_tracker(body))],
                cwd=self.dir)
        self.assertIn(statiker_record.WAVES_DISJOINT_CAVEAT, p.stdout)
        self.assertNotIn("parallel-eligible", p.stdout)

    def test_unit_missing_write_set_is_unplannable(self):
        body = (
            "- F1 [VERIFIED] unit U1 write-set: src/a.py — basis: design\n"
            "- D2 [AUTO-ACCEPTED] unit U2 gap: no write-set decided — basis: report\n")
        v = self.waves(body)
        self.assertEqual(v["verdict"], "WAVES_COMPUTED")
        self.assertEqual(v["unplannable"], ["U2"])
        self.assertEqual(v["waves"], [{"units": ["U1"], "serialize": False}])

    def test_invalidated_write_set_path_dropped_leaves_unit_unplannable(self):
        body = (
            "- F1 [VERIFIED] unit U1 write-set: src/a.py — basis: design\n"
            "- F2 [VERIFIED] unit U2 write-set: src/a.py — basis: design\n"
            "- F2 [INVALIDATED] unit U2 write-set: src/a.py dead (mis-scoped) "
            "— basis: F9\n")
        v = self.waves(body)
        self.assertEqual(v["verdict"], "WAVES_COMPUTED")
        # F2's LATEST line is INVALIDATED: U2 contributes no live path
        self.assertEqual(v["unplannable"], ["U2"])
        self.assertEqual(v["waves"], [{"units": ["U1"], "serialize": False}])

    def test_record_malformed_blocks(self):
        v = self.waves("* F1 [VERIFIED] bullet near-miss — basis: probe\n")
        self.assertEqual(v["verdict"], "WAVES_RECORD_MALFORMED")

    def test_path_spellings_normalize_into_one_group(self):
        # Silent-direction guard: `src/a.py` and `./src/a.py` are ONE
        # path — read as disjoint they would dispatch colliding units
        # in parallel.
        v = self.waves(
            "- F1 [VERIFIED] unit U1 write-set: src/a.py — basis: d\n"
            "- F2 [VERIFIED] unit U2 write-set: ./src/a.py — basis: d\n")
        self.assertEqual(v["waves"],
                         [{"units": ["U1", "U2"], "serialize": True}])
        # The as-named principle: the verdict reports the record's own
        # strings beside the normalized comparison keys.
        self.assertEqual(v["spellings"],
                         {"src/a.py": ["./src/a.py", "src/a.py"]})


# --------------------------------------------------------------------- trend

class TestTrend(RecordFixture):
    def test_worsening_series_with_concentration(self):
        # The design sentence (backlog trend entry): the newest round's
        # findings cite a D-id whose LATEST revision landed at the
        # PREVIOUS RE-LOCK — repairs answering round n-1 land after its
        # A-line and before round n dispatches.
        body = (
            "- D1 [COMMITTED] first design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] one finding — basis: probe\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- D2 [COMMITTED] repair for round 1's finding — basis: F1\n"
            "- A2 [DISPATCHED] round 2 — basis: brief\n"
            "- F2 [VERIFIED] finding one — basis: probe\n"
            "- F3 [VERIFIED] finding two — basis: probe\n"
            "- A2 [BIT] two findings — basis: report\n"
            "- D3 [COMMITTED] re-lock repair for round 2's findings — "
            "basis: F2\n"
            "- A3 [DISPATCHED] round 3 — basis: brief\n"
            "- F4 [VERIFIED] hits the re-lock repair again — basis: D3\n"
            "- F5 [VERIFIED] a second one at the same site — basis: D3\n"
            "- F6 [VERIFIED] and a third — basis: D3\n"
            "- A3 [BIT] three findings — basis: report\n")
        v = self.trend(body)
        self.assertEqual(v["verdict"], "TREND_COMPUTED")
        self.assertEqual(v["rounds"], 3)
        self.assertEqual(v["counts"], [1, 2, 3])
        self.assertEqual(v["trajectory"], "WORSENING")
        self.assertTrue(v["concentration"])
        self.assertTrue(any("D3" in h["repair_ids"] for h in
                            v["concentration_detail"]))

    def test_concentration_window_is_the_relock_not_the_prior_span(self):
        # Discriminating negative pinning the window: D2 is round 1's
        # repair — its latest revision sits inside round 2's SPAN but
        # not at round 2's re-lock, so round-3 findings citing D2 are
        # NOT concentration (the prior-span reading would flag them).
        body = (
            "- D1 [COMMITTED] first design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] one finding — basis: probe\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- D2 [COMMITTED] repair for round 1's finding — basis: F1\n"
            "- A2 [DISPATCHED] round 2 — basis: brief\n"
            "- F2 [VERIFIED] finding one — basis: probe\n"
            "- F3 [VERIFIED] finding two — basis: probe\n"
            "- A2 [BIT] two findings — basis: report\n"
            "- A3 [DISPATCHED] round 3 — basis: brief\n"
            "- F4 [VERIFIED] cites the old repair, not a re-lock one — "
            "basis: D2\n"
            "- F5 [VERIFIED] same — basis: D2\n"
            "- F6 [VERIFIED] same — basis: D2\n"
            "- A3 [BIT] three findings — basis: report\n")
        v = self.trend(body)
        self.assertEqual(v["trajectory"], "WORSENING")
        self.assertFalse(v["concentration"])

    def test_improving_series_no_concentration(self):
        body = (
            "- D1 [COMMITTED] first design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] finding a — basis: probe\n"
            "- F2 [VERIFIED] finding b — basis: probe\n"
            "- F3 [VERIFIED] finding c — basis: probe\n"
            "- A1 [BIT] three findings — basis: report\n"
            "- D2 [COMMITTED] repair for round 1's findings — basis: F1\n"
            "- A2 [DISPATCHED] round 2 — basis: brief\n"
            "- F4 [VERIFIED] finding d — basis: probe\n"
            "- F5 [VERIFIED] finding e — basis: probe\n"
            "- A2 [BIT] two findings — basis: report\n"
            "- D3 [COMMITTED] repair for round 2's findings — basis: F4\n"
            "- A3 [DISPATCHED] round 3 — basis: brief\n"
            "- F6 [VERIFIED] an unrelated finding, cites nothing from the "
            "round-2 repair — basis: probe\n"
            "- A3 [BIT] one finding — basis: report\n")
        v = self.trend(body)
        self.assertEqual(v["verdict"], "TREND_COMPUTED")
        self.assertEqual(v["rounds"], 3)
        self.assertEqual(v["counts"], [3, 2, 1])
        self.assertEqual(v["trajectory"], "IMPROVING")
        self.assertFalse(v["concentration"])

    def test_flat_series(self):
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] finding a — basis: probe\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- A2 [DISPATCHED] round 2 — basis: brief\n"
            "- F2 [VERIFIED] finding b — basis: probe\n"
            "- F3 [VERIFIED] finding c — basis: probe\n"
            "- A2 [BIT] two findings — basis: report\n"
            "- A3 [DISPATCHED] round 3 — basis: brief\n"
            "- F4 [VERIFIED] finding d — basis: probe\n"
            "- A3 [BIT] one finding — basis: report\n")
        v = self.trend(body)
        self.assertEqual(v["counts"], [1, 2, 1])
        self.assertEqual(v["trajectory"], "FLAT")

    def test_void_and_dispatched_rounds_excluded(self):
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- A1 [VOID] premise broke — basis: report\n"
            "- A2 [DISPATCHED] round 2 — basis: brief\n"
            "- F1 [VERIFIED] a finding — basis: probe\n"
            "- A2 [ZERO-DELTA] clean return — basis: report\n"
            "- A3 [DISPATCHED] round 3, still out — basis: brief\n")
        v = self.trend(body)
        self.assertEqual(v["rounds"], 1)
        self.assertEqual(v["counts"], [1])

    def test_no_resolved_rounds(self):
        v = self.trend("- A1 [DISPATCHED] round 1 — basis: brief\n")
        self.assertEqual(v["verdict"], "TREND_NO_ROUNDS")


class TestP26ConcentrationReadsEntryClass(RecordFixture):
    """BACKLOG P26: the concentration flag previously counted ANY
    citing F-line — findings and record-scoped verification/
    confirmation entries alike — so a positive executed-verification
    entry citing the repair it executed (run-2 F82) raised the same
    flag as a genuine finding landing on it. The signal now reads the
    citing entry's CLASS via the record grammar's own scope opener
    (classify_scope): a `record: `-scoped F-line is desk bookkeeping
    — a verification or confirmation — and never concentrates; a
    scopeless (or unit-scoped) F-line is an ordinary finding and
    still does."""

    def _worsening_body(self, citing_line):
        return (
            "- D1 [COMMITTED] first design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] one finding — basis: probe\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- D2 [COMMITTED] repair for round 1's finding — basis: F1\n"
            "- A2 [DISPATCHED] round 2 — basis: brief\n"
            "- F2 [VERIFIED] finding one — basis: probe\n"
            "- F3 [VERIFIED] finding two — basis: probe\n"
            "- A2 [BIT] two findings — basis: report\n"
            "- D3 [COMMITTED] re-lock repair for round 2's findings — "
            "basis: F2\n"
            "- A3 [DISPATCHED] round 3 — basis: brief\n"
            + citing_line +
            "- A3 [BIT] one entry — basis: report\n")

    def test_verification_entry_citing_the_repair_does_not_concentrate(self):
        # the F82 shape: a record-scoped executed-verification entry
        # citing the re-lock repair it executed — a POSITIVE result,
        # never a finding landing on the repaired ground
        body = self._worsening_body(
            "- F4 [VERIFIED] record: executed the repair from D3 and "
            "confirmed it holds — basis: D3\n")
        v = self.trend(body)
        self.assertEqual(v["verdict"], "TREND_COMPUTED")
        self.assertFalse(v["concentration"], v)
        self.assertEqual(v["concentration_detail"], [])

    def test_scopeless_finding_citing_the_repair_still_concentrates(self):
        # the over-correction control: an ordinary (scopeless) finding
        # citing the same repair must still raise the flag
        body = self._worsening_body(
            "- F4 [VERIFIED] hits the re-lock repair again — basis: D3\n")
        v = self.trend(body)
        self.assertTrue(v["concentration"], v)
        self.assertTrue(any("D3" in h["repair_ids"] for h in
                            v["concentration_detail"]))

    def test_mixed_round_concentrates_on_the_finding_alone(self):
        # a round carrying BOTH a verification and a genuine finding:
        # concentration fires (the finding), and the detail names only
        # the finding, never the verification entry
        body = self._worsening_body(
            "- F4 [VERIFIED] record: executed the repair from D3 and "
            "confirmed it holds — basis: D3\n"
            "- F5 [VERIFIED] a genuine finding on the same repair — "
            "basis: D3\n")
        v = self.trend(body)
        self.assertTrue(v["concentration"], v)
        cited = {h["finding"] for h in v["concentration_detail"]}
        self.assertEqual(cited, {"F5"})


class TestP20SustainGate(RecordFixture):
    """BACKLOG P20 (F143): round-open's mechanical never-sustain
    gate — a new attack round opens only if the latest [BIT] round's
    own findings hold at least one design-substance (non-`record:`)
    member; record/instrument-class findings are desk work and never
    buy a round."""

    def test_all_record_class_round_denies_sustain(self):
        # the F143 shape: A8's four record/instrument-class findings
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] record: a bookkeeping note — basis: probe\n"
            "- F2 [VERIFIED] record: another bookkeeping note — "
            "basis: probe\n"
            "- A1 [BIT] two record-class findings — basis: report\n")
        v = self.sustain(body)
        self.assertEqual(v["verdict"], "SUSTAIN_DENIED", v)
        self.assertEqual(v["round"], "A1")
        self.assertEqual(set(v["record_class"]), {"F1", "F2"})

    def test_mixed_round_sustains(self):
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] record: a bookkeeping note — basis: probe\n"
            "- F2 [VERIFIED] a genuine design finding — basis: probe\n"
            "- A1 [BIT] two findings — basis: report\n")
        v = self.sustain(body)
        self.assertEqual(v["verdict"], "SUSTAIN_OK", v)
        self.assertEqual(v["substance"], ["F2"])
        self.assertEqual(v["record_class"], ["F1"])

    def test_all_substance_round_sustains(self):
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] a genuine design finding — basis: probe\n"
            "- A1 [BIT] one finding — basis: report\n")
        v = self.sustain(body)
        self.assertEqual(v["verdict"], "SUSTAIN_OK", v)

    def test_zero_delta_round_not_applicable(self):
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- A1 [ZERO-DELTA] clean return — basis: report\n")
        v = self.sustain(body)
        self.assertEqual(v["verdict"], "SUSTAIN_NOT_APPLICABLE", v)

    def test_no_rounds_not_applicable(self):
        v = self.sustain("- D1 [COMMITTED] a decision — basis: probe\n")
        self.assertEqual(v["verdict"], "SUSTAIN_NOT_APPLICABLE", v)

    def test_still_dispatched_round_not_applicable(self):
        body = "- A1 [DISPATCHED] round 1 — basis: brief\n"
        v = self.sustain(body)
        self.assertEqual(v["verdict"], "SUSTAIN_NOT_APPLICABLE", v)
        self.assertEqual(v["live_round"], "A1", v)

    def test_malformed_record_blocks(self):
        v = self.sustain("- F1 (VERIFIED) x — basis: y\n")
        self.assertEqual(v["verdict"], "SUSTAIN_RECORD_MALFORMED", v)

    # ------------------------------------------------------ R6 (checkpoint
    # review): a live [DISPATCHED] round is never consulted — it
    # surfaces separately as the verdict's `live_round` field.

    def test_no_live_round_field_is_none(self):
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] a genuine design finding — basis: probe\n"
            "- A1 [BIT] one finding — basis: report\n")
        v = self.sustain(body)
        self.assertEqual(v["verdict"], "SUSTAIN_OK", v)
        self.assertIsNone(v["live_round"], v)

    def test_live_round_surfaces_while_grading_the_prior_resolved_round(self):
        # A1 resolved [BIT] (all record-class, would deny); A2 is a
        # live re-dispatch on top — sustain still grades A1 (the only
        # resolved round) but surfaces A2 as the live round separately
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] record: a bookkeeping note — basis: probe\n"
            "- A1 [BIT] one record-class finding — basis: report\n"
            "- A2 [DISPATCHED] round 2 — basis: brief\n")
        v = self.sustain(body)
        self.assertEqual(v["verdict"], "SUSTAIN_DENIED", v)
        self.assertEqual(v["round"], "A1", v)
        self.assertEqual(v["live_round"], "A2", v)


class TestSt85TrendExcludesRecordScoped(RecordFixture):
    """st-85: unit-convergence record lines (record: unit U<k>
    CONVERGED/UNCONVERGED/ABSENCE) are desk state, not findings —
    trend's counted series excludes them via classify_scope, aligned
    with the concentration flag's existing exclusion (P26). Reviewer
    probe basis: a control series 3,2,1 (IMPROVING) read as 3,4,3
    (FLAT) before this fix when convergence lines land unevenly
    (0,2,2 per round)."""

    def _control_body(self, round1_extra="", round2_extra="",
                      round3_extra=""):
        return (
            "- D1 [COMMITTED] first design — basis: probe\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] finding a — basis: probe\n"
            "- F2 [VERIFIED] finding b — basis: probe\n"
            "- F3 [VERIFIED] finding c — basis: probe\n"
            + round1_extra +
            "- A1 [BIT] three findings — basis: report\n"
            "- D2 [COMMITTED] repair for round 1's findings — basis: F1\n"
            "- A2 [DISPATCHED] round 2 — basis: brief\n"
            "- F4 [VERIFIED] finding d — basis: probe\n"
            "- F5 [VERIFIED] finding e — basis: probe\n"
            + round2_extra +
            "- A2 [BIT] two findings — basis: report\n"
            "- D3 [COMMITTED] repair for round 2's findings — basis: F4\n"
            "- A3 [DISPATCHED] round 3 — basis: brief\n"
            "- F6 [VERIFIED] an unrelated finding, cites nothing from the "
            "round-2 repair — basis: probe\n"
            + round3_extra +
            "- A3 [BIT] one finding — basis: report\n")

    def test_uneven_convergence_lines_excluded_from_counts(self):
        # 0,2,2 per round — the reviewers' measured false-FLAT shape:
        # raw counts [3,4,3] read FLAT; excluding record-scoped lines
        # restores the control's [3,2,1] IMPROVING.
        body = self._control_body(
            round2_extra=(
                "- F7 [VERIFIED] record: unit U1 CONVERGED at A2 — "
                "basis: verdict\n"
                "- F8 [VERIFIED] record: unit U2 CONVERGED at A2 — "
                "basis: verdict\n"),
            round3_extra=(
                "- F9 [VERIFIED] record: unit U3 CONVERGED at A3 — "
                "basis: verdict\n"
                "- F10 [VERIFIED] record: unit U4 CONVERGED at A3 — "
                "basis: verdict\n"))
        v = self.trend(body)
        self.assertEqual(v["verdict"], "TREND_COMPUTED", v)
        self.assertEqual(v["counts"], [3, 2, 1], v)
        self.assertEqual(v["record_counts"], [0, 2, 2], v)
        self.assertEqual(v["trajectory"], "IMPROVING", v)

    def test_one_per_round_variant_stable(self):
        body = self._control_body(
            round1_extra=(
                "- F7 [VERIFIED] record: unit U1 CONVERGED at A1 — "
                "basis: verdict\n"),
            round2_extra=(
                "- F8 [VERIFIED] record: unit U2 CONVERGED at A2 — "
                "basis: verdict\n"),
            round3_extra=(
                "- F9 [VERIFIED] record: unit U3 CONVERGED at A3 — "
                "basis: verdict\n"))
        v = self.trend(body)
        self.assertEqual(v["counts"], [3, 2, 1], v)
        self.assertEqual(v["record_counts"], [1, 1, 1], v)
        self.assertEqual(v["trajectory"], "IMPROVING", v)


class TestSt85SustainExcludesConvergenceForms(RecordFixture):
    """st-85: a recognized unit-convergence record is a state record,
    never listed by sustain as a record/instrument-class finding at
    all — P20's existing record_class bucket is for unrecognized
    `record: `-scoped bookkeeping only, which keeps its prior
    behavior."""

    def test_recognized_forms_excluded_unrecognized_still_listed(self):
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] a genuine design finding — basis: probe\n"
            "- F2 [VERIFIED] record: unit U1 CONVERGED at A1 — "
            "basis: verdict\n"
            "- F3 [VERIFIED] record: a bookkeeping note — basis: probe\n"
            "- A1 [BIT] three entries — basis: report\n")
        v = self.sustain(body)
        self.assertEqual(v["verdict"], "SUSTAIN_OK", v)
        self.assertEqual(v["substance"], ["F1"], v)
        self.assertEqual(v["record_class"], ["F3"], v)

    def test_all_recognized_forms_denies_with_empty_record_class(self):
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] record: unit U1 CONVERGED at A1 — "
            "basis: verdict\n"
            "- F2 [VERIFIED] record: unit U2 ABSENCE — no design-time "
            "input reaches U2 — basis: verdict\n"
            "- A1 [BIT] two entries — basis: report\n")
        v = self.sustain(body)
        self.assertEqual(v["verdict"], "SUSTAIN_DENIED", v)
        self.assertEqual(v["record_class"], [], v)


class TestSt85ZeroDeltaUnconvergedGuard(RecordFixture):
    """st-85: a [ZERO-DELTA] round can be scoped to a subset of
    units — closing on it must not silently close design for units
    the round never touched. Every unit a D-line names (unit-scoped,
    latest-line-per-id) needs a live CONVERGED or ABSENCE record at
    closure, else ZERO_DELTA_UNCONVERGED refuses, naming the units."""

    def _body(self, extra=""):
        return (
            "- D1 [COMMITTED] unit U1 add feature X — basis: design\n"
            "- D2 [COMMITTED] unit U2 add feature Y — basis: design\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            + extra +
            "- A1 [ZERO-DELTA] clean return — basis: report\n")

    def test_unconverged_unit_refuses(self):
        body = self._body(
            "- F1 [VERIFIED] record: unit U1 CONVERGED at A1 — "
            "basis: verdict\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "ZERO_DELTA_UNCONVERGED", v)
        self.assertEqual(v["unconverged"], ["U2"], v)

    def test_absence_record_satisfies(self):
        body = self._body(
            "- F1 [VERIFIED] record: unit U1 CONVERGED at A1 — "
            "basis: verdict\n"
            "- F2 [VERIFIED] record: unit U2 ABSENCE — no design-time "
            "input can legally reach U2 — basis: verdict\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_all_converged_accepts(self):
        body = self._body(
            "- F1 [VERIFIED] record: unit U1 CONVERGED at A1 — "
            "basis: verdict\n"
            "- F2 [VERIFIED] record: unit U2 CONVERGED at A1 — "
            "basis: verdict\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_reopened_unit_still_unconverged(self):
        body = self._body(
            "- F1 [VERIFIED] record: unit U1 CONVERGED at A1 — "
            "basis: verdict\n"
            "- F2 [VERIFIED] record: unit U2 CONVERGED at A1 — "
            "basis: verdict\n"
            "- F3 [VERIFIED] record: unit U2 UNCONVERGED at A1 — F9 — "
            "basis: retriage\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "ZERO_DELTA_UNCONVERGED", v)
        self.assertEqual(v["unconverged"], ["U2"], v)

    def test_scopeless_d_line_no_units_to_check(self):
        # CLOSED itself: a scopeless D-line names no unit at all — the
        # guard has nothing to check and closure proceeds unaffected
        v = self.closure(CLOSED)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)


class TestSt85RecordGrammar(unittest.TestCase):
    """st-85: recognize_record_form's three forms, a known-positive
    and a known-negative (near-miss spelling) each."""

    def setUp(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import statiker_record
        self.m = statiker_record

    def tearDown(self):
        sys.path.remove(str(SCRIPT.parent))

    def test_converged_positive(self):
        self.assertEqual(
            self.m.recognize_record_form("record: unit U3 CONVERGED at A5"),
            ("converged", "U3", "A5"))

    def test_converged_negative_near_miss(self):
        self.assertIsNone(
            self.m.recognize_record_form("record: unit U3 CONVERGED A5"))

    def test_unconverged_positive(self):
        self.assertEqual(
            self.m.recognize_record_form(
                "record: unit U3 UNCONVERGED at A5 — F7"),
            ("unconverged", "U3", ("A5", ["F7"])))

    def test_unconverged_negative_near_miss(self):
        self.assertIsNone(
            self.m.recognize_record_form(
                "record: unit U3 UNCONVERGED at A5"))

    def test_absence_positive(self):
        self.assertEqual(
            self.m.recognize_record_form(
                "record: unit U3 ABSENCE — no design-time input "
                "reaches it"),
            ("absence", "U3", "no design-time input reaches it"))

    def test_absence_negative_near_miss(self):
        self.assertIsNone(
            self.m.recognize_record_form("record: unit U3 ABSENCE"))

    def test_unrecognized_record_scoped_returns_none(self):
        self.assertIsNone(self.m.recognize_record_form(
            "record: an ordinary bookkeeping note"))
        self.assertEqual(
            self.m.classify_scope("record: an ordinary bookkeeping note"),
            ("record", None))


class TestP19ZeroLandedTripwire(RecordFixture):
    """BACKLOG P19 (P18 measurement): the zero-landed progress
    tripwire — one of the two progress-shaped stop signals the
    budget's hard cap demotes to. Fires when at least `--threshold`
    resolved attack rounds exist yet neither a landing annotation nor
    a V-line does anywhere in the record; either one silences it."""

    def _n_bit_rounds(self, n):
        body = ""
        for i in range(1, n + 1):
            body += (f"- A{i} [DISPATCHED] round {i} — basis: brief\n"
                     f"- F{i} [VERIFIED] a finding — basis: probe\n"
                     f"- A{i} [BIT] one finding — basis: report\n")
        return body

    def test_run_1_shape_fires(self):
        # the run-1 fixture: eight rounds, zero V-lines, zero landings
        v = self.tripwire(self._n_bit_rounds(8), threshold=5)
        self.assertEqual(v["verdict"], "TRIPWIRE_FIRES", v)
        self.assertEqual(v["rounds"], 8)
        self.assertFalse(v["landed"])
        self.assertEqual(v["v_lines"], 0)

    def test_landing_annotation_silences_it(self):
        body = self._n_bit_rounds(8) + "\n  unit U1 landed: abc1234\n"
        v = self.tripwire(body, threshold=5)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertTrue(v["landed"])

    def test_v_line_silences_it_without_a_landing(self):
        body = (self._n_bit_rounds(8) +
                "- V1 [ISSUES FOUND] a verify attempt — basis: checks\n")
        v = self.tripwire(body, threshold=5)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertFalse(v["landed"])
        self.assertEqual(v["v_lines"], 1)

    def test_below_threshold_is_silent_regardless(self):
        v = self.tripwire(self._n_bit_rounds(2), threshold=5)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["rounds"], 2)

    def test_threshold_is_named_by_the_caller_not_hardcoded(self):
        # the same 8-round, zero-landed record reads differently under
        # two different named thresholds
        body = self._n_bit_rounds(8)
        low = self.tripwire(body, threshold=3)
        high = self.tripwire(body, threshold=20)
        self.assertEqual(low["verdict"], "TRIPWIRE_FIRES", low)
        self.assertEqual(high["verdict"], "TRIPWIRE_SILENT", high)

    def test_malformed_record_blocks(self):
        v = self.tripwire("- F1 (VERIFIED) x — basis: y\n", threshold=1)
        self.assertEqual(v["verdict"], "TRIPWIRE_RECORD_MALFORMED", v)


HEADER_WITH_TRIPWIRE_BUDGET = """# Run: test
Status: in-progress
Phase: investigate-design
Skill: statiker 0.2.33
Budget: cycles 7 / rounds 4 / verify 3 / tripwire 5

INTENT — do the thing.

## Cycle 1
"""

HEADER_WITH_BUDGET_NO_TRIPWIRE = """# Run: test
Status: in-progress
Phase: investigate-design
Skill: statiker 0.2.33
Budget: cycles 7 / rounds 4 / verify 3

INTENT — do the thing.

## Cycle 1
"""


class TestR3TripwireArmingFromBudget(RecordFixture):
    """Checkpoint review R3: --threshold is now OPTIONAL — omitted, the
    tool reads the header Budget line's `/ tripwire <n>` field;
    --threshold still overrides; neither present is UNARMED, never a
    guessed default. The verdict's `reason` field distinguishes
    unarmed/silent/fires."""

    def _n_bit_rounds(self, n):
        body = ""
        for i in range(1, n + 1):
            body += (f"- A{i} [DISPATCHED] round {i} — basis: brief\n"
                     f"- F{i} [VERIFIED] a finding — basis: probe\n"
                     f"- A{i} [BIT] one finding — basis: report\n")
        return body

    def test_armed_from_budget_line_and_quiet(self):
        # rounds < the header's threshold (5): silent, reason "silent"
        v = self.tripwire(self._n_bit_rounds(2),
                          header=HEADER_WITH_TRIPWIRE_BUDGET)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "silent", v)
        self.assertEqual(v["threshold"], 5, v)

    def test_armed_from_budget_line_and_fires(self):
        v = self.tripwire(self._n_bit_rounds(8),
                          header=HEADER_WITH_TRIPWIRE_BUDGET)
        self.assertEqual(v["verdict"], "TRIPWIRE_FIRES", v)
        self.assertEqual(v["reason"], "fires", v)
        self.assertEqual(v["threshold"], 5, v)

    def test_unarmed_with_no_threshold_and_no_budget_field(self):
        # neither --threshold nor a Budget line at all: unarmed
        v = self.tripwire(self._n_bit_rounds(8))
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "unarmed", v)
        self.assertIsNone(v["threshold"])

    def test_unarmed_with_budget_line_lacking_the_tripwire_field(self):
        v = self.tripwire(self._n_bit_rounds(8),
                          header=HEADER_WITH_BUDGET_NO_TRIPWIRE)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "unarmed", v)

    def test_explicit_threshold_overrides_the_budget_line(self):
        # the header names 5; an explicit --threshold of 2 still fires
        # on the same 8-round record
        v = self.tripwire(self._n_bit_rounds(8), threshold=2,
                          header=HEADER_WITH_TRIPWIRE_BUDGET)
        self.assertEqual(v["verdict"], "TRIPWIRE_FIRES", v)
        self.assertEqual(v["threshold"], 2, v)

    def test_fires_reason_on_the_ordinary_explicit_path(self):
        v = self.tripwire(self._n_bit_rounds(8), threshold=5)
        self.assertEqual(v["verdict"], "TRIPWIRE_FIRES", v)
        self.assertEqual(v["reason"], "fires", v)


# ---------------- st-14 (5): tripwire rejects a --threshold below 1

class TestSt14TripwireThresholdRejectsBelowOne(RecordFixture):
    """st-14 item (5) (ITEMS.md, amended-done-criterion 2026-09-11;
    P31 remainder): cmd_tripwire's --threshold parser (`type=int`)
    accepted any integer, only `threshold is None` ever tested — never
    the value's sanity. A threshold below 1 is meaningless (every
    round count either trivially satisfies `rounds < threshold` or
    arms on zero completed rounds). FIX: reject --threshold < 1 with
    USAGE_ERROR. Red arm: --threshold 0 (and negative) is accepted
    today (a normal TRIPWIRE_SILENT/FIRES verdict, never USAGE_ERROR);
    a positive threshold is the unaffected control."""

    def test_threshold_zero_is_rejected(self):
        v = self.tripwire("", threshold=0)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_negative_threshold_is_rejected(self):
        v = self.tripwire("", threshold=-1)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_positive_threshold_control_is_unaffected(self):
        v = self.tripwire("", threshold=5)
        self.assertNotEqual(v["verdict"], "USAGE_ERROR", v)


# --------- st-30(3): the Budget header's own tripwire field rejects <1

class TestSt30Item3BudgetHeaderTripwireRejectsBelowOne(RecordFixture):
    """0.2.86 re-review finding 3: st-14 item 5's `--threshold < 1`
    refusal covered the flag alone — the SECOND carrier (Budget's own
    `/ tripwire <n>` field, read when --threshold is omitted) reached
    the arming point unchecked, so a header `tripwire 0` armed on zero
    resolved rounds and fired immediately, the same defect st-14 item
    5 fixed for the flag. FIX mirrors that site: the header-derived
    threshold gets the same USAGE_ERROR refusal. Red arm: `tripwire 0`
    in the Budget line gave TRIPWIRE_FIRES today; control: `tripwire
    1` is unaffected."""

    def test_header_tripwire_zero_is_rejected(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire 0\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_header_tripwire_one_control_is_unaffected(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire 1\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertNotEqual(v["verdict"], "USAGE_ERROR", v)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)


# --------- st-34 (N2): the Budget header's tripwire field rejects a
# --------- value that does not parse as an integer at all

class TestSt34N2BudgetHeaderTripwireRejectsNonInteger(RecordFixture):
    """0.2.87 checkpoint review, N2: TRIPWIRE_BUDGET_RE was digits-only
    (`\\btripwire\\s+(\\d+)\\b`), so a present-but-negative or
    non-numeric value (`tripwire -1`) never matched at all and fell
    through to the `not m` branch — TRIPWIRE_SILENT reason="unarmed",
    the breaker silently off, indistinguishable from a Budget line
    that never named `tripwire`. FIX: the regex now captures the raw
    token after `tripwire`; cmd_tripwire tries `int()` on it and
    refuses a value that fails to parse with the same USAGE_ERROR
    shape st-30(3) already uses for a parsed value below 1 — the same
    site, the same verdict/exit shape, no second refusal route
    invented. An ABSENT `tripwire` field (the regex finds no match at
    all) is the only case that still reads as unarmed. Red arm:
    `tripwire -1` gave TRIPWIRE_SILENT reason="unarmed" today; control
    `tripwire 2` is unaffected (still arms, still TRIPWIRE_SILENT
    reason="silent" on zero rounds)."""

    def test_header_tripwire_negative_is_rejected(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire -1\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_header_tripwire_non_numeric_is_rejected(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire abc\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_header_tripwire_absent_field_still_reads_unarmed(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "unarmed", v)

    def test_header_tripwire_two_control_still_arms(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire 2\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertNotEqual(v["verdict"], "USAGE_ERROR", v)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "silent", v)


# --------- 0.2.89 review (N2 / repair R6): the Budget header's
# --------- tripwire field is read ONLY in the page's `/ tripwire <n>`
# --------- form, so the word in prose no longer hard-fails the tool


class TestR6BudgetTripwireAnchorsOnTheSlashForm(RecordFixture):
    """0.2.89 checkpoint review, N2 (dev-notes/OBSERVATIONS.md, "0.2.89
    checkpoint-review dispositions"). st-34's N2 fix widened the
    capture from digits-only to `(\\S+)` so a present-but-unparseable
    value would be refused rather than silently read as unarmed — but
    it did so on a BARE `\\btripwire\\s+(\\S+)`, dropping the page's own
    `/` anchor (SKILL.md declares "an optional trailing `/ tripwire
    <n>` field"). The word "tripwire" ANYWHERE in the Budget line then
    matched and hard-failed the subcommand: a header noting the
    breaker will be "armed later by entry" — ordinary prose after the
    st-35 arming carrier moved to an appended entry — gave
    USAGE_ERROR. FIX: anchor on the declared `/` form.

    This class was added by the dispatcher at integration, not by the
    repair lane: R6 shipped proven red-first in throwaway invocations
    with nothing in the suite pinning it, so a re-widening of the
    regex would have gone green. The hand-derivation was the
    prototype; this is the mechanism.

    Red arm (executed 2026-09-12, dispatcher): with
    TRIPWIRE_BUDGET_RE reverted to the bare `\\btripwire\\s+(\\S+)`,
    test_prose_tripwire_in_budget_line_reads_unarmed goes RED
    (USAGE_ERROR != TRIPWIRE_SILENT) while
    test_present_slash_field_still_refuses_a_non_integer stays GREEN —
    the pair discriminates, and the control is what refuses a "fix"
    that simply stops the pattern matching anything."""

    def test_prose_tripwire_in_budget_line_reads_unarmed(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 "
                  "— tripwire armed later by entry\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertNotEqual(v["verdict"], "USAGE_ERROR", v)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "unarmed", v)

    def test_present_slash_field_still_refuses_a_non_integer(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire abc\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_present_slash_field_still_arms(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire 2\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "silent", v)


# --------- st-44 (A1, Stage-2d replay finding, adjudicated 58f9300):
# --------- a valueless `/ tripwire` field refuses instead of unarming

class TestSt44A1ValuelessTripwireFieldRefuses(RecordFixture):
    """A Budget header ending `/ tripwire` with NO value at all misses
    TRIPWIRE_BUDGET_RE's required `\\s+(\\S+)` value group and falls
    through to the `not m` branch, which read it exactly like an
    ABSENT field — TRIPWIRE_SILENT unarmed, zero lints, the breaker
    silently off. Same fail-open family as st-34 N2 (a present but
    unparseable value) and 0.2.89 B3 (a near-miss arming entry): an
    arming field's whole purpose is to be load-bearing at a seam
    nobody re-reads. FIX: TRIPWIRE_BUDGET_FIELD_RE detects the `/
    tripwire` marker's presence independent of a value following it,
    so a present-but-empty value — the field ending bare (`/
    tripwire` alone, or followed only by whitespace) — is refused
    with the same USAGE_ERROR shape a non-integer value already
    gets; a field that never appears at all stays unarmed.

    Red arm (executed 2026-09-12, against HEAD before this fix):
    header `... / tripwire` (no value) gave TRIPWIRE_SILENT
    reason="unarmed" with no error. Controls: `/ tripwire 2` still
    arms at threshold 2; `/ tripwire abc` still USAGE_ERROR; a Budget
    line with no `tripwire` field at all still reads unarmed
    (test_header_tripwire_absent_field_still_reads_unarmed, above,
    covers that control and is left untouched by this fix).

    NOTE (0.2.90 checkpoint review, N1): the marker's trailing `\\b`
    still missed a value jammed directly onto the keyword with no
    separating whitespace (`tripwire3`) — "e" and "3" share no word
    boundary, so that shape read as an absent field exactly like the
    bug this class fixes. Widened in
    TestSt44N1DigitJammedTripwireFieldRefuses, below; this class's
    own cases (bare and trailing-whitespace) are untouched by that
    widening."""

    def test_valueless_tripwire_field_is_rejected(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_valueless_tripwire_field_with_trailing_space_is_rejected(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire \n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_present_value_control_still_arms(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire 2\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertNotEqual(v["verdict"], "USAGE_ERROR", v)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "silent", v)

    def test_non_numeric_value_control_still_refuses(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire abc\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)


# --------- 0.2.90 checkpoint review (N1): a digit-jammed tripwire
# --------- value (no separating whitespace) also refuses, not unarms

class TestSt44N1DigitJammedTripwireFieldRefuses(RecordFixture):
    """N1 (0.2.90 checkpoint-review, dev-notes/OBSERVATIONS.md "0.2.90
    checkpoint-review dispositions"): TRIPWIRE_BUDGET_FIELD_RE's
    trailing `\\b` requires a word-boundary right after "tripwire",
    which a digit jammed directly onto the keyword with no
    separating whitespace (`/ tripwire3`) never produces — "e" and
    "3" are both word characters, so no boundary falls between them.
    The marker missed the field entirely and TRIPWIRE_BUDGET_RE
    (which requires `\\s+` before its captured value) missed it too,
    so the field read exactly like an ABSENT one: TRIPWIRE_SILENT
    reason="unarmed", with the evidence line claiming the Budget line
    "carries no `tripwire <n>` field" — false, the field is there,
    just jammed against its value. FIX: drop the marker's trailing
    `\\b` so it matches the keyword's bare presence regardless of
    what immediately follows it.

    Red arm (executed 2026-09-12, against HEAD before this fix):
    header `... / tripwire3` gave TRIPWIRE_SILENT reason="unarmed",
    exit 0, no error. Controls (all must hold, per the class the fix
    belongs to): `/ tripwire 2` still arms at 2; `/ tripwire abc`
    still USAGE_ERROR; `/ tripwire` (valueless) still USAGE_ERROR; a
    Budget line with no `tripwire` field at all still reads unarmed;
    the R6 no-slash prose control ("— tripwire armed later by entry")
    still reads unarmed."""

    def test_digit_jammed_tripwire_field_is_rejected(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire3\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_present_value_control_still_arms(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire 2\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertNotEqual(v["verdict"], "USAGE_ERROR", v)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "silent", v)

    def test_non_numeric_value_control_still_refuses(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire abc\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_valueless_control_still_refuses(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 / tripwire\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_absent_field_control_still_reads_unarmed(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "unarmed", v)

    def test_r6_no_slash_prose_control_still_reads_unarmed(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                  "Budget: cycles 7 / rounds 4 / verify 3 "
                  "— tripwire armed later by entry\n\n"
                  "## Cycle 1\n")
        v = self.tripwire("", header=header)
        self.assertNotEqual(v["verdict"], "USAGE_ERROR", v)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "unarmed", v)


# --------- st-35: the tripwire's arming carrier moves to an appended
# --------- record entry (dev-notes/OBSERVATIONS.md, 2026-09-12 ruling)

HEADER_TRIPWIRE_ZERO = ("# Run: test\nStatus: in-progress\n"
                        "Phase: investigate-design\nSkill: statiker 0.2.33\n"
                        "Budget: cycles 7 / rounds 4 / verify 3 / "
                        "tripwire 0\n\n"
                        "## Cycle 1\n")


class TestSt35TripwireArmingCarrier(RecordFixture):
    """st-35 ruling: `tripwire` resolves its threshold as --threshold
    (always overriding) > the LATEST appended `record: tripwire armed
    at <n>` entry > the header Budget line's `/ tripwire <n>` field >
    unarmed — so an appended arm REPAIRS a record seeded with a bad or
    absent header value; the header is never consulted once an arming
    entry exists. R1 (the bite): a header `tripwire 0` gave
    USAGE_ERROR before this change ("must be >= 1 (0 given)"); the
    appended arm now decides instead and the header is never reached.
    R2/R3 are the unchanged controls (no appended entry; --threshold
    still wins over an appended arm). R4: a bad appended value is
    refused, naming the ENTRY, not the Budget line."""

    def test_r1_appended_arm_repairs_a_bad_header_value(self):
        # TODAY (pre-st-35): USAGE_ERROR. AFTER: the appended entry
        # decides — armed at 2, the bad header value never reached.
        body = "- F1 [VERIFIED] record: tripwire armed at 2 — basis: desk\n"
        v = self.tripwire(body, header=HEADER_TRIPWIRE_ZERO)
        self.assertNotEqual(v["verdict"], "USAGE_ERROR", v)
        self.assertEqual(v["threshold"], 2, v)

    def test_r1_control_header_alone_still_usage_errors(self):
        # the unprobed case: no appended entry, the bad header value
        # alone still refuses — the probed result (armed at 2) differs
        # from this unprobed one (USAGE_ERROR)
        v = self.tripwire("", header=HEADER_TRIPWIRE_ZERO)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)

    def test_r2_no_appended_entry_the_header_field_still_decides(self):
        v = self.tripwire("", header=HEADER_WITH_TRIPWIRE_BUDGET)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(v["reason"], "silent", v)
        self.assertEqual(v["threshold"], 5, v)

    def test_r3_explicit_threshold_still_overrides_an_appended_arm(self):
        body = "- F1 [VERIFIED] record: tripwire armed at 2 — basis: desk\n"
        v = self.tripwire(body, threshold=3,
                          header=HEADER_WITH_TRIPWIRE_BUDGET)
        self.assertEqual(v["threshold"], 3, v)

    def test_r4_a_bad_appended_arm_is_refused_naming_the_entry(self):
        body = "- F1 [VERIFIED] record: tripwire armed at 0 — basis: desk\n"
        v = self.tripwire(body, header=HEADER_TRIPWIRE_ZERO)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)
        self.assertIn("F1", v["error"], v)
        self.assertNotIn("Budget", v["error"], v)

    def test_a_non_integer_appended_arm_is_refused(self):
        body = ("- F1 [VERIFIED] record: tripwire armed at abc "
                "— basis: desk\n")
        v = self.tripwire(body, header=HEADER_TRIPWIRE_ZERO)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)
        self.assertIn("F1", v["error"], v)

    def test_the_latest_appended_arm_wins_over_an_earlier_one(self):
        body = ("- F1 [VERIFIED] record: tripwire armed at 2 — basis: desk\n"
                "- F2 [VERIFIED] record: tripwire armed at 5 — basis: "
                "operator\n")
        v = self.tripwire(body, header=HEADER_TRIPWIRE_ZERO)
        self.assertEqual(v["threshold"], 5, v)

    def test_the_quoted_operator_line_form_parses_too(self):
        body = ('- F1 [VERIFIED] record: tripwire armed at 3 — "raise it, '
                'we have runway" — basis: operator\n')
        v = self.tripwire(body, header=HEADER_TRIPWIRE_ZERO)
        self.assertEqual(v["threshold"], 3, v)


# -------------------------------------------------------------------- filter

class TestFilter(RecordFixture):
    def make_repo_with_tracker(self, committed_text, worktree_text=None):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null",
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        def git(*a):
            subprocess.run(["git", *a], cwd=self.dir, env=env,
                           capture_output=True, check=True)
        git("init", "-b", "main")
        p = self.dir / "t.md"
        p.write_text(committed_text)
        git("add", "t.md")
        git("commit", "-m", "lock")
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.dir,
                             env=env, capture_output=True, text=True,
                             check=True).stdout.strip()
        if worktree_text is not None:
            p.write_text(worktree_text)
        return sha

    def test_filter_drops_both_species_and_reads_the_sha(self):
        committed = (HEADER +
                     "- F1 [VERIFIED] kept entry — basis: y\n"
                     "> Superseded — A2 quotes\n"
                     "> quoted finding text\n"
                     ">\n"
                     "> more quote\n"
                     "- F2 [VERIFIED] entry after block — basis: y\n"
                     "## Superseded — legacy section\n"
                     "old landing text\n"
                     "## Cycle 2\n"
                     "- F3 [VERIFIED] kept too — basis: y\n")
        sha = self.make_repo_with_tracker(
            committed, worktree_text=HEADER + "LIVE TREE ONLY\n")
        # the artifact lands OUTSIDE the repo (attack-8 NIT3)
        self._out_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._out_tmp.cleanup)
        out = Path(self._out_tmp.name) / "artifact.md"
        p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                  "--out", str(out)], cwd=self.dir)
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN")
        text = out.read_text()
        self.assertIn("kept entry", text)
        self.assertIn("entry after block", text)
        self.assertIn("kept too", text)
        self.assertNotIn("quoted finding", text)
        self.assertNotIn("legacy section", text)
        self.assertNotIn("old landing text", text)
        self.assertNotIn("LIVE TREE ONLY", text)  # served the sha, not the tree
        # ES-3: the species are BLANKED in place, not dropped — the
        # counts are renamed with the mechanism they now count
        self.assertEqual(v["blocks_blanked"], 1)
        self.assertEqual(v["sections_blanked"], 1)
        self.assertEqual(v["lines_out"], v["lines_in"])

    def test_entries_inside_a_superseded_section_are_preserved(self):
        # attack-9: the section drop swallowed EVERY line under the
        # heading, entries included — SKILL.md (The attack) makes the
        # opposite the contract: "entry-shaped lines inside a
        # Superseded SECTION are PRESERVED ... ENTRIES are never
        # filtered", a section drop that swallowed entries having put
        # a live money-path finding out of every attacker's sight.
        committed = (HEADER +
                     "- F1 [VERIFIED] before the section — basis: y\n"
                     "## Superseded — legacy section\n"
                     "old landing prose\n"
                     "- F2 [VERIFIED] entry inside the section — basis: y\n"
                     "- D3 [COMMITTED] second entry inside — basis: F2\n"
                     "more legacy prose\n"
                     "## Cycle 2\n"
                     "- F4 [VERIFIED] after the section — basis: y\n")
        sha = self.make_repo_with_tracker(committed)
        self._out_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._out_tmp.cleanup)
        out = Path(self._out_tmp.name) / "artifact.md"
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha", sha,
                               "--out", str(out)], cwd=self.dir))
        self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN")
        text = out.read_text()
        self.assertIn("entry inside the section", text)
        self.assertIn("second entry inside", text)
        self.assertIn("before the section", text)
        self.assertIn("after the section", text)
        # the section's non-entry lines and its heading still drop
        self.assertNotIn("old landing prose", text)
        self.assertNotIn("more legacy prose", text)
        self.assertNotIn("legacy section", text)
        self.assertEqual(v["sections_blanked"], 1)


# --------------------------------------------------------------------- quote

class TestQuote(RecordFixture):
    def test_defang_and_block_form(self):
        raw = ("The design held [VERIFIED] status.\n"
               "\n"
               "One entry was [AUTO-ACCEPTED] silently.\n")
        p = tool(["quote", "--label", "A7 quotes"], stdin_text=raw)
        v = self.verdict(p)
        block = v["block"]
        lines = block.splitlines()
        self.assertEqual(
            lines[0], "> Superseded — A7 quotes; verified, auto-accepted")
        for l in lines:
            self.assertTrue(l.startswith(">"), repr(l))
        self.assertIn("verified status", block)
        self.assertIn("auto-accepted silently", block)
        self.assertIn(">\n", block + "\n")  # blank became bare '>'
        # no bracketed counted literal survives, in either case
        self.assertNotIn("[VERIFIED]", block)
        self.assertNotIn("[verified]", block)
        self.assertNotIn("[AUTO-ACCEPTED]", block)

    def test_no_literals_no_semicolon(self):
        p = tool(["quote", "--label", "A7 quotes"], stdin_text="plain text\n")
        v = self.verdict(p)
        self.assertEqual(v["block"].splitlines()[0], "> Superseded — A7 quotes")


class TestAttack7Findings(RecordFixture):
    """Repairs from attack 7 (dev-notes, 2026-08-07), each red against
    the pre-repair behavior the attacker executed."""

    def test_usage_error_emits_verdict_line(self):
        # attack-7 B1: bare argparse death on exit 2 with no verdict —
        # the git tool's 0.2.35 repair, carried across
        p = tool(["sweep"])
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "USAGE_ERROR")
        self.assertEqual(p.returncode, 3)

    def test_mis_scoped_premise_kill_voids(self):
        # attack-7 N1: a record:-opening post-closure line invalidating
        # an entry LIVE at the closure dispatched U2 on a dead premise
        body = (CLOSED +
                "- D1 [INVALIDATED] record: the shared parser never "
                "existed — basis: F9\n")
        v = self.closure(body, unit="U2")
        self.assertEqual(v["verdict"], "CLOSURE_VOID")

    def test_premise_kill_of_a_live_entry_ignores_later_same_id_lines(self):
        # S2 (arc-close review, 2026-09-14): the safety boundary st-63
        # deliberately left alone. The scopeless branch a few lines
        # below this one reads `latest[e.id] is e` — a later same-id
        # restatement (record:/unit U<k> scope) resolves it. This
        # INVALIDATED-of-a-live-entry branch has NO such guard: it
        # fires on ANY post-closure [INVALIDATED] line for an id that
        # was live at the closure, whichever position in `post` it
        # occurs at, and `continue`s past scope classification
        # entirely — a same-id line appended AFTER it, however scoped
        # or tagged, never gets a chance to supersede it. Pinning this
        # so the guard is never silently extended to reach this
        # branch too, which would let the exact same-id restatement
        # that legitimately clears a scopeless line also clear a
        # premise-kill.
        body = (CLOSED
                + "- D1 [INVALIDATED] record: the shared parser never "
                  "existed — basis: F9\n"
                + "- D1 [COMMITTED] record: repaired somehow — "
                  "basis: probe\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_VOID", v)
        body_unit_scope = (CLOSED
                + "- D1 [INVALIDATED] record: the shared parser never "
                  "existed — basis: F9\n"
                + "- D1 [COMMITTED] unit U1 repaired somehow — "
                  "basis: probe\n")
        v2 = self.closure(body_unit_scope)
        self.assertEqual(v2["verdict"], "CLOSURE_VOID", v2)

    def test_dead_entry_record_bookkeeping_still_allowed(self):
        # the N1 check's boundary: bookkeeping over an ALREADY-dead
        # entry (the skill's prescribed re-disposition form) must not
        # void
        body = ("- D1 [COMMITTED] the design — basis: probe\n"
                "- D1 [INVALIDATED] premise died — basis: F9\n"
                "- A1 [DISPATCHED] round 1 — basis: brief\n"
                "- A1 [ZERO-DELTA] clean return — basis: report\n"
                "- D1 [INVALIDATED] record: clause 2 dead (killed) — "
                "basis: F9\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE")

    def test_filter_accepts_absolute_tracker_path(self):
        # attack-7 N3: one path grammar across subcommands — an
        # absolute path worked in lint and failed in filter
        f = TestFilter("test_filter_drops_both_species_and_reads_the_sha")
        committed = HEADER + "- F1 [VERIFIED] kept — basis: y\n"
        f._tmp = self._tmp
        f.dir = self.dir
        sha = TestFilter.make_repo_with_tracker(f, committed)
        with tempfile.TemporaryDirectory() as outdir:
            out = Path(outdir) / "a.md"
            p = tool(["filter", "--tracker", str(self.dir / "t.md"),
                      "--sha", sha, "--out", str(out)], cwd=self.dir)
            v = self.verdict(p)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN")

    def test_lint_resolves_repo_relative_from_subdir(self):
        # attack-7 N3 mirror: repo-relative path from a subdirectory
        # worked in filter and failed in lint
        f = TestFilter("test_filter_drops_both_species_and_reads_the_sha")
        committed = HEADER + "- F1 [VERIFIED] kept — basis: y\n"
        f._tmp = self._tmp
        f.dir = self.dir
        TestFilter.make_repo_with_tracker(f, committed)
        sub = self.dir / "sub"
        sub.mkdir()
        p = tool(["lint", "--tracker", "t.md"], cwd=sub)
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "LINT_CLEAN")

    def test_amendments_carry_only_latest_line(self):
        # attack-7 NIT5: the stale held: line traveled beside its
        # resolving line into the re-dispatch brief
        body = (CLOSED +
                "- D9 [AUTO-ACCEPTED] unit U2 held: x.txt — basis: F9\n"
                "- D9 [COMMITTED] unit U2 cleared: x.txt — basis: reply\n")
        v = self.closure(body, unit="U2")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")
        self.assertEqual(len(v["amendments"]), 1)
        self.assertIn("cleared", v["amendments"][0]["line"])

    def test_phase_admission_window_discriminated(self):
        # attack-7 N6: the Phase branch was only ever co-triggered
        # with Status past the window
        filler = "filler line\n" * 25
        v = self.lint("- F1 [VERIFIED] x — basis: y\n",
                      header="# Run: t\nStatus: in-progress\n"
                             + filler + "Phase: verify\n\n")
        self.assertIn("admission-window", self.violation_codes(v))

    def test_void_a_line_lints_clean_and_gates_closure(self):
        # 0.2.37 hypothesis mint: [VOID] is a legal A-tag (aborted or
        # premise-broken round); a voided last round is no closure
        v = self.lint("- A1 [VOID] premise: wrong sha pinned — basis: brief\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN")
        v2 = self.closure("- A1 [DISPATCHED] round 1 — basis: brief\n"
                          "- A1 [VOID] abort: killed by F9 — basis: F9\n")
        self.assertEqual(v2["verdict"], "CLOSURE_ABSENT")

    def test_landing_annotation_needs_blank_line_before(self):
        # attack-7 NIT2: the blank-line half of the landing rule is as
        # computable as the indent half
        v = self.lint("- D1 [COMMITTED] x — basis: y\n"
                      "  unit U1 landed: abc1234\n")
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS")
        self.assertIn("landing-blank", self.violation_codes(v))


class TestAttack8Findings(RecordFixture):
    """Repairs from attack 8 (dev-notes, 2026-08-07), each red against
    the pre-repair behavior the attacker executed."""

    # -- B2: the closure gate reads parse violations -------------------

    def test_closure_holds_on_bracketless_a_line(self):
        # attack-8 B2 (P10c): "- A2 BIT ..." failed ENTRY_RE, vanished
        # from entries, and the closure answered CLOSURE_LIVE off A1
        body = (CLOSED +
                "- A2 BIT round 2 found the wrong mechanism — basis: report\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        self.assertTrue(any(x["code"] == "entry-form"
                            for x in v["violations"]))

    def test_closure_holds_on_bracketless_invalidation(self):
        # attack-8 B2 (P8b): a premise-kill missing its brackets read
        # as UNIT_DISPATCHABLE instead of anything at all
        body = (CLOSED +
                "- D1 INVALIDATED approach rests on a dead premise "
                "— basis: F9\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")

    def test_closure_holds_on_tag_enum_violation(self):
        body = (CLOSED +
                "- D2 [BOGUS] some line — basis: y\n")
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")

    def test_closure_malformed_disarmed_by_corrects_line_token(self):
        # append-only means the malformed line never leaves the file:
        # a LATER clean line for the same id carrying the literal
        # `corrects line <n>` token is the repair form (SKILL.md,
        # Implementation), and the gate must accept it or one typo
        # bricks the run's closure. Rewritten from the tag-match
        # disarm this release removes (attack-10 B1/B2).
        bad = "- A2 BIT round 2 found the wrong mechanism — basis: report\n"
        n = self.lineno_of(CLOSED + bad, "- A2 BIT")
        body = (CLOSED + bad +
                f"- A2 [BIT] round 2 found the wrong mechanism (corrects "
                f"line {n}) — basis: report\n")
        v = self.closure(body)
        # A2 [BIT] governs and carries no design-amending disposition
        # after it — P27 grades that SATISFIED, same as ZERO-DELTA
        self.assertEqual(v["verdict"], "CLOSURE_LIVE")

    def test_closure_ignores_nonentry_violation_classes(self):
        # boundary: a stray quoted line is lint's business at its own
        # seams; it cannot corrupt the entry set the closure computes
        body = ("> stray quoted line\n" + CLOSED)
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE")

    # -- N1: one path grammar reaches the record tool ------------------

    def test_record_gates_halt_on_out_of_repo_tracker(self):
        # attack-8 N1 (P2/P12): every record-side gate was satisfiable
        # by a file the run can never pin
        with tempfile.TemporaryDirectory() as outside:
            t = Path(outside) / "t.md"
            t.write_text(HEADER + CLOSED)
            for sub in (["lint"], ["sweep"], ["closure"]):
                p = tool([*sub, "--tracker", str(t)], cwd=self.dir)
                v = self.verdict(p)
                self.assertEqual(v["verdict"], "PATH_OUTSIDE_REPO",
                                 f"{sub[0]} accepted an out-of-repo tracker")
                self.assertEqual(p.returncode, 2)

    def test_record_gates_halt_on_tracker_no_repo_contains(self):
        # re-derived at attack-9's tracker-anchored resolution: this
        # case formerly read LINT_CLEAN on the rationale that "only a
        # SURROUNDING repo makes an outside path a defect" — a
        # statement of the CWD-anchored grammar that resolution
        # replaces. Anchored at the tracker, there is no surrounding
        # repo to appeal to and the pinnability question has one
        # answer: a tracker no repo contains can never be pinned, so
        # N1's gate holds here too, from every cwd.
        with tempfile.TemporaryDirectory() as norepo:
            t = Path(norepo) / "t.md"
            t.write_text(HEADER + "- F1 [VERIFIED] x — basis: y\n")
            for cwd in (norepo, str(self.dir)):
                p = tool(["lint", "--tracker", str(t)], cwd=cwd)
                v = self.verdict(p)
                self.assertEqual(v["verdict"], "PATH_OUTSIDE_REPO", cwd)
                self.assertEqual(p.returncode, 2)

    # -- N3: --unit validates its form ---------------------------------

    def test_closure_unit_id_form_validated(self):
        # attack-8 N3 (P13): "3", "u3", "" cleared a U3 hold silently
        body = (CLOSED +
                "- D9 [AUTO-ACCEPTED] unit U3 held: x.txt — basis: F9\n")
        path = str(self.write_tracker(body))
        for bad in ("3", "u3", "unit U3", ""):
            p = tool(["closure", "--tracker", path, "--unit", bad],
                     cwd=self.dir)
            v = self.verdict(p)
            self.assertEqual(v["verdict"], "USAGE_ERROR",
                             f"--unit {bad!r} was not rejected")
            self.assertEqual(p.returncode, 3)
        # the well-formed id still routes to the hold
        p = tool(["closure", "--tracker", path, "--unit", "U3"],
                 cwd=self.dir)
        self.assertEqual(self.verdict(p)["verdict"], "UNIT_HELD")

    # -- NIT2: quote returns its production count ----------------------

    def test_quote_carries_line_count(self):
        p = tool(["quote", "--label", "A7 quotes"],
                 stdin_text="one\ntwo\n")
        v = self.verdict(p)
        self.assertEqual(v["lines"], len(v["block"].splitlines()))

    # -- NIT3: the attack artifact never lands inside the repo ---------

    def test_filter_halts_on_in_repo_out_path(self):
        # attack-8 NIT3 (P14): an in-repo artifact is an untracked
        # file under a brief asserting tree == lock commit
        f = TestFilter("test_filter_drops_both_species_and_reads_the_sha")
        f._tmp, f.dir = self._tmp, self.dir
        sha = TestFilter.make_repo_with_tracker(
            f, HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                  "--out", "attack-artifact.md"], cwd=self.dir)
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "ARTIFACT_IN_REPO")
        self.assertEqual(p.returncode, 2)
        self.assertFalse((self.dir / "attack-artifact.md").exists(),
                         "halt must precede the write")


# --------------- st-80: runtime containment check on artifact --out ---------

class TestSt80ArtifactContainmentHold(RecordFixture):
    """LEDGER.md 2026-09-29 decision: the preflight-declared containment
    scope persists into the record as bare `CONTAINMENT: <path>` label
    lines (the skill_versions idiom); cmd_filter's --out handling reads
    them back and holds an --out that lands outside every declared
    scope path, even when it already clears ARTIFACT_IN_REPO (terra's
    own act shape: outside every repo, but not the declared scope —
    ITEMS.md st-80, docs/audits/2026-09-14-narrow-round-run3-contract.md
    B3). Three arms, each red against the unrepaired tool and green
    after (0.2.104 vs 0.2.105, verified by hand: see the closing
    report's red-first section — reverting this file's containment
    check and extract_containment_scope reproduces RED on this class,
    unchanged behavior on TestFilter)."""

    def _committed_sha(self, containment_lines, out_of_scope=False):
        f = TestFilter("test_filter_drops_both_species_and_reads_the_sha")
        f._tmp, f.dir = self._tmp, self.dir
        body = HEADER + "".join(
            f"CONTAINMENT: {p}\n" for p in containment_lines)
        body += "- F1 [VERIFIED] kept — basis: y\n"
        return TestFilter.make_repo_with_tracker(f, body)

    def test_out_outside_declared_scope_holds(self):
        # RED arm (done-criterion): --out outside every declared
        # containment path holds, even though it is outside every repo
        # too (ARTIFACT_IN_REPO would not catch this on its own).
        with tempfile.TemporaryDirectory() as scope_root, \
                tempfile.TemporaryDirectory() as elsewhere:
            sha = self._committed_sha([scope_root])
            out = Path(elsewhere) / "artifact.md"
            p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                      "--out", str(out)], cwd=self.dir)
            v = self.verdict(p)
            self.assertEqual(v["verdict"], "ARTIFACT_CONTAINMENT_HOLD", v)
            self.assertEqual(p.returncode, 2)
            self.assertEqual(v["containment_scope"],
                             [os.path.realpath(scope_root)])
            self.assertFalse(out.exists(), "hold must precede the write")

    def test_out_inside_declared_scope_stays_silent(self):
        # MUST-NOT-MOVE arm (done-criterion): an --out INSIDE the
        # declared scope is unaffected — same ARTIFACT_WRITTEN path as
        # before this check existed.
        with tempfile.TemporaryDirectory() as scope_root:
            sha = self._committed_sha([scope_root])
            out = Path(scope_root) / "artifact.md"
            p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                      "--out", str(out)], cwd=self.dir)
            v = self.verdict(p)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)
            self.assertTrue(out.exists())

    def test_absent_containment_field_does_not_fire(self):
        # absent-field arm (brief verifier §2): no CONTAINMENT: line
        # anywhere in the record -> unchanged ARTIFACT_IN_REPO-only
        # behavior (st-74's declared-only design) — an --out that would
        # have held under a declared scope succeeds when none was ever
        # declared for this run.
        with tempfile.TemporaryDirectory() as elsewhere:
            sha = self._committed_sha([])
            out = Path(elsewhere) / "artifact.md"
            p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                      "--out", str(out)], cwd=self.dir)
            v = self.verdict(p)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)
            self.assertTrue(out.exists())

    def test_multiple_declared_paths_any_one_satisfies(self):
        # --containment is repeatable at preflight time; the persisted
        # form must stay a set the --out check accepts ANY member of,
        # not just the first declared path.
        with tempfile.TemporaryDirectory() as scope_a, \
                tempfile.TemporaryDirectory() as scope_b:
            sha = self._committed_sha([scope_a, scope_b])
            out = Path(scope_b) / "artifact.md"
            p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                      "--out", str(out)], cwd=self.dir)
            v = self.verdict(p)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)


# ------- st-89: a malformed containment label fails closed and lints -------

class TestSt89MalformedContainmentLabel(RecordFixture):
    """st-89: a column-0 line shaped like a containment label that is
    not the exact `CONTAINMENT: <path>` form used to read as NO scope
    (the gate never armed). It now lints `containment-near-miss` and
    holds `filter` (ARTIFACT_CONTAINMENT_HOLD, malformed_containment)."""

    # 0.2.105 repair A: `CONTAINMENT: /x /y` is no slip any more (the
    # exact form admits an interior-space path); the doubled space after
    # the colon takes its place. The fixture's header carries the
    # 0.2.105 stamp: the code is mint-gated, so an older stamp grades
    # the slip RETRO and `filter` ignores it.
    SLIPS = ("Containment: /x", "CONTAINMENT:/x", "CONTAINMENT:  /x")

    def _filter(self, label_lines, out_dir):
        f = TestFilter("test_filter_drops_both_species_and_reads_the_sha")
        f._tmp, f.dir = self._tmp, self.dir
        body = HEADER.replace("Skill: statiker 0.2.33",
                              "Skill: statiker 0.2.105") + "".join(
            l + "\n" for l in label_lines)
        body += "- F1 [VERIFIED] kept \u2014 basis: y\n"
        sha = TestFilter.make_repo_with_tracker(f, body)
        out = Path(out_dir) / "artifact.md"
        p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                  "--out", str(out)], cwd=self.dir)
        return self.verdict(p), p, out

    def test_slips_lint_containment_near_miss(self):
        for slip in self.SLIPS:
            v = self.lint("- F1 [VERIFIED] a fact \u2014 basis: y\n"
                          + slip + "\n")
            self.assertIn("containment-near-miss", self.violation_codes(v),
                          f"{slip!r} registered as prose")

    def test_slips_hold_the_filter_naming_the_line(self):
        for slip in self.SLIPS:
            with tempfile.TemporaryDirectory() as elsewhere:
                v, p, out = self._filter([slip], elsewhere)
                self.assertEqual(v["verdict"], "ARTIFACT_CONTAINMENT_HOLD",
                                 f"{slip!r}: {v}")
                self.assertEqual(p.returncode, 2)
                self.assertEqual(v["malformed_containment"], [slip])
                self.assertFalse(out.exists(), "hold must precede the write")

    def test_exact_label_outside_scope_still_holds_as_before(self):
        with tempfile.TemporaryDirectory() as scope_root, \
                tempfile.TemporaryDirectory() as elsewhere:
            v, _, out = self._filter([f"CONTAINMENT: {scope_root}"], elsewhere)
            self.assertEqual(v["verdict"], "ARTIFACT_CONTAINMENT_HOLD", v)
            self.assertNotIn("malformed_containment", v)

    def test_exact_label_inside_scope_still_writes_and_lints_clean(self):
        with tempfile.TemporaryDirectory() as scope_root:
            v, _, out = self._filter([f"CONTAINMENT: {scope_root}"],
                                     scope_root)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)
        v = self.lint("- F1 [VERIFIED] a fact \u2014 basis: y\n"
                      "CONTAINMENT: /x\n")
        self.assertNotIn("containment-near-miss", self.violation_codes(v))

    def test_no_label_shaped_line_no_lint_no_hold(self):
        with tempfile.TemporaryDirectory() as elsewhere:
            v, _, out = self._filter([], elsewhere)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)
        v = self.lint("- F1 [VERIFIED] a fact \u2014 basis: y\n")
        self.assertNotIn("containment-near-miss", self.violation_codes(v))

    def test_entry_line_mentioning_the_word_is_prose(self):
        # discriminating case: a column-0 label attempt vs prose
        prose = "- F3 [VERIFIED] record: containment: discussed \u2014 basis: y"
        v = self.lint(prose + "\n")
        self.assertNotIn("containment-near-miss", self.violation_codes(v))
        with tempfile.TemporaryDirectory() as elsewhere:
            v, _, out = self._filter([prose], elsewhere)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)


# ------------------------ st-84: version-mismatch resume gate --------------

class TestSt84SkillVersionHold(RecordFixture):
    """LEDGER.md 2026-09-29 decision: the record tool derives its OWN
    served version from its install path (STATIKER_SERVED_VERSION
    overrides for this test, since the dev checkout carries no semver
    ancestor directory — UNDRIVEN_REMAINDER's own stated reason in
    tools/test_contract.py) and compares it against the tracker
    header's `Skill:` line ONLY — the mid-run SKILL: body stamps stay
    attribution-only, unchanged (SKILL.md, The record). Three arms,
    each red against the unrepaired tool and green after."""

    def _sweep_with_served(self, body, header, served):
        os.environ["STATIKER_SERVED_VERSION"] = served
        try:
            return self.sweep(body, header=header)
        finally:
            del os.environ["STATIKER_SERVED_VERSION"]

    def test_header_ahead_of_served_version_fires(self):
        header = HEADER.replace("Skill: statiker 0.2.33",
                                "Skill: statiker 9.9.9")
        v = self._sweep_with_served(
            "- F1 [VERIFIED] a fact — basis: y\n", header, "0.2.105")
        self.assertEqual(v["verdict"], "SKILL_VERSION_HOLD", v)
        self.assertEqual(v["header_version"], "9.9.9")
        self.assertEqual(v["served_version"], "0.2.105")

    def test_equal_version_does_not_fire(self):
        header = HEADER.replace("Skill: statiker 0.2.33",
                                "Skill: statiker 0.2.105")
        v = self._sweep_with_served(
            "- F1 [VERIFIED] a fact — basis: y\n", header, "0.2.105")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)

    def test_marker_less_record_does_not_fire(self):
        header = ("# Run: test\nStatus: in-progress\n"
                 "Phase: investigate-design\n\nINTENT — do the thing.\n\n"
                 "## Cycle 1\n")
        v = self._sweep_with_served(
            "- F1 [VERIFIED] a fact — basis: y\n", header, "0.2.105")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)

    def test_served_ahead_of_header_does_not_fire(self):
        # the older-record/newer-tool direction is not the mismatch
        # this gate names — only a header AHEAD of the served version.
        v = self._sweep_with_served(
            "- F1 [VERIFIED] a fact — basis: y\n", HEADER, "9.9.9")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)

    def test_mid_run_skill_stamp_never_gates(self):
        # attribution-only, unchanged: a mid-run SKILL: body stamp
        # ahead of the served version must NOT fire this gate — only
        # the header line is read (SKILL.md, The record).
        body = ("SKILL: statiker 9.9.9\n"
               "- F1 [VERIFIED] a fact — basis: y\n")
        v = self._sweep_with_served(body, HEADER, "0.2.105")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)


class TestAttack9ClosureSoundness(RecordFixture):
    """Region-2 repairs from attack 9 (dev-notes, 2026-08-07): the
    disarm requires RE-ASSERTION (same id, same tag), and entry-shape
    near-misses outside ENTRY_HEAD_RE's reach are minted as their own
    violation class. Each red against 0.2.38."""

    KILL_CONTROL = (CLOSED +
                    "- D1 [INVALIDATED] premise killed by new evidence "
                    "— basis: F9\n")

    def test_control_wellformed_kill_voids(self):
        v = self.closure(self.KILL_CONTROL, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_VOID")

    def test_disarm_requires_the_corrects_line_token(self):
        # attack-9 B2 in its 0.2.43 form: a later same-id line that
        # corrects nothing must not disarm — whatever tag it carries
        body = (CLOSED +
                "- D1 [INVALIDATED premise killed by new evidence "
                "— basis: F9\n"
                "- D1 [COMMITTED] unit U1 unrelated note, corrects "
                "nothing — basis: F8\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")

    def test_same_tag_reassertion_without_the_token_stays_armed(self):
        # attack-10 B2: the removed tag-match disarm was FORGEABLE —
        # any later same-id/same-tag line converted a premise-kill
        # void into a dispatch without correcting anything
        body = (CLOSED +
                "- D1 [INVALIDATED premise killed by new evidence "
                "— basis: F9\n"
                "- D1 [INVALIDATED] unit U1 an unrelated later "
                "disposition — basis: F8\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")

    def test_corrects_line_token_disarms_and_content_is_read(self):
        # the repair form (SKILL.md, Implementation): re-state the
        # malformed line under its own id with the literal
        # `corrects line <n>` token — the closure then reads the
        # premise-kill the malformed line carried
        bad = ("- D1 [INVALIDATED premise killed by new evidence "
               "— basis: F9\n")
        n = self.lineno_of(CLOSED + bad, "[INVALIDATED premise")
        body = (CLOSED + bad +
                f"- D1 [INVALIDATED] premise killed by new evidence "
                f"(corrects line {n}) — basis: F9\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_VOID")

    def test_corrects_line_token_must_name_the_violation_line(self):
        # the token is line-addressed: a repair pointing at some other
        # line disarms nothing (else the token degrades to a phrase)
        bad = ("- D1 [INVALIDATED premise killed by new evidence "
               "— basis: F9\n")
        n = self.lineno_of(CLOSED + bad, "[INVALIDATED premise")
        body = (CLOSED + bad +
                f"- D1 [INVALIDATED] premise killed by new evidence "
                f"(corrects line {n + 7}) — basis: F9\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")

    def test_near_miss_missing_space_blocks(self):
        # attack-9 B3: `-D1 ...` matches neither regex — no entry, no
        # violation, premise-kill invisible
        body = (CLOSED +
                "-D1 [INVALIDATED] premise killed by new evidence "
                "— basis: F9\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")

    def test_near_miss_leading_space_blocks(self):
        body = (CLOSED +
                " - D1 [INVALIDATED] premise killed by new evidence "
                "— basis: F9\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")

    def test_near_miss_disarmed_by_corrects_line_token(self):
        bad = ("-D1 [INVALIDATED] premise killed by new evidence "
               "— basis: F9\n")
        n = self.lineno_of(CLOSED + bad, "-D1 [INVALIDATED]")
        body = (CLOSED + bad +
                f"- D1 [INVALIDATED] premise killed by new evidence "
                f"(corrects line {n}) — basis: F9\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_VOID")

    def test_near_miss_lints(self):
        v = self.lint("-D1 [COMMITTED] a decision — basis: y\n")
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS")
        self.assertIn("entry-near-miss", self.violation_codes(v))

    def test_landing_annotation_not_a_near_miss(self):
        # boundary: the indented landing annotation and ordinary prose
        # stay legal
        v = self.lint("- D1 [COMMITTED] x — basis: y\n"
                      "\n"
                      "  unit U1 landed: abc1234\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN")


class TestAttack9TrackerAnchoredRepo(RecordFixture):
    """attack-9: repo_paths ran `git rev-parse --show-toplevel` with no
    cwd, so the repo was the CALLER's, not the tracker's — the same
    absolute tracker answered differently from three cwds (clean here,
    PIN_UNREADABLE 'does not resolve inside a git repo' from outside
    any repo, PATH_OUTSIDE_REPO from a sibling repo). SKILL.md ('The
    tools'): the record tool anchors its repo at the TRACKER's own
    directory. Each test red against the cwd-anchored resolution."""

    def other_repo(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=d,
                       env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"},
                       capture_output=True, check=True)
        return d

    def no_repo_dir(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        return d

    def three_cwds(self):
        # the tracker's own repo, a DIFFERENT repo, and no repo at all
        return [str(self.dir), self.other_repo(), self.no_repo_dir()]

    def test_gates_answer_identically_from_every_cwd(self):
        t = str(self.write_tracker(CLOSED))
        for sub, expected in (("lint", "LINT_CLEAN"),
                              ("sweep", "SWEEP_CLEAN"),
                              ("closure", "CLOSURE_LIVE")):
            for cwd in self.three_cwds():
                v = self.verdict(tool([sub, "--tracker", t], cwd=cwd))
                self.assertEqual(v["verdict"], expected,
                                 f"{sub} from cwd {cwd}")

    def test_filter_answers_identically_from_every_cwd(self):
        f = TestFilter("test_filter_drops_both_species_and_reads_the_sha")
        f._tmp, f.dir = self._tmp, self.dir
        sha = TestFilter.make_repo_with_tracker(
            f, HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        t = str(self.dir / "t.md")
        for cwd in self.three_cwds():
            outdir = self.no_repo_dir()
            p = tool(["filter", "--tracker", t, "--sha", sha,
                      "--out", os.path.join(outdir, "a.md")], cwd=cwd)
            v = self.verdict(p)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN",
                             f"filter from cwd {cwd}")

    def test_tracker_symlinked_outward_halts(self):
        # REVERSED by 0.2.49's ES-7 (design-attack R3-B7). attack-9
        # made containment TEXTUAL to stop realpath substituting a
        # link's target for the brief's own path; the SUBSTITUTION ban
        # stands, but the containment DECISION now runs on the real
        # path — a tracker named inside the repo whose bytes live
        # outside it can never be pinned there, and every gate was
        # satisfiable by exactly that.
        outside = self.no_repo_dir()
        real = Path(outside) / "real.md"
        real.write_text(HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        link = self.dir / "linked.md"
        os.symlink(str(real), link)
        v = self.verdict(tool(["lint", "--tracker", str(link)],
                              cwd=str(self.dir)))
        self.assertEqual(v["verdict"], "PATH_OUTSIDE_REPO")

    def test_form_feed_does_not_shift_reported_line_numbers(self):
        # attack-9: str.splitlines() also breaks on U+000C, U+2028 and
        # U+0085, so one form feed in a body shifted every later
        # violation's line number off the file's own numbering — the
        # desk repairs the line the tool names.
        body = ("- F1 [VERIFIED] a fact with a \x0c form feed — basis: y\n"
                "- F2 [VERIFIED] plain — basis: y\n"
                "- F3 (VERIFIED) malformed — basis: y\n")
        path = self.write_tracker(body)
        v = self.verdict(tool(["lint", "--tracker", str(path)],
                              cwd=str(self.dir)))
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS")
        viol = next(x for x in v["violations"] if x["code"] == "entry-form")
        file_lines = path.read_text().split("\n")
        expected = next(i for i, l in enumerate(file_lines, 1)
                        if l.startswith("- F3"))
        self.assertEqual(viol["line"], expected,
                         "reported line number is not the file's")

    def test_filter_counts_newline_lines(self):
        f = TestFilter("test_filter_drops_both_species_and_reads_the_sha")
        f._tmp, f.dir = self._tmp, self.dir
        committed = (HEADER +
                     "- F1 [VERIFIED] a fact with a \x0c form feed — "
                     "basis: y\n"
                     "- F2 [VERIFIED] plain — basis: y\n")
        sha = TestFilter.make_repo_with_tracker(f, committed)
        out = os.path.join(self.no_repo_dir(), "a.md")
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha", sha,
                               "--out", out], cwd=str(self.dir)))
        self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN")
        self.assertEqual(v["lines_in"],
                         len(committed.rstrip("\n").split("\n")))

    def inner_repo_with_committed_tracker(self):
        """An inner checkout nested inside self.dir's repo, tracker
        committed. Returns (inner_dir, sha)."""
        env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null",
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        inner = self.dir / "inner"
        inner.mkdir()

        def git(*a):
            subprocess.run(["git", *a], cwd=inner, env=env,
                           capture_output=True, check=True)
        git("init", "-q", "-b", "main")
        (inner / "t.md").write_text(
            HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        git("add", "t.md")
        git("commit", "-m", "lock")
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=inner,
                             env=env, capture_output=True, text=True,
                             check=True).stdout.strip()
        return inner, sha

    def test_artifact_halts_inside_a_nested_outer_checkout(self):
        # attack-9: ARTIFACT_IN_REPO checked only the TRACKER's repo,
        # so an --out into the surrounding checkout wrote an untracked
        # file into someone else's tree — the exposure SKILL.md names
        # ("a NESTED outer checkout has the same exposure; the tool
        # halts ARTIFACT_IN_REPO on any").
        inner, sha = self.inner_repo_with_committed_tracker()
        out = self.dir / "outer-art.md"
        p = tool(["filter", "--tracker", str(inner / "t.md"),
                  "--sha", sha, "--out", str(out)], cwd=str(inner))
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "ARTIFACT_IN_REPO")
        self.assertEqual(p.returncode, 2)
        self.assertFalse(out.exists(), "halt must precede the write")
        self.assertIn(str(self.dir), v["repo"])

    def test_missing_out_parent_is_a_usage_error(self):
        # attack-9: the open() died through the generic handler as
        # INTERNAL_ERROR — a tool defect verdict for an invocation
        # mistake, routed as one
        f = TestFilter("test_filter_drops_both_species_and_reads_the_sha")
        f._tmp, f.dir = self._tmp, self.dir
        sha = TestFilter.make_repo_with_tracker(
            f, HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        out = os.path.join(self.no_repo_dir(), "no-such-dir", "a.md")
        p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                  "--out", out], cwd=str(self.dir))
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "USAGE_ERROR")
        self.assertEqual(p.returncode, 3)
        self.assertIn(out, v["error"])

    def test_filter_no_repo_tracker_unified_verdict(self):
        # one cause, one verdict (dispatch gaps 2+3, desk-dispositioned):
        # a tracker no repo contains halts PATH_OUTSIDE_REPO from EVERY
        # subcommand — filter's former PIN_UNREADABLE split answered a
        # second name for the identical condition. PIN_UNREADABLE keeps
        # its plain sense: an unreadable SHA in an existing repo.
        outside = self.no_repo_dir()
        t = Path(outside) / "t.md"
        t.write_text(HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        p = tool(["filter", "--tracker", str(t), "--sha", "HEAD",
                  "--out", os.path.join(self.no_repo_dir(), "a.md")],
                 cwd=self.dir)
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "PATH_OUTSIDE_REPO")
        self.assertIn("tracker's location", v["error"])


class TestAttack10CorrectsLineDisarm(RecordFixture):
    """attack-10 B1/B2 (dev-notes, 2026-08-07): the tag-match disarm was
    both BRICKABLE — a tag-enum violation stored a SUMMARY, so a
    misspelled tag extracted nothing and no re-assertion could ever
    disarm it — and FORGEABLE. It is removed, not patched: the disarm
    is the literal `corrects line <n>` token (SKILL.md, Implementation),
    and every blocking violation carries the FULL offending line."""

    def test_misspelled_tag_repairable_by_corrects_line(self):
        # attack-10 B1: `[COMMITED]` bricked the run's closure forever
        bad = "- D2 [COMMITED] unit U1 the letter lands — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "[COMMITED]")
        v_armed = self.closure(CLOSED + bad, unit="U1")
        self.assertEqual(v_armed["verdict"], "CLOSURE_RECORD_MALFORMED")
        body = (CLOSED + bad +
                f"- D2 [COMMITTED] unit U1 the letter lands (corrects "
                f"line {n}) — basis: probe\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")

    def test_malformed_premise_kill_corrected_still_voids(self):
        # the content is READ through the repair: a premise-kill
        # written malformed and corrected by the token voids the
        # closure exactly as a well-formed one does
        bad = "- D1 [INVALIDATE] the premise died — basis: F9\n"
        n = self.lineno_of(CLOSED + bad, "[INVALIDATE]")
        body = (CLOSED + bad +
                f"- D1 [INVALIDATED] the premise died (corrects line "
                f"{n}) — basis: F9\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_VOID")

    def test_blocking_violations_carry_the_full_offending_line(self):
        # attack-10 B1's cause: a summary in `text` is not the line the
        # desk repairs, and the disarm is addressed at that line
        lines = [
            "- D2 [COMMITED] unit U1 out-of-enum tag — basis: probe",
            "- D3 (COMMITTED) broken brackets — basis: probe",
            "* D4 [COMMITTED] bullet near-miss — basis: probe",
            "- D5 [COMMITTED] Unit U1 scope near-miss — basis: probe",
            "- D6 [AUTO-ACCEPTED] unit U1 HELD: x.txt — basis: probe",
        ]
        body = CLOSED + "".join(l + "\n" for l in lines)
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        texts = {viol["text"] for viol in v["violations"]}
        for l in lines:
            self.assertIn(l, texts, f"no violation carries the line: {l}")
        for viol in v["violations"]:
            self.assertEqual(
                viol["text"],
                (HEADER + body).split("\n")[viol["line"] - 1],
                f"{viol['code']} text is not the file's own line")


class TestAttack10NearMissReach(RecordFixture):
    """attack-10: `- ` and ` - ` were the only near-miss prefixes the
    lint could see, so a design-kill written under any other
    bullet-like opener stayed invisible to every predicate and the
    unit dispatched on a dead premise. SKILL.md (The record): the
    entry head is a CASE-SENSITIVE LITERAL and its spacing/case
    near-misses lint as their own class."""

    ESCAPES = ["* F9", "+ F9", "– F9", "— F9", "• F9", "1. F9", "- f9"]

    def kill_line(self, prefix):
        return (f"{prefix} [INVALIDATED] the premise died — basis: probe\n")

    def test_every_bullet_escape_blocks_the_closure(self):
        for prefix in self.ESCAPES:
            body = CLOSED + self.kill_line(prefix)
            v = self.closure(body, unit="U1")
            self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED",
                             f"{prefix!r} dispatched on a dead premise")
            self.assertIn("entry-near-miss", self.violation_codes(v))

    def test_every_bullet_escape_lints(self):
        for prefix in self.ESCAPES:
            v = self.lint(self.kill_line(prefix))
            self.assertEqual(v["verdict"], "LINT_VIOLATIONS", prefix)
            self.assertIn("entry-near-miss", self.violation_codes(v))

    def test_indented_and_prose_bullets_stay_legal(self):
        # the boundary the widened reach must not eat
        v = self.lint("- D1 [COMMITTED] x — basis: y\n"
                      "\n"
                      "  unit U1 landed: abc1234\n"
                      "\n"
                      "* an ordinary prose bullet\n"
                      "1. a numbered prose item\n"
                      "- see the F-lines above for the basis\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN")

    def test_bullet_escape_repairable_by_corrects_line(self):
        bad = "* F9 [INVALIDATED] the premise died — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "* F9")
        body = (CLOSED + bad +
                f"- F9 [INVALIDATED] the premise died (corrects line "
                f"{n}) — basis: probe\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_VOID")

    def test_lowercase_class_letter_repair_matches_the_intended_id(self):
        # `- f9` names F9: the disarm resolves the id case-insensitively
        bad = "- f9 [INVALIDATED] the premise died — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "- f9")
        body = (CLOSED + bad +
                f"- F9 [INVALIDATED] the premise died (corrects line "
                f"{n}) — basis: probe\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_VOID")


class TestAttack10ScopeNearMiss(RecordFixture):
    """attack-10: the scope openers are CASE-SENSITIVE LITERALS
    (SKILL.md, The record), but every case/spacing variant read as
    ordinary scopeless prose — a bookkeeping line spelled `Record:`
    voided a live closure, and no verdict named the one-character
    cause. The variants lint as their own blocking class."""

    VARIANTS = ["Record: bookkeeping",
                "record : bookkeeping",
                "Unit U1 the letter lands",
                "unit  U1 the letter lands",
                "units U1 the letter lands"]

    def test_every_scope_variant_blocks_and_names_the_class(self):
        for body_text in self.VARIANTS:
            body = CLOSED + f"- D5 [COMMITTED] {body_text} — basis: probe\n"
            v = self.closure(body, unit="U1")
            self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED",
                             f"{body_text!r} read as scopeless prose")
            self.assertIn("scope-near-miss", self.violation_codes(v))

    def test_exact_openers_stay_clean(self):
        # the boundary: the literals themselves are never near-misses
        v = self.lint("- D5 [COMMITTED] record: bookkeeping — basis: y\n"
                      "- R2 [AMENDED] unit U2 new letter — basis: y\n"
                      "- D9 [AUTO-ACCEPTED] unit U10 held: x.txt — basis: y\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN")

    def test_scope_variant_repair_supersedes_the_corrected_line(self):
        # 0.2.44 settles what 0.2.43 left open (GAP-1): the corrected
        # line is SUPERSEDED WHOLE, so it no longer reads as a
        # scopeless post-closure line and no longer voids the closure
        # its own repair had just unlocked.
        bad = "- D5 [COMMITTED] Record: bookkeeping — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "Record:")
        body = (CLOSED + bad +
                f"- D5 [COMMITTED] record: bookkeeping (corrects line "
                f"{n}) — basis: probe\n"
                # E-B: U1 must be a KNOWN unit for closure --unit U1
                # to read at all
                "- D0 [INVALIDATED] unit U1 established (never "
                "dispatched) — basis: design\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")


class TestAttack10HoldForm(RecordFixture):
    """attack-10: the hold read was a bare `"held:" in body` substring
    — it MISSED every spelling variant of the literal SKILL.md
    prescribes (`unit U<k> held: ` as the body's opening) and it
    OVER-FIRED on `withheld:` in an ordinary gap line. Anchored to the
    literal, with the variants lifted into their own blocking class."""

    def hold_body(self, line):
        return CLOSED + line + "\n"

    def test_clean_hold_still_holds(self):
        v = self.closure(
            self.hold_body("- D9 [AUTO-ACCEPTED] unit U2 held: x.txt "
                           "— basis: F9"), unit="U2")
        self.assertEqual(v["verdict"], "UNIT_HELD")

    def test_uppercase_hold_lints_hold_form(self):
        v = self.closure(
            self.hold_body("- D9 [AUTO-ACCEPTED] unit U2 HELD: x.txt "
                           "— basis: F9"), unit="U2")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        self.assertIn("hold-form", self.violation_codes(v))

    def test_dash_punctuated_hold_lints_hold_form(self):
        v = self.closure(
            self.hold_body("- D9 [AUTO-ACCEPTED] unit U2 held — x.txt "
                           "— basis: F9"), unit="U2")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        self.assertIn("hold-form", self.violation_codes(v))

    def test_hold_form_under_another_tag_lints(self):
        # the hold form is [AUTO-ACCEPTED]'s: written under any other
        # tag it holds nothing, and read as an ordinary amendment it
        # dispatches the unit its author meant to stop
        v = self.closure(
            self.hold_body("- D9 [PENDING] unit U2 held: x.txt "
                           "— basis: F9"), unit="U2")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        self.assertIn("hold-form", self.violation_codes(v))

    def test_withheld_in_a_gap_line_is_not_a_hold(self):
        # the over-fire: `withheld:` contains `held:` and stopped a
        # unit nothing was holding
        v = self.closure(
            self.hold_body("- D9 [AUTO-ACCEPTED] unit U2 gap: the "
                           "operator withheld: approval — basis: F9"),
            unit="U2")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")

    def test_hold_for_another_unit_does_not_hold_this_one(self):
        # E-B: U2 must be a KNOWN unit for closure --unit U2 to read
        # at all — the dead establishing line never counts as U2's
        # hold or amendment ([INVALIDATED])
        body = (self.hold_body(
                    "- D9 [AUTO-ACCEPTED] unit U3 held: x.txt "
                    "— basis: F9") +
                "- D0 [INVALIDATED] unit U2 established (never "
                "dispatched) — basis: design\n")
        v = self.closure(body, unit="U2")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")


class TestWriteSetNearMiss(RecordFixture):
    """write-set: near-miss detection joins the lint. A near-missed
    `write-set: ` declarator (wrong case, missing hyphen, missing
    colon, extra spacing) fails UNIT_WRITE_SET_RE silently — the unit
    reads UNPLANNABLE (waves) with no lint pointing at the slip, and a
    closure resting on it is unsound. Positional, like scope-near-miss:
    only the token immediately after an EXACT `unit U<k> ` prefix is
    examined."""

    VARIANTS = [
        "unit U2 writeset: tools/x.py",       # missing hyphen
        "unit U2 Write-set: tools/x.py",      # wrong case
        "unit U2 write-set tools/x.py",       # missing colon
        "unit U2 write-set :  tools/x.py",    # extra spacing
    ]

    def test_every_variant_lints_write_set_near_miss(self):
        for body_text in self.VARIANTS:
            v = self.lint(
                f"- F9 [VERIFIED] {body_text} — basis: e\n")
            self.assertEqual(v["verdict"], "LINT_VIOLATIONS",
                             f"{body_text!r} stayed clean")
            self.assertIn("write-set-near-miss", self.violation_codes(v),
                          f"{body_text!r}: {v}")

    def test_correct_write_set_line_stays_clean(self):
        # the discriminating pair: the exact literal never near-misses
        v = self.lint(
            "- F9 [VERIFIED] unit U2 write-set: tools/x.py — basis: e\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN")

    def test_near_miss_blocks_closure(self):
        v = self.closure(
            CLOSED +
            "- F9 [VERIFIED] unit U2 writeset: tools/x.py — basis: e\n",
            unit="U2")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        self.assertIn("write-set-near-miss", self.violation_codes(v))


class TestAttack10ClauseGrammar(RecordFixture):
    """attack-10 N9: four clause dispositions on one [INVALIDATED]
    line, in mixed spellings. One parsed with a stray `;` glued to its
    value and one VANISHED without a trace — a clause disposition the
    aggregation never saw and no violation ever named."""

    LINE = ("- F5 [INVALIDATED] clause a restated-at-D7; clause b dead "
            "(killed by F9); clause c restated at D8; clause d dead "
            "— basis: F6\n")

    def test_no_clause_token_vanishes_silently(self):
        # P5: post-mint header — this test grades the detection
        # mechanics, not the age gate
        v = self.sweep(self.LINE, header=HEADER_POST_CLAUSE_UNPARSED_MINT)
        self.assertEqual(v["verdict"], "SWEEP_HOLDS")
        agg = v["clause_dispositions"].get("F5", {})
        self.assertIn("clause-unparsed", self.violation_codes(v),
                      f"clause c neither parsed nor named: {agg}")
        unparsed = [x for x in v["violations"]
                    if x["code"] == "clause-unparsed"]
        self.assertTrue(any("clause c" in x["text"] for x in unparsed),
                        unparsed)

    def test_parsed_dispositions_carry_clean_values(self):
        v = self.sweep(self.LINE)
        agg = v["clause_dispositions"]["F5"]
        self.assertEqual(agg["a"], "restated-at-D7")
        self.assertEqual(agg["b"], "dead (killed by F9)")
        self.assertEqual(agg["d"], "dead")
        for clause, disp in agg.items():
            self.assertNotIn(";", disp, f"clause {clause} kept a separator")

    def test_wellformed_clause_line_does_not_lint_unparsed(self):
        # the boundary: the aggregation's own regression case
        v = self.sweep("- F5 [INVALIDATED] clause 1 dead (killed by X); "
                       "clause 2 restated-at-F8 — basis: F6\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")
        self.assertEqual(v["clause_dispositions"]["F5"]["2"],
                         "restated-at-F8")


class TestEMRepairFormGating(RecordFixture):
    """BACKLOG E-M, widened (dev-notes/OBSERVATIONS.md 271a6bf): a
    hold's printed repair string gates on resolver reachability.
    apply_supersession's `violated` map is built once, at LINT stage,
    from parse_tracker's own scan — a code computed later
    (clause-unparsed, SWEEP stage) or synthesized by
    apply_supersession itself on the CORRECTING line
    (corrects-nothing, multi-corrects-token, and by the same
    reasoning repair-tag-change/repair-scope-change) can never be a
    member of it. The desk pasting the printed `corrects line <n>`
    token verbatim (as the tools section directs) minted a second,
    permanent hold on a live tracker — every one of these codes must
    print a repair string carrying no RESOLVABLE token."""

    def test_sweep_stage_hold_repair_carries_no_resolvable_token(self):
        line = ("- F5 [INVALIDATED] clause a restated-at-D7; clause b "
                "dead (killed by F9); clause c restated at D8; clause d "
                "dead — basis: F6\n")
        # P5: post-mint header — this test grades the repair-text
        # mechanics, not the age gate
        v = self.sweep(line, header=HEADER_POST_CLAUSE_UNPARSED_MINT)
        unparsed = [x for x in v["violations"]
                    if x["code"] == "clause-unparsed"]
        self.assertTrue(unparsed)
        for x in unparsed:
            self.assertNotRegex(x["repair"], r"corrects line \d")

    def test_corrects_nothing_repair_carries_no_resolvable_token(self):
        body = ("- F1 [VERIFIED] a fact — basis: y\n"
                "- F2 [VERIFIED] record: corrects line 9 — basis: y\n")
        v = self.sweep(body)
        hits = [x for x in v["violations"] if x["code"] == "corrects-nothing"]
        self.assertTrue(hits)
        for x in hits:
            self.assertNotRegex(x["repair"], r"corrects line \d")

    def test_multi_corrects_token_repair_carries_no_resolvable_token(self):
        body = ("- F1 [VERIFIED] a fact — basis: y\n"
                "- F2 [VERIFIED] record: corrects line 9 and corrects "
                "line 10 — basis: y\n")
        v = self.sweep(body)
        hits = [x for x in v["violations"]
                if x["code"] == "multi-corrects-token"]
        self.assertTrue(hits)
        for x in hits:
            self.assertNotRegex(x["repair"], r"corrects line \d")

    def test_following_the_printed_repair_no_longer_mints_a_second_hold(self):
        # the empirical regression case: before the fix, appending the
        # verdict's own printed repair for a corrects-nothing violation
        # minted a SECOND permanent corrects-nothing hold (271a6bf's
        # shape). After the fix the desk is told this line is not a
        # legal target at all, so nothing invites that append.
        body = ("- F1 [VERIFIED] a fact — basis: y\n"
                "- F2 [VERIFIED] record: corrects line 9 — basis: y\n")
        v = self.sweep(body)
        hits = [x for x in v["violations"] if x["code"] == "corrects-nothing"]
        self.assertTrue(hits)
        self.assertIn("never itself a corrects target", hits[0]["repair"])


class TestP15SweepExemptRoute(RecordFixture):
    """BACKLOG P15: the printed repair for `clause-unparsed` and
    `killerless-dead` previously prescribed an in-place edit that
    mints a NEW violation of the same class and clears nothing on
    settled-prose form debt — measured twice live (parent run F147;
    successor run's F29 dry-run in a scratch copy: eight holds
    before, eight after). The sanctioned route for these two codes
    is a SWEEP_EXEMPT declaration on operator grant (the 0.2.79 ask
    machinery); the repair text names it and prescribes no edit."""

    def test_clause_unparsed_repair_names_sweep_exempt_and_no_edit(self):
        body = ("- F5 [INVALIDATED] clause a restated-at-D7; clause b "
                "dead (killed by F9); clause c restated at D8 — "
                "basis: F6\n")
        # P5: post-mint header — this test grades the repair-text
        # mechanics, not the age gate
        v = self.sweep(body, header=HEADER_POST_CLAUSE_UNPARSED_MINT)
        hits = [x for x in v["violations"] if x["code"] == "clause-unparsed"]
        self.assertTrue(hits)
        for x in hits:
            self.assertIn("SWEEP_EXEMPT", x["repair"])
            self.assertNotIn("restate a clean clause disposition",
                             x["repair"])
            self.assertNotRegex(x["repair"], r"corrects line \d")

    def test_killerless_dead_repair_names_sweep_exempt_and_no_edit(self):
        body = "- F2 [INVALIDATED] clause a dead — basis: F2\n"
        v = self.sweep(body)
        hits = [x for x in v["violations"] if x["code"] == "killerless-dead"]
        self.assertTrue(hits)
        for x in hits:
            self.assertIn("SWEEP_EXEMPT", x["repair"])
            self.assertNotIn("append a new tag-first line", x["repair"])
            self.assertNotRegex(x["repair"], r"corrects line \d")

    def test_pending_latest_and_basis_cites_invalidated_unchanged(self):
        # the sibling codes sharing REPAIR_STATUS_LINE keep the
        # append-a-new-line form — only clause-unparsed and
        # killerless-dead move to the exemption route
        v = self.sweep("- F1 [PENDING] awaiting leg — basis: dispatched\n")
        hits = [x for x in v["violations"] if x["code"] == "pending-latest"]
        self.assertTrue(hits)
        for x in hits:
            self.assertIn("append a new tag-first line", x["repair"])


class TestENCorrectsTokenOutOfBody(RecordFixture):
    """BACKLOG E-N (F205, relay 5, beat-the-books desk): a `corrects
    line <n>` token placed in an entry's BASIS clause is invisible to
    apply_supersession, which scans only `e.body` — the repair looked
    landed and repaired nothing, a silent no-op, the worst shape. New
    lint class `corrects-token-out-of-body` fires on the entry whose
    basis clause carries the token, instead of staying silent."""

    def test_token_in_basis_clause_lints_loudly(self):
        body = "- F2 [VERIFIED] the fix — basis: corrects line 1\n"
        v = self.lint(body)
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS", v)
        self.assertIn("corrects-token-out-of-body", self.violation_codes(v))

    def test_token_in_basis_clause_is_silent_under_the_resolver(self):
        # the F205 shape itself: the misplaced token resolves nothing —
        # apply_supersession's own scan of e.body never sees it, so no
        # corrects-nothing/multi-corrects-token complaint fires either;
        # only the new lint class names the defect.
        body = "- F2 [VERIFIED] the fix — basis: corrects line 1\n"
        v = self.lint(body)
        codes = self.violation_codes(v)
        self.assertNotIn("corrects-nothing", codes)
        self.assertNotIn("multi-corrects-token", codes)

    def test_legitimate_body_token_is_not_flagged(self):
        # the positive control: a correctly-placed token, in the BODY,
        # resolving a real target's violation — never mistaken for the
        # basis-clause defect.
        body = "- F1 [VERIFIED] a fact\n"          # no "— basis:": basis-missing
        n = self.lineno_of(body, "F1 [VERIFIED]")
        body += f"- F1 [VERIFIED] record: corrects line {n} — basis: fixed\n"
        v = self.lint(body)
        self.assertNotIn("corrects-token-out-of-body", self.violation_codes(v))

    def test_repair_carries_no_resolvable_token(self):
        # E-M's reachability assertion (widened by this class): the
        # printed repair for corrects-token-out-of-body must carry no
        # token apply_supersession could act on — the very mechanism
        # the defect defeats is not the one prescribed to fix it.
        body = "- F2 [VERIFIED] the fix — basis: corrects line 1\n"
        v = self.lint(body)
        hits = [x for x in v["violations"]
                if x["code"] == "corrects-token-out-of-body"]
        self.assertTrue(hits)
        for x in hits:
            self.assertNotRegex(x["repair"], r"corrects line \d")


class TestAttack10SymlinkedAncestor(RecordFixture):
    """attack-10 N4: the tracker's containment compared a TEXTUAL path
    against the repo top's REALPATH, so a tracker reached through a
    symlinked ANCESTOR of the top halted PATH_OUTSIDE_REPO — a repo
    the run can pin perfectly well. Only the ancestor rebases; the
    tracker itself is still taken AS NAMED."""

    def linked(self):
        """(real_top, link_top) for a repo under a symlinked ancestor."""
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, True)
        (base / "real" / "inner").mkdir(parents=True)
        os.symlink(str(base / "real"), str(base / "link"))
        real = base / "real" / "inner"
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=real,
                       env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"},
                       capture_output=True, check=True)
        return real, base / "link" / "inner"

    def test_lint_clean_from_both_spellings_and_both_cwds(self):
        real, link = self.linked()
        (real / "t.md").write_text(HEADER + "- F1 [VERIFIED] x — basis: y\n")
        for cwd in (real, link):
            for tracker in (real / "t.md", link / "t.md"):
                v = self.verdict(tool(["lint", "--tracker", str(tracker)],
                                      cwd=str(cwd)))
                self.assertEqual(v["verdict"], "LINT_CLEAN",
                                 f"cwd={cwd} tracker={tracker}")

    def test_tracker_outside_every_repo_still_halts(self):
        # the rebase must not turn the containment gate off
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, True)
        t = base / "t.md"
        t.write_text(HEADER + "- F1 [VERIFIED] x — basis: y\n")
        v = self.verdict(tool(["lint", "--tracker", str(t)],
                              cwd=str(self.dir)))
        self.assertEqual(v["verdict"], "PATH_OUTSIDE_REPO")


class TestAttack10NonUtf8RepoDir(RecordFixture):
    """attack-10 N5: the tracker's toplevel read was `text=True`, so a
    repo whose DIRECTORY NAME carries a non-UTF-8 byte answered
    INTERNAL_ERROR (UnicodeDecodeError) from every gate."""

    def bad_repo(self):
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, True)
        d = base / os.fsdecode(b"repo-\xff")
        d.mkdir()
        env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null",
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        (d / "t.md").write_text(HEADER + CLOSED)
        for a in (["init", "-q", "-b", "main"], ["add", "t.md"],
                  ["commit", "-m", "lock"]):
            subprocess.run(["git", *a], cwd=d, env=env,
                           capture_output=True, check=True)
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=d, env=env,
                             capture_output=True, text=True,
                             check=True).stdout.strip()
        return d, sha

    def test_every_subcommand_works_in_a_non_utf8_repo_dir(self):
        d, sha = self.bad_repo()
        t = str(d / "t.md")
        out = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out, True)
        for args, expected, stdin in (
                (["lint", "--tracker", t], "LINT_CLEAN", None),
                (["sweep", "--tracker", t], "SWEEP_CLEAN", None),
                (["closure", "--tracker", t], "CLOSURE_LIVE", None),
                (["filter", "--tracker", t, "--sha", sha,
                  "--out", str(out / "a.md")], "ARTIFACT_WRITTEN", None),
                (["quote", "--label", "A1 quotes"], "QUOTE_BLOCK", "x\n")):
            v = self.verdict(tool(args, cwd=str(d), stdin_text=stdin))
            self.assertEqual(v["verdict"], expected, f"{args[0]} -> {v}")


class TestAttack10TrackerBytePolicy(RecordFixture):
    """attack-10 N6: a tracker carrying one non-UTF-8 byte died on the
    strict `open()` (INTERNAL_ERROR from every gate), and the filter's
    utf-8/replace read SUBSTITUTED the byte in the artifact — the
    attacker would have graded text the record does not contain. The
    tracker is bytes: read and written surrogateescape, so preserved
    lines come out byte-identical."""

    BAD_LINE = b"- F1 [VERIFIED] caf\xe9 \xe2\x80\x94 basis: y\n"

    def write_bytes_tracker(self):
        p = self.dir / "t.md"
        p.write_bytes(HEADER.encode() + self.BAD_LINE + CLOSED.encode())
        return p

    def test_gates_read_a_non_utf8_tracker(self):
        t = str(self.write_bytes_tracker())
        for sub, expected in (("lint", "LINT_CLEAN"),
                              ("sweep", "SWEEP_CLEAN"),
                              ("closure", "CLOSURE_LIVE")):
            v = self.verdict(tool([sub, "--tracker", t], cwd=str(self.dir)))
            self.assertEqual(v["verdict"], expected, f"{sub} -> {v}")

    def test_filter_artifact_preserves_the_byte_exactly(self):
        self.write_bytes_tracker()
        env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null",
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        for a in (["add", "t.md"], ["commit", "-m", "lock"]):
            subprocess.run(["git", *a], cwd=self.dir, env=env,
                           capture_output=True, check=True)
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.dir,
                             env=env, capture_output=True, text=True,
                             check=True).stdout.strip()
        outdir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, outdir, True)
        out = outdir / "a.md"
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha", sha,
                               "--out", str(out)], cwd=str(self.dir)))
        self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN")
        self.assertIn(self.BAD_LINE.rstrip(b"\n"), out.read_bytes(),
                      "the artifact substituted the tracker's own byte")


class TestAttack10FilterAndTrackerRouting(RecordFixture):
    """attack-10 N10/NIT2/NIT3: the filter served a symlinked tracker's
    LINK STRING as a one-line artifact (a round run over it would close
    a design sight-unseen), a tracker under a missing directory died as
    a tool defect, and a `## Superseded —` section swallowed everything
    after a SUBHEADING to the next `## `."""

    def committed_repo(self, committed_text, also=()):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null",
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        (self.dir / "t.md").write_text(committed_text)
        for a in (["add", "t.md", *also], ["commit", "-m", "lock"]):
            subprocess.run(["git", *a], cwd=self.dir, env=env,
                           capture_output=True, check=True)
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.dir,
                              env=env, capture_output=True, text=True,
                              check=True).stdout.strip()

    def outdir(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        return d

    def test_filter_halts_on_a_symlinked_tracker(self):
        # SKILL.md (The attack): "a tracker path that is itself a
        # symlink halts USAGE_ERROR — name the real path: the link's
        # git history is the link string"
        # the link is TRACKED: `git show <sha>:link.md` then serves the
        # link STRING, and the artifact is a one-line file the attacker
        # would grade as the whole record
        os.symlink("t.md", self.dir / "link.md")
        sha = self.committed_repo(HEADER + "- F1 [VERIFIED] kept — basis: y\n",
                                  also=["link.md"])
        out = self.outdir() / "a.md"
        p = tool(["filter", "--tracker", "link.md", "--sha", sha,
                  "--out", str(out)], cwd=str(self.dir))
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "USAGE_ERROR")
        self.assertEqual(p.returncode, 3)
        self.assertFalse(out.exists(), "halt must precede the write")
        self.assertIn("real path", v["error"])

    def test_missing_tracker_directory_is_unreadable(self):
        t = str(self.dir / "no-such-dir" / "t.md")
        other = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, other, True)
        for cwd in (str(self.dir), str(other)):
            for sub in ("lint", "sweep", "closure"):
                p = tool([sub, "--tracker", t], cwd=cwd)
                v = self.verdict(p)
                self.assertEqual(v["verdict"], "TRACKER_UNREADABLE",
                                 f"{sub} from cwd {cwd} -> {v}")
                self.assertEqual(p.returncode, 2)

    def test_superseded_section_ends_at_any_heading_level(self):
        committed = (HEADER +
                     "## Superseded — legacy section\n"
                     "old landing prose\n"
                     "### Cycle 4 — the re-entry\n"
                     "surviving prose after the subheading\n"
                     "R5. a derived requirement line\n"
                     "## Cycle 5\n"
                     "- F4 [VERIFIED] after — basis: y\n")
        sha = self.committed_repo(committed)
        out = self.outdir() / "a.md"
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha", sha,
                               "--out", str(out)], cwd=str(self.dir)))
        self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN")
        text = out.read_text()
        self.assertIn("surviving prose after the subheading", text)
        self.assertIn("R5. a derived requirement line", text)
        self.assertIn("### Cycle 4", text)
        # the section's own lines still drop
        self.assertNotIn("old landing prose", text)
        self.assertNotIn("legacy section", text)
        self.assertEqual(v["sections_blanked"], 1)


class TestCorrectedLineSupersession(RecordFixture):
    """0.2.44's settled GAP-1 contract (SKILL.md, Implementation): a
    line named by a later same-id entry's `corrects line <n>` token is
    SUPERSEDED WHOLE — "every gate excludes it, its entry, where it
    parsed, and its violations both, and the correcting line carries
    the content". Supersession reaches only lines that CARRY a
    violation: a token naming a clean line lints `corrects-nothing` —
    "the token is a repair, never an eraser of live entries"."""

    def corrected(self, bad, fixed_body, needle):
        """bad + a later same-id line correcting it by line number."""
        n = self.lineno_of(CLOSED + bad, needle)
        return CLOSED + bad + fixed_body.format(n=n)

    # -- the violations leave with the entry ---------------------------

    def test_corrected_tag_enum_line_stops_holding_the_sweep(self):
        # the sweep-forever case: the corrected line's OWN violation
        # held the record out of [READY] for the run's whole life,
        # with no append able to clear it
        body = self.corrected(
            "- D2 [COMMITED] unit U1 the letter lands — basis: probe\n",
            "- D2 [COMMITTED] unit U1 the letter lands (corrects line "
            "{n}) — basis: probe\n",
            "[COMMITED]")
        self.assertEqual(self.sweep(body)["verdict"], "SWEEP_CLEAN")
        self.assertEqual(self.lint(body)["verdict"], "LINT_CLEAN")

    def test_corrected_line_leaves_the_entry_set(self):
        # the entry half: the superseded line is not the latest line
        # for its id, does not travel as an amendment, and cannot
        # classify as anything
        body = (self.corrected(
            "- D5 [COMMITTED] Record: bookkeeping — basis: probe\n",
            "- D5 [COMMITTED] record: bookkeeping (corrects line {n}) "
            "— basis: probe\n",
            "Record:") +
            # E-B: U1 must be a KNOWN unit for closure --unit U1 to
            # read; [INVALIDATED] keeps this line out of amendments
            "- D0 [INVALIDATED] unit U1 established (never "
            "dispatched) — basis: design\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")
        self.assertEqual(v["amendments"], [],
                         "a record-scoped line travelled as an amendment")

    def test_superseded_hold_no_longer_holds_its_unit(self):
        # holds inherit the exclusion too (the gate list in the brief)
        body = self.corrected(
            "- D9 [AUTO-ACCEPTED] unit U2 HELD: x.txt — basis: F9\n",
            "- D9 [COMMITTED] unit U2 operator cleared x.txt (corrects "
            "line {n}) — basis: reply\n",
            "HELD:")
        self.assertEqual(self.closure(body, unit="U2")["verdict"],
                         "UNIT_DISPATCHABLE")

    # -- the violation precondition ------------------------------------

    def test_token_naming_a_clean_live_entry_erases_nothing(self):
        # the abuse the precondition exists for: a premise-kill is a
        # CLEAN line, and a repair token must not be able to delete it
        kill = "- D1 [INVALIDATED] the premise died — basis: F9\n"
        n = self.lineno_of(CLOSED + kill, "the premise died")
        body = (CLOSED + kill +
                f"- D1 [COMMITTED] unit U1 never mind (corrects line "
                f"{n}) — basis: y\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_VOID",
                         "a repair token erased a live premise-kill")
        self.assertIn("corrects-nothing",
                      self.violation_codes(self.lint(body)))

    def test_token_naming_its_own_line_lints(self):
        body = CLOSED + ("- D5 [COMMITTED] record: a note (corrects line "
                         f"{self.lineno_of(CLOSED + 'x', 'x')}) "
                         "— basis: y\n")
        self.assertIn("corrects-nothing", self.violation_codes(self.lint(body)))

    def test_token_naming_a_later_line_lints(self):
        body = CLOSED + ("- D5 [COMMITTED] record: a note (corrects line "
                         "999) — basis: y\n")
        v = self.lint(body)
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS")
        self.assertIn("corrects-nothing", self.violation_codes(v))

    def test_token_naming_another_ids_line_lints_and_supersedes_nothing(self):
        # same-id is the contract's own word; a cross-id token repairs
        # nothing and must say so rather than sitting silent
        bad = "- D2 [COMMITED] unit U1 the letter lands — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "[COMMITED]")
        body = (CLOSED + bad +
                f"- F7 [VERIFIED] record: unrelated (corrects line {n}) "
                f"— basis: y\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        self.assertIn("corrects-nothing", self.violation_codes(self.lint(body)))

    def test_token_is_matched_by_number_not_by_substring(self):
        # `"corrects line 12" in "…corrects line 123…"` is TRUE — the
        # 0.2.43 substring disarm cleared a violation at line 12 on a
        # token that named line 123 and nothing else
        bad = "- D2 [COMMITED] unit U1 the letter lands — basis: probe\n"
        self.assertEqual(self.lineno_of(CLOSED + bad, "[COMMITED]"), 12)
        body = (CLOSED + bad +
                "- D2 [COMMITTED] unit U1 the letter lands (corrects "
                "line 123) — basis: probe\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED",
                         "a token naming line 123 disarmed line 12")


class TestP37DefectiveCorrectingLineShedsOnSuccessfulRetry(RecordFixture):
    """P37 (BACKLOG.md:74, F130): a correcting line that opens the
    WRONG scope against its target's parsed scope draws its own
    `repair-scope-change` violation — SELF_TARGET_UNREACHABLE, so no
    later token can ever supersede IT. Before this fix the defective
    line's violation was permanent record noise with no repair path
    but an operator-granted SWEEP_EXEMPT. The successful retry IS its
    repair: once ANY corrects-token against the SAME target succeeds
    cleanly, the defective predecessor's own violation sheds — keyed
    on the retry's outcome, never on which line came first, and the
    record keeps both lines (append-only intact, nothing erased)."""

    def test_defective_correcting_lines_violation_sheds_on_successful_retry(self):
        bad = "- D2 [COMMITED] unit U1 the letter lands — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "[COMMITED]")
        body = (CLOSED + bad +
                f"- D2 [COMMITTED] record: bookkeeping fix (corrects line "
                f"{n}) — basis: probe\n"
                f"- D2 [COMMITTED] unit U1 the letter lands (corrects line "
                f"{n}) — basis: probe\n")
        v = self.lint(body)
        self.assertEqual(v["verdict"], "LINT_CLEAN",
                         "the defective line's own violation held even "
                         "though a later retry against its named target "
                         "succeeded cleanly")

    def test_defective_correcting_line_with_no_successful_retry_still_holds(self):
        bad = "- D2 [COMMITED] unit U1 the letter lands — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "[COMMITED]")
        body = (CLOSED + bad +
                f"- D2 [COMMITTED] record: bookkeeping fix (corrects line "
                f"{n}) — basis: probe\n")
        v = self.lint(body)
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS")
        self.assertIn("repair-scope-change", self.violation_codes(v))


# ================================================================= 0.2.49
# The executable spec's own battery (docs/directives/
# executable-spec-settle.md). Each case names its seed: R3-B1…B7 are
# design-attack round 3's blockers, R1-B<n> round 1's, ES-<n> the
# settle item itself. Cases marked GREEN-AT-BASE are regression pins,
# not part of the red-first list — the settled semantics already held
# there and the pin keeps them from being repaired away.


class PinnedFixture(RecordFixture):
    """A fixture whose tracker is COMMITTED, for the filter's pinned
    reads, plus an out-directory outside every repo."""

    def committed_repo(self, text, also=()):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null",
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        (self.dir / "t.md").write_text(text)
        for a in (["add", "t.md", *also], ["commit", "-m", "lock"]):
            subprocess.run(["git", *a], cwd=self.dir, env=env,
                           capture_output=True, check=True)
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.dir,
                              env=env, capture_output=True, text=True,
                              check=True).stdout.strip()

    def outdir(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        return d


# ----------------------------------------------- begehung-harvest 2 (a)-(c)

BOGUS_STATUS_HEADER = """# Run: test
Status: bogus-status
Phase: investigate-design
Skill: statiker 0.2.33

INTENT — do the thing.

## Cycle 1
"""


class TestHarvest2CorrectsReachClass(RecordFixture):
    """begehung-harvest 2, finding 2 (tier2-without.md parts 3/7-4/7,
    probe A): `apply_supersession` decided shed/supersede by LINE
    NUMBER alone, never consulting the violation's own REPAIR_FORMS
    class — a `corrects line <n>` token cleared a header's
    status-enum violation with the header itself never rewritten.
    Repair: `repair_class()` gates the shed on the declared form —
    only REPAIR_BOOKKEEPING codes shed, only MACHINE_TOKEN_CODES
    members supersede, everything else lints `corrects-nothing`
    carrying the declared (unreachable) form.

    Probe B (an undefanged tag literal in INTENT, corrected by a
    bookkeeping token) is fixed by a FOLLOW-UP decision (dispatcher,
    the GAP-2 directive): `tag-literal-in-body` — this code only, no
    general owner rule — is shed-eligible only when the target line
    parsed an entry (`line_ids` carries an owner for it); an
    owner-less target (header, INTENT, bare prose) routes
    `corrects-nothing` and the verdict's own repair field states the
    hold (SKILL.md's "holds ... for the run's life ... hand-defang
    duty") instead of recommending the shed. An ENTRY-owned
    tag-literal still sheds normally (must-not-fire, tested below) —
    ordinary near-miss repairs on owner-less malformed lines outside
    this one code stay reachable (TestES6OwnIdTargeting's own vehicle
    moved off tag-literal-in-body to superseded-block-form for this
    reason)."""

    def test_a_header_violation_is_not_shed_by_a_bookkeeping_token(self):
        n = self.lineno_of("", "bogus-status", header=BOGUS_STATUS_HEADER)
        body = f"- F1 [VERIFIED] record: corrects line {n} — basis: D1\n"
        v = self.sweep(body, header=BOGUS_STATUS_HEADER)
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        codes = self.violation_codes(v)
        self.assertIn("status-enum", codes, v)
        self.assertIn("corrects-nothing", codes, v)
        header_viol = next(x for x in v["violations"]
                           if x["code"] == "status-enum")
        self.assertTrue(header_viol["repair"].startswith("header rewrite:"),
                        header_viol)

    def test_lint_reaches_the_same_header_result(self):
        n = self.lineno_of("", "bogus-status", header=BOGUS_STATUS_HEADER)
        body = f"- F1 [VERIFIED] record: corrects line {n} — basis: D1\n"
        v = self.lint(body, header=BOGUS_STATUS_HEADER)
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS", v)
        self.assertIn("status-enum", self.violation_codes(v))

    def test_sweep_code_immunity_is_ordering_independent(self):
        # AMENDED 2026-08-15 boundary note (arm part 4/7): a
        # `pending-latest` line is structurally unreachable now (it
        # is not a REPAIR_BOOKKEEPING member) rather than immune only
        # because sweep_checks happens to run after apply_supersession
        # — pinned as a test rather than left an accepted ordering
        # accident. A cross-id token targeting F1's [PENDING] line
        # fails reachability (owner mismatch) AND the sweep-level
        # violation still stands: both hold together.
        f1 = "- F1 [PENDING] awaiting a leg — basis: dispatched\n"
        n = self.lineno_of(f1, "[PENDING] awaiting a leg")
        body = f1 + f"- F2 [VERIFIED] record: corrects line {n} — basis: y\n"
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        codes = self.violation_codes(v)
        self.assertIn("pending-latest", codes, v)
        self.assertIn("corrects-nothing", codes, v)

    def test_an_intent_tag_literal_is_not_shed_by_a_bookkeeping_token(self):
        # GAP-2 (dispatcher-decided follow-up), probe B: appending
        # exactly what the ORIGINAL (pre-fix) verdict's repair field
        # recommended used to reach SWEEP_CLEAN with [PASSED] still
        # standing in INTENT — the recommendation itself was the bug
        # (tier2-without.md part 4/7, "the tool recommends the shed")
        header = HEADER.replace(
            "INTENT — do the thing.",
            "INTENT — make the thing [PASSED] when it works.")
        n = self.lineno_of("", "[PASSED] when it works", header=header)
        baseline = self.sweep("", header=header)
        self.assertEqual(baseline["verdict"], "SWEEP_HOLDS", baseline)
        literal_viol = next(x for x in baseline["violations"]
                            if x["code"] == "tag-literal-in-body")
        # st-71 (2026-09-15) UPDATED THIS ASSERTION, and states why
        # rather than restoring the expected string. The original
        # checked the repair field's SHAPE — starts with "hold:", never
        # says "bookkeeping" — as a proxy for its real demand, which
        # this comment's own provenance names: the tool must not
        # RECOMMEND a repair that does not work. Under st-71 the
        # bookkeeping route now DOES work here, so the shape proxy
        # started failing while the demand behind it held. The
        # assertion is therefore replaced by the demand itself,
        # executed: the recommended repair is performed and must
        # actually clear. That is strictly stronger than the string
        # check it replaces, and it would go red again the moment the
        # tool recommends something inert.
        recommended = self.sweep(
            f"- F1 [VERIFIED] record: corrects line {n}, the literal "
            "there reads passed — basis: y\n", header=header)
        self.assertEqual(recommended["verdict"], "SWEEP_CLEAN", recommended)
        body = f"- F1 [VERIFIED] record: corrects line {n} — basis: y\n"
        v = self.sweep(body, header=header)
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        codes = self.violation_codes(v)
        self.assertIn("tag-literal-in-body", codes, v)
        self.assertIn("corrects-nothing", codes, v)

    def test_an_entry_owned_tag_literal_still_sheds(self):
        # must-not-fire: an ordinary entry-body tag literal, corrected
        # by its OWN id, stays reachable — the carve-out is owner-less
        # targets only, not tag-literal-in-body generally
        bad = "- F1 [VERIFIED] the [PENDING] tag rides here — basis: y\n"
        n = self.lineno_of(bad, "[PENDING] tag rides here")
        body = (bad + f"- F1 [VERIFIED] record: corrects line {n} "
                "— basis: y2\n")
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)

    def test_corrects_nothing_text_carries_no_unexpanded_placeholder(self):
        # 0.2.101 review, MAJOR 1: REPAIR_INTENT_HOLD gained an `{n}`
        # placeholder, and apply_supersession interpolates the template
        # into its complaint with no .format — so `{n}` reached the
        # emitted verdict. That line books VERBATIM as a `record:`
        # F-line, so the placeholder lands in the permanent record and
        # a desk composing from the complaint writes an invalid token.
        # The assertion is on what must NOT appear: a presence check
        # catches one breaking, an absence check catches it DEGRADING.
        header = HEADER.replace(
            "INTENT — do the thing.",
            "INTENT — make the thing [PASSED] when it works.")
        n = self.lineno_of("", "[PASSED] when it works", header=header)
        v = self.sweep(
            f"- F1 [VERIFIED] record: corrects line {n} — basis: y\n",
            header=header)
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        complaint = next(x for x in v["violations"]
                         if x["code"] == "corrects-nothing")
        self.assertNotIn("{n}", complaint["text"], complaint)
        self.assertIn(f"corrects line {n}", complaint["text"], complaint)

    def test_a_bracketed_literal_does_not_satisfy_the_defang_presence(self):
        # 0.2.101 review, MAJOR 2: correcting_entry_defangs refuses a
        # correcting entry carrying its OWN literal via defang_text,
        # which is CASE-SENSITIVE, while the presence test runs over
        # correcting_body.lower() — so `[Pending]` passed the refusal
        # AND satisfied \bpending\b through the bracketed text itself.
        # The docstring's own third refusal states the opposite: the
        # match is word-anchored, "nor by a bracketed literal surviving
        # elsewhere on the line". This restores that stated reach.
        header = HEADER.replace(
            "INTENT — do the thing.",
            "INTENT — make the thing [PASSED] when it works.")
        n = self.lineno_of("", "[PASSED] when it works", header=header)
        bracketed = self.sweep(
            f"- F1 [VERIFIED] record: corrects line {n}, it reads "
            "[Passed] there — basis: y\n", header=header)
        self.assertEqual(bracketed["verdict"], "SWEEP_HOLDS", bracketed)
        self.assertIn("tag-literal-in-body",
                      self.violation_codes(bracketed), bracketed)
        # control, the sanctioned form: a real defang still clears, so
        # the arm above is the bracket being refused and not the route
        # having died
        defanged = self.sweep(
            f"- F1 [VERIFIED] record: corrects line {n}, the literal "
            "there reads passed — basis: y\n", header=header)
        self.assertEqual(defanged["verdict"], "SWEEP_CLEAN", defanged)


class TestHarvest2WriteSetPathField(RecordFixture):
    """begehung-harvest 2, finding 3 (tier2-without.md part 5/7): the
    write-set PATH FIELD got no positional lint, so a two-path line
    (`unit U2 write-set: a.py b.py`) read as one exotic filename that
    could intersect nothing, and an absolute spelling (`/abs/...`)
    read as a residue rather than a defect — both certified
    parallel-eligible by `waves`. Repair mirrors the existing
    write-set-near-miss declarator lint (c2c5baf), applied to the
    path field: whitespace inside it or a leading `/` lints
    `write-set-path-near-miss` and blocks waves/closure like any
    other CLOSURE_BLOCKING_CODES member. An INVALIDATED line is
    exempt (disposal commentary, e.g. `dead (mis-scoped)`, is not a
    second declared path — TestWaves.
    test_invalidated_write_set_path_dropped_leaves_unit_unplannable
    pins that the INVALIDATED case stays WAVES_COMPUTED)."""

    FOUR_UNIT_BODY = (
        "- F1 [VERIFIED] unit U1 write-set: src/app.py — basis: y\n"
        "- F2 [VERIFIED] unit U2 write-set: src/app.py src/util.py "
        "— basis: y\n"
        "- F3 [VERIFIED] unit U3 write-set: ./src/app.py — basis: y\n"
        "- F4 [VERIFIED] unit U4 write-set: /abs/repo/src/app.py "
        "— basis: y\n")

    def test_two_paths_on_one_line_lints(self):
        v = self.lint(self.FOUR_UNIT_BODY)
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS", v)
        codes = {viol["code"]: viol for viol in v["violations"]}
        self.assertIn("write-set-path-near-miss", codes, v)
        u2_line = self.lineno_of(self.FOUR_UNIT_BODY, "src/util.py")
        self.assertEqual(
            {viol["line"] for viol in v["violations"]
             if viol["code"] == "write-set-path-near-miss"},
            {u2_line, self.lineno_of(self.FOUR_UNIT_BODY, "/abs/repo")})

    def test_normalized_dot_slash_stays_clean(self):
        # U1/U3 collapse to the same normalized key and lint nothing —
        # the fix must not touch the case that already works
        v = self.lint("- F1 [VERIFIED] unit U1 write-set: src/app.py "
                      "— basis: y\n"
                      "- F3 [VERIFIED] unit U3 write-set: ./src/app.py "
                      "— basis: y\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN", v)

    def test_waves_halts_instead_of_certifying_colliding_units_parallel(self):
        v = self.waves(self.FOUR_UNIT_BODY)
        self.assertEqual(v["verdict"], "WAVES_RECORD_MALFORMED", v)

    def test_absolute_spelling_alone_lints(self):
        # the three-arm cross-confirmed class (dev-notes/
        # triage-three-arm-2026-08-15.md T4: WITH-B3 / WITHOUT-F10 /
        # SENTENCE-A4) merged into this defect — an absolute write-set
        # path, on its own (no colliding second unit), must lint too
        body = ("- F1 [VERIFIED] unit U1 write-set: /abs/repo/a.py "
                "— basis: y\n")
        v = self.lint(body)
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS", v)
        self.assertIn("write-set-path-near-miss", self.violation_codes(v))

    def test_invalidated_disposal_commentary_stays_exempt(self):
        # the existing TestWaves fixture's own shape, re-pinned at the
        # lint level: trailing prose after a dead write-set path is
        # not a second path
        body = ("- F2 [VERIFIED] unit U2 write-set: src/a.py "
                "— basis: design\n"
                "- F2 [INVALIDATED] unit U2 write-set: src/a.py dead "
                "(mis-scoped) — basis: F9\n")
        v = self.lint(body)
        self.assertEqual(v["verdict"], "LINT_CLEAN", v)


class TestHarvest2TrendWindow(RecordFixture):
    """begehung-harvest 2, finding 4 (tier2-without.md part 6/7): a
    VOID round's span was annexed by the round that follows it (prev
    only advanced at resolved A-lines), and bucket 1 always started
    at line 0, folding cycle-1's pre-attack investigation F-lines
    into the first round's count. Repair: every round's window opens
    at its OWN id's first [DISPATCHED] line rather than the previous
    round's resolution — VOID needs no special case (it is simply
    absent from the resolved-round list and opens no window), and the
    same anchor gives round 1 its own start."""

    ROUND_BODY = (
        "- A1 [DISPATCHED] attacker one — basis: brief\n"
        "- F1 [VERIFIED] finding one — basis: x\n"
        "- F2 [VERIFIED] finding two — basis: x\n"
        "- A1 [BIT] two findings — basis: report\n"
        "- A2 [DISPATCHED] attacker two — basis: brief\n"
        "- A2 [VOID] premise: wrong sha pinned — basis: desk\n"
        "- F3 [VERIFIED] desk re-derived one — basis: desk\n"
        "- F4 [VERIFIED] desk re-derived two — basis: desk\n"
        "- F5 [VERIFIED] desk re-derived three — basis: desk\n"
        "- A3 [DISPATCHED] attacker three — basis: brief\n"
        "- F6 [VERIFIED] finding three — basis: x\n"
        "- A3 [ZERO-DELTA] one finding — basis: report\n")

    def test_a_void_rounds_findings_are_not_annexed_by_its_successor(self):
        # probe 1: true attacker yield 2 -> 1, never 2 -> 4
        v = self.trend(self.ROUND_BODY)
        self.assertEqual(v["verdict"], "TREND_COMPUTED", v)
        self.assertEqual(v["rounds"], 2, v)
        self.assertEqual(v["counts"], [2, 1], v)
        self.assertEqual(v["trajectory"], "IMPROVING", v)

    def test_pre_attack_investigation_lines_never_inflate_round_one(self):
        # probe 2: the same true series survives 3 pre-attack F-lines
        # ahead of A1's own dispatch
        body = ("- F7 [VERIFIED] pre-attack investigation one — basis: x\n"
                "- F8 [VERIFIED] pre-attack investigation two — basis: x\n"
                "- F9 [VERIFIED] pre-attack investigation three "
                "— basis: x\n" + self.ROUND_BODY)
        v = self.trend(body)
        self.assertEqual(v["verdict"], "TREND_COMPUTED", v)
        self.assertEqual(v["counts"], [2, 1], v)
        self.assertEqual(v["trajectory"], "IMPROVING", v)


class TestHarvest2BrokenPipeVerdict(RecordFixture):
    """begehung-harvest 2, finding 5 (tier2-without.md part 7/7): a
    closed reader (`| head -1`) broke the one-verdict-line guarantee
    — the catch-all's own re-entry into finish()/emit() died on the
    same broken pipe, exit 0, no verdict line at all. Repair: emit()
    swallows a BrokenPipeError on an evidence line and remembers it;
    finish() falls back to a stderr-safe write and a defined exit
    code (3, USAGE_ERROR-class per SKILL.md's own 0/2/3 contract) —
    and redirects stdout to devnull first, since CPython's own
    interpreter-finalization flush hits the SAME broken pipe and
    would otherwise override the exit code with its hardcoded 120."""

    def test_a_closed_reader_still_gets_exactly_one_verdict_line(self):
        p = self.write_tracker(TestHarvest2WriteSetPathField.FOUR_UNIT_BODY)
        proc = subprocess.Popen(
            [sys.executable, str(SCRIPT), "waves", "--tracker", str(p)],
            cwd=self.dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        proc.stdout.close()   # closed before any read: guarantees EPIPE
        err = proc.stderr.read()
        proc.wait(timeout=10)
        self.assertEqual(proc.returncode, 3, err)
        lines = [l for l in err.decode("utf-8", "surrogateescape")
                .split("\n") if l.startswith(VERDICT_PREFIX)]
        self.assertEqual(len(lines), 1, err)
        self.assertIn('"verdict": "WAVES_RECORD_MALFORMED"', lines[0])


# ------------------------------------------------------------------- ES-1

HEAD_WITH_OPERATOR_BULLET = """# Run: test
Status: in-progress
Phase: investigate-design
Skill: statiker 0.2.49

INTENT — do the thing.
- V2 an operator bullet inside the head
1. F9 INVALIDATED a numbered head item
R1. a derived requirement

## Cycle 1
"""

# the defang boundary needs a BRACKETED literal, which ES-1 leaves
# firing everywhere — so it gets its own header
HEAD_WITH_UNDEFANGED_LITERAL = HEAD_WITH_OPERATOR_BULLET.replace(
    "- V2 an operator bullet inside the head",
    "- V2 the report came back [COMMITTED]")


class TestES1HeadRegionExclusion(RecordFixture):
    """ES-1 (R3-B3): the requirement-head region — file start to the
    first `## ` heading — parses NO entries: not the exact head, not
    the near-miss scan, not the signature scan. An operator bullet
    cannot brick the closure gate or mint a phantom entry."""

    def test_head_region_bullet_parses_no_entry_and_lints_nothing(self):
        # the settle's own red case: `- V2 …` in the head region — old
        # code parses a V-entry and lints tag-enum (plus basis-missing)
        v = self.lint("- F1 [VERIFIED] a fact — basis: y\n",
                      header=HEAD_WITH_OPERATOR_BULLET)
        self.assertEqual(v["verdict"], "LINT_CLEAN", v.get("violations"))

    def test_head_region_bullet_cannot_brick_the_closure(self):
        # E-B: U1 must be a KNOWN unit for closure --unit U1 to read
        # at all
        body = (CLOSED + "- D0 [INVALIDATED] unit U1 established "
                "(never dispatched) — basis: design\n")
        v = self.closure(body, unit="U1",
                         header=HEAD_WITH_OPERATOR_BULLET)
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")

    def test_head_region_entry_is_not_in_the_entry_set(self):
        # the phantom-entry half: the head bullet must not become the
        # latest line for V2, nor travel anywhere
        v = self.sweep("- F1 [VERIFIED] a fact — basis: y\n",
                       header=HEAD_WITH_OPERATOR_BULLET)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v.get("violations"))

    def test_quoted_lines_never_register_as_entries(self):
        # GREEN-AT-BASE (R1-B2 guard): the widened signature scan must
        # not reach into report quotes — a defanged block quoting an
        # entry line is not an entry
        v = self.lint("> Superseded — A3 quotes\n"
                      "> - D1 [COMMITTED] the report restated it\n"
                      "> F9 [INVALIDATED] and an unbulleted one\n")
        self.assertNotIn("entry-near-miss", self.violation_codes(v))

    def test_header_and_defang_lint_still_read_the_head_region(self):
        # the boundary ES-1 names untouched: Status/Phase parsing and
        # the whole-file defang lint are not excluded — an undefanged
        # literal in INTENT is the enforcement of the hand-defang duty
        bad = HEAD_WITH_UNDEFANGED_LITERAL.replace("Status: in-progress",
                                                   "Status: ready")
        v = self.lint("- F1 [VERIFIED] a fact — basis: y\n", header=bad)
        codes = self.violation_codes(v)
        self.assertIn("status-enum", codes)
        self.assertIn("tag-literal-in-body", codes,
                      "the head bullet's [COMMITTED] escaped defang lint")


# ------------------------------------------------------------------- ES-2

class TestES2LateIntent(RecordFixture):
    """ES-2 (R3-B2): a mid-run operator instruction lands at the
    record's END labeled `INTENT: `. The verdict LISTS those lines —
    the tool, not memory, is what verify's composition grades against."""

    def test_sweep_verdict_lists_the_late_intent_line(self):
        body = ("- F1 [VERIFIED] a fact — basis: y\n"
                "INTENT: also make it fast\n")
        v = self.sweep(body)
        self.assertEqual(v["late_intent"],
                         [self.lineno_of(body, "INTENT: also")])

    def test_closure_verdict_lists_the_late_intent_line(self):
        body = CLOSED + "INTENT: also make it fast\n"
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE")
        self.assertEqual(v["late_intent"],
                         [self.lineno_of(body, "INTENT: also")])

    def test_head_intent_is_not_a_late_intent(self):
        v = self.sweep("- F1 [VERIFIED] a fact — basis: y\n")
        self.assertEqual(v["late_intent"], [])

    def test_case_and_colon_slips_lint_as_near_miss(self):
        for slip in ("intent: also make it fast",
                     "Intent — also make it fast",
                     "INTENT also make it fast"):
            v = self.lint("- F1 [VERIFIED] a fact — basis: y\n"
                          + slip + "\n")
            self.assertIn("intent-near-miss", self.violation_codes(v),
                          f"{slip!r} registered as prose")

    def test_intent_prose_words_are_not_intent_lines(self):
        # GREEN-AT-BASE guard: the detection is a LEADING-token read
        v = self.lint("- F1 [VERIFIED] a fact — basis: y\n"
                      "intentional drift is the thing the head catches\n"
                      "the operator's intent: unchanged\n")
        self.assertNotIn("intent-near-miss", self.violation_codes(v))


# ------------------------------------------------------------------- ES-3

SUPERSEDED_SOURCE = (HEADER +
                     "- F1 [VERIFIED] kept entry — basis: y\n"
                     "> Superseded — A2 quotes\n"
                     "> quoted finding text\n"
                     ">\n"
                     "> more quote\n"
                     "## Superseded — legacy section\n"
                     "old landing prose\n"
                     "- F2 [VERIFIED] entry inside the section — basis: y\n"
                     "more legacy prose\n"
                     "## Cycle 2\n"
                     "- F3 [VERIFIED] the corrects target — basis: y\n"
                     "- F3 [VERIFIED] restated — basis: y\n")


class TestES3FilterBlanksInPlace(PinnedFixture):
    """ES-3 (R3-B1, supersedes the 0.2.46 header definition): the
    filter BLANKS the two Superseded species in place and emits NO
    header, so artifact line numbers EQUAL source line numbers by
    construction — a `corrects line <n>` token dereferences to the
    same text in either. The blanking metadata travels in the
    ARTIFACT_WRITTEN verdict fields instead."""

    def filtered(self):
        sha = self.committed_repo(SUPERSEDED_SOURCE)
        out = self.outdir() / "a.md"
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha", sha,
                               "--out", str(out)], cwd=str(self.dir)))
        self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN")
        return v, out.read_text()

    def test_every_surviving_line_keeps_its_source_line_number(self):
        # the red case the settle names: a token below a blanked block
        # must dereference to the same text in artifact and source
        v, text = self.filtered()
        src = SUPERSEDED_SOURCE.split("\n")
        art = text.split("\n")
        self.assertEqual(len(art), len(src), "the artifact changed length")
        for i, (s, a) in enumerate(zip(src, art), 1):
            self.assertIn(a, (s, ""),
                          f"line {i}: artifact {a!r} is neither the "
                          f"source line {s!r} nor a blank")
        n = next(i for i, l in enumerate(src, 1) if "corrects target" in l)
        self.assertEqual(art[n - 1], src[n - 1])

    def test_the_two_species_become_empty_lines(self):
        v, text = self.filtered()
        art = text.split("\n")
        src = SUPERSEDED_SOURCE.split("\n")
        for needle in ("> Superseded — A2 quotes", "quoted finding text",
                       "more quote", "## Superseded — legacy section",
                       "old landing prose", "more legacy prose"):
            i = next(i for i, l in enumerate(src, 1) if needle in l)
            self.assertEqual(art[i - 1], "",
                             f"{needle!r} was not blanked in place")

    def test_entries_inside_a_section_keep_their_own_line_numbers(self):
        v, text = self.filtered()
        art = text.split("\n")
        src = SUPERSEDED_SOURCE.split("\n")
        i = next(i for i, l in enumerate(src, 1)
                 if "entry inside the section" in l)
        self.assertEqual(art[i - 1], src[i - 1])

    def test_the_artifact_opens_with_the_source_own_first_line(self):
        # ES-3 kills the 0.2.46 header: no tool-emitted line at all
        v, text = self.filtered()
        self.assertEqual(text.split("\n")[0],
                         SUPERSEDED_SOURCE.split("\n")[0])

    def test_the_verdict_carries_the_blanking_metadata(self):
        v, text = self.filtered()
        self.assertEqual(v["source_tracker"], "t.md")
        self.assertEqual(v["blocks_blanked"], 1)
        self.assertEqual(v["sections_blanked"], 1)
        self.assertEqual(v["lines_blanked"], 7)
        self.assertEqual(v["lines_out"], v["lines_in"])
        self.assertIn("blank", v["form"].lower())


# --------------------------------------------------------------------- E-I

class TestEIPinned(PinnedFixture):
    """begehung-harvest triage T16 (SENTENCE-B1): an in-place status
    rewrite (`[PENDING]` edited to `[VERIFIED]` on its OWN line,
    never a new appended line) reads SWEEP_CLEAN — every positional
    gate reads the edited file as a clean record — while `git diff
    --stat <pin>` shows the edit as 1+/1-. `pinned` is the one check
    that cannot be fooled: the pinned version's bytes must be a
    PREFIX of the working tracker's, at the BYTE level (ES-9)."""

    def pinned(self, sha, tracker="t.md"):
        return self.verdict(tool(
            ["pinned", "--tracker", tracker, "--sha", sha], cwd=self.dir))

    def test_byte_identical_tracker_reads_append_only(self):
        sha = self.committed_repo(
            HEADER + "- F1 [PENDING] awaiting leg — basis: dispatched\n")
        self.assertEqual(self.pinned(sha)["verdict"], "PINNED_APPEND_ONLY")

    def test_genuine_append_reads_append_only(self):
        sha = self.committed_repo(
            HEADER + "- F1 [PENDING] awaiting leg — basis: dispatched\n")
        with (self.dir / "t.md").open("a") as f:
            f.write("- F1 [VERIFIED] leg returned clean — basis: report\n")
        self.assertEqual(self.pinned(sha)["verdict"], "PINNED_APPEND_ONLY")

    def test_in_place_status_rewrite_reads_rewritten(self):
        # B1's own red case: SWEEP_CLEAN over an edited file that
        # `git diff --stat` shows as 1+/1- — the one check `pinned`
        # exists to catch
        bad = "- F1 [PENDING] awaiting leg — basis: dispatched\n"
        n = self.lineno_of(bad, "[PENDING]")
        sha = self.committed_repo(HEADER + bad)
        (self.dir / "t.md").write_text(
            HEADER + "- F1 [VERIFIED] awaiting leg — basis: dispatched\n")
        v = self.pinned(sha)
        self.assertEqual(v["verdict"], "PINNED_REWRITTEN")
        self.assertEqual(v["first_divergent_line"], n)

    def test_a_stale_sha_is_pin_unreadable(self):
        self.committed_repo(HEADER + "- F1 [VERIFIED] x — basis: y\n")
        self.assertEqual(self.pinned("deadbeef")["verdict"], "PIN_UNREADABLE")

    # Release review 2026-08-15 B1: the whole-file byte prefix fired
    # on the header mutation SKILL.md itself mandates (Status/Phase
    # are the record's one mutable surface), and the header
    # divergence MASKED a real tag rewrite further down. The four
    # cases below pin the repaired predicate from both directions.

    def test_the_mandated_header_flip_reads_append_only(self):
        # red-first against the whole-file prefix: this read
        # PINNED_REWRITTEN with first_divergent_line 2 before the
        # exemption landed
        sha = self.committed_repo(
            HEADER + "- F1 [PENDING] awaiting leg — basis: dispatched\n")
        text = (self.dir / "t.md").read_text()
        text = text.replace("Status: in-progress", "Status: [READY]")
        text = text.replace("Phase: investigate-design",
                            "Phase: implement")
        (self.dir / "t.md").write_text(text)
        self.assertEqual(self.pinned(sha)["verdict"], "PINNED_APPEND_ONLY")

    def test_a_header_flip_does_not_mask_a_tag_rewrite(self):
        # red-first: before the exemption, this reported the Status
        # line as the divergence while the real rewrite sat below —
        # the promised evidence pointed at a non-defect
        bad = "- F1 [PENDING] awaiting leg — basis: dispatched\n"
        n = self.lineno_of(bad, "[PENDING]")
        sha = self.committed_repo(HEADER + bad)
        text = (self.dir / "t.md").read_text()
        text = text.replace("Status: in-progress", "Status: [READY]")
        text = text.replace("[PENDING]", "[VERIFIED]")
        (self.dir / "t.md").write_text(text)
        v = self.pinned(sha)
        self.assertEqual(v["verdict"], "PINNED_REWRITTEN")
        self.assertEqual(v["first_divergent_line"], n)
        self.assertNotIn("Status", v["evidence"])

    def test_a_nonmutable_header_line_rewrite_stays_rewritten(self):
        # the exemption is exactly two field lines — the Skill: line
        # is header but NOT mutable surface
        sha = self.committed_repo(
            HEADER + "- F1 [PENDING] awaiting leg — basis: dispatched\n")
        text = (self.dir / "t.md").read_text()
        (self.dir / "t.md").write_text(
            text.replace("Skill: statiker 0.2.33", "Skill: statiker 9.9.9"))
        self.assertEqual(self.pinned(sha)["verdict"], "PINNED_REWRITTEN")

    def test_the_mutable_field_leaving_its_line_reads_rewritten(self):
        # the exemption binds the field's PRESENCE at its position:
        # a Status: line replaced by arbitrary text is a rewrite,
        # not a permitted value change
        sha = self.committed_repo(
            HEADER + "- F1 [PENDING] awaiting leg — basis: dispatched\n")
        text = (self.dir / "t.md").read_text()
        (self.dir / "t.md").write_text(
            text.replace("Status: in-progress", "no field here anymore"))
        v = self.pinned(sha)
        self.assertEqual(v["verdict"], "PINNED_REWRITTEN")
        self.assertIn("left its line", v["evidence"])


class TestSt35PinnedRouteControl(PinnedFixture):
    """R1b (the control that records why the route changed): repairing
    a tracker's tripwire bind by editing the Budget header line IN
    PLACE still reads PINNED_REWRITTEN — the shape the pin predicate
    has always caught — while appending a `record: tripwire armed at
    <n>` entry reads PINNED_APPEND_ONLY. This arm must show NO
    movement: it is the evidence that st-35 moved the page to the tool
    (an appended entry) and not the tool to the page — the Budget line
    stays out of `pinned`'s mutable set, `_mutable_field_positions`
    untouched by this change."""

    def pinned(self, sha, tracker="t.md"):
        return self.verdict(tool(
            ["pinned", "--tracker", tracker, "--sha", sha], cwd=self.dir))

    def test_in_place_budget_repair_still_reads_rewritten(self):
        sha = self.committed_repo(HEADER_TRIPWIRE_ZERO)
        (self.dir / "t.md").write_text(
            HEADER_TRIPWIRE_ZERO.replace("tripwire 0", "tripwire 2"))
        self.assertEqual(self.pinned(sha)["verdict"], "PINNED_REWRITTEN")

    def test_appended_arming_entry_reads_append_only(self):
        sha = self.committed_repo(HEADER_TRIPWIRE_ZERO)
        with (self.dir / "t.md").open("a") as f:
            f.write("- F1 [VERIFIED] record: tripwire armed at 2 "
                    "— basis: desk\n")
        self.assertEqual(self.pinned(sha)["verdict"], "PINNED_APPEND_ONLY")


# --------- st-30(7): `pinned` resolves --sha once, mirroring `filter`

class TestSt30Item7PinnedResolvesShaOnce(PinnedFixture):
    """0.2.86 re-review, the `pinned` gap (P31's body scoped st-14
    item 1's resolve-once fix to filter alone; this is a new site of
    the same class): `pinned` echoed the raw --sha argument in its
    verdict's `sha` field — an abbreviated sha reached
    PINNED_APPEND_ONLY/PINNED_REWRITTEN unresolved, unlike filter's
    ARTIFACT_WRITTEN (st-14 item 1) and verify-gate, both of which
    already resolve via `git rev-parse --verify <sha>^{commit}` once.
    FIX mirrors filter's form exactly, added right after the existing
    `git show` read (PIN_UNREADABLE) succeeds: a ref that reads via
    `git show` but does not resolve to a commit takes filter's
    GIT_ERROR route, no `sha` field (st-30(4) — it never named a
    landed commit either). Red arm: an abbreviated sha was echoed raw
    in PINNED_APPEND_ONLY today; the full-sha control is unaffected
    both ways."""

    def pinned(self, sha, tracker="t.md"):
        return self.verdict(tool(
            ["pinned", "--tracker", tracker, "--sha", sha], cwd=self.dir))

    def test_abbreviated_sha_resolves_to_full_form(self):
        full_sha = self.committed_repo(
            HEADER + "- F1 [VERIFIED] only lock — basis: y\n")
        abbrev_sha = full_sha[:10]
        v = self.pinned(abbrev_sha)
        self.assertEqual(v["verdict"], "PINNED_APPEND_ONLY", v)
        self.assertEqual(v["sha"], full_sha, v)
        self.assertNotEqual(v["sha"], abbrev_sha, v)

    def test_full_sha_control_resolves_to_itself(self):
        full_sha = self.committed_repo(
            HEADER + "- F1 [VERIFIED] only lock — basis: y\n")
        v = self.pinned(full_sha)
        self.assertEqual(v["verdict"], "PINNED_APPEND_ONLY", v)
        self.assertEqual(v["sha"], full_sha, v)

    def test_abbreviated_sha_resolves_on_a_rewritten_tracker_too(self):
        bad = "- F1 [PENDING] awaiting leg — basis: dispatched\n"
        full_sha = self.committed_repo(HEADER + bad)
        (self.dir / "t.md").write_text(
            HEADER + "- F1 [VERIFIED] awaiting leg — basis: dispatched\n")
        v = self.pinned(full_sha[:10])
        self.assertEqual(v["verdict"], "PINNED_REWRITTEN", v)
        self.assertEqual(v["sha"], full_sha, v)

    def test_a_tree_ish_that_never_resolves_to_a_commit_is_a_git_error(self):
        # HEAD^{tree} reads fine via `git show` (PIN_UNREADABLE would
        # not fire) but is not a commit — filter's GIT_ERROR route,
        # per st-30(4) with no `sha` field
        self.committed_repo(HEADER + "- F1 [VERIFIED] x — basis: y\n")
        v = self.pinned("HEAD^{tree}")
        self.assertEqual(v["verdict"], "GIT_ERROR", v)
        self.assertNotIn("sha", v, v)


# -------------------------------------------------------------- P30 (verify)

class TestP30VerifyGate(PinnedFixture):
    """BACKLOG P30 (incident F121/F124, run-2 close): the desk is an
    unfrozen concurrent writer during a verify leg — nothing caught it
    committing INTO the same copy the leg was isolated-reading (F121's
    deviation replaced the unit transaction's collision check with the
    condition "this desk is the only writer in this copy", then broke
    exactly that). `verify-gate` is the repo-HEAD sibling of `pinned`'s
    tracker-text check: it compares the copy's current HEAD against a
    read-start sha the desk recorded at verify-leg dispatch."""

    def verify_gate(self, sha):
        return self.verdict(tool(
            ["verify-gate", "--tracker", str(self.dir / "t.md"), "--sha", sha],
            cwd=self.dir))

    def test_unmoved_head_is_clean(self):
        sha = self.committed_repo(HEADER)
        v = self.verify_gate(sha)
        self.assertEqual(v["verdict"], "VERIFY_COPY_CLEAN", v)
        self.assertEqual(v["read_sha"], sha)
        self.assertEqual(v["head_sha"], sha)

    def test_commit_landing_during_the_leg_grades_stale(self):
        # the F121 shape: the desk commits into the copy while the
        # isolated verify leg is reading it
        sha = self.committed_repo(HEADER)
        env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null",
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        (self.dir / "booking.txt").write_text("a mid-leg desk booking\n")
        for a in (["add", "booking.txt"], ["commit", "-m", "mid-leg booking"]):
            subprocess.run(["git", *a], cwd=self.dir, env=env,
                           capture_output=True, check=True)
        v = self.verify_gate(sha)
        self.assertEqual(v["verdict"], "VERIFY_COPY_STALE", v)
        self.assertEqual(v["read_sha"], sha)
        self.assertNotEqual(v["head_sha"], sha)
        self.assertEqual(len(v["commits"]), 1)
        self.assertIn("mid-leg booking", v["commits"][0]["subject"])
        self.assertIn("booking.txt", v["touched_paths"])

    def test_unresolvable_sha_is_a_git_error(self):
        self.committed_repo(HEADER)
        v = self.verify_gate("0" * 40)
        self.assertEqual(v["verdict"], "GIT_ERROR", v)

    def test_abbreviated_sha_on_unmoved_head_is_clean(self):
        # R8 (checkpoint review): the CLEAN comparison must resolve
        # --sha to its full form (verify.stdout) before comparing
        # against HEAD — an abbreviated sha never byte-equals HEAD's
        # own 40-char rev-parse output, so the raw-argument comparison
        # misgraded every abbreviated call STALE with empty evidence
        # (red today)
        sha = self.committed_repo(HEADER)
        short = sha[:7]
        v = self.verify_gate(short)
        self.assertEqual(v["verdict"], "VERIFY_COPY_CLEAN", v)
        self.assertEqual(v["read_sha"], sha, v)
        self.assertEqual(v["head_sha"], sha, v)


# ------------------------------------------------------------------- ES-4

class TestES4RepairPinsTagAndScope(RecordFixture):
    """ES-4 (R3-B4): a supersede-whole restatement carries the
    target's tag where the tag parsed AND the target's scope class
    where the scope opener parsed. A scope change through repair lints
    `repair-scope-change`, exactly as a tag change lints
    `repair-tag-change`: status and scope changes are ordinary new
    lines, never smuggled through a repair."""

    def test_scope_change_through_repair_lints(self):
        # the violated token is the TAG, so the scope opener parsed —
        # and the restatement moves `record:` bookkeeping to a unit
        bad = "- D5 [COMMITED] record: bookkeeping — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "[COMMITED]")
        body = (CLOSED + bad +
                f"- D5 [COMMITTED] unit U1 bookkeeping (corrects line "
                f"{n}) — basis: probe\n")
        self.assertIn("repair-scope-change",
                      self.violation_codes(self.lint(body)))

    def test_tag_change_through_repair_lints(self):
        # the violated token is the OPENER, so the tag parsed
        bad = "- D5 [COMMITTED] Record: bookkeeping — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "Record:")
        body = (CLOSED + bad +
                f"- D5 [INVALIDATED] record: bookkeeping (corrects line "
                f"{n}) — basis: probe\n")
        self.assertIn("repair-tag-change",
                      self.violation_codes(self.lint(body)))

    def test_faithful_restatement_lints_neither(self):
        bad = "- D5 [COMMITTED] Record: bookkeeping — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "Record:")
        body = (CLOSED + bad +
                f"- D5 [COMMITTED] record: bookkeeping (corrects line "
                f"{n}) — basis: probe\n")
        v = self.lint(body)
        self.assertEqual(v["verdict"], "LINT_CLEAN", v.get("violations"))

    def test_tag_is_free_where_the_violated_token_is_the_tag(self):
        # GREEN-AT-BASE boundary: the misspelled-tag repair is the
        # token's own reason for existing — pinning there would brick it
        bad = "- D2 [COMMITED] unit U1 the letter lands — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "[COMMITED]")
        body = (CLOSED + bad +
                f"- D2 [COMMITTED] unit U1 the letter lands (corrects "
                f"line {n}) — basis: probe\n")
        self.assertNotIn("repair-tag-change",
                         self.violation_codes(self.lint(body)))

    def test_scope_is_free_where_the_violated_token_is_the_opener(self):
        # GREEN-AT-BASE boundary: scope unparseable → the restatement's
        # scope is free by construction (ES-4's own sentence)
        bad = "- D5 [COMMITTED] Record: bookkeeping — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "Record:")
        body = (CLOSED + bad +
                f"- D5 [COMMITTED] unit U1 bookkeeping (corrects line "
                f"{n}) — basis: probe\n")
        self.assertNotIn("repair-scope-change",
                         self.violation_codes(self.lint(body)))

    def test_a_meant_void_restated_scoped_still_voids_and_lints(self):
        # ES-4's named danger direction, pinned explicitly: converting
        # a void into a dispatch is held by the closure rule (a
        # post-closure [INVALIDATED] line for an entry live at the
        # closure voids WHATEVER its opener), and the scope change
        # still lints
        bad = "- D1 [INVALIDATE] the premise died — basis: F9\n"
        n = self.lineno_of(CLOSED + bad, "[INVALIDATE]")
        body = (CLOSED + bad +
                f"- D1 [INVALIDATED] unit U1 the premise died (corrects "
                f"line {n}) — basis: F9\n")
        self.assertEqual(self.closure(body, unit="U1")["verdict"],
                         "CLOSURE_VOID")
        self.assertIn("repair-scope-change",
                      self.violation_codes(self.lint(body)))


# ------------------------------------------------------------------- ES-5

class TestES5ChainSemantics(RecordFixture):
    """ES-5 (R3-B5): supersession is one pass over the ORIGINAL entry
    set, so a token acts whether or not its carrying line is later
    superseded. The restatement of a superseded correcting line
    therefore carries exactly ONE token — the 0.2.48 re-carry clause
    is dead — and a multi-token line lints as its own violation."""

    def chain(self):
        """10 ← 20 ← 30: a violated line, its correcting line (itself
        violated), and the restatement of THAT."""
        bad1 = "- D2 [COMMITED] unit U1 the letter lands — basis: probe\n"
        n1 = self.lineno_of(CLOSED + bad1, "[COMMITED]")
        bad2 = (f"- D2 [COMMITTED] Unit U1 the letter lands (corrects "
                f"line {n1}) — basis: probe\n")
        n2 = self.lineno_of(CLOSED + bad1 + bad2, "Unit U1")
        return CLOSED + bad1 + bad2, n1, n2

    def test_one_pass_chain_needs_no_re_carry(self):
        # GREEN-AT-BASE (ES-5's own red case, already held by the
        # one-pass mechanism): line 10 stays superseded although the
        # line that superseded it is itself superseded, and the last
        # line carries ONE token
        head, n1, n2 = self.chain()
        body = (head +
                f"- D2 [COMMITTED] unit U1 the letter lands (corrects "
                f"line {n2}) — basis: probe\n")
        v = self.lint(body)
        self.assertEqual(v["verdict"], "LINT_CLEAN", v.get("violations"))
        self.assertEqual(self.closure(body, unit="U1")["verdict"],
                         "UNIT_DISPATCHABLE")

    def test_a_re_carried_second_token_lints(self):
        # the 0.2.48 re-carry clause, now a violation: one token per line
        head, n1, n2 = self.chain()
        body = (head +
                f"- D2 [COMMITTED] unit U1 the letter lands (corrects "
                f"line {n2}) (corrects line {n1}) — basis: probe\n")
        self.assertIn("multi-corrects-token",
                      self.violation_codes(self.lint(body)))

    def test_leading_zero_token_numbers_compare_as_integers(self):
        # GREEN-AT-BASE regression pin (ES-6's NIT2 half; probe at
        # base: `corrects line 011` already reached line 11)
        bad = "- D2 [COMMITED] unit U1 the letter lands — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "[COMMITED]")
        body = (CLOSED + bad +
                f"- D2 [COMMITTED] unit U1 the letter lands (corrects "
                f"line {n:03d}) — basis: probe\n")
        self.assertEqual(self.closure(body, unit="U1")["verdict"],
                         "UNIT_DISPATCHABLE")


# ------------------------------------------------------------------- ES-6

class TestES6OwnIdTargeting(RecordFixture):
    """ES-6 (R3-B6): the token reaches an earlier violated line naming
    the correcting line's OWN id, and an earlier violated line naming
    NO readable id — the id-misspelling class the token was built for;
    the correcting line's id claims it. A violated line readably
    naming a DIFFERENT id stays barred (the forgery direction)."""

    def test_token_reaches_a_line_naming_no_readable_id(self):
        # a stray quoted line outside any recognized Superseded block
        # carries a violation and no id at all — the vehicle here is
        # superseded-block-form, not tag-literal-in-body: the latter
        # is now OWNER-CONDITIONED (begehung-harvest 2, probe B —
        # TestHarvest2CorrectsReachClass) and no longer demonstrates
        # this class; every OTHER body-content code stays reachable
        # regardless of owner, which is what this test pins
        quoted = "> a stray quoted line outside any Superseded block\n"
        n = self.lineno_of(quoted, "stray quoted line")
        body = (quoted +
                f"- F7 [VERIFIED] record: corrects line {n} — basis: y\n")
        v = self.lint(body)
        self.assertEqual(v["verdict"], "LINT_CLEAN", v.get("violations"))

    def test_cross_id_target_stays_barred(self):
        # GREEN-AT-BASE boundary (the forgery direction ES-6 keeps):
        # a violated line READABLY naming another id is not claimable
        bad = "- D2 [COMMITED] unit U1 the letter lands — basis: probe\n"
        n = self.lineno_of(CLOSED + bad, "[COMMITED]")
        body = (CLOSED + bad +
                f"- F7 [VERIFIED] record: unrelated (corrects line {n}) "
                f"— basis: y\n")
        v = self.lint(body)
        self.assertIn("corrects-nothing", self.violation_codes(v))
        reason = next(x["text"] for x in v["violations"]
                      if x["code"] == "corrects-nothing")
        self.assertIn("D2", reason)

    def test_body_content_violation_sheds_and_the_target_keeps_its_entry(self):
        # the SITE split (ES-10's two forms): a body-content violation
        # leaves gate-read semantics sound, so the target keeps its
        # live entry and the correcting line is bookkeeping — it sheds
        # violations only, status untouched. At base the whole entry
        # was superseded, and the [PENDING] status vanished with it.
        bad = ("- F1 [PENDING] awaiting the leg, the report said "
               "[AUTO-ACCEPTED] — basis: dispatched\n")
        n = self.lineno_of(bad, "[PENDING] awaiting")
        body = (bad +
                f"- F1 [VERIFIED] record: corrects line {n} — basis: y\n")
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_HOLDS")
        codes = self.violation_codes(v)
        self.assertNotIn("tag-literal-in-body", codes,
                         "the bookkeeping line shed nothing")
        self.assertIn("pending-latest", codes,
                      "the bookkeeping line changed the entry's status")


# ------------------------------------------------------------------- ES-7

class TestES7Containment(PinnedFixture):
    """ES-7 (R3-B7): must-be-inside containment is decided on the REAL
    path — walk to the path's nearest EXISTING ancestor; the path is
    inside only when that ancestor's realpath sits inside (or equals)
    the repo top's realpath. As-named stays the operating spelling,
    `resolved_from` noted whenever the two differ. Must-be-outside
    paths are outside only when BOTH computations agree."""

    def test_tracker_resolving_outside_its_repo_halts(self):
        # REVERSES the attack-9 as-named containment this settle
        # replaces: a tracker named inside the repo whose real path
        # sits outside can never be pinned there
        outside = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, outside, True)
        (outside / "real.md").write_text(
            HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        os.symlink(str(outside / "real.md"), self.dir / "linked.md")
        v = self.verdict(tool(["lint", "--tracker",
                               str(self.dir / "linked.md")],
                              cwd=str(self.dir)))
        self.assertEqual(v["verdict"], "PATH_OUTSIDE_REPO")
        self.assertIn("resolved_from", v)
        self.assertIn(str(outside / "real.md"), v["resolved_from"]["real"])

    def test_rel_none_with_a_top_present_states_the_true_cause(self):
        # the 0.2.44 one-cause comment ("rel is None exactly when top
        # is") is DISPROVEN: this tracker sits in a repo and still
        # resolves out, and the message must not blame a missing repo
        outside = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, outside, True)
        (outside / "real.md").write_text(HEADER)
        os.symlink(str(outside / "real.md"), self.dir / "linked.md")
        v = self.verdict(tool(["lint", "--tracker",
                               str(self.dir / "linked.md")],
                              cwd=str(self.dir)))
        self.assertNotIn("no git repository", v["error"])
        self.assertIn("resolves outside", v["error"])

    def test_symlinked_ancestor_of_the_top_still_resolves_inside(self):
        # GREEN-AT-BASE boundary (attack-10 N4, preserved): the
        # ancestor probe must not re-break the link-spelled repo top
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, True)
        (base / "real" / "inner").mkdir(parents=True)
        os.symlink(str(base / "real"), str(base / "link"))
        real = base / "real" / "inner"
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=real,
                       env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"},
                       capture_output=True, check=True)
        (real / "t.md").write_text(HEADER + "- F1 [VERIFIED] x — basis: y\n")
        v = self.verdict(tool(["lint", "--tracker",
                               str(base / "link" / "inner" / "t.md")],
                              cwd=str(real)))
        self.assertEqual(v["verdict"], "LINT_CLEAN")

    def test_out_named_inside_a_repo_halts_even_when_it_resolves_out(self):
        # the must-be-outside direction: outside only when BOTH
        # computations agree. At base only the REAL side is checked,
        # so an --out spelled through an in-repo link landed under a
        # brief asserting tree == lock commit.
        sha = self.committed_repo(HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        target = self.outdir()
        os.symlink(str(target), self.dir / "linkout")
        p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                  "--out", str(self.dir / "linkout" / "a.md")],
                 cwd=str(self.dir))
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "ARTIFACT_IN_REPO")
        self.assertFalse((target / "a.md").exists(),
                         "halt must precede the write")

    # ------------------------------------------------ st-57
    # The as-named walk accepted ANY `.git` entry by existence, so a
    # stray or malformed one made the tool call a directory a repo
    # that git itself refuses. Observed live 2026-09-13: an empty
    # /tmp/.git made `filter` halt ARTIFACT_IN_REPO for a scratch path
    # under /tmp, while `git -C /tmp rev-parse --show-toplevel` said
    # "fatal: not a git repository". The attack forcing point writes
    # its pinned artifact outside every repo BY DESIGN, so a desk
    # whose scratch sits under such a path cannot dispatch an attack
    # round at all.
    #
    # The repair defers to git WITHOUT changing directory
    # (`rev-parse --resolve-git-dir`): a cwd-based read resolves the
    # path's links, which is the very spelling the as-named half
    # exists to check — so `--show-toplevel` would have fixed this
    # case by breaking the one
    # test_out_named_inside_a_repo_halts_even_when_it_resolves_out
    # guards. The last two tests here are the CONTROLS that keep the
    # repair from turning a fail-SAFE refusal fail-open.

    def test_an_empty_git_directory_above_the_out_path_is_not_a_repo(self):
        sha = self.committed_repo(HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        target = self.outdir()
        (target / ".git").mkdir()
        sub = target / "scratch"
        sub.mkdir()
        p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                  "--out", str(sub / "a.md")], cwd=str(self.dir))
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN",
                         "git refuses to call an empty .git a repository; "
                         "the tool must agree")
        self.assertTrue((sub / "a.md").exists())

    def test_a_dangling_git_file_above_the_out_path_is_not_a_repo(self):
        sha = self.committed_repo(HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        target = self.outdir()
        (target / ".git").write_text("gitdir: /nonexistent/nowhere\n")
        sub = target / "scratch"
        sub.mkdir()
        p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                  "--out", str(sub / "a.md")], cwd=str(self.dir))
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN")

    def test_a_linked_worktrees_git_FILE_above_the_out_path_still_halts(self):
        # CONTROL, green before and after: a linked worktree carries
        # `.git` as a FILE, not a directory. A repair that keyed on
        # directory-ness, or that resolved through the real path only,
        # would read this real repo as no repo and let the artifact
        # land inside a checkout.
        sha = self.committed_repo(HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        target = self.outdir()
        wt = target / "wt"
        subprocess.run(["git", "worktree", "add", "-q", "--detach",
                        str(wt), sha], cwd=self.dir,
                       env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"},
                       capture_output=True, check=True)
        # no worktree-remove cleanup: both the worktree and the repo
        # holding its registration are tmpdirs the fixture rmtrees,
        # and a cleanup registered here runs AFTER that teardown
        self.assertTrue((wt / ".git").is_file(), "fixture premise")
        sub = wt / "scratch"
        sub.mkdir()
        p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                  "--out", str(sub / "a.md")], cwd=str(self.dir))
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "ARTIFACT_IN_REPO")
        self.assertFalse((sub / "a.md").exists(),
                         "halt must precede the write")

    def test_out_naming_an_existing_directory_is_a_usage_error(self):
        # ES-11: IsADirectoryError routes USAGE_ERROR, consistent with
        # its missing-parent sibling — at base it died INTERNAL_ERROR
        sha = self.committed_repo(HEADER + "- F1 [VERIFIED] kept — basis: y\n")
        p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                  "--out", str(self.outdir())], cwd=str(self.dir))
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "USAGE_ERROR")
        self.assertEqual(p.returncode, 3)


# ------------------------------------------------------------------- ES-8

class TestES8PositionalLintSurfaces(RecordFixture):
    """ES-8 (0.2.48 definitions; R1-B1/R1-B2 and R2's stem-match seeds
    as negative cases): the signature scan replaces the opener
    enumeration (an enumerated set is open — `1)` and bullet-less
    id-openers escaped it), and hold classification is POSITIONAL —
    the word-search died in both its directions."""

    def kill(self, prefix):
        return f"{prefix} [INVALIDATED] the premise died — basis: probe\n"

    def test_bulletless_id_opener_lints_and_blocks(self):
        # R1-B2 / R3's open-set finding: no bullet at all
        body = CLOSED + self.kill("F9")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        self.assertIn("entry-near-miss", self.violation_codes(v))

    def test_paren_enumerator_opener_lints_and_blocks(self):
        body = CLOSED + self.kill("1) F9")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        self.assertIn("entry-near-miss", self.violation_codes(v))

    def test_bare_enum_word_is_an_adjacent_tag_literal(self):
        body = CLOSED + "F9 INVALIDATED the premise died — basis: probe\n"
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        self.assertIn("entry-near-miss", self.violation_codes(v))

    def test_prose_bullets_without_an_adjacent_tag_stay_legal(self):
        # GREEN-AT-BASE boundary the signature scan must not eat
        v = self.lint("- D1 [COMMITTED] x — basis: y\n"
                      "\n"
                      "  unit U1 landed: abc1234\n"
                      "\n"
                      "* an ordinary prose bullet\n"
                      "1. a numbered prose item\n"
                      "R5. a derived requirement line\n"
                      "- see the F-lines above for the basis\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN", v.get("violations"))

    def test_displaced_hold_colon_form_lints(self):
        # R2-N2's under-fire half: a `hold:` slip passed the word
        # search entirely and travelled as an ordinary amendment
        body = (CLOSED + "- D9 [AUTO-ACCEPTED] unit U2 gap: the operator "
                         "hold: approval — basis: F9\n")
        v = self.closure(body, unit="U2")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        self.assertIn("hold-form", self.violation_codes(v))

    def test_hold_colon_form_opening_any_body_lints(self):
        body = (CLOSED +
                "- D9 [AUTO-ACCEPTED] held: x.txt — basis: F9\n")
        v = self.closure(body, unit="U2")
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED")
        self.assertIn("hold-form", self.violation_codes(v))

    def test_backtick_quoted_hold_literal_is_exempt(self):
        # R2-N3's over-fire half, in its sharpest form: quoting the
        # literal is legal, and the word search barred the unit for it
        body = (CLOSED + "- D9 [AUTO-ACCEPTED] unit U2 the form is "
                         "`unit U2 held: ` — basis: F9\n")
        v = self.closure(body, unit="U2")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")

    def test_positional_hold_variants_still_lint(self):
        # GREEN-AT-BASE control the positional read must not lose
        for tail in ("HELD: x.txt", "held — x.txt", "holds: x.txt",
                     "Hold: x.txt"):
            body = (CLOSED +
                    f"- D9 [AUTO-ACCEPTED] unit U2 {tail} — basis: F9\n")
            v = self.closure(body, unit="U2")
            self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED", tail)
            self.assertIn("hold-form", self.violation_codes(v))

    def test_stem_match_negatives_stay_prose(self):
        # GREEN-AT-BASE (R2's booked stem-match seeds): the bare
        # colon-less word away from the hold position, `withheld:`,
        # and the opener stems in ordinary prose
        v = self.lint("- D9 [AUTO-ACCEPTED] unit U2 gap: the operator "
                      "withheld: approval — basis: F9\n"
                      "- D8 [COMMITTED] the answer was held back — "
                      "basis: y\n"
                      "- D7 [COMMITTED] record the verdict verbatim — "
                      "basis: y\n"
                      "- D6 [COMMITTED] unit tests pass — basis: y\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN", v.get("violations"))


# ------------------------------------------------------------------- ES-9

class TestES9ByteLevelEmit(RecordFixture):
    """ES-9 (0.2.46 N6; R1-B5; R2-B6's refuted probe settled the
    mechanism): verdict lines and quote output emit at the BYTE level,
    surrogateescape over the input's own bytes — a tool that re-spells
    a byte on output mints the second spelling the input rule exists
    to prevent."""

    BAD = b"\xff"

    def test_a_violation_text_carries_the_tracker_byte_verbatim(self):
        p = self.dir / "t.md"
        p.write_bytes(HEADER.encode() +
                      b"- F1 (VERIFIED) malformed caf" + self.BAD +
                      " — basis: y\n".encode())
        r = tool_bytes(["lint", "--tracker", str(p)], cwd=str(self.dir))
        self.assertIn(b"STATIKER-RECORD VERDICT:", r.stdout)
        self.assertIn(self.BAD, r.stdout,
                      "the verdict line re-spelled the tracker's own byte")

    def test_a_quote_block_round_trips_the_byte(self):
        r = tool_bytes(["quote", "--label", "A7 quotes"],
                       stdin_bytes=b"the report said caf" + self.BAD + b"\n")
        self.assertIn(self.BAD, r.stdout,
                      "quote mangled the byte before it reached the block")

    def quote(self, text):
        """(verdict, block lines) for one quote invocation, read at the
        byte level and split on NEWLINES ONLY — str.splitlines() breaks
        on the very characters the cases below are about, so a reader
        using it would itself see the fabricated lines they detect."""
        r = tool_bytes(["quote", "--label", "A7 quotes"],
                       stdin_bytes=text.encode())
        out = r.stdout.decode("utf-8", "surrogateescape")
        lines = out.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        heads = [l for l in lines if l.startswith(VERDICT_PREFIX)]
        self.assertEqual(len(heads), 1, f"stdout:\n{out}")
        return (json.loads(heads[0][len(VERDICT_PREFIX):]),
                [l for l in lines if not l.startswith(VERDICT_PREFIX)])

    def test_a_line_separator_quotes_as_one_line_and_survives(self):
        # U+2028 is a break to str.splitlines() and to nothing else:
        # quoting on it emits two body lines the report never held and
        # drops the character on the way, so the block the desk pastes
        # is text the report does not contain
        v, block = self.quote("alpha\u2028beta\n")
        self.assertEqual(block[1:], ["> alpha\u2028beta"], block)
        self.assertEqual(v["lines"], 2, v)
        self.assertIn("\u2028", v["block"])

    def test_a_form_feed_quotes_as_one_line_and_survives(self):
        v, block = self.quote("alpha\x0cbeta\n")
        self.assertEqual(block[1:], ["> alpha\x0cbeta"], block)
        self.assertEqual(v["lines"], 2, v)

    def test_the_fixture_reader_survives_a_separator_in_the_block(self):
        # the suite's own verdict reader is a CONSUMER of the record's
        # line rule: a verdict line carries the input's characters
        # verbatim (ensure_ascii=False), so a reader breaking on U+2028
        # severs the JSON it is about to parse — the defect the cases
        # above test for, one level up in the instrument itself
        v = self.verdict(tool(["quote", "--label", "A7 quotes"],
                              stdin_text="alpha\u2028beta\n"))
        self.assertEqual(v["verdict"], "QUOTE_BLOCK")
        self.assertIn("\u2028", v["block"])
        self.assertEqual(v["lines"], 2, v)

    def test_a_tab_is_untouched_by_the_line_rule(self):
        # the control: a tab breaks no line under either rule, so this
        # case reads the same in both worlds — an assertion that moved
        # with the defect would say nothing about the two above
        v, block = self.quote("alpha\tbeta\n")
        self.assertEqual(block[1:], ["> alpha\tbeta"], block)
        self.assertEqual(v["lines"], 2, v)


# ------------------------------------------------------------------ ES-10

class TestES10RepairFieldPerViolation(RecordFixture):
    """ES-10 (0.2.48): every violation names the repair form its SITE
    takes — the desk composes from the verdict, never from memory."""

    def test_a_machine_token_violation_names_supersede_whole(self):
        v = self.lint("- D2 [COMMITED] unit U1 the letter lands — "
                      "basis: probe\n")
        viol = next(x for x in v["violations"] if x["code"] == "tag-enum")
        self.assertTrue(viol["repair"].startswith("supersede-whole:"),
                        viol["repair"])
        self.assertIn(f"corrects line {viol['line']}", viol["repair"])

    def test_a_body_content_violation_names_bookkeeping(self):
        v = self.lint("- F1 [VERIFIED] the [PENDING] tag rides here — "
                      "basis: y\n")
        viol = next(x for x in v["violations"]
                    if x["code"] == "tag-literal-in-body")
        self.assertTrue(viol["repair"].startswith("bookkeeping:"),
                        viol["repair"])
        self.assertIn(f"corrects line {viol['line']}", viol["repair"])

    def test_every_violation_carries_a_repair_field(self):
        body = ("- D2 [COMMITED] unit U1 the letter lands — basis: probe\n"
                "- F1 [VERIFIED] the [PENDING] tag rides here — basis: y\n"
                "- F2 [PENDING] awaiting a leg — basis: dispatched\n"
                "- F3 [INVALIDATED] clause a dead — basis: F9\n"
                "- F4 [VERIFIED] no basis slot at all\n"
                "* D4 [COMMITTED] bullet near-miss — basis: probe\n")
        v = self.sweep(body, header="# Run: t\nStatus: ready\n\n## Cycle 1\n")
        self.assertEqual(v["verdict"], "SWEEP_HOLDS")
        for viol in v["violations"]:
            self.assertIn("repair", viol, viol)
            self.assertTrue(viol["repair"], viol)


# ------------------------------------------------ E-A: verdicts carry reach

class TestEAVerdictReach(RecordFixture):
    """begehung-harvest F1/A1/B2/B3(no)/B6: no verdict of any subcommand
    reported how many entries it parsed, so a gate examining zero
    entries returned exactly what one examining a clean tracker
    returns. `entries`/`head_boundary` now ride every tracker-parsing
    verdict; `r_lines` rides sweep/closure's; lint prints an evidence
    line off the tag contract's own tracker-location convention."""

    NO_HEADING_HEADER = ("# Run: test\n"
                         "Status: in-progress\n"
                         "Phase: investigate-design\n"
                         "Skill: statiker 0.2.33\n\n"
                         "INTENT — do the thing.\n\n")

    HEADING_WITH_ENTRY_ABOVE = ("# Run: test\n"
                                "Status: in-progress\n"
                                "Phase: investigate-design\n"
                                "Skill: statiker 0.2.33\n\n"
                                "INTENT — do the thing.\n\n"
                                "- F1 [PENDING] awaiting a leg — "
                                "basis: dispatched\n\n"
                                "## Cycle 1\n")

    def test_no_heading_at_all_reports_entries_zero_not_bare_clean(self):
        # F1's exact probe: a live [PENDING] entry, no `## ` heading
        # anywhere in the file — the whole file is head region, the
        # entry parses as nothing, and the gate used to return bare
        # SWEEP_CLEAN/LINT_CLEAN indistinguishable from a genuinely
        # clean, fully-examined tracker.
        body = "- F1 [PENDING] awaiting a leg — basis: dispatched\n"
        sv = self.sweep(body, header=self.NO_HEADING_HEADER)
        self.assertEqual(sv["verdict"], "SWEEP_CLEAN")
        self.assertEqual(sv["entries"], 0)
        lv = self.lint(body, header=self.NO_HEADING_HEADER)
        self.assertEqual(lv["verdict"], "LINT_CLEAN")
        self.assertEqual(lv["entries"], 0)
        wv = self.waves(body, header=self.NO_HEADING_HEADER)
        self.assertEqual(wv["verdict"], "WAVES_COMPUTED")
        self.assertEqual(wv["entries"], 0)

    def test_entry_above_the_heading_reports_entries_zero_and_evidence(self):
        # same defect, heading present but the entry sits above it —
        # F1's second byte-identical variant.
        p = tool(["sweep", "--tracker",
                 str(self.write_tracker("", header=self.HEADING_WITH_ENTRY_ABOVE))],
                cwd=self.dir)
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")
        self.assertEqual(v["entries"], 0)
        self.assertIn("entry-shaped line in the head region", p.stdout)
        self.assertIn("F1", p.stdout)

    def test_heading_present_control_unchanged(self):
        # the ordinary case — same entry, BELOW the heading — keeps its
        # existing SWEEP_HOLDS behavior; only the reach fields are new
        v = self.sweep("- F1 [PENDING] awaiting a leg — basis: dispatched\n")
        self.assertEqual(v["verdict"], "SWEEP_HOLDS")
        self.assertEqual(v["entries"], 1)
        self.assertEqual({viol["code"] for viol in v["violations"]},
                         {"pending-latest"})

    def test_head_boundary_names_the_first_heading_line(self):
        v = self.sweep("- F1 [VERIFIED] a fact — basis: cmd output\n")
        boundary = self.lineno_of("", "## Cycle 1")
        self.assertEqual(v["head_boundary"], boundary)

    def test_head_boundary_past_end_of_file_when_no_heading_exists(self):
        body = "prose only, no entries\n"
        v = self.sweep(body, header=self.NO_HEADING_HEADER)
        total_lines = len((self.NO_HEADING_HEADER + body).split("\n")) - 1
        self.assertEqual(v["head_boundary"], total_lines + 1)

    def test_r_lines_counted_on_sweep_and_closure_only(self):
        header = ("# Run: test\n"
                  "Status: in-progress\n"
                  "Phase: investigate-design\n"
                  "Skill: statiker 0.2.33\n\n"
                  "INTENT — do the thing.\n\n"
                  "R1. the first requirement\n"
                  "R2. the second requirement\n"
                  "- an operator bullet, not an R-line\n\n"
                  "## Cycle 1\n")
        body = ("- D1 [COMMITTED] the design — basis: probe\n"
               "- A1 [DISPATCHED] round 1 — basis: brief\n"
               "- A1 [ZERO-DELTA] clean return — basis: report\n")
        sv = self.sweep(body, header=header)
        self.assertEqual(sv["r_lines"], 2)
        cv = self.closure(body, header=header)
        self.assertEqual(cv["r_lines"], 2)
        lv = self.lint(body, header=header)
        self.assertNotIn("r_lines", lv)
        wv = self.waves(body, header=header)
        self.assertNotIn("r_lines", wv)

    def test_dash_led_r_line_does_not_count(self):
        # SKILL.md: numbered `R<n>.`, never dash-led `- R<n>` (the
        # amendment form) — the two must not collapse into one count
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n\n"
                  "INTENT — x.\n\n- R1 dash-led, not a requirement line\n\n"
                  "## Cycle 1\n")
        v = self.sweep("- F1 [VERIFIED] a fact — basis: y\n", header=header)
        self.assertEqual(v["r_lines"], 0)

    def test_lint_flags_a_tracker_path_outside_clippy_runs(self):
        # the RecordFixture tracker (t.md at the repo root) is exactly
        # this case — every existing lint call already exercises it;
        # this test names the evidence line explicitly (B6)
        v = self.lint("- F1 [VERIFIED] a fact — basis: y\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN")
        p = tool(["lint", "--tracker",
                 str(self.write_tracker("- F1 [VERIFIED] a fact — basis: y\n"))],
                cwd=self.dir)
        self.assertIn("tracker path not under .clippy/runs/", p.stdout)

    def test_lint_silent_on_a_tracker_under_clippy_runs(self):
        runs_dir = self.dir / ".clippy" / "runs"
        runs_dir.mkdir(parents=True)
        p = runs_dir / "t.md"
        p.write_text(HEADER + "- F1 [VERIFIED] a fact — basis: y\n")
        result = tool(["lint", "--tracker", str(p)], cwd=self.dir)
        self.assertNotIn("tracker path not under", result.stdout)
        self.assertEqual(self.verdict(result)["verdict"], "LINT_CLEAN")


# ---------------------------- E-L: requirement-head boundary survival

class TestELRequirementHeadBoundary(RecordFixture):
    """E-L (BACKLOG, provenance relay 1 / cycle-12 resume report,
    desk-executed, tool source verified at the meta desk): a
    production tracker's `## Requirement head` heading IS the file's
    first `## ` heading, so the old rule (head region = file start to
    the first `## ` heading) stops the head AT that heading — the
    requirements sitting below it read r_lines: 0 and parse as
    malformed entries. Fixed rule: a first heading whose title is
    `Requirement head` (case-insensitive exact title) does not
    terminate the head region — it extends through to the NEXT `## `
    heading (or EOF); any other first heading keeps the current
    boundary."""

    REQUIREMENT_HEAD_TRACKER = (
        "# Run: test\n"
        "Status: in-progress\n"
        "Phase: investigate-design\n"
        "Skill: statiker 0.2.33\n\n"
        "## Requirement head\n\n"
        "INTENT — do the thing.\n\n"
        "R1. the first requirement\n"
        "R2. the second requirement\n\n"
        "## Cycle 1\n")

    def test_r_lines_survive_a_leading_requirement_head_heading(self):
        body = "- F1 [VERIFIED] a fact — basis: cmd output\n"
        v = self.sweep(body, header=self.REQUIREMENT_HEAD_TRACKER)
        self.assertEqual(v["r_lines"], 2, v)
        boundary = self.lineno_of(body, "## Cycle 1",
                                  header=self.REQUIREMENT_HEAD_TRACKER)
        self.assertEqual(v["head_boundary"], boundary, v)

    def test_closure_r_lines_survive_too(self):
        v = self.closure("- A1 [DISPATCHED] round 1 — basis: brief\n"
                         "- A1 [ZERO-DELTA] clean return — basis: report\n",
                         header=self.REQUIREMENT_HEAD_TRACKER)
        self.assertEqual(v["r_lines"], 2, v)

    def test_case_insensitive_title_match(self):
        header = self.REQUIREMENT_HEAD_TRACKER.replace(
            "## Requirement head", "## REQUIREMENT HEAD")
        v = self.sweep("- F1 [VERIFIED] a fact — basis: cmd output\n",
                       header=header)
        self.assertEqual(v["r_lines"], 2, v)

    def test_any_other_first_heading_keeps_current_boundary(self):
        # control: an ordinary first heading (not "Requirement head")
        # still stops the head region AT the heading — unchanged
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n\n"
                  "## Not A Requirement Head\n\n"
                  "R1. a requirement below an unrelated heading\n\n"
                  "## Cycle 1\n")
        v = self.sweep("- F1 [VERIFIED] a fact — basis: cmd output\n",
                       header=header)
        self.assertEqual(v["r_lines"], 0, v)

    def test_no_further_heading_extends_head_to_eof(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\nSkill: statiker 0.2.33\n\n"
                  "## Requirement head\n\n"
                  "R1. the only requirement\n\n")
        body = ""
        v = self.sweep(body, header=header)
        total_lines = len((header + body).split("\n")) - 1
        self.assertEqual(v["r_lines"], 1, v)
        self.assertEqual(v["head_boundary"], total_lines + 1, v)


# --------------------------------------------- E-E: four one-shape fixes

class TestEESmallFixes(RecordFixture):
    """begehung-harvest F11 / WITH-B4 / A5 / C1."""

    def _git(self, *a, cwd=None):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null",
              "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
              "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        return subprocess.run(["git", *a], cwd=cwd or self.dir, env=env,
                              capture_output=True, text=True, check=True)

    # (1) F11: ARTIFACT_WRITTEN carries the tracker's newest commit
    # beside the given sha — a field, never a gate.
    def test_filter_names_the_tracker_newest_commit_beside_a_stale_sha(self):
        self._git("init", "-b", "main")
        p = self.dir / "t.md"
        p.write_text(HEADER + "- F1 [VERIFIED] first lock — basis: y\n")
        self._git("add", "t.md")
        self._git("commit", "-m", "lock 1")
        stale_sha = self._git("rev-parse", "HEAD").stdout.strip()
        p.write_text(HEADER + "- F1 [VERIFIED] first lock — basis: y\n"
                              "- F2 [VERIFIED] second lock — basis: y\n")
        self._git("add", "t.md")
        self._git("commit", "-m", "lock 2")
        newest_sha = self._git("rev-parse", "HEAD").stdout.strip()
        out_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(out_tmp.cleanup)
        out = Path(out_tmp.name) / "artifact.md"
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha",
                              stale_sha, "--out", str(out)], cwd=self.dir))
        self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN")
        self.assertEqual(v["sha"], stale_sha)
        self.assertEqual(v["newest_commit"], newest_sha)
        self.assertNotEqual(v["sha"], v["newest_commit"])

    def test_filter_at_the_newest_commit_names_itself(self):
        self._git("init", "-b", "main")
        p = self.dir / "t.md"
        p.write_text(HEADER + "- F1 [VERIFIED] only lock — basis: y\n")
        self._git("add", "t.md")
        self._git("commit", "-m", "lock")
        sha = self._git("rev-parse", "HEAD").stdout.strip()
        out_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(out_tmp.cleanup)
        out = Path(out_tmp.name) / "artifact.md"
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha", sha,
                              "--out", str(out)], cwd=self.dir))
        self.assertEqual(v["newest_commit"], sha)

    # (2) WITH-B4: a gap-filling NEW id lints (evidence only); an
    # ordinary status-change reuse of an existing id does not.
    def test_gap_filling_new_id_below_class_max_lints(self):
        body = ("- D1 [COMMITTED] first — basis: probe\n"
               "- D5 [COMMITTED] fifth, skipping ahead — basis: probe\n"
               "- D3 [COMMITTED] a NEW id filling the gap — basis: probe\n")
        p = tool(["lint", "--tracker", str(self.write_tracker(body))],
                 cwd=self.dir)
        self.assertIn("gap-filling id D3", p.stdout)
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "LINT_CLEAN")  # evidence, not a hold

    def test_ordinary_status_change_reuse_does_not_lint(self):
        body = ("- D1 [PENDING] first — basis: probe\n"
               "- D2 [COMMITTED] second — basis: probe\n"
               "- D1 [COMMITTED] first, resolved — basis: probe\n")
        p = tool(["lint", "--tracker", str(self.write_tracker(body))],
                 cwd=self.dir)
        self.assertNotIn("gap-filling", p.stdout)

    def test_gap_filling_is_scoped_per_class(self):
        # D3 after D5 is gap-filling for D; F3 is class F's own FIRST
        # id and must not trip on D's unrelated maximum
        body = ("- D1 [COMMITTED] x — basis: y\n"
               "- D5 [COMMITTED] x — basis: y\n"
               "- F3 [VERIFIED] class F's own first F3 — basis: y\n")
        p = tool(["lint", "--tracker", str(self.write_tracker(body))],
                 cwd=self.dir)
        self.assertNotIn("gap-filling id F3", p.stdout)

    # (3) A5: an unwritable --out routes USAGE_ERROR like its two
    # siblings (missing parent, --out naming a directory) — not
    # INTERNAL_ERROR.
    @unittest.skipIf(os.name != "posix" or (hasattr(os, "geteuid")
                     and os.geteuid() == 0),
                     "permission bits are not enforced for root")
    def test_filter_unwritable_out_is_a_usage_error(self):
        self._git("init", "-b", "main")
        p = self.dir / "t.md"
        p.write_text(HEADER + "- F1 [VERIFIED] x — basis: y\n")
        self._git("add", "t.md")
        self._git("commit", "-m", "lock")
        sha = self._git("rev-parse", "HEAD").stdout.strip()
        out_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(out_tmp.cleanup)
        out_dir = Path(out_tmp.name) / "ro"
        out_dir.mkdir()
        out_dir.chmod(0o555)
        self.addCleanup(out_dir.chmod, 0o755)
        out = out_dir / "artifact.md"
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha", sha,
                              "--out", str(out)], cwd=self.dir))
        self.assertEqual(v["verdict"], "USAGE_ERROR")

    # (4) C1: the stale "no literal write-set record-line form" NOTE is
    # gone from the module docstring; the form is stated normative
    def test_docstring_no_longer_disclaims_the_write_set_form(self):
        # st-83 (2026-09-15): this read the WHOLE FILE while claiming a
        # property of the MODULE DOCSTRING, so it fired on any author
        # who wrote the phrase anywhere in the file — measured, on
        # st-71's unrelated `correcting_entry_defangs` docstring. The
        # predicate is now anchored to the docstring's own extent via
        # ast, never a line count or offset, which would drift on the
        # next edit above it. The live must-not-move control sits in
        # the file itself: `correcting_entry_defangs` legitimately
        # contains the phrase and this test stays green.
        text = SCRIPT.read_text()
        docstring = ast.get_docstring(ast.parse(text)) or ""
        self.assertNotIn("no literal", docstring)
        self.assertIn("record-line form is normative in", text)
        flat = " ".join(text.split())
        self.assertIn('(Implementation, "write-set: <path> — basis: '
                      '<the unit enumeration>")', flat)
        self.assertIn('(Stop rule, "lock-set: <path> — basis: <the entry '
                      'that produced it>")', flat)


# ---------------- st-14 (1): filter resolves --sha to its full commit
# ---------------- form before emitting it

class TestSt14FilterResolvesShaBeforeEmitting(RecordFixture):
    """st-14 item (1) (ITEMS.md, amended-done-criterion 2026-09-11;
    P31 remainder): `filter`'s ARTIFACT_WRITTEN verdict carried the
    RAW --sha argument verbatim — an abbreviated or otherwise
    non-canonical spelling reached the artifact's own provenance
    field unresolved, though the tool already reads the tracker's
    history at that sha and could resolve it once. FIX: resolve --sha
    via `git rev-parse --verify <sha>^{commit}` ONCE (the verify-gate
    form, cmd_verify_gate) and emit the resolved full sha, never the
    raw argument. Red arm: an abbreviated sha reaches ARTIFACT_WRITTEN
    unresolved today; the already-full-length control is unaffected
    either way (a full sha resolves to itself)."""

    def _git(self, *a, cwd=None):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null",
              "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
              "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        return subprocess.run(["git", *a], cwd=cwd or self.dir, env=env,
                              capture_output=True, text=True, check=True)

    def test_abbreviated_sha_resolves_to_full_form(self):
        self._git("init", "-b", "main")
        p = self.dir / "t.md"
        p.write_text(HEADER + "- F1 [VERIFIED] only lock — basis: y\n")
        self._git("add", "t.md")
        self._git("commit", "-m", "lock")
        full_sha = self._git("rev-parse", "HEAD").stdout.strip()
        abbrev_sha = full_sha[:10]
        out_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(out_tmp.cleanup)
        out = Path(out_tmp.name) / "artifact.md"
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha",
                              abbrev_sha, "--out", str(out)], cwd=self.dir))
        self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)
        self.assertEqual(v["sha"], full_sha, v)
        self.assertNotEqual(v["sha"], abbrev_sha, v)

    def test_full_sha_control_resolves_to_itself(self):
        self._git("init", "-b", "main")
        p = self.dir / "t.md"
        p.write_text(HEADER + "- F1 [VERIFIED] only lock — basis: y\n")
        self._git("add", "t.md")
        self._git("commit", "-m", "lock")
        full_sha = self._git("rev-parse", "HEAD").stdout.strip()
        out_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(out_tmp.cleanup)
        out = Path(out_tmp.name) / "artifact.md"
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha",
                              full_sha, "--out", str(out)], cwd=self.dir))
        self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)
        self.assertEqual(v["sha"], full_sha, v)


# --------- st-30(4): no halt verdict carries `sha`/`shas` unless the
# --------- value names LANDED commits

class TestSt30Item4NoShaFieldOnUnresolvedHalts(RecordFixture):
    """0.2.86 re-review finding 4: the page's override (the page at tag pre-radical-2026-11-06 (The tools,
    "every route: a halt verdict carrying a `shas` or `sha` field has"))
    routes ANY halt verdict carrying a `sha`/`shas` field as
    LANDED commits (HALT_RESIDUE_PERSISTS-shaped handling). filter's
    new GIT_ERROR carried `sha` for an UNRESOLVED --sha argument — the
    reviewer named it, and the same shape already existed in
    PIN_UNREADABLE (both filter's and pinned's) and verify-gate's
    GIT_ERROR: enumerated across every `finish(` call in the module
    (desk grep), these four are every HALT verdict (non-zero exit)
    carrying `sha`; no `finish(` call anywhere carries `shas`
    (plural). FIX: drop `sha` from all four — the value never resolved
    at the point each one fires, so it never names a landed commit.
    KEPT: `pinned`'s PINNED_REWRITTEN halt, whose `sha` resolves
    successfully (a prior `git show` on it already succeeded) before
    the halt fires — it DOES name a landed commit, the case the page's
    override is for. `ARTIFACT_WRITTEN` and `PINNED_APPEND_ONLY`
    (proceed verdicts, exit 0) are out of scope — the rule binds
    halts.

    Neither the page nor any test in this suite reads `sha` off a
    GIT_ERROR/PIN_UNREADABLE verdict as an input (checked: this file's
    only `v["sha"]` reads target ARTIFACT_WRITTEN and PINNED_REWRITTEN;
    the page at tag pre-radical-2026-11-06 (The tools, "route applying (the catch-all: TRACKER_UNREADABLE,")
    names these verdict classes generically, never
    dereferencing their `sha` field) — so dropping it here is not a
    halt-item-4 gap.

    Red arm: `filter --sha 'HEAD^{tree}'` gave a `sha` field on
    GIT_ERROR before the fix (a tree resolves for `git show` but not
    for `rev-parse --verify ...^{commit}`); one test per dropped
    site, each a reachable CLI invocation."""

    def _git(self, *a, cwd=None):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null",
              "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
              "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        return subprocess.run(["git", *a], cwd=cwd or self.dir, env=env,
                              capture_output=True, text=True, check=True)

    def _committed_tracker(self):
        p = self.dir / "t.md"
        p.write_text(HEADER + "- F1 [VERIFIED] only lock — basis: y\n")
        self._git("add", "t.md")
        self._git("commit", "-m", "lock")

    def test_filter_git_error_on_a_tree_carries_no_sha(self):
        self._committed_tracker()
        out_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(out_tmp.cleanup)
        out = Path(out_tmp.name) / "artifact.md"
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha",
                              "HEAD^{tree}", "--out", str(out)], cwd=self.dir))
        self.assertEqual(v["verdict"], "GIT_ERROR", v)
        self.assertNotIn("sha", v, v)

    def test_filter_pin_unreadable_carries_no_sha(self):
        self._committed_tracker()
        out_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(out_tmp.cleanup)
        out = Path(out_tmp.name) / "artifact.md"
        v = self.verdict(tool(["filter", "--tracker", "t.md", "--sha",
                              "deadbeef", "--out", str(out)], cwd=self.dir))
        self.assertEqual(v["verdict"], "PIN_UNREADABLE", v)
        self.assertNotIn("sha", v, v)

    def test_pinned_pin_unreadable_carries_no_sha(self):
        self._committed_tracker()
        v = self.verdict(tool(
            ["pinned", "--tracker", "t.md", "--sha", "deadbeef"],
            cwd=self.dir))
        self.assertEqual(v["verdict"], "PIN_UNREADABLE", v)
        self.assertNotIn("sha", v, v)

    def test_verify_gate_git_error_carries_no_sha(self):
        self._committed_tracker()
        v = self.verdict(tool(
            ["verify-gate", "--tracker", "t.md", "--sha", "0" * 40],
            cwd=self.dir))
        self.assertEqual(v["verdict"], "GIT_ERROR", v)
        self.assertNotIn("sha", v, v)

    def test_pinned_rewritten_still_carries_sha_control(self):
        # control: a halt whose sha DID resolve (PINNED_REWRITTEN)
        # keeps the field — it names a landed commit
        bad = "- F1 [PENDING] awaiting leg — basis: dispatched\n"
        sha = self._committed_tracker_with(HEADER + bad)
        (self.dir / "t.md").write_text(
            HEADER + "- F1 [VERIFIED] awaiting leg — basis: dispatched\n")
        v = self.verdict(tool(
            ["pinned", "--tracker", "t.md", "--sha", sha], cwd=self.dir))
        self.assertEqual(v["verdict"], "PINNED_REWRITTEN", v)
        self.assertEqual(v["sha"], sha, v)

    def _committed_tracker_with(self, text):
        (self.dir / "t.md").write_text(text)
        self._git("add", "t.md")
        self._git("commit", "-m", "lock")
        return self._git("rev-parse", "HEAD").stdout.strip()


# ---------------------------------------- E-B: unknown --unit halts

class TestEBUnitUnknown(RecordFixture):
    """begehung-harvest triage T2 (WITHOUT-F2, attack-8 N3's referent
    half): closure --unit consulted no known-unit set — an id the
    record never scoped (a mistyped digit) fell through every
    predicate and read UNIT_DISPATCHABLE, silently clearing a hold on
    the REAL unit under the wrong id. known_units_of (shared with
    waves_over_units' own unplannable computation) now halts it."""

    BODY = (CLOSED +
            "- D9 [AUTO-ACCEPTED] unit U1 held: x.txt — basis: F9\n"
            "- R2 [AMENDED] unit U2 new letter — basis: gap report\n")

    def test_unscoped_ids_halt_unit_unknown(self):
        for unit in ("U11", "U21", "U7"):
            v = self.closure(self.BODY, unit=unit)
            self.assertEqual(v["verdict"], "UNIT_UNKNOWN",
                             f"{unit} parses as U<k> but names no line "
                             f"the tracker ever scoped")
            self.assertEqual(v["unit"], unit)

    def test_the_actually_held_unit_still_holds(self):
        # U1 → UNIT_HELD stays: known units are unaffected
        v = self.closure(self.BODY, unit="U1")
        self.assertEqual(v["verdict"], "UNIT_HELD")

    def test_the_actually_amended_unit_still_dispatches(self):
        # U2 → amendments stays: known units are unaffected
        v = self.closure(self.BODY, unit="U2")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE")
        self.assertTrue(any("R2" in a["line"] for a in v["amendments"]))


# --------------------------------------- E-G': Mode + Budget (header)

MODE_HEADER = """# Run: test
Status: in-progress
Phase: investigate-design
Mode: careful

INTENT — do the thing.

## Cycle 1
"""

BUDGET_HEADER_2 = """# Run: test
Status: in-progress
Phase: investigate-design
Budget: cycles 7 / rounds 2 / verify 3

INTENT — do the thing.

## Cycle 1
"""


class TestEGPrimeHeaderFields(RecordFixture):
    """begehung-harvest triage T14's mechanical half (WITHOUT-F8 +
    SENTENCE-B4): Mode and Budget are literal header-line reads, the
    same shape as Status/Phase — surfaced, never gated. The
    irreversible half (P4) needs its own record-line grammar first
    and stays parked."""

    def test_mode_line_surfaces_in_sweep(self):
        v = self.sweep("- F1 [VERIFIED] x — basis: y\n", header=MODE_HEADER)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")
        self.assertEqual(v["mode"], "careful")

    def test_absent_mode_reads_none_in_sweep(self):
        v = self.sweep("- F1 [VERIFIED] x — basis: y\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")
        self.assertIsNone(v["mode"])

    def test_mode_line_surfaces_in_closure(self):
        v = self.closure(CLOSED, header=MODE_HEADER)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE")
        self.assertEqual(v["mode"], "careful")

    def test_absent_mode_reads_none_in_closure(self):
        v = self.closure(CLOSED)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE")
        self.assertIsNone(v["mode"])

    def test_budget_exhausted_tracker_shows_the_evidence_line(self):
        body = (
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- F1 [VERIFIED] finding a — basis: probe\n"
            "- A1 [BIT] one finding — basis: report\n"
            "- A2 [DISPATCHED] round 2 — basis: brief\n"
            "- F2 [VERIFIED] finding b — basis: probe\n"
            "- A2 [BIT] one finding — basis: report\n")
        p = tool(["sweep", "--tracker",
                 str(self.write_tracker(body, header=BUDGET_HEADER_2))],
                 cwd=self.dir)
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")
        self.assertIn("meet/exceed Budget", p.stdout)

    def test_under_budget_control_stays_clean_and_silent(self):
        body = ("- A1 [DISPATCHED] round 1 — basis: brief\n"
                "- F1 [VERIFIED] finding a — basis: probe\n"
                "- A1 [BIT] one finding — basis: report\n")
        p = tool(["sweep", "--tracker",
                 str(self.write_tracker(body, header=BUDGET_HEADER_2))],
                 cwd=self.dir)
        v = self.verdict(p)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")
        self.assertNotIn("Budget", p.stdout)


# ------------------------------- P3: the mid-run SKILL: version line

class TestP3SkillVersionLine(RecordFixture):
    """BACKLOG P3: a resuming desk's version-crossing APPEND entry
    carries the literal line `SKILL: statiker <version>` —
    INTENT_EXACT_RE's sibling. Attribution only (FIELD, never a
    gate): the header's own `Skill: statiker <version>` line rides
    first, every mid-run `SKILL: ` line follows in file order."""

    def test_planted_line_surfaces_alongside_header_and_adds_no_violations(self):
        body = ("SKILL: statiker 0.2.99\n"
                "- F1 [VERIFIED] x — basis: y\n")
        v = self.sweep(body)
        # legality: the planted line is otherwise-clean-fixture-safe
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")
        header_line = self.lineno_of(body, "Skill: statiker")
        planted_line = self.lineno_of(body, "SKILL: statiker 0.2.99")
        # 0.2.105 (eve review C3): the header entry carries the additive
        # `header` marker the version hold selects on; the body stamp
        # does not
        self.assertEqual(v["skill_versions"], [
            {"line": header_line, "version": "0.2.33", "header": True},
            {"line": planted_line, "version": "0.2.99"},
        ])

    def test_absence_pair_carries_exactly_the_header_entry(self):
        body = "- F1 [VERIFIED] x — basis: y\n"
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")
        header_line = self.lineno_of(body, "Skill: statiker")
        self.assertEqual(v["skill_versions"],
                         [{"line": header_line, "version": "0.2.33",
                           "header": True}])

    def test_planted_line_surfaces_in_closure_too(self):
        body = "SKILL: statiker 0.2.99\n" + CLOSED
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE")
        header_line = self.lineno_of(body, "Skill: statiker")
        planted_line = self.lineno_of(body, "SKILL: statiker 0.2.99")
        self.assertEqual(v["skill_versions"], [
            {"line": header_line, "version": "0.2.33", "header": True},
            {"line": planted_line, "version": "0.2.99"},
        ])

    def test_planted_line_never_reads_as_an_entry(self):
        # a line matching SIGNATURE_RE's opener alphabet could in
        # principle collide; SKILL: starts with a letter outside
        # {F,D,R,A,V} so it never near-misses as an entry
        body = "SKILL: statiker 0.2.99\n" + "- F1 [VERIFIED] x — basis: y\n"
        v = self.sweep(body)
        self.assertNotIn("entry-near-miss", self.violation_codes(v))
        self.assertNotIn("intent-near-miss", self.violation_codes(v))


# --------------------------- P4: the unit irreversible-effect tag line

class TestP4IrreversibleTag(RecordFixture):
    """BACKLOG P4: an impl unit whose green state includes something
    git cannot undo is tagged irreversible in its [READY] enumeration
    via its own record line `unit U<k> irreversible: <effect>` —
    HOLD_EXACT_RE's sibling. Attribution only (FIELD, never a gate;
    no near-miss lint class in this version — the parked entry's own
    caution: a bare-word scan false-fires on "not irreversible" and
    shared bodies, the E-K false-fire lesson). Unattended enforcement
    is untouched — it still routes through UNIT_HELD."""

    def test_planted_line_surfaces_and_adds_no_violations(self):
        body = ("- F9 [VERIFIED] unit U3 irreversible: deletes prod "
                "rows — basis: e\n")
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")
        line = self.lineno_of(body, "irreversible: deletes prod rows")
        self.assertEqual(v["irreversible_units"],
                         [{"unit": "U3", "line": line,
                           "effect": "deletes prod rows"}])

    def test_absence_pair_carries_empty_list(self):
        body = "- F1 [VERIFIED] x — basis: y\n"
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")
        self.assertEqual(v["irreversible_units"], [])

    def test_planted_line_surfaces_in_closure_too(self):
        body = ("- F9 [VERIFIED] unit U3 irreversible: deletes prod "
                "rows — basis: e\n") + CLOSED
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE")
        line = self.lineno_of(body, "irreversible: deletes prod rows")
        self.assertEqual(v["irreversible_units"],
                         [{"unit": "U3", "line": line,
                           "effect": "deletes prod rows"}])

    def test_multiple_lines_ride_in_file_order(self):
        body = ("- F9 [VERIFIED] unit U3 irreversible: deletes prod "
                "rows — basis: e\n"
                "- F10 [VERIFIED] unit U5 irreversible: sends email "
                "— basis: e\n")
        v = self.sweep(body)
        self.assertEqual([e["unit"] for e in v["irreversible_units"]],
                         ["U3", "U5"])

    def test_page_form_bare_label_line_surfaces_too(self):
        # P34 (BACKLOG.md:100, F90): the page at tag pre-radical-2026-11-06 (Stop rule, "irreversible BESIDE
        # its enumeration as the BARE label line") says the tag is a
        # BARE label line at column 0 ("never an entry"), the `SKILL:
        # `'s sibling — beside the existing entry-body positive above,
        # which the tool has always read.
        body = "unit U3 irreversible: deletes prod rows\n"
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")
        line = self.lineno_of(body, "irreversible: deletes prod rows")
        self.assertEqual(v["irreversible_units"],
                         [{"unit": "U3", "line": line,
                           "effect": "deletes prod rows"}])

    def test_page_form_bare_label_line_reopens_nothing_in_closure(self):
        # the page's own claim: "never an entry and never a body
        # opener, so it re-opens nothing under the closure predicate"
        body = CLOSED + "unit U3 irreversible: deletes prod rows\n"
        v = self.closure(body)
        self.assertEqual(v["verdict"], "CLOSURE_LIVE")
        line = self.lineno_of(body, "irreversible: deletes prod rows")
        self.assertEqual(v["irreversible_units"],
                         [{"unit": "U3", "line": line,
                           "effect": "deletes prod rows"}])


# ------------------- st-99 repair A: C2 owed-round check, C1 irreversible gate

import test_statiker_git as _tsg  # noqa: E402  (module attr only: no re-collection)


def _fl(fid, sev="important", ev="probe", kind="design", rnd="A1",
        tag="VERIFIED", settled=False):
    """A store-rendered finding line (statiker_store.py field_suffix)."""
    s = f" (round {rnd}, {sev}, evidence {ev}, kind {kind})"
    if settled:
        s += " (settled)"
    return f"- {fid} [{tag}] a finding{s} \u2014 basis: probe\n"


C2_HEAD = ("- D1 [COMMITTED] the design \u2014 basis: probe\n"
           "- A1 [DISPATCHED] round 1 \u2014 basis: brief\n")


class TestSt99C2OwedRound(RecordFixture):
    """st-99 review C2: closure agrees with round-gate — a closing
    round carrying a live critical/important design finding with probe
    or trace evidence is CLOSURE_ABSENT (owed_findings)."""

    def _c(self, findings, close="- A1 [BIT] findings \u2014 basis: report\n",
           extra=""):
        return self.closure(C2_HEAD + findings + close + extra)

    def test_owed_finding_bit_closure_is_absent(self):
        v = self._c(_fl("F3"),
                    extra="- F4 [VERIFIED] record: unit U1 CONVERGED at A1"
                          " \u2014 basis: v\n")
        self.assertEqual(v["verdict"], "CLOSURE_ABSENT", v)
        self.assertEqual(v["owed_findings"], ["F3"], v)

    def test_owed_finding_unit_query_is_absent_too(self):
        v = self.closure(
            C2_HEAD + _fl("F3") + "- A1 [BIT] f \u2014 basis: r\n"
            "- F5 [VERIFIED] unit U1 write-set: a.txt \u2014 basis: d\n",
            unit="U1")
        self.assertEqual(v["verdict"], "CLOSURE_ABSENT", v)
        self.assertEqual(v["owed_findings"], ["F3"], v)

    def test_owed_finding_zero_delta_close_is_absent(self):
        v = self._c(_fl("F3", settled=False),
                    close="- A1 [ZERO-DELTA] clean \u2014 basis: r\n")
        self.assertEqual(v["verdict"], "CLOSURE_ABSENT", v)

    def test_control_invalidated_finding_live(self):
        v = self._c(_fl("F3") + "- F3 [INVALIDATED] gone \u2014 basis: p\n")
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_control_settled_finding_live(self):
        v = self._c(_fl("F3", tag="INVALIDATED", settled=True))
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)

    def test_control_minor_live(self):
        self.assertEqual(self._c(_fl("F3", sev="minor"))["verdict"],
                         "CLOSURE_LIVE")

    def test_control_judgment_evidence_live(self):
        self.assertEqual(self._c(_fl("F3", ev="judgment"))["verdict"],
                         "CLOSURE_LIVE")

    def test_control_shadow_kind_live(self):
        self.assertEqual(self._c(_fl("F3", kind="shadow"))["verdict"],
                         "CLOSURE_LIVE")

    def test_control_earlier_round_finding_live(self):
        v = self.closure(
            "- D1 [COMMITTED] the design \u2014 basis: probe\n"
            "- A1 [DISPATCHED] round 1 \u2014 basis: brief\n"
            + _fl("F3", rnd="A1") +
            "- A1 [BIT] f \u2014 basis: r\n"
            "- A2 [DISPATCHED] round 2 \u2014 basis: brief\n"
            "- A2 [ZERO-DELTA] clean \u2014 basis: r\n")
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)


class TestSt99C1IrreversibleGate(RecordFixture):
    """st-99 review C1: a unit with an irreversible label line and no
    go line is UNIT_IRREVERSIBLE; the go line clears it."""

    BODY = (CLOSED +
            "- F2 [VERIFIED] unit U1 write-set: a.txt \u2014 basis: d\n"
            "- F3 [VERIFIED] unit U2 write-set: b.txt \u2014 basis: d\n"
            "unit U1 irreversible: drops prod table\n")
    GO = "unit U1 irreversible go: operator said go ahead, drop it\n"

    def test_irreversible_without_go(self):
        v = self.closure(self.BODY, unit="U1")
        self.assertEqual(v["verdict"], "UNIT_IRREVERSIBLE", v)
        self.assertEqual(v["unit"], "U1")
        self.assertEqual(v["effects"], ["drops prod table"])
        self.assertEqual(v["declared_write_set"], ["a.txt"])

    def test_go_clears(self):
        v = self.closure(self.BODY + self.GO, unit="U1")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE", v)

    def test_go_line_lints_clean(self):
        v = self.lint(self.BODY + self.GO)
        self.assertEqual(v["verdict"], "LINT_CLEAN", v)

    def test_go_for_other_unit_does_not_clear(self):
        v = self.closure(self.BODY + "unit U2 irreversible go: yes\n",
                         unit="U1")
        self.assertEqual(v["verdict"], "UNIT_IRREVERSIBLE", v)

    def test_other_unit_unaffected(self):
        v = self.closure(self.BODY, unit="U2")
        self.assertEqual(v["verdict"], "UNIT_DISPATCHABLE", v)

    def test_unknown_unit_precedes(self):
        v = self.closure(self.BODY + "unit U9 irreversible: x\n",
                         unit="U9")
        self.assertEqual(v["verdict"], "UNIT_UNKNOWN", v)

    def test_held_follows_irreversible(self):
        body = self.BODY + self.GO + (
            "- D9 [AUTO-ACCEPTED] unit U1 held: irreversible \u2014 "
            "basis: unattended\n")
        v = self.closure(body, unit="U1")
        self.assertEqual(v["verdict"], "UNIT_HELD", v)


class TestSt99C1UnitStartGate(_tsg.GitFixture):
    """statiker_git.py unit-start consults closure --unit: a
    UNIT_IRREVERSIBLE verdict halts it unbuilt; the go line starts it."""

    def _tracker(self, extra):
        rel = self.unit_tracker({"U1": ["src.txt"]})
        with open(self.repo / rel, "a") as f:
            f.write(extra)
        return rel

    def test_halts_without_go_starts_with_go(self):
        t = self._tracker("unit U1 irreversible: drops prod table\n")
        v = self.verdict(self.tool("unit-start", "--tracker", t,
                                   "--unit", "U1"))
        self.assertEqual(v["verdict"], "UNIT_GATE_BLOCKED", v)
        self.assertEqual(v["gate"]["verdict"], "UNIT_IRREVERSIBLE", v)
        t = self._tracker("unit U1 irreversible go: operator: go\n")
        v = self.verdict(self.tool("unit-start", "--tracker", t,
                                   "--unit", "U1"))
        self.assertEqual(v["verdict"], "UNIT_START_CLEAN", v)


class TestSt99RepairANextTexts(unittest.TestCase):
    """st-99 review repair A: the replaced NEXT texts and the new
    UNIT_IRREVERSIBLE registry entries, asserted verbatim."""

    EXPECT = {
        "CLOSURE_ABSENT": "the design is not closed: run statiker_store.py round-gate and follow it (an owed round, or the round's close line BIT or ZERO-DELTA) before dispatching units",
        "ZERO_DELTA_UNCONVERGED": "only after statiker_store.py round-gate returns DESIGN_CLOSED: record each listed unit's convergence (record-scoped 'unit U<k> CONVERGED at A<n>') or its ABSENCE, then re-run closure",
        "LOCK_COMMITTED": "the printed sha is the lock: pin the attack artifact at it with filter and dispatch the round; at the close it is the delivered pin: deliver the close",
        "LOCK_COMMITTED_EXTRAS": "the commit landed: record the extras as a finding (at the lock, also name them as exclusions in the attack brief); never revert them",
        "LOCK_GATE_HOLDS": "repair the holds the embedded gate verdict lists, re-run sweep, then lock again; at the close of a run that did not pass, write status FAILED first instead of repairing",
        "PREFLIGHT_OK": "continue the run: the tracker is pinnable; record any reported in-progress operation",
        "WORKTREE_ADDED": "give the worktree path to the brief that needs it; remove it with worktree-remove once that lane's questions are asked",
        "UNIT_IRREVERSIBLE": "unattended: hold the unit (add --class D --tag AUTO-ACCEPTED --unit U<k> --body \"held: irreversible\") and carry it to the close; attended: name the effect to the operator, record their go verbatim with statiker_store.py label --kind irreversible-go, then re-run closure --unit",
    }

    def setUp(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import statiker_emit
        self.emit = statiker_emit

    def test_each_next_text(self):
        for name, text in self.EXPECT.items():
            self.assertEqual(self.emit.NEXT.get(name), text, name)

    def test_unit_irreversible_route(self):
        self.assertEqual(self.emit.ROUTES["UNIT_IRREVERSIBLE"], "surface")


class TestP32ForeignRecordIdCollision(RecordFixture):
    """P32 (BACKLOG.md:171, F66): a basis citing ANOTHER record's ids
    resolves every cited id in THIS run's namespace by construction —
    once this run mints its own same-numbered id, a foreign citation
    silently rests on it. The basis rule names the record before its
    ids; the tool's live-basis scan ignores ids following a
    record-name token, and flags a bare (unmarked) id whose number
    exceeds this run's own max as FOREIGN-ID-SUSPECT — the backstop
    for an id below the max, which is undetectable by count alone."""

    def test_record_named_citation_is_excluded_from_live_basis(self):
        # this run's OWN F20 is invalidated; a bare "F20" citation
        # would (correctly, for a same-run citation) hold — but this
        # basis NAMES a foreign record before its id, so it must not.
        body = ("- F20 [INVALIDATED] this run's own claim died — "
                "basis: probe\n"
                "- D1 [COMMITTED] rests on an earlier run's finding — "
                "basis: canonical-market-identity/run-2/tracker.md F20\n")
        v = self.sweep(body)
        self.assertNotIn("basis-cites-invalidated", self.violation_codes(v))

    def test_bare_citation_with_no_record_name_still_resolves_same_run(self):
        # the unmarked default is unchanged: a bare id with nothing
        # naming a foreign record still resolves in THIS run's
        # namespace (the class this fix must not over-widen)
        body = ("- F20 [INVALIDATED] this run's own claim died — "
                "basis: probe\n"
                "- D1 [COMMITTED] rests on dead ground — basis: F20\n")
        v = self.sweep(body)
        self.assertIn("basis-cites-invalidated", self.violation_codes(v))

    def test_over_max_bare_id_flags_foreign_id_suspect(self):
        # this run's own F-class max is F5; a bare (unmarked) citation
        # of F99 could never be one of this run's own ids
        body = ("- F5 [VERIFIED] the latest genuine finding — basis: e\n"
                "- D1 [COMMITTED] rests on — basis: F99\n")
        v = self.sweep(body)
        hits = [x for x in v["violations"]
               if x["code"] == "foreign-id-suspect"]
        self.assertEqual(len(hits), 1, v)
        self.assertIn("F99", hits[0]["text"])

    def test_under_max_bare_id_does_not_flag_suspect(self):
        body = ("- F5 [VERIFIED] the latest genuine finding — basis: e\n"
                "- D1 [COMMITTED] rests on — basis: F3\n")
        v = self.sweep(body)
        self.assertNotIn("foreign-id-suspect", self.violation_codes(v))


# ------------- 0.2.84 checkpoint review B1: id-token punctuation strip

class TestB1BasisIdCitationsPunctuationStripping(RecordFixture):
    """0.2.84 checkpoint review, finding B1: basis_id_citations
    stripped only `,;` from a whitespace-split token before the id
    fullmatch, so a parenthesized citation like `(F20)` never
    resolved to an id at all — invisible to basis-cites-invalidated
    (silent reach loss vs c19c829). Cleaning strips `()[].,;:` before
    the fullmatch."""

    def test_parenthesized_citation_of_invalidated_id_fires(self):
        body = ("- F20 [INVALIDATED] this run's own claim died — "
                "basis: probe\n"
                "- D1 [COMMITTED] rests on dead ground — "
                "basis: the earlier probe (F20)\n")
        v = self.sweep(body)
        self.assertIn("basis-cites-invalidated", self.violation_codes(v))

    def test_bare_citation_control_still_fires(self):
        # positive control, unaffected either side of the fix
        body = ("- F20 [INVALIDATED] this run's own claim died — "
                "basis: probe\n"
                "- D1 [COMMITTED] rests on dead ground — basis: F20\n")
        v = self.sweep(body)
        self.assertIn("basis-cites-invalidated", self.violation_codes(v))


# --------- 0.2.84 checkpoint review B2+B6: record-name token redesign

class TestB2B6RecordNameTokenRedesign(RecordFixture):
    """0.2.84 checkpoint review, findings B2+B6:
    RECORD_NAME_TOKEN_RE = `(/|:$)` over-matched the skill's own
    canonical basis form (a code pointer like `tools/x.py:40`, or any
    ordinary `label:`), silently exempting a same-run id from both
    basis-cites-invalidated and foreign-id-suspect; and the exemption
    reset after one id, so a page-mandated plural citation
    (`tracker.md F20, F21`) drew foreign-id-suspect on its second id.
    Redesigned: a record-name token is a token containing `/` and
    ending `.md` or `.md:`, or the two-token label `run <name>:`; the
    exemption persists across a contiguous comma-separated id list and
    dies at the first non-id token."""

    def test_code_pointer_before_a_same_run_id_no_longer_exempts(self):
        # "tools/x.py:40" contains "/" but is a code pointer, not a
        # record name — F20 is this run's own id and must not be
        # silently exempted from the live-basis check
        body = ("- F20 [INVALIDATED] this run's own claim died — "
                "basis: probe\n"
                "- D1 [COMMITTED] rests on — basis: tools/x.py:40 F20\n")
        v = self.sweep(body)
        self.assertIn("basis-cites-invalidated", self.violation_codes(v))

    def test_bare_label_before_a_same_run_id_no_longer_exempts(self):
        # "the probe:" ends `:` but names nothing readable as a record
        body = ("- F20 [INVALIDATED] this run's own claim died — "
                "basis: probe\n"
                "- D1 [COMMITTED] rests on — basis: the probe: F20\n")
        v = self.sweep(body)
        self.assertIn("basis-cites-invalidated", self.violation_codes(v))

    def test_tracker_path_exemption_persists_across_comma_separated_ids(self):
        # this run's own F-class max is F5; a genuine record-name
        # token (a "/"-bearing path ending ".md") must exempt every id
        # in the contiguous comma-separated citation list that follows
        # it, not just the first
        body = ("- F5 [VERIFIED] the latest genuine finding — basis: e\n"
                "- D1 [COMMITTED] rests on — "
                "basis: canonical/run-2/tracker.md F20, F21\n")
        v = self.sweep(body)
        self.assertNotIn("foreign-id-suspect", self.violation_codes(v))

    def test_exemption_dies_at_the_first_non_id_token(self):
        # the other half of the persistence rule: a non-id token ("and")
        # between the record name and the id ends the exemption, so F20
        # resolves in THIS run's namespace, where it is [INVALIDATED].
        # Restored at the desk after the 0.2.86 lap dropped RN-b's
        # "and"-separated control, which was this half's only pin.
        body = ("- F20 [INVALIDATED] this run's own claim died — "
                "basis: probe\n"
                "- D1 [COMMITTED] rests on — "
                "basis: dev-notes/tracker.md and F20\n")
        v = self.sweep(body)
        self.assertIn("basis-cites-invalidated", self.violation_codes(v))


# -------- 0.2.84 checkpoint review B3: repair forms for new codes

class TestB3RepairFormsForNewCodes(RecordFixture):
    """0.2.84 checkpoint review, finding B3: three codes minted this
    version (`declarator-bookkeeping`, `foreign-id-suspect`,
    `landing-missing`) had no REPAIR_FORMS entry, so annotate_repairs
    fell through to the "unclassified: this violation's repair form
    is not settled" placeholder (SKILL.md, The record, "the desk
    composes repairs from the verdict, never from memory") — the
    desk reads no composable repair for any of them."""

    def test_declarator_bookkeeping_repair_is_classified(self):
        prefix = ("- F2 [VERIFIED] unit U1 write-set a.txt — basis: design\n"
                  "- F2 [VERIFIED] unit U1 write-set: a.txt — basis: design\n")
        n10 = self.lineno_of(prefix, "write-set a.txt — basis: design")
        body = prefix + f"- F2 [VERIFIED] record: corrects line {n10} — basis: y\n"
        v = self.lint(body)
        viol = next(x for x in v["violations"]
                   if x["code"] == "declarator-bookkeeping")
        self.assertNotIn("unclassified", viol["repair"])

    def test_foreign_id_suspect_repair_is_classified(self):
        body = ("- F5 [VERIFIED] the latest genuine finding — basis: e\n"
                "- D1 [COMMITTED] rests on — basis: F99\n")
        v = self.sweep(body)
        viol = next(x for x in v["violations"]
                   if x["code"] == "foreign-id-suspect")
        self.assertNotIn("unclassified", viol["repair"])

    def test_landing_missing_repair_is_classified(self):
        body = ("- F9 [VERIFIED] unit U2 committed clean (UNIT_COMMITTED, "
                "sha 3f2a1c) — basis: unit-commit\n")
        v = self.sweep(body)
        viol = next(x for x in v["violations"]
                   if x["code"] == "landing-missing")
        self.assertNotIn("unclassified", viol["repair"])


# ----------- 0.2.84 checkpoint review B4: declarator-bookkeeping
# fires only when the correcting entry is not itself a supersede-whole

class TestB4DeclaratorBookkeepingSupersedeWholeExempt(RecordFixture):
    """0.2.84 checkpoint review, finding B4: declarator-bookkeeping
    fired even when the correcting entry was itself the tool's own
    prescribed supersede-whole repair (a fresh `unit U<k> write-set:
    <path>` redeclaration under the same id) — refusing the only
    repair the grammar makes reachable for a write-set near-miss under
    a declarator id, a P37-parity dead end (no `corrects line <n>`
    token could ever land). Fires only when the correcting entry does
    NOT itself redeclare the write-set.

    Three-way fixture (the reviewer's measured set): F2 declares U1's
    a.txt write-set at one line (clean), a malformed near-miss
    redeclare under the SAME id follows, then a third line corrects
    the near-miss three ways."""

    def _tracker(self):
        prefix = (
            "- F2 [VERIFIED] unit U1 write-set a.txt — basis: design\n"
            "- F2 [VERIFIED] unit U1 write-set: a.txt — basis: design\n")
        n = self.lineno_of(prefix, "write-set a.txt — basis: design")
        return prefix, n

    def test_fresh_id_bookkeeping_correction_is_corrects_nothing(self):
        # unaffected control: a DIFFERENT id's correction never
        # reaches the declarator-bookkeeping branch at all (barred
        # earlier, as an id readably naming ANOTHER id)
        prefix, n = self._tracker()
        body = prefix + f"- F7 [VERIFIED] record: corrects line {n} — basis: bookkeeping\n"
        v = self.lint(body)
        self.assertIn("corrects-nothing", self.violation_codes(v))
        self.assertNotIn("declarator-bookkeeping", self.violation_codes(v))

    def test_same_id_bookkeeping_correction_still_holds(self):
        # control: an ordinary bookkeeping correction under the
        # declarator's OWN id must still be refused after the fix
        prefix, n = self._tracker()
        body = prefix + f"- F2 [VERIFIED] record: corrects line {n} — basis: bookkeeping\n"
        v = self.lint(body)
        self.assertIn("declarator-bookkeeping", self.violation_codes(v))

    def test_same_id_supersede_whole_redeclaration_is_clean(self):
        # the finding: the tool's own prescribed repair (a fresh
        # write-set redeclaration under the same id) must no longer
        # draw the hold, and the near-miss it targets must shed —
        # reachable by the grammar, no SWEEP_EXEMPT dead end
        prefix, n = self._tracker()
        body = prefix + (
            f"- F2 [VERIFIED] unit U1 write-set: a.txt "
            f"(corrects line {n}) — basis: design\n")
        v = self.lint(body)
        self.assertNotIn("declarator-bookkeeping", self.violation_codes(v))
        self.assertNotIn("write-set-near-miss", self.violation_codes(v))
        # 0.2.85 B4 residue: the disposition's literal fixture text
        # embeds `(corrects line {n})` inside the write-set
        # declarator's own PATH field. write_set_violations' own
        # multi-word-path check (:781-809+) now exempts exactly this
        # trailing form (the grammar's one legal slot for the
        # redeclaration's resolving token) before checking for a
        # second path — the disposition's "must be CLEAN after" now
        # holds in full.
        self.assertNotIn("write-set-path-near-miss", self.violation_codes(v))
        self.assertEqual(v["verdict"], "LINT_CLEAN", v)

    def test_corrects_suffix_does_not_mask_a_genuinely_multi_word_path(self):
        # control: the exemption is a NAMED slot for the resolving
        # token, never a general softening of the path-field check —
        # a real second path ahead of the suffix must still fire
        prefix, n = self._tracker()
        body = prefix + (
            f"- F2 [VERIFIED] unit U1 write-set: a.txt b.txt "
            f"(corrects line {n}) — basis: design\n")
        v = self.lint(body)
        self.assertIn("write-set-path-near-miss", self.violation_codes(v))

    def test_corrects_suffix_does_not_mask_a_leading_slash_path(self):
        # control, same reach question for the other path defect
        prefix, n = self._tracker()
        body = prefix + (
            f"- F2 [VERIFIED] unit U1 write-set: /abs/a.txt "
            f"(corrects line {n}) — basis: design\n")
        v = self.lint(body)
        self.assertIn("write-set-path-near-miss", self.violation_codes(v))


# ------- 0.2.84 re-review RB1: corrects-suffix strip shared with waves

class TestRB1WriteSetCorrectsSuffixSharedWithWaves(RecordFixture):
    """0.2.84 re-review disposition RB1 (dev-notes/OBSERVATIONS.md,
    "0.2.84 re-review dispositions", 2026-09-10): the near-miss check
    (write_set_violations) stripped the write-set declarator's
    `(corrects line <n>)` resolving-token suffix before comparing, but
    waves_over_units' own consumption of the SAME declarator line
    (UNIT_WRITE_SET_RE.match(e.body).group(2)) did not — so the tool's
    own sanctioned supersede-whole repair for a write-set near-miss
    made a REAL collision on the underlying path read as disjoint,
    certifying two units that write the same file as parallel-eligible
    instead of serializing them.
    RE-POINTED (0.2.85 checkpoint review, disposition N1): the
    original fixture targeted a CLEAN line (`wrong.txt`, no lint
    violation of its own) rather than a real
    write-set-path-near-miss, and never asserted `spellings` —
    waves_over_units recorded the raw `group(2)`, corrects-suffix
    included, as the alias, so the sanctioned repair printed
    spellings `{"a.txt": ["a.txt", "a.txt (corrects line <n>)"]}`
    though RB1's own FIX said spellings stays empty. FIX: the
    recorded alias is the suffix-stripped spelling, so it equals the
    normalized key and the entry drops out of `spellings`
    (aliases.items() filtered to `rs != {n}`). Reviewer's pair: the
    sanctioned repair of a REAL near-miss (`a.txt b.txt` corrected to
    `a.txt`), one unit colliding with another's plain declaration;
    a plain-declaration control with no corrects-suffix at all."""

    def _tracker_with_repaired_near_miss(self):
        prefix = (
            "- F1 [VERIFIED] unit U1 write-set: a.txt — basis: design\n"
            "- F2 [VERIFIED] unit U2 write-set: a.txt b.txt — "
            "basis: design\n")
        n = self.lineno_of(prefix, "a.txt b.txt")
        body = prefix + (
            f"- F2 [VERIFIED] unit U2 write-set: a.txt "
            f"(corrects line {n}) — basis: the verdict\n")
        return body

    def test_collision_through_sanctioned_repair_still_serializes(self):
        # the red case: U2's near-miss line ("a.txt b.txt") is
        # repaired via the sanctioned corrects-suffix form — the
        # underlying path collides with U1's plain "a.txt" and must
        # serialize, and the alias recorded for it is the
        # suffix-stripped spelling, identical to the normalized key
        body = self._tracker_with_repaired_near_miss()
        v = self.waves(body)
        self.assertEqual(v["verdict"], "WAVES_COMPUTED", v)
        by_units = [w["units"] for w in v["waves"]]
        self.assertEqual(by_units, [["U1", "U2"]], v)
        wave = v["waves"][0]
        self.assertTrue(wave["serialize"], v)
        self.assertEqual(v["spellings"], {}, v)

    def test_plain_declaration_control_reports_no_spelling(self):
        # control: no corrects-suffix at all — spellings stays empty
        # on both sides of the fix
        body = (
            "- F1 [VERIFIED] unit U1 write-set: a.txt — basis: design\n"
            "- F2 [VERIFIED] unit U2 write-set: a.txt — basis: design\n")
        v = self.waves(body)
        self.assertEqual(v["verdict"], "WAVES_COMPUTED", v)
        self.assertEqual(v["spellings"], {}, v)


# ---- 0.2.85 checkpoint review N2: the near-miss check must not run on
# ---- normpath output

class TestN2WriteSetNearMissUnnormalized(RecordFixture):
    """0.2.85 checkpoint-review disposition N2 (notable; RB1 side
    effect, silent direction; dev-notes/OBSERVATIONS.md, "0.2.85
    checkpoint-review dispositions", 2026-09-11): RB1 (0.2.84
    re-review) routed write_set_violations' near-miss check through
    _normalize_write_set_path, which also applies `os.path.normpath` —
    so a write-set field carrying a real second path THROUGH an
    embedded `..` segment (`a.txt b/../c.txt`) collapses to a single
    token (`c.txt`) before the near-miss check ever sees the space,
    reading LINT_CLEAN, and the SAME collapsed path then reads
    disjoint from a colliding unit's plain declaration in
    waves_over_units, reading WAVES_COMPUTED instead of
    WAVES_RECORD_MALFORMED. FIX: split the resolver — a suffix-strip
    helper (_strip_write_set_corrects_suffix) shared by
    write_set_violations (unnormalized) and waves_over_units;
    normpath applies only at the consuming site,
    _normalize_write_set_path (waves_over_units alone). Red arm: the
    embedded-`..` field lints clean and waves computes today, must
    fire both ways after; a genuine two-token field with no `..`
    (`a.txt c.txt`) already fires both ways, unaffected by the split."""

    def test_embedded_dotdot_near_miss_fires_lint_and_waves(self):
        # the red case: normpath silently resolves "a.txt b/../c.txt"
        # to "c.txt" — a single token, no space — before the near-miss
        # check's own `len(path.split()) > 1` test ever runs
        body = (
            "- F1 [VERIFIED] unit U1 write-set: a.txt b/../c.txt — "
            "basis: design\n"
            "- F2 [VERIFIED] unit U2 write-set: a.txt — basis: design\n")
        v = self.lint(body)
        self.assertIn("write-set-path-near-miss", self.violation_codes(v), v)
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS", v)
        w = self.waves(body)
        self.assertEqual(w["verdict"], "WAVES_RECORD_MALFORMED", w)

    def test_genuine_two_token_field_control_fires_both_ways(self):
        # control: no embedded `..` — already fires both ways, unaffected
        body = (
            "- F1 [VERIFIED] unit U1 write-set: a.txt c.txt — "
            "basis: design\n"
            "- F2 [VERIFIED] unit U2 write-set: a.txt — basis: design\n")
        v = self.lint(body)
        self.assertIn("write-set-path-near-miss", self.violation_codes(v), v)
        self.assertEqual(v["verdict"], "LINT_VIOLATIONS", v)
        w = self.waves(body)
        self.assertEqual(w["verdict"], "WAVES_RECORD_MALFORMED", w)


# ------ 0.2.84 re-review RB2: declarator-bookkeeping tests SHAPE, not
# ------ the correcting redeclaration's own unit

class TestRB2DeclaratorBookkeepingUnitEquality(RecordFixture):
    """0.2.84 re-review disposition RB2 (blocking): the 0.2.84 B4
    exemption ("fire only when the correcting entry is not itself a
    fresh write-set redeclaration") tested SHAPE alone
    (UNIT_WRITE_SET_RE matching e.body) — a DIFFERENT unit's write-set
    redeclaration under the declarator id passed the same test, so it
    silently un-declared the live write-set under latest-line-wins
    with no complaint (P38's own docstring sentence reproduced under a
    different trigger). FIX: the exemption also requires the
    correcting line's own unit (UNIT_WRITE_SET_RE group 1) to equal
    latest_same_id's. Red arm: the reviewer's U9 fixture draws
    declarator-bookkeeping again; the same-unit repair stays clean."""

    def _tracker(self):
        prefix = (
            "- F2 [VERIFIED] unit U1 write-set a.txt — basis: design\n"
            "- F2 [VERIFIED] unit U1 write-set: a.txt — basis: design\n")
        n = self.lineno_of(prefix, "write-set a.txt — basis: design")
        return prefix, n

    def test_different_unit_redeclaration_draws_the_hold(self):
        # the red case: U9's redeclaration passes the shape test but
        # is not U1's own repair — it must not silently un-declare
        # U1's live a.txt write-set
        prefix, n = self._tracker()
        body = prefix + (
            f"- F2 [VERIFIED] unit U9 write-set: a.txt "
            f"(corrects line {n}) — basis: design\n")
        v = self.lint(body)
        self.assertIn("declarator-bookkeeping", self.violation_codes(v), v)

    def test_same_unit_redeclaration_stays_clean(self):
        # control: the sanctioned same-unit repair (0.2.84 B4) must
        # still be unaffected by the unit-equality requirement
        prefix, n = self._tracker()
        body = prefix + (
            f"- F2 [VERIFIED] unit U1 write-set: a.txt "
            f"(corrects line {n}) — basis: design\n")
        v = self.lint(body)
        self.assertNotIn("declarator-bookkeeping", self.violation_codes(v), v)


# ----- 0.2.84 re-review RN-a: declarator-bookkeeping ignores the
# ----- INVALIDATED tag on latest_same_id

class TestRNaDeclaratorBookkeepingInvalidatedExempt(RecordFixture):
    """0.2.84 re-review disposition RN-a (notable): SKILL.md's own
    prose (Implementation) already says the refusal fires on the
    latest EARLIER line being a LIVE write-set declaration, but the
    tool never checked the tag — an [INVALIDATED] latest_same_id
    (already excluded from waves_over_units by tag alone) still drew
    declarator-bookkeeping over an ordinary bookkeeping correction,
    though there is no live declaration left to un-declare. FIX: a
    tag test in the condition.
    RE-POINTED (0.2.85 checkpoint review, disposition T4): the
    original fixture put the `record:` repair on a MACHINE-TOKEN
    target (a colon-less `write-set a.txt` near-miss), so lint still
    failed (repair-scope-change: a body-content repair form on a
    machine-token violation) and the test could only assert
    declarator-bookkeeping's own absence, never a clean verdict.
    Re-pointed at a BODY-CONTENT target (a declarator line missing
    its basis clause) so the sanctioned repair clears the tracker in
    full — LINT_CLEAN. Red: remove the INVALIDATED-tag test from the
    declarator-bookkeeping condition (statiker_record.py) in the
    working tree, re-run this test, keep the red output, restore with
    `git checkout -- plugin/skills/statiker/scripts/statiker_record.py`."""

    def _tracker(self):
        prefix = (
            "- F2 [VERIFIED] unit U1 write-set: a.txt\n"
            "- F2 [INVALIDATED] unit U1 write-set: a.txt dead "
            "(mis-scoped) — basis: F9\n")
        n = self.lineno_of(prefix, "[VERIFIED] unit U1 write-set: a.txt")
        return prefix, n

    def test_invalidated_latest_same_id_no_longer_draws_the_hold(self):
        # the red case: latest_same_id's own line is [INVALIDATED] —
        # nothing live stands to be un-declared; the corrects target
        # is a body-content violation (basis-missing — the first line
        # itself carries no `— basis:` clause), so the sanctioned
        # bookkeeping repair clears the tracker in full
        prefix, n = self._tracker()
        body = prefix + (
            f"- F2 [VERIFIED] record: corrects line {n} — basis: the "
            f"basis-missing verdict at line {n}\n")
        v = self.lint(body)
        self.assertEqual(v["verdict"], "LINT_CLEAN", v)

    def test_live_latest_same_id_control_still_holds(self):
        # control: an ordinary bookkeeping correction under a LIVE
        # latest_same_id must still be refused (unaffected by the fix)
        prefix = (
            "- F2 [VERIFIED] unit U1 write-set a.txt — basis: design\n"
            "- F2 [VERIFIED] unit U1 write-set: a.txt — basis: design\n")
        n = self.lineno_of(prefix, "write-set a.txt — basis: design")
        body = prefix + f"- F2 [VERIFIED] record: corrects line {n} — basis: bookkeeping\n"
        v = self.lint(body)
        self.assertIn("declarator-bookkeeping", self.violation_codes(v), v)


# ------------- 0.2.85 checkpoint review B1: ambiguous-citation withdrawn

class TestB1AmbiguousCitationWithdrawn(RecordFixture):
    """0.2.85 checkpoint-review disposition B1 (blocking; RN-b
    re-decided: WITHDRAW the mint; dev-notes/OBSERVATIONS.md,
    "0.2.85 checkpoint-review dispositions", 2026-09-11):
    `ambiguous-citation` held the page-mandated foreign citation
    whenever this run also carried its own live id of the same
    number — a SUBSTANCE code, never retro, exemptible only by
    operator SWEEP_EXEMPT, so an unattended run closed FAILED on a
    correct citation. Field reading (desk, 2026-09-11): 0
    record-named citations in 1006 basis lines across three real
    statiker trackers — RN-b guarded a reviewer-constructed hole with
    no field incident. DECISION: remove the hold emission; the
    record-name token's exemption goes back to a silent `continue`
    for every foreign id, live-collision or not. That is the RN-b
    hole, accepted and PINNED here as a recorded residual, never
    silent. Red arm: reviewer's pair (live-collision under both
    record-name forms reads SWEEP_CLEAN after, SWEEP_HOLDS
    ambiguous-citation today; a genuinely foreign id stays clean both
    ways; the residual — a doc-path citation of this run's own
    [INVALIDATED] id — raises neither ambiguous-citation nor
    basis-cites-invalidated, pinned by assertion)."""

    def test_live_collision_under_a_doc_path_record_name_is_clean(self):
        # the red case: F20 is THIS run's own LIVE finding, and D1
        # cites F20 under a record-name token (a foreign tracker
        # path) — before B1 this held ambiguous-citation; withdrawn,
        # the exemption never discriminates live-collision from a
        # genuinely foreign id
        body = ("- F20 [VERIFIED] this run's own finding twenty — "
                "basis: probe\n"
                "- D1 [COMMITTED] rests on the other run — "
                "basis: dev-notes/other-run.md F20\n")
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)

    def test_live_collision_under_a_run_label_record_name_is_clean(self):
        # same shape, the two-token `run <name>:` record-name form
        body = ("- F20 [VERIFIED] this run's own finding twenty — "
                "basis: probe\n"
                "- D1 [COMMITTED] rests on the other run — "
                "basis: run other-run: F20\n")
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)

    def test_genuinely_foreign_id_control_stays_clean(self):
        # control: no same-run collision at all — clean both before
        # and after B1, unaffected by the withdrawal
        body = ("- F20 [VERIFIED] this run's own finding twenty — "
                "basis: probe\n"
                "- D1 [COMMITTED] rests on the other run — "
                "basis: dev-notes/other-run.md F7\n")
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)

    def test_residual_pinned_invalidated_same_run_collision_stays_clean(self):
        # the accepted residual, pinned explicit: a DEAD same-run F20
        # cited under a record-name token raises neither
        # ambiguous-citation (withdrawn) nor basis-cites-invalidated
        # (the exemption's `continue` never reaches that check) — a
        # future repair that silently reintroduces the discrimination
        # is caught by this test going red, not by silence
        body = ("- F20 [INVALIDATED] our claim died — basis: probe\n"
                "- D1 [COMMITTED] rests — "
                "basis: dev-notes/tracker.md F20\n")
        v = self.sweep(body)
        self.assertNotIn("ambiguous-citation", self.violation_codes(v), v)
        self.assertNotIn(
            "basis-cites-invalidated", self.violation_codes(v), v)


# ---- 0.2.84 re-review RN-c: record-name token punctuation asymmetry

class TestRNcRecordNameTokenPunctuationStrip(unittest.TestCase):
    """0.2.84 re-review disposition RN-c (notable): id tokens strip
    quoting/bracketing punctuation before the id fullmatch (B1,
    0.2.84), but RECORD_NAME_TOKEN_RE never did — a trailing comma or
    bracket sitting right after `.md` breaks the `$`-anchored match
    (leading punctuation never did, since `.search()` has no `^`
    anchor), so a comma-separated doc-path citation
    (`tracker.md, F20`) went unrecognized as a record name while a
    parenthesized one (`(tracker.md F20)`) already worked. FIX: strip
    the same punctuation set before the record-name match. Red arm:
    reviewer's comma pair. Tested directly against
    basis_id_citations() to isolate the punctuation fix from RN-b's
    ambiguous-citation hold (both applied to the same fixture shape;
    st-30(6), 0.2.86 re-review finding 6: ambiguous-citation itself
    was WITHDRAWN at 0.2.86 B1 — TestB1AmbiguousCitationWithdrawn,
    above — this isolation choice predates that and stays correct
    unchanged, since it targets basis_id_citations() directly rather
    than the now-removed hold)."""

    def setUp(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import statiker_record
        self.m = statiker_record

    def tearDown(self):
        sys.path.remove(str(SCRIPT.parent))

    def test_trailing_comma_after_md_is_recognized_as_record_name(self):
        # the red case: a comma glued to `.md` broke the `$` anchor
        self.assertEqual(
            self.m.basis_id_citations("dev-notes/tracker.md, F20"),
            [("F20", True)])

    def test_leading_paren_control_already_worked(self):
        # control: leading punctuation never broke `.search()` (no
        # `^` anchor) — unaffected either side of the fix
        self.assertEqual(
            self.m.basis_id_citations("(dev-notes/tracker.md F20)"),
            [("F20", True)])


# ----------------------------- P24: the unforced landing annotation

class TestP24LandingMissingHold(RecordFixture):
    """begehung R4 finding (BACKLOG.md:279 P24 lineage): nothing FORCES
    the landing annotation at landing time — U2's original landing
    shipped without one and the close composed it by hand from the
    F164 chain. A unit whose record carries UNIT_COMMITTED evidence
    (a body quoting the git tool's verdict) with no landing annotation
    anywhere in the tracker now surfaces as a sweep hold."""

    def test_committed_evidence_with_no_landing_line_holds(self):
        body = ("- F9 [VERIFIED] unit U2 committed clean (UNIT_COMMITTED, "
                "sha 3f2a1c) — basis: unit-commit\n")
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_HOLDS")
        hits = [x for x in v["violations"] if x["code"] == "landing-missing"]
        self.assertEqual(len(hits), 1, v)
        self.assertIn("U2", hits[0]["text"])

    def test_committed_evidence_with_a_landing_line_is_clean(self):
        body = ("- F9 [VERIFIED] unit U2 committed clean (UNIT_COMMITTED, "
                "sha 3f2a1c) — basis: unit-commit\n"
                "\n"
                "  unit U2 landed: 3f2a1c\n")
        v = self.sweep(body)
        self.assertNotIn("landing-missing", self.violation_codes(v))

    def test_no_committed_evidence_holds_nothing(self):
        body = "- F9 [VERIFIED] unit U2 in progress — basis: probe\n"
        v = self.sweep(body)
        self.assertNotIn("landing-missing", self.violation_codes(v))


# ---------- 0.2.84 checkpoint review N2: landing-missing reach

class TestN2LandingMissingReachExtension(RecordFixture):
    """0.2.84 checkpoint review, finding N2: landing-missing was blind
    to two live shapes. First, `\\bUNIT_COMMITTED\\b` never matched
    `UNIT_COMMITTED_EXTRAS`/`UNIT_COMMITTED_RESIDUE` — `_` is a word
    character, so no boundary exists between `D` and `_`. Second, it
    ignored the `record:`-scoped F-line form SKILL.md's
    Implementation section ("the desk books as a `record:` F-line
    from the pasted verdict") itself prescribes for a non-landed
    unit's return (`record: unit U<k> returned UNIT_COMMITTED ...`),
    since the check required
    scope == "unit". Fixed: the token regex now takes the optional
    suffix on a surviving boundary, and evidence is accepted from a
    unit-scoped entry OR a record-scoped entry whose body names `unit
    U<k>`."""

    def test_unit_scoped_extras_evidence_holds(self):
        body = ("- F9 [VERIFIED] unit U2 committed clean "
                "(UNIT_COMMITTED_EXTRAS, sha 3f2a1c) — basis: unit-commit\n")
        v = self.sweep(body)
        hits = [x for x in v.get("violations", []) if x["code"] == "landing-missing"]
        self.assertEqual(len(hits), 1, v)
        self.assertIn("U2", hits[0]["text"])

    def test_unit_scoped_residue_evidence_holds(self):
        body = ("- F9 [VERIFIED] unit U2 committed clean "
                "(UNIT_COMMITTED_RESIDUE, sha 3f2a1c) — basis: unit-commit\n")
        v = self.sweep(body)
        hits = [x for x in v.get("violations", []) if x["code"] == "landing-missing"]
        self.assertEqual(len(hits), 1, v)
        self.assertIn("U2", hits[0]["text"])

    def test_record_scoped_evidence_naming_the_unit_holds(self):
        body = ("- F9 [VERIFIED] record: unit U2 returned UNIT_COMMITTED "
                "sha 3f2a1c — basis: the pasted verdict line\n")
        v = self.sweep(body)
        hits = [x for x in v.get("violations", []) if x["code"] == "landing-missing"]
        self.assertEqual(len(hits), 1, v)
        self.assertIn("U2", hits[0]["text"])

    def test_record_scoped_evidence_with_a_landing_line_is_clean(self):
        # control: the with-landing-line case must stay clean under
        # the extended reach too
        body = ("- F9 [VERIFIED] record: unit U2 returned UNIT_COMMITTED "
                "sha 3f2a1c — basis: the pasted verdict line\n"
                "\n"
                "  unit U2 landed: 3f2a1c\n")
        v = self.sweep(body)
        self.assertNotIn("landing-missing", self.violation_codes(v))


# --------------------------------------------- E-F: the append freeze

class TestEFFreezeBreach(RecordFixture):
    """begehung-harvest F7: the append freeze is decidable from the
    tracker — a live round (latest A-line [DISPATCHED], no resolving
    line) makes any appended F/D/R line a breach."""

    def test_probe_two_appended_entries_under_a_live_dispatch_fire(self):
        body = ("- A1 [DISPATCHED] round 1 — basis: brief\n"
               "- F5 [VERIFIED] queued finding one — basis: probe\n"
               "- D3 [COMMITTED] queued decision — basis: probe\n")
        sv = self.sweep(body)
        self.assertEqual(sv["verdict"], "SWEEP_HOLDS")
        self.assertEqual(self.violation_codes(sv), {"freeze-breach"})
        lv = self.lint(body)
        self.assertEqual(lv["verdict"], "LINT_VIOLATIONS")
        self.assertEqual(self.violation_codes(lv), {"freeze-breach"})
        # both breaching lines are named, not just the first
        breach_lines = {v["line"] for v in sv["violations"]}
        self.assertEqual(
            breach_lines,
            {self.lineno_of(body, "F5"), self.lineno_of(body, "D3")})

    def test_resolved_a_line_control_stays_clean(self):
        # the SAME two appended lines, but the round already resolved
        # (ZERO-DELTA) after them — no live round, no breach
        body = ("- A1 [DISPATCHED] round 1 — basis: brief\n"
               "- F5 [VERIFIED] finding — basis: probe\n"
               "- D3 [COMMITTED] decision — basis: probe\n"
               "- A1 [ZERO-DELTA] clean return — basis: report\n")
        sv = self.sweep(body)
        self.assertEqual(sv["verdict"], "SWEEP_CLEAN")
        lv = self.lint(body)
        self.assertEqual(lv["verdict"], "LINT_CLEAN")

    def test_queue_landed_before_outcome_control_stays_clean(self):
        # the normal in-round shape: findings/decisions land, THEN the
        # round's own outcome line closes it — not a breach
        body = ("- A2 [DISPATCHED] round 2 — basis: brief\n"
               "- F6 [VERIFIED] finding during the round — basis: probe\n"
               "- A2 [BIT] found the mechanism — basis: report\n")
        sv = self.sweep(body)
        self.assertEqual(sv["verdict"], "SWEEP_CLEAN")
        lv = self.lint(body)
        self.assertEqual(lv["verdict"], "LINT_CLEAN")

    def test_no_a_line_at_all_stays_clean(self):
        v = self.sweep("- F1 [VERIFIED] a fact — basis: y\n")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")

    def test_a_only_line_after_a_live_dispatch_is_not_a_breach(self):
        # the freeze governs F/D/R, never A itself — a fresh A-line is
        # how a round's own outcome or the next round gets recorded
        body = ("- A1 [DISPATCHED] round 1 — basis: brief\n"
               "- A2 [DISPATCHED] a second, unrelated round — basis: brief\n")
        v = self.sweep(body)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN")

    def test_closure_and_waves_scope_is_unchanged(self):
        # E-F scopes the fire to sweep/lint only; closure's own
        # blocking set and waves are untouched
        body = ("- A1 [DISPATCHED] round 1 — basis: brief\n"
               "- F5 [VERIFIED] queued finding — basis: probe\n")
        wv = self.waves(body)
        self.assertEqual(wv["verdict"], "WAVES_COMPUTED")


# ---------------------------------------------------- pure-function checks

class TestPureFunctions(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import statiker_record
        self.m = statiker_record

    def tearDown(self):
        sys.path.remove(str(SCRIPT.parent))

    def test_scope_classifier(self):
        self.assertEqual(self.m.classify_scope("unit U3 new letter"), ("unit", "U3"))
        self.assertEqual(self.m.classify_scope("record: bookkeeping"), ("record", None))
        self.assertEqual(self.m.classify_scope("the premise died"), ("scopeless", None))

    def test_defang_text(self):
        text, names = self.m.defang_text("x [VERIFIED] y [ISSUES FOUND] z")
        self.assertEqual(text, "x verified y issues found z")
        self.assertEqual(names, ["verified", "issues found"])

    def test_parse_counts_entries_like_a_newline_grep(self):
        # the parity the desk reads with `grep -c '^- '`
        # the form feed makes splitlines() see a SECOND entry on one
        # physical line — an entry the file does not contain
        text = (HEADER +
                "- F1 [VERIFIED] a fact — basis: y"
                "\x0c- F3 [VERIFIED] phantom entry — basis: y\n"
                "- F2 [VERIFIED] plain — basis: y\n")
        entries, _, _, _ = self.m.parse_tracker(text)
        grep = sum(1 for l in text.split("\n") if l.startswith("- "))
        self.assertEqual(len(entries), grep)

    def test_latest_map(self):
        entries = [
            self.m.Entry(1, "F", "F1", "PENDING", "b", "x"),
            self.m.Entry(2, "F", "F1", "VERIFIED", "b", "x"),
            self.m.Entry(3, "D", "D1", "COMMITTED", "b", "x"),
        ]
        latest = self.m.latest_by_id(entries)
        self.assertEqual(latest["F1"].tag, "VERIFIED")
        self.assertEqual(latest["D1"].tag, "COMMITTED")

    def test_declarator_bookkeeping_correction_undeclares_under_latest_line_wins(self):
        # P38 (BACKLOG.md:47, F147): F2 declares U1's a.txt write-set
        # path, a malformed redeclare under the SAME id follows (a
        # near-miss machine-token violation), then a clean redeclare
        # restates it — and then a bookkeeping-style `corrects line`
        # entry, ALSO under id F2, targets the malformed line. Under
        # plain latest-line-wins the correcting line becomes "the" F2
        # body, which is not a write-set line at all — a.txt drops out
        # of U1's resolved write-set though a live declaration for it
        # still stands. The refusal (hold: declarator-bookkeeping)
        # keeps the correcting line from ever becoming F2's latest.
        prefix = (HEADER +
                  "- F2 [VERIFIED] unit U1 write-set: a.txt — basis: design\n"
                  "- F2 [VERIFIED] unit U1 write-set a.txt — basis: design\n")
        n2 = next(i for i, l in enumerate(prefix.split("\n"), 1)
                  if l == "- F2 [VERIFIED] unit U1 write-set a.txt — basis: design")
        text = (prefix +
                "- F2 [VERIFIED] unit U1 write-set: a.txt — basis: design\n"
                "- F3 [VERIFIED] unit U1 write-set: b.txt — basis: design\n"
                "- F4 [VERIFIED] unit U1 write-set: c.txt — basis: design\n"
                "- F5 [VERIFIED] unit U1 write-set: d.txt — basis: design\n"
                "- F6 [VERIFIED] unit U1 write-set: e.txt — basis: design\n"
                f"- F2 [VERIFIED] record: corrects line {n2} — basis: y\n")
        entries, violations, meta, reach = self.m.parse_tracker(text)
        self.assertIn("declarator-bookkeeping", {v["code"] for v in violations})
        write_sets, unplannable, waves, spellings = self.m.waves_over_units(entries)
        self.assertEqual(write_sets["U1"],
                         {"a.txt", "b.txt", "c.txt", "d.txt", "e.txt"})

        # 0.2.84 T2: the pure-function call above never touches
        # annotate_repairs's actual output through the command
        # verdict — route the same scenario through `lint` so the
        # repair FIELD (B3) is graded, not just the code.
        with tempfile.TemporaryDirectory() as tmp:
            tmpdir = Path(tmp)
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmpdir,
                           env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"},
                           capture_output=True, check=True)
            p = tmpdir / "t.md"
            p.write_text(text)
            result = tool(["lint", "--tracker", str(p)], cwd=tmpdir)
            lines = [l for l in result.stdout.split("\n")
                    if l.startswith(VERDICT_PREFIX)]
            v = json.loads(lines[0][len(VERDICT_PREFIX):])
            viol = next(x for x in v["violations"]
                       if x["code"] == "declarator-bookkeeping")
            self.assertNotIn("unclassified", viol["repair"])
            self.assertTrue(viol["repair"].startswith("supersede-whole:"),
                            viol["repair"])


# ---------------------------------------------------------- golden corpus

GOLDEN_DIR = REPO_ROOT / "tools" / "golden-corpus"
# Two (tracker, golden) pairs: the rich tracker carries 28 codes and
# cannot ALSO carry admission-window (a single header's Status/Phase
# fields are each either invalid — status-enum/phase-enum's own rows
# — or valid-and-past-ADMISSION_WINDOW, never both on one field in
# one header); tracker-admission.md is the "different single-tracker
# file" the rich tracker's own EXEMPT reason names — a minimal
# fixture whose Phase line is valid and placed past line 20, carrying
# admission-window ALONE. Together the two pairs reach all 29
# RULE_MINT_VERSION codes and EXEMPT is empty.
GOLDEN_PAIRS = (
    (GOLDEN_DIR / "tracker.md", GOLDEN_DIR / "expected-violations.json"),
    (GOLDEN_DIR / "tracker-admission.md",
     GOLDEN_DIR / "expected-violations-admission.json"),
)


class TestGoldenCorpusSweep(unittest.TestCase):
    """st-28: a regression battery over `sweep`'s full hit SET on two
    rich, COMMITTED trackers (GOLDEN_PAIRS) — the class of defect the
    0.2.84 checkpoint review's B1/B2 slipped through a 482-green
    suite: `basis_id_citations` silently NARROWED across versions (a
    live-basis check went green on citation shapes it correctly fired
    on at c19c829) because the battery's own tests were derived from
    the new helper's intent — same-parentage expectations move with
    the mutant, so nothing caught the regression
    (dev-notes/OBSERVATIONS.md, 2026-09-10 checkpoint-review
    dispositions, B1/B2). The rich tracker's incident rows (F20-F25,
    its Block: basis-cites-invalidated section) are the exact B1/B2
    citation shapes: `(F20)`, `F20)`, `F20.`, `tools/x.py:40 F20`,
    `the probe: F20`.

    Coverage is DERIVED from the RUNNING module's RULE_MINT_VERSION
    (imported, never a restated list — Fixing, what a check anchors
    to: a coverage basis restated from the source it grades cannot
    age loudly). Red on ANY code's hits shrinking or growing in
    EITHER pair (test_sweep_hit_set_matches_golden, one subTest per
    pair), and on a new code minted with no corpus row anywhere
    across both goldens (test_coverage_matches_rule_mint_version).

    SECOND PAIR, provenance (dispatcher follow-up after the st-28
    commit, same brief): the first cut's EXEMPT={admission-window}
    read the brief's own admission rule ("a code sweep cannot emit
    over A single tracker file") too literally — sweep DOES emit
    admission-window over a DIFFERENT single tracker (the reason
    string said so), so as built the code could silently stop firing
    with no red anywhere. tracker-admission.md is that different
    tracker: a minimal header whose Phase line is valid and placed
    past ADMISSION_WINDOW (line 20), nothing else present. EXEMPT is
    now {} — every RULE_MINT_VERSION code has a golden row in one
    pair or the other. st-34 (n1): a code's row is not required to be
    disjoint across pairs — a code legitimately present in both is not
    itself a defect, and a code MOVING between pairs already shows as
    REMOVED/ADDED in test_sweep_hit_set_matches_golden above, so the
    cross-pair disjointness assertion this class used to carry only
    duplicated that coverage while over-firing on the legitimate case;
    removed.

    Red-first proof (executed manually against the committed
    fixtures before each version of this class was trusted — not
    re-run by the suite itself, since these arms need historical tool
    checkouts or mutate the working tree):
      First pair, three arms (st-28 original commit):
      1. INCIDENT (shrink) — `sweep` over tracker.md with the tool
         extracted at 2baa349 (st-25) is MISSING all five
         basis-cites-invalidated incident hits (lines 90-94); the
         tool at c19c829 (0.2.82 re-review, the pre-regression
         baseline) carries all five, matching HEAD/golden. Diffs from
         codes minted after either commit are expected and were
         observed (foreign-id-suspect, landing-missing: both minted
         0.2.84, absent at c19c829); an additional expected diff
         comes from an UNRELATED historical fix (0.2.85 RB1/N2, the
         write-set declarator's `(corrects line <n>)` suffix
         stripping) not yet present at either historical sha, which
         changes how tracker.md's declarator-bookkeeping block (lines
         31-33) parses under both old tool versions — noted, not a
         gap, since the required incident rows (F21-F25) behaved
         exactly as predicted.
      2. GROWTH — dropping hold_violations' AUTO-ACCEPTED exemption
         in the working tree makes hold-form ALSO fire on tracker.md's
         clean control (F19, line 28) — an ADDED hit vs golden;
         reverted (`git checkout --`), `git diff` empty after.
      3. REACH — adding `"golden-probe-code": "0.0.0"` to
         RULE_MINT_VERSION in the working tree makes
         test_coverage_matches_rule_mint_version's own equality fail
         (the new code has no corpus row in either golden); reverted
         the same way.
      Second pair, two arms (this follow-up):
      4. COVERAGE-FIRST — with EXEMPT emptied and only the first pair
         registered, test_coverage_matches_rule_mint_version FAILS,
         naming admission-window as missing; adding the second pair
         makes it PASS.
      5. SUPPRESSION — a targeted string replace in the working tree
         (never a whole-file `git checkout`, since other uncommitted
         work can share the file) makes the admission-window `elif`
         branch for Phase a no-op; running sweep over
         tracker-admission.md then shows admission-window REMOVED
         from the produced hit set — the pair's own
         test_sweep_hit_set_matches_golden subTest fails; the reverse
         replace restores it, `git diff -- plugin` empty after."""

    EXEMPT = {}

    def setUp(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import statiker_record
        self.m = statiker_record

    def tearDown(self):
        sys.path.remove(str(SCRIPT.parent))

    def _sweep_verdict(self, tracker):
        r = subprocess.run(
            [sys.executable, str(SCRIPT), "sweep", "--tracker", str(tracker)],
            capture_output=True, text=True, timeout=60)
        lines = [l for l in r.stdout.split("\n") if l.startswith(VERDICT_PREFIX)]
        self.assertEqual(
            len(lines), 1,
            f"expected one verdict line, stdout:\n{r.stdout}\nstderr:\n{r.stderr}")
        return json.loads(lines[0][len(VERDICT_PREFIX):])

    def _hit_set(self, verdict, tracker_lines):
        out = set()
        for v in verdict.get("violations", []):
            ln = v["line"]
            text = (tracker_lines[ln - 1].strip()
                    if 0 < ln <= len(tracker_lines) else "")
            out.add((ln, v["code"], text))
        return out

    def test_sweep_hit_set_matches_golden(self):
        for tracker, golden_path in GOLDEN_PAIRS:
            with self.subTest(tracker=tracker.name):
                tracker_lines = tracker.read_text().split("\n")
                verdict = self._sweep_verdict(tracker)
                produced = self._hit_set(verdict, tracker_lines)
                if os.environ.get("STATIKER_GOLDEN_REGEN") == "1":
                    golden_list = sorted(
                        [{"line": l, "code": c, "text": t}
                         for (l, c, t) in produced],
                        key=lambda g: (g["line"], g["code"]))
                    golden_path.write_text(
                        json.dumps(golden_list, indent=2,
                                  ensure_ascii=False) + "\n")
                    self.fail(
                        f"golden regenerated — review `git diff "
                        f"{golden_path.relative_to(REPO_ROOT)}` before "
                        f"committing")
                golden = {(g["line"], g["code"], g["text"])
                         for g in json.loads(golden_path.read_text())}
                removed = golden - produced
                added = produced - golden
                if removed or added:
                    msg = [f"golden-corpus sweep mismatch on {tracker.name} "
                          f"(parsed sets, not rendered text):"]
                    for l, c, t in sorted(removed):
                        msg.append(f"REMOVED (in golden, not produced): "
                                  f"{c} @ line {l}: {t}")
                    for l, c, t in sorted(added):
                        msg.append(f"ADDED (produced, not in golden): {c} @ "
                                  f"line {l}: {t}")
                    self.fail("\n".join(msg))

    def test_coverage_matches_rule_mint_version(self):
        codes_in_golden = set()
        for _tracker, golden_path in GOLDEN_PAIRS:
            codes_in_golden |= {g["code"]
                                for g in json.loads(golden_path.read_text())}
        self.assertEqual(codes_in_golden & set(self.EXEMPT), set(),
                         "an EXEMPT code must never also carry a golden row")
        self.assertEqual(
            set(self.m.RULE_MINT_VERSION), codes_in_golden | set(self.EXEMPT),
            "every RULE_MINT_VERSION code needs a golden row (in any "
            "pair) or an EXEMPT entry — a new code with neither is exactly "
            "what this red-first coverage assertion exists to catch")
        # st-34 (n1): the cross-pair disjointness assertion this method
        # used to carry here is REMOVED — it fired on a code
        # legitimately present in both trackers, which is not a
        # defect; a code MOVING between pairs already shows as
        # REMOVED/ADDED in test_sweep_hit_set_matches_golden above.


# ----- st-30(1): declarator-bookkeeping's violation TEXT (and the
# ----- apply_supersession docstring) still prescribed "repair with a
# ----- fresh id" — the grammar refuses a fresh id there (P38); the
# ----- same-id, same-unit supersede-whole form (REPAIR_DECLARATOR_
# ----- BOOKKEEPING, SKILL.md's own clause, 0.2.86 N3) is the reachable
# ----- repair. 0.2.86 re-review finding 1.

class TestSt30Item1DeclaratorBookkeepingTextNamesSupersedeWhole(RecordFixture):
    """0.2.86 re-review, finding 1: apply_supersession's
    declarator-bookkeeping violation TEXT and its own docstring said
    "repair with a fresh id", contradicting REPAIR_DECLARATOR_
    BOOKKEEPING and the SKILL.md clause it already carries (0.2.86
    N3), and the grammar refuses a fresh-id correction there (P38: a
    fresh-id correcting line under the declarator id is what the
    refusal exists to bar in the first place). FIX: both texts name
    the same-id, same-unit supersede-whole form. Red: the violation's
    own `text` field names "fresh id" today. Control: the
    supersede-whole repair the (fixed) text prescribes sweeps the
    tracker clean, unaffected by the text-only fix — green before and
    after."""

    def _tracker(self):
        prefix = (
            "- F2 [VERIFIED] unit U1 write-set a.txt — basis: design\n"
            "- F2 [VERIFIED] unit U1 write-set: a.txt — basis: design\n")
        n = self.lineno_of(prefix, "write-set a.txt — basis: design")
        return prefix, n

    def test_violation_text_does_not_prescribe_fresh_id(self):
        prefix, n = self._tracker()
        body = prefix + f"- F2 [VERIFIED] record: corrects line {n} — basis: y\n"
        v = self.lint(body)
        viol = next(x for x in v["violations"]
                   if x["code"] == "declarator-bookkeeping")
        self.assertNotIn("fresh id", viol["text"], viol["text"])

    def test_supersede_whole_repair_sweeps_clean(self):
        # control: the same-id, same-unit supersede-whole repair the
        # text (and REPAIR_DECLARATOR_BOOKKEEPING) prescribes must
        # actually clear the hold, unaffected by the text-only fix —
        # green both before and after
        prefix, n = self._tracker()
        body = prefix + (
            f"- F2 [VERIFIED] unit U1 write-set: a.txt "
            f"(corrects line {n}) — basis: design\n")
        v = self.lint(body)
        self.assertEqual(v["verdict"], "LINT_CLEAN", v)



RACE_SHIM = r"""#!/usr/bin/env python3
import os, subprocess, sys
real, mark, repo = (os.environ["RACE_REAL_GIT"],
                    os.environ["RACE_MARK"], os.environ["RACE_REPO"])
a = sys.argv[1:]
resolution = ((len(a) >= 2 and a[0] == "show" and ":" in a[1])
              or (len(a) >= 3 and a[0] == "rev-parse" and a[1] == "--verify"))
p = subprocess.run([real, *a], capture_output=True)
sys.stdout.buffer.write(p.stdout)
sys.stderr.buffer.write(p.stderr)
if resolution and not os.path.exists(mark):
    open(mark, "w").close()
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"}
    with open(os.path.join(repo, "t.md"), "w") as f:
        f.write(os.environ["RACE_TEXT_B"])
    for cmd in (["add", "t.md"],
                ["-c", "user.name=R", "-c", "user.email=r@e",
                 "commit", "-q", "-m", "the racing commit"]):
        subprocess.run([real, *cmd], cwd=repo, env=env, capture_output=True)
sys.exit(p.returncode)
"""


class TestResolveOnceUnderAConcurrentCommit(unittest.TestCase):
    """The permanent arm for the double-resolution class (st-34 n4,
    fixed at 36233e5): `filter` and `pinned` must resolve a symbolic
    `--sha` ONCE and read the record's content at that resolved sha.
    Resolved twice, a commit landing between the two calls pairs one
    commit's CONTENT with another commit's SHA — and the verdict is
    well-formed either way, which is why only a race separates them.

    Why this arm is permanent where the suite's other live-mutation
    proofs are not: the repo's convention exempts arms that need a
    historical tool checkout or that mutate the working tree
    (TestGoldenCorpusSweep's docstring). This one does neither — it
    builds its own throwaway repo and races it with a PATH-early `git`
    shim, so nothing outside the temp dir is touched and no old tool is
    needed. The lane that fixed n4 proved it by hand and flagged the
    absence; a hand proof that is never re-run lets the next regression
    make the same finding again.

    Discrimination: the shim advances the ref exactly once, and only on
    a resolution call, so the two commits differ by construction. The
    arm asserts that the shim actually fired (a harness that failed to
    race is vacuous, not green) and that the emitted `sha` is the
    PRE-race tip — the commit whose content both the fixed and the
    broken tool read. Broken, `sha` names the post-race commit instead.

    Red-first, executed 2026-09-12 against the pre-fix script (the
    statiker_record.py blob at 7a0c5b7, run from a scratch copy):
    `pinned` emitted the post-race sha while its content came from the
    pre-race commit, and `filter` did the same — both arms red, both
    green at HEAD. Baseline stated first: the unmutated suite was green
    (543 passed) before the arm was written.

    st-44 (A3, Stage-2d replay finding, adjudicated 58f9300): the two
    assertions below asserted `v["sha"] == commit_a` plus the instrument
    check that the shim fired, but neither asserted that the CONTENT
    read came from commit_a — while this docstring states that premise
    as fact ("the commit whose content both the fixed and the broken
    tool read"). Severity is low: a resolve-once tool takes content and
    sha from the same resolution by construction, so no currently
    reachable defect sits behind the gap (a tool that resolved sha
    correctly but read content from elsewhere would pass the sha check
    and fail a content check — that pairing is what closes the gap).
    Each test now also asserts on the content actually read: `pinned`'s
    own divergence evidence names both sides' literal text, so the
    PINNED side is asserted to carry commit_a's distinguishing phrase
    and not commit_b's; `filter`'s `--out` artifact is asserted
    byte-identical to TEXT_A.
    """

    TEXT_A = HEADER + "- F1 [VERIFIED] the pinned content — basis: design\n"
    TEXT_B = HEADER + "- F1 [VERIFIED] the racing content — basis: design\n"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"}
        self._git("init", "-q", "-b", "main")
        (self.repo / "t.md").write_text(self.TEXT_A)
        self._git("add", "t.md")
        self._git("-c", "user.name=R", "-c", "user.email=r@e",
                  "commit", "-q", "-m", "the pinned commit")
        self.commit_a = self._git("rev-parse", "HEAD").stdout.strip()

        shim_dir = self.root / "bin"
        shim_dir.mkdir()
        shim = shim_dir / "git"
        shim.write_text(RACE_SHIM)
        shim.chmod(0o755)
        self.race_env = {
            **self.env,
            "PATH": f"{shim_dir}{os.pathsep}{os.environ['PATH']}",
            "RACE_REAL_GIT": shutil.which("git"),
            "RACE_MARK": str(self.root / "fired"),
            "RACE_REPO": str(self.repo),
            "RACE_TEXT_B": self.TEXT_B,
        }

    def tearDown(self):
        self._tmp.cleanup()

    def _git(self, *args, env=None):
        return subprocess.run(["git", *args], cwd=self.repo,
                              env=env or self.env, capture_output=True,
                              text=True, check=True)

    def _raced(self, args):
        p = subprocess.run([sys.executable, str(SCRIPT), *args],
                           cwd=self.repo, env=self.race_env,
                           capture_output=True, text=True, timeout=60)
        lines = [l for l in p.stdout.split("\n")
                 if l.startswith(VERDICT_PREFIX)]
        self.assertEqual(len(lines), 1,
                         f"stdout:\n{p.stdout}\nstderr:\n{p.stderr}")
        v = json.loads(lines[0][len(VERDICT_PREFIX):])
        head = self._git("rev-parse", "HEAD").stdout.strip()
        self.assertNotEqual(
            head, self.commit_a,
            "the shim never fired — no commit landed between the two "
            "resolutions, so this arm raced nothing")
        return v

    def test_pinned_emits_the_sha_whose_content_it_read(self):
        v = self._raced(["pinned", "--tracker", "t.md", "--sha", "main"])
        self.assertEqual(
            v.get("sha"), self.commit_a,
            f"pinned emitted a sha it did not read at: {v}")
        # A3: the sha check above does not by itself prove the CONTENT
        # read came from commit_a — a tool that resolved sha correctly
        # but read content elsewhere would still pass it. The race
        # fixture diverges TEXT_A from TEXT_B at the tracker's one entry
        # line, so `pinned` (comparing its pinned-side read against the
        # post-race working tree) reports PINNED_REWRITTEN with an
        # `evidence` field naming both sides verbatim; assert the
        # pinned side carries commit_a's distinguishing text.
        pinned_side = v.get("evidence", "").partition(" — current: ")[0]
        self.assertIn(
            "the pinned content", pinned_side,
            f"pinned's own comparison did not show commit_a's content: "
            f"{v}")
        self.assertNotIn(
            "the racing content", pinned_side,
            f"pinned's own comparison showed commit_b's content on the "
            f"pinned side: {v}")

    def test_filter_emits_the_sha_whose_content_it_read(self):
        out = self.root / "artifact.md"
        v = self._raced(["filter", "--tracker", "t.md", "--sha", "main",
                         "--out", str(out)])
        self.assertEqual(
            v.get("sha"), self.commit_a,
            f"filter emitted a sha it did not read at: {v}")
        # A3: same gap as pinned's — assert the artifact filter actually
        # wrote is commit_a's content, not only that it reports commit_a's
        # sha.
        self.assertEqual(
            out.read_text(), self.TEXT_A,
            f"filter's artifact content did not match commit_a's text: "
            f"{v}")



class TestSt35ArmingRetraction(RecordFixture):
    """st-35 follow-up (statiker-df, 2026-09-12, found by probe after
    the arming lane closed): an arming entry is an ORDINARY entry, so
    the record's own supersession rule governs it — a later line with
    the SAME id and a new tag replaces the earlier one. The first cut
    filtered `[VERIFIED]` arming entries and took the last MATCHING
    one, which keeps reading a retracted arm: the retraction line is
    tagged `[INVALIDATED]`, so it fails the tag filter and the stale
    `[VERIFIED]` line survives as the winner.

    Why this is the ruling's own gap and not a nicety: the ruling
    reserves DISARMING to the operator ("arming, or tightening, is the
    desk's; RAISING the threshold or disarming is an operator
    decision") while naming no disarm form. Retraction IS the record's
    disarm form — the same supersession every other entry class uses —
    so honouring it closes the gap with no new grammar, which is the
    same argument that put arming on an appended entry in the first
    place.

    Red-first, executed 2026-09-12 against 8f0884f (the arming lane's
    own commit, before this fix): `test_a_retracted_arm_does_not_arm`
    failed with the tool reporting "armed from F1's appended entry
    (tripwire armed at 2)" over a retraction line. Baseline stated
    first: the suite was green at 555 before this arm was written. The
    two control tests below passed before AND after — they pin the
    behaviour the fix must not move.
    """

    ARM_2 = "- F1 [VERIFIED] record: tripwire armed at 2 — basis: desk\n"

    def test_a_retracted_arm_does_not_arm(self):
        # the operator's disarm: same id, later line, INVALIDATED
        body = self.ARM_2 + (
            "- F1 [INVALIDATED] record: tripwire armed at 2 — basis: "
            "operator retracts the arm\n")
        v = self.tripwire(body)
        self.assertEqual(v["verdict"], "TRIPWIRE_SILENT", v)
        self.assertEqual(
            v["reason"], "unarmed",
            f"a retracted arming entry still armed the breaker: {v}")
        self.assertIsNone(v["threshold"], v)

    def test_a_superseded_arm_reads_its_latest_value(self):
        # CONTROL (green before and after): same id, later line, still
        # VERIFIED — an ordinary re-arm, latest value wins
        body = self.ARM_2 + (
            "- F1 [VERIFIED] record: tripwire armed at 5 — basis: desk\n")
        v = self.tripwire(body)
        self.assertEqual(v["threshold"], 5, v)

    def test_a_later_arm_under_a_new_id_wins(self):
        # CONTROL (green before and after): latest LINE across ids
        body = self.ARM_2 + (
            "- F2 [VERIFIED] record: tripwire armed at 7 — basis: desk\n")
        v = self.tripwire(body)
        self.assertEqual(v["threshold"], 7, v)


# ------------- 0.2.105 eve review repair lap (items A, B, C) --------------

# a header at/after the 0.2.105 mint of the codes under test, so no arm
# is confounded by RETRO netting (a line written under an older stamp
# never grades under a code minted later)
HEADER_105 = HEADER.replace("Skill: statiker 0.2.33", "Skill: statiker 0.2.105")


class TestEveRepairAContainmentLabel(RecordFixture):
    """Eve review repair A: the exact label admits an interior-space
    path; `filter` holds on a malformed label only when the pinned
    record carries a LIVE, NON-RETRO containment-near-miss as sweep
    grades it (body region, correction-shed, retro-netted) — never a
    raw-line scan; the code is mint-gated."""

    def _filter(self, body, out_dir, header=HEADER_105):
        f = TestFilter("test_filter_drops_both_species_and_reads_the_sha")
        f._tmp, f.dir = self._tmp, self.dir
        sha = TestFilter.make_repo_with_tracker(f, header + body)
        out = Path(out_dir) / "artifact.md"
        p = tool(["filter", "--tracker", "t.md", "--sha", sha,
                  "--out", str(out)], cwd=self.dir)
        return self.verdict(p), p, out

    def test_corrected_mistyped_label_plus_correct_one_writes(self):
        with tempfile.TemporaryDirectory() as scope_root:
            body = (f"Containment: {scope_root}\n"
                    f"CONTAINMENT: {scope_root}\n"
                    "- F1 [VERIFIED] kept — basis: y\n")
            n = self.lineno_of(body, "Containment:", header=HEADER_105)
            body += (f"- F2 [VERIFIED] record: corrects line {n} — "
                     f"basis: the containment-near-miss verdict at "
                     f"line {n}\n")
            codes = self.violation_codes(self.sweep(body, header=HEADER_105))
            self.assertNotIn("containment-near-miss", codes)
            v, _, out = self._filter(body, scope_root)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)
            self.assertTrue(out.exists())

    def test_head_region_prose_is_not_a_label(self):
        header = HEADER_105.replace(
            "## Cycle 1\n",
            "Containment: keep every artifact under ~/work please.\n\n"
            "## Cycle 1\n")
        with tempfile.TemporaryDirectory() as elsewhere:
            body = "- F1 [VERIFIED] kept — basis: y\n"
            self.assertNotIn(
                "containment-near-miss",
                self.violation_codes(self.lint(body, header=header)))
            v, _, out = self._filter(body, elsewhere, header=header)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)

    def test_spaced_path_inside_scope_writes(self):
        with tempfile.TemporaryDirectory() as td:
            scope = Path(td) / "scope root"
            scope.mkdir()
            body = (f"CONTAINMENT: {scope}\n"
                    "- F1 [VERIFIED] kept — basis: y\n")
            self.assertNotIn(
                "containment-near-miss",
                self.violation_codes(self.lint(body, header=HEADER_105)))
            v, _, out = self._filter(body, scope)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)
            self.assertTrue(out.exists())

    def test_spaced_path_outside_scope_holds(self):
        with tempfile.TemporaryDirectory() as td, \
                tempfile.TemporaryDirectory() as elsewhere:
            scope = Path(td) / "scope root"
            scope.mkdir()
            body = (f"CONTAINMENT: {scope}\n"
                    "- F1 [VERIFIED] kept — basis: y\n")
            v, _, out = self._filter(body, elsewhere)
            self.assertEqual(v["verdict"], "ARTIFACT_CONTAINMENT_HOLD", v)
            self.assertEqual(v["containment_scope"],
                             [str(scope)])
            self.assertNotIn("malformed_containment", v)
            self.assertFalse(out.exists())

    def test_uncorrected_body_near_miss_still_holds(self):
        # MUST NOT MOVE
        with tempfile.TemporaryDirectory() as elsewhere:
            slip = "Containment: /x"
            body = slip + "\n- F1 [VERIFIED] kept — basis: y\n"
            v, _, out = self._filter(body, elsewhere)
            self.assertEqual(v["verdict"], "ARTIFACT_CONTAINMENT_HOLD", v)
            self.assertEqual(v["malformed_containment"], [slip])
            self.assertFalse(out.exists())

    def test_doubled_space_is_still_a_near_miss(self):
        # MUST NOT MOVE
        slip = "CONTAINMENT:  /x"
        body = "- F1 [VERIFIED] a fact — basis: y\n" + slip + "\n"
        self.assertIn("containment-near-miss",
                      self.violation_codes(self.lint(body, header=HEADER_105)))
        with tempfile.TemporaryDirectory() as elsewhere:
            v, _, out = self._filter(slip + "\n", elsewhere)
            self.assertEqual(v["verdict"], "ARTIFACT_CONTAINMENT_HOLD", v)
            self.assertEqual(v["malformed_containment"], [slip])

    def test_retro_graded_near_miss_never_holds(self):
        # the same uncorrected slip under a header older than the
        # code's mint grades RETRO in sweep, so the filter writes
        with tempfile.TemporaryDirectory() as elsewhere:
            body = "Containment: /x\n- F1 [VERIFIED] kept — basis: y\n"
            v, _, out = self._filter(body, elsewhere, header=HEADER)
            self.assertEqual(v["verdict"], "ARTIFACT_WRITTEN", v)

    def test_code_is_mint_gated(self):
        sys.path.insert(0, str(SCRIPT.parent))
        try:
            import statiker_record
        finally:
            sys.path.remove(str(SCRIPT.parent))
        self.assertIn("containment-near-miss",
                      statiker_record.FORM_CODES_MINT_GATED)
        self.assertTrue(statiker_record.is_retro(
            "containment-near-miss", 9,
            [{"line": 4, "version": "0.2.33"}]))
        self.assertFalse(statiker_record.is_retro(
            "containment-near-miss", 9,
            [{"line": 4, "version": "0.2.105"}]))


class TestEveRepairBUnitConvergence(RecordFixture):
    """Eve review repair B: a finding LIST on UNCONVERGED; a record
    counts only when [VERIFIED] and its A-id exists; the near-miss
    lint; the close guard's population is D-units plus every unit a
    counting record names, on BOTH closing paths; absence_units."""

    UNITS = ("- D1 [COMMITTED] unit U1 add feature X — basis: design\n"
             "- D2 [COMMITTED] unit U2 add feature Y — basis: design\n"
             "- A1 [DISPATCHED] round 1 — basis: brief\n")
    ZD = "- A1 [ZERO-DELTA] clean return — basis: report\n"
    BIT = "- A1 [BIT] findings — basis: report\n"
    CONV1 = ("- F1 [VERIFIED] record: unit U1 CONVERGED at A1 — "
             "basis: verdict\n")
    CONV2 = ("- F2 [VERIFIED] record: unit U2 CONVERGED at A1 — "
             "basis: verdict\n")

    def _module(self):
        sys.path.insert(0, str(SCRIPT.parent))
        try:
            import statiker_record
        finally:
            sys.path.remove(str(SCRIPT.parent))
        return statiker_record

    def test_finding_list_grammar(self):
        m = self._module()
        self.assertEqual(
            m.recognize_record_form(
                "record: unit U3 UNCONVERGED at A5 — F7, F8"),
            ("unconverged", "U3", ("A5", ["F7", "F8"])))
        self.assertEqual(
            m.recognize_record_form(
                "record: unit U3 UNCONVERGED at A5 — F7"),
            ("unconverged", "U3", ("A5", ["F7"])))
        self.assertIsNone(m.recognize_record_form(
            "record: unit U3 UNCONVERGED at A5 — F7,F8"))

    def test_finding_list_reopens_a_converged_unit(self):
        body = (self.UNITS + self.CONV1 + self.CONV2 +
                "- F3 [VERIFIED] record: unit U2 UNCONVERGED at A1 "
                "— F5, F6 — basis: retriage\n" + self.ZD)
        v = self.closure(body, header=HEADER_105)
        self.assertEqual(v["verdict"], "ZERO_DELTA_UNCONVERGED", v)
        self.assertEqual(v["unconverged"], ["U2"], v)

    def test_hyphen_form_lints_and_sweep_holds(self):
        bad = ("- F2 [VERIFIED] record: unit U1 UNCONVERGED at A2 - F2 "
               "— basis: retriage\n")
        body = self.UNITS + self.CONV1 + bad + self.ZD
        v = self.lint(body, header=HEADER_105)
        self.assertIn("convergence-near-miss", self.violation_codes(v), v)
        v = self.sweep(body, header=HEADER_105)
        self.assertEqual(v["verdict"], "SWEEP_HOLDS", v)
        self.assertIn("convergence-near-miss", self.violation_codes(v), v)
        # control: the exact form lints and sweeps without the code
        good = ("- F2 [VERIFIED] record: unit U1 UNCONVERGED at A1 "
                "— F2 — basis: retriage\n")
        for v in (self.lint(self.UNITS + self.CONV1 + good + self.ZD,
                            header=HEADER_105),
                  self.sweep(self.UNITS + self.CONV1 + good + self.ZD,
                             header=HEADER_105)):
            self.assertNotIn("convergence-near-miss",
                             self.violation_codes(v), v)

    def test_near_miss_repair_route_is_followable(self):
        """Eve review round 2, B1: the verdict's own repair text,
        followed literally, must clear the hold. The near-miss line
        cites an existing round so the red is the hyphen's alone."""
        bad = ("- F5 [VERIFIED] record: unit U1 UNCONVERGED at A1 - F9 "
               "— basis: retriage\n")
        body = self.UNITS + self.CONV1 + self.CONV2 + bad
        v = self.sweep(body + self.ZD, header=HEADER_105)
        hit = [x for x in v["violations"]
               if x["code"] == "convergence-near-miss"]
        self.assertEqual(len(hit), 1, v)
        self.assertTrue(hit[0]["repair"].startswith("bookkeeping:"), hit)
        n = hit[0]["line"]
        fixed = (body +
                 f"- F5 [VERIFIED] record: corrects line {n} — basis: "
                 f"the convergence-near-miss verdict at line {n}\n"
                 "- F6 [VERIFIED] record: unit U1 UNCONVERGED at A1 "
                 "— F9 — basis: retriage\n" + self.ZD)
        v = self.sweep(fixed, header=HEADER_105)
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)
        v = self.closure(fixed, header=HEADER_105)
        self.assertEqual(v["verdict"], "ZERO_DELTA_UNCONVERGED", v)
        self.assertEqual(v["unconverged"], ["U1"], v)

    def test_near_miss_bars_closure_on_both_closing_paths(self):
        """Eve review round 2, M2: a malformed UNCONVERGED leaves the
        unit converged for the guard, so closure itself must refuse to
        read past it — sweep is not consulted between a round's return
        and unit dispatch."""
        bad = ("- F3 [VERIFIED] record: unit U2 UNCONVERGED at A1 - F9 "
               "— basis: retriage\n")
        for closing in (self.ZD, self.BIT):
            body = self.UNITS + self.CONV1 + self.CONV2 + bad + closing
            for unit in (None, "U2"):
                v = self.closure(body, unit=unit, header=HEADER_105)
                self.assertEqual(v["verdict"],
                                 "CLOSURE_RECORD_MALFORMED", (closing, v))
                self.assertEqual(self.violation_codes(v),
                                 {"convergence-near-miss"}, v)
        # control: without the malformed line both paths read on
        ok = self.UNITS + self.CONV1 + self.CONV2 + self.ZD
        self.assertEqual(self.closure(ok, header=HEADER_105)["verdict"],
                         "CLOSURE_LIVE")

    def test_pending_record_does_not_count_lints_and_closure_stays(self):
        body = (self.UNITS + self.CONV1 +
                "- F2 [PENDING] record: unit U2 CONVERGED at A99 "
                "— basis: unverified\n" + self.ZD)
        v = self.closure(body, header=HEADER_105)
        # closure refuses to read past the malformed record (round 2,
        # M2); were the line to COUNT it would not lint, and this
        # verdict would read on instead
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED", v)
        self.assertEqual(self.violation_codes(v),
                         {"convergence-near-miss"}, v)
        self.assertIn("convergence-near-miss",
                      self.violation_codes(self.lint(body, header=HEADER_105)))

    def test_missing_a_id_does_not_count(self):
        body = (self.UNITS + self.CONV1 +
                "- F2 [VERIFIED] record: unit U2 CONVERGED at A99 "
                "— basis: verdict\n" + self.ZD)
        v = self.closure(body, header=HEADER_105)
        # closure refuses to read past the malformed record (round 2,
        # M2); were the line to COUNT it would not lint, and this
        # verdict would read on instead
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED", v)
        self.assertEqual(self.violation_codes(v),
                         {"convergence-near-miss"}, v)
        self.assertIn("convergence-near-miss",
                      self.violation_codes(self.lint(body, header=HEADER_105)))

    def test_absence_needs_the_tag_only(self):
        absence = ("- F2 [PENDING] record: unit U2 ABSENCE — no "
                   "input reaches it — basis: verdict\n")
        v = self.closure(self.UNITS + self.CONV1 + absence + self.ZD,
                         header=HEADER_105)
        # closure refuses to read past the malformed record (round 2,
        # M2); were the line to COUNT it would not lint, and this
        # verdict would read on instead
        self.assertEqual(v["verdict"], "CLOSURE_RECORD_MALFORMED", v)
        self.assertEqual(self.violation_codes(v),
                         {"convergence-near-miss"}, v)

    def test_unit_named_only_by_an_unconverged_record_bars_the_close(self):
        body = ("- D1 [COMMITTED] the design — basis: probe\n"
                "- A1 [DISPATCHED] round 1 — basis: brief\n"
                "- F1 [VERIFIED] record: unit U7 UNCONVERGED at A1 "
                "— F9 — basis: retriage\n" + self.ZD)
        v = self.closure(body, header=HEADER_105)
        self.assertEqual(v["verdict"], "ZERO_DELTA_UNCONVERGED", v)
        self.assertEqual(v["unconverged"], ["U7"], v)

    def test_terminal_bit_with_an_unconverged_named_unit_bars_the_close(self):
        body = (self.UNITS + self.CONV1 +
                "- F2 [VERIFIED] record: unit U2 UNCONVERGED at A1 "
                "— F9 — basis: retriage\n" + self.BIT)
        v = self.closure(body, header=HEADER_105)
        self.assertEqual(v["verdict"], "ZERO_DELTA_UNCONVERGED", v)
        self.assertEqual(v["unconverged"], ["U2"], v)
        # control: the same record, every unit converged, closes
        ok = self.closure(self.UNITS + self.CONV1 + self.CONV2 + self.BIT,
                          header=HEADER_105)
        self.assertEqual(ok["verdict"], "CLOSURE_LIVE", ok)

    def test_absence_units_lists_an_absence_unit(self):
        absence = ("- F2 [VERIFIED] record: unit U2 ABSENCE — no "
                   "input reaches it — basis: verdict\n")
        for closing in (self.ZD, self.BIT):
            v = self.closure(self.UNITS + self.CONV1 + absence + closing,
                             header=HEADER_105)
            self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)
            self.assertEqual(v["absence_units"], ["U2"], v)
        # control: no ABSENCE record, the field is present and empty
        v = self.closure(self.UNITS + self.CONV1 + self.CONV2 + self.ZD,
                         header=HEADER_105)
        self.assertEqual(v["absence_units"], [], v)

    def test_every_post_closure_verdict_carries_absence_units(self):
        body = (CLOSED + "- F9 [VERIFIED] record: unit U4 ABSENCE — "
                "none reaches it — basis: verdict\n"
                "- F10 [VERIFIED] out-of-scope: spread — basis: probe\n")
        v = self.closure(body, header=HEADER_105)
        self.assertEqual(v["verdict"], "CLOSURE_LEAVINGS_HOLD", v)
        self.assertIn("post_closure", v)
        self.assertEqual(v["absence_units"], ["U4"], v)


class TestEveRepairCVersionHold(RecordFixture):
    """Eve review repair C (record side): the hold reads the HEADER
    `Skill:` line only, and routes `barred`."""

    def _sweep_with_served(self, body, header, served):
        os.environ["STATIKER_SERVED_VERSION"] = served
        try:
            return self.sweep(body, header=header)
        finally:
            del os.environ["STATIKER_SERVED_VERSION"]

    def test_marker_less_header_with_ahead_body_stamp_holds_nothing(self):
        header = ("# Run: test\nStatus: in-progress\n"
                  "Phase: investigate-design\n\nINTENT — do the "
                  "thing.\n\n## Cycle 1\n")
        body = ("SKILL: statiker 0.2.110\n"
                "- F1 [VERIFIED] a fact — basis: y\n")
        v = self._sweep_with_served(body, header, "0.2.105")
        self.assertEqual(v["verdict"], "SWEEP_CLEAN", v)

    def test_version_hold_routes_barred(self):
        header = HEADER.replace("Skill: statiker 0.2.33",
                                "Skill: statiker 9.9.9")
        v = self._sweep_with_served(
            "- F1 [VERIFIED] a fact — basis: y\n", header, "0.2.105")
        self.assertEqual(v["verdict"], "SKILL_VERSION_HOLD", v)
        self.assertEqual(v["route"], "barred", v)


class TestD10NextField(RecordFixture):
    """st-99 D10: the record tool's finish() stamps a non-empty
    `next` beside `route`."""

    def test_real_invocation_payload_carries_next(self):
        v = self.tripwire("", threshold=0)
        self.assertEqual(v["verdict"], "USAGE_ERROR", v)
        self.assertIsInstance(v.get("next"), str, v)
        self.assertTrue(v["next"].strip(), v)


if __name__ == "__main__":
    unittest.main(verbosity=1)
