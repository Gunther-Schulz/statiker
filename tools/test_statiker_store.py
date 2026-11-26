#!/usr/bin/env python3
"""Battery for statiker_store.py — the tool-written record (st-99).

The central claim (dev-notes/2026-11-26-st99-sample-probe-
preregistration.md, P2): for entries the verbs write, six lint codes
cannot occur. Each claim is a PAIR. The hand-written line must draw
the code from today's `statiker_record.py lint` (the instrument is
live on a known positive), and the same content written through the
verbs must either be refused or render to a tracker that lints clean.
P4: `closure` reads a rendered tracker exactly as it reads the same
entries written by hand.

Run: python3 -m pytest tools/test_statiker_store.py -q
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "plugin" / "skills" / "statiker" / "scripts"
STORE = SCRIPTS / "statiker_store.py"
RECORD = SCRIPTS / "statiker_record.py"

HAND_HEADER = """# Run: probe
Status: in-progress
Phase: investigate-design
Skill: statiker 0.2.105
Budget: cycles 7 / rounds 4 / verify 3

## Requirement head

INTENT (operator, verbatim):

    do the thing

R1. the thing is done

## Cycle 1

"""


def run(script, args, cwd):
    p = subprocess.run([sys.executable, str(script), *args], cwd=cwd,
                       capture_output=True, text=True, timeout=60)
    prefix = ("STATIKER-STORE VERDICT: " if script == STORE
              else "STATIKER-RECORD VERDICT: ")
    lines = [l for l in p.stdout.split("\n") if l.startswith(prefix)]
    assert len(lines) == 1, f"stdout:\n{p.stdout}\nstderr:\n{p.stderr}"
    return json.loads(lines[0][len(prefix):]), p.returncode


class Fixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.dir,
                       env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"},
                       capture_output=True, check=True)
        self.rec = self.dir / "run.record.jsonl"
        self.md = self.dir / "run.md"

    def tearDown(self):
        self._tmp.cleanup()

    def store(self, *args):
        return run(STORE, list(args), self.dir)

    def init(self, intent="do the thing", requirements=("the thing is done",)):
        f = self.dir / "intent.txt"
        f.write_text(intent)
        v, _ = self.store("init", "--record", str(self.rec), "--title",
                          "probe", "--intent-file", str(f), "--skill",
                          "0.2.105")
        self.assertEqual(v["verdict"], "INITIALIZED", v)
        for r in requirements:
            v, _ = self.store("require", "--record", str(self.rec),
                              "--text", r)
            self.assertEqual(v["verdict"], "REQUIREMENT_WRITTEN", v)

    def add(self, cls, tag, body, basis, *extra):
        return self.store("add", "--record", str(self.rec), "--class", cls,
                          "--tag", tag, "--body", body, "--basis", basis,
                          *extra)

    def rendered_lint(self):
        v, _ = self.store("render", "--record", str(self.rec),
                          "--out", str(self.md))
        self.assertEqual(v["verdict"], "RENDERED", v)
        return run(RECORD, ["lint", "--tracker", str(self.md)], self.dir)[0]

    def hand_lint(self, body):
        p = self.dir / "hand.md"
        p.write_text(HAND_HEADER + body)
        return run(RECORD, ["lint", "--tracker", str(p)], self.dir)[0]

    @staticmethod
    def codes(v):
        return {x["code"] for x in v.get("violations", [])}


class TestHandHeaderIsClean(Fixture):
    def test_control_header_lints_clean(self):
        # the pairs below attribute each code to the planted line alone
        v = self.hand_lint("- F1 [VERIFIED] fine — basis: x\n")
        self.assertEqual(v["verdict"], "LINT_CLEAN", v)


class TestSixCodesUnreachable(Fixture):
    """P2, one pair per code."""

    def test_entry_form(self):
        self.assertIn("entry-form", self.codes(self.hand_lint(
            "- F1 VERIFIED tag without brackets — basis: x\n")))
        self.init()
        v, _ = self.add("F", "VERIFIED", "tag without brackets", "x")
        self.assertEqual(v["verdict"], "ENTRY_WRITTEN", v)
        self.assertEqual(self.rendered_lint()["verdict"], "LINT_CLEAN")

    def test_entry_near_miss(self):
        self.assertIn("entry-near-miss", self.codes(self.hand_lint(
            "-F1 [VERIFIED] dash without space — basis: x\n")))
        self.init()
        self.add("F", "verified", "dash without space", "x")
        self.assertEqual(self.rendered_lint()["verdict"], "LINT_CLEAN")

    def test_tag_enum(self):
        self.assertIn("tag-enum", self.codes(self.hand_lint(
            "- F1 [COMMITTED] a decision tag on a finding — basis: x\n")))
        self.init()
        v, code = self.add("F", "COMMITTED", "a decision tag", "x")
        self.assertEqual((v["verdict"], code), ("REFUSED", 2))
        self.assertEqual([p["code"] for p in v["problems"]], ["tag"])
        self.assertIn("VERIFIED", v["problems"][0]["fix"])

    def test_tag_literal_in_body(self):
        self.assertIn("tag-literal-in-body", self.codes(self.hand_lint(
            "- F1 [VERIFIED] D2 is still [PENDING] — basis: x\n")))
        self.init()
        self.add("F", "VERIFIED", "D2 is still [PENDING]", "see [VERIFIED] F0")
        self.assertEqual(self.rendered_lint()["verdict"], "LINT_CLEAN")
        # the data keeps the words; only the rendering defangs them
        ev = json.loads(self.rec.read_text().splitlines()[-1])
        self.assertEqual(ev["body"], "D2 is still [PENDING]")
        self.assertIn("D2 is still pending — basis: see verified F0",
                      self.md.read_text())

    def test_basis_missing(self):
        self.assertIn("basis-missing", self.codes(self.hand_lint(
            "- F1 [VERIFIED] no basis at all\n")))
        self.init()
        v, _ = self.add("F", "VERIFIED", "no basis at all", "  ")
        self.assertEqual(v["verdict"], "REFUSED")
        self.assertIn("basis-empty", [p["code"] for p in v["problems"]])

    def test_scope_near_miss(self):
        self.assertIn("scope-near-miss", self.codes(self.hand_lint(
            "- F1 [VERIFIED] Unit U1 capitalised scope — basis: x\n")))
        self.init()
        v, _ = self.add("F", "VERIFIED", "Unit U1 capitalised scope", "x")
        self.assertEqual(v["verdict"], "REFUSED")
        self.assertIn("body-scope", [p["code"] for p in v["problems"]])
        v, _ = self.add("F", "VERIFIED", "capitalised scope", "x",
                        "--unit", "U1")
        self.assertEqual(v["verdict"], "ENTRY_WRITTEN")
        self.assertEqual(self.rendered_lint()["verdict"], "LINT_CLEAN")
        self.assertIn("- F1 [VERIFIED] unit U1 capitalised scope — basis: x",
                      self.md.read_text())


class TestRealisticSequence(Fixture):
    def test_full_cycle_lints_clean_and_counts(self):
        self.init(requirements=("ingest works", "fails toward paper"))
        self.store("cycle", "--record", str(self.rec))
        self.add("D", "PENDING", "one implementation run or a decomposition",
                 "unverified")
        self.add("F", "PENDING", "leg L1 dispatched for venue research",
                 "brief at scratch/L1.md")
        self.add("F", "VERIFIED", "leg L1 returned: ids changed prefix",
                 "GET /conditions, 4465 rows", "--id", "F1")
        self.add("D", "COMMITTED", "decomposition run", "F1", "--id", "D1")
        self.add("F", "VERIFIED", "the run record is pinned", "lock sha abc",
                 "--record-scope")
        self.add("R", "AMENDED", "fails toward paper, loudly", "F1",
                 "--id", "R2")
        self.store("cycle", "--record", str(self.rec))
        self.add("A", "DISPATCHED", "round 1 over the whole design",
                 "brief at scratch/A1.md")
        self.add("A", "ZERO-DELTA", "no findings", "report A1", "--id", "A1")
        self.store("status", "--record", str(self.rec), "--status",
                   "[READY]")
        v = self.rendered_lint()
        self.assertEqual(v["verdict"], "LINT_CLEAN", v)
        text = self.md.read_text()
        self.assertIn("Status: [READY]", text)
        self.assertIn("## Cycle 2", text)
        self.assertIn("R2. fails toward paper", text)

    def test_hostile_intent_stays_in_the_head(self):
        # an operator's text that, unindented, would close the head,
        # open a quote block, read as an R-line or parse as an entry
        self.init(intent="## not a heading\n> not a quote\nR9. not mine\n"
                  "- F7 [VERIFIED] not an entry — basis: none\n\nend")
        self.add("F", "VERIFIED", "only entry", "x")
        v = self.rendered_lint()
        self.assertEqual(v["verdict"], "LINT_CLEAN", v)
        self.assertEqual(v.get("entries"), 1, v)


class TestBridgeClosure(Fixture):
    """P4: closure reads the rendered tracker as it reads the hand one."""

    def closure_of(self, path):
        return run(RECORD, ["closure", "--tracker", str(path)], self.dir)[0]

    def pair(self, hand_body, writes):
        hand = self.dir / "hand.md"
        hand.write_text(HAND_HEADER + hand_body)
        self.init()
        for w in writes:
            self.add(*w)
        self.store("render", "--record", str(self.rec), "--out",
                   str(self.md))
        return self.closure_of(hand)["verdict"], \
            self.closure_of(self.md)["verdict"]

    def test_open_design(self):
        h, r = self.pair(
            "- D1 [COMMITTED] unit U1 use a queue — basis: F1\n",
            [("D", "COMMITTED", "use a queue", "F1", "--unit", "U1")])
        self.assertEqual(h, r)
        self.assertEqual(h, "CLOSURE_ABSENT")

    def test_closed_design(self):
        h, r = self.pair(
            "- D1 [COMMITTED] use a queue — basis: F1\n"
            "- A1 [DISPATCHED] round 1 — basis: brief\n"
            "- A1 [ZERO-DELTA] nothing found — basis: report\n",
            [("D", "COMMITTED", "use a queue", "F1"),
             ("A", "DISPATCHED", "round 1", "brief"),
             ("A", "ZERO-DELTA", "nothing found", "report", "--id", "A1")])
        self.assertEqual(h, r)
        self.assertEqual(h, "CLOSURE_LIVE")


class TestRecordIntegrity(Fixture):
    def test_ids_allocate_per_class(self):
        self.init()
        self.assertEqual(self.add("F", "PENDING", "a", "x")[0]["id"], "F1")
        self.assertEqual(self.add("D", "PENDING", "b", "x")[0]["id"], "D1")
        self.assertEqual(self.add("F", "PENDING", "c", "x")[0]["id"], "F2")

    def test_unknown_id_refused(self):
        self.init()
        v, _ = self.add("F", "VERIFIED", "a", "x", "--id", "F3")
        self.assertEqual(v["problems"][0]["code"], "id-unknown")

    def test_r_entry_needs_a_head_requirement(self):
        self.init(requirements=("one",))
        self.assertEqual(self.add("R", "AMENDED", "a", "x")[0]["problems"][0]
                         ["code"], "id-missing")
        self.assertEqual(self.add("R", "AMENDED", "a", "x", "--id", "R2")[0]
                         ["problems"][0]["code"], "id-unknown")
        self.assertEqual(self.add("R", "AMENDED", "a", "x", "--id", "R1")[0]
                         ["verdict"], "ENTRY_WRITTEN")

    def test_head_closes_at_first_entry(self):
        self.init()
        self.add("F", "PENDING", "a", "x")
        v, _ = self.store("require", "--record", str(self.rec), "--text", "x")
        self.assertEqual(v["problems"][0]["code"], "head-closed")

    def test_refusal_writes_nothing(self):
        self.init()
        before = self.rec.read_bytes()
        self.add("F", "BOGUS", "a\nb", "")
        self.assertEqual(self.rec.read_bytes(), before)

    def test_init_never_overwrites(self):
        self.init()
        before = self.rec.read_bytes()
        f = self.dir / "intent.txt"
        v, code = self.store("init", "--record", str(self.rec), "--title",
                             "t", "--intent-file", str(f), "--skill", "0.2.105")
        self.assertEqual((v["verdict"], code), ("RECORD_EXISTS", 2))
        self.assertEqual(self.rec.read_bytes(), before)

    def test_corrupt_record_refuses_write_and_render(self):
        self.init()
        with open(self.rec, "a") as f:
            f.write('{"seq": 99, "kind": "entry"}\n')
        before = self.rec.read_bytes()
        v, code = self.add("F", "PENDING", "a", "x")
        self.assertEqual((v["verdict"], code), ("RECORD_CORRUPT", 3))
        self.assertEqual(self.rec.read_bytes(), before)
        v, _ = self.store("render", "--record", str(self.rec), "--out",
                          str(self.md))
        self.assertEqual(v["verdict"], "RECORD_CORRUPT")
        self.assertFalse(self.md.exists())

    def test_text_hazards_refused(self):
        self.init()
        v, _ = self.add("F", "PENDING", "see — basis: smuggled", "x")
        self.assertIn("body-basis-token", [p["code"] for p in v["problems"]])
        v, _ = self.add("F", "PENDING", "fix", "corrects line 12")
        self.assertIn("basis-line-reference",
                      [p["code"] for p in v["problems"]])


class TestFindingFields(Fixture):
    """D5: --round/--severity/--evidence/--kind on a new F entry."""

    FIELDS = ("--round", "A1", "--severity", "important", "--evidence",
              "probe", "--kind", "design")

    def codes_of(self, v):
        return [p["code"] for p in v.get("problems", [])]

    def setup_round(self):
        self.init()
        self.add("A", "DISPATCHED", "round 1", "brief")
        self.add("A", "BIT", "round 1 returned", "report", "--id", "A1")

    def test_round_on_non_f_refused(self):
        self.setup_round()
        v, code = self.add("D", "PENDING", "d", "x", *self.FIELDS)
        self.assertEqual((v["verdict"], code), ("REFUSED", 2), v)
        self.assertIn("round-class", self.codes_of(v))

    def test_round_with_id_refused(self):
        self.setup_round()
        self.add("F", "PENDING", "f", "x")
        v, _ = self.add("F", "VERIFIED", "f", "x", "--id", "F1", *self.FIELDS)
        self.assertIn("round-existing", self.codes_of(v))

    def test_unknown_round_refused(self):
        self.setup_round()
        v, _ = self.add("F", "PENDING", "f", "x", "--round", "A2",
                        "--severity", "minor", "--evidence", "probe",
                        "--kind", "design")
        self.assertIn("round-unknown", self.codes_of(v))
        v, _ = self.add("F", "PENDING", "f", "x", "--round", "F1",
                        "--severity", "minor", "--evidence", "probe",
                        "--kind", "design")
        self.assertIn("round-unknown", self.codes_of(v))

    def test_missing_one_of_three_refused(self):
        self.setup_round()
        for drop in ("--severity", "--evidence", "--kind"):
            args = list(self.FIELDS)
            i = args.index(drop)
            del args[i:i + 2]
            before = self.rec.read_bytes()
            v, _ = self.add("F", "PENDING", "f", "x", *args)
            self.assertEqual(v["verdict"], "REFUSED", (drop, v))
            self.assertIn("round-fields-missing", self.codes_of(v))
            self.assertEqual(self.rec.read_bytes(), before)

    def test_field_without_round_refused(self):
        self.setup_round()
        for extra in (("--severity", "minor"), ("--evidence", "probe"),
                      ("--kind", "design")):
            v, _ = self.add("F", "PENDING", "f", "x", *extra)
            self.assertEqual(v["verdict"], "REFUSED", (extra, v))
            self.assertIn("round-missing", self.codes_of(v))

    def test_fields_stored_and_rendered_clean(self):
        self.setup_round()
        v, _ = self.add("F", "PENDING", "the gate misses X", "x", *self.FIELDS)
        self.assertEqual(v["verdict"], "ENTRY_WRITTEN", v)
        ev = json.loads(self.rec.read_text().splitlines()[-1])
        self.assertEqual((ev["round"], ev["severity"], ev["evidence"],
                          ev["finding_kind"]),
                         ("A1", "important", "probe", "design"))
        self.assertEqual(ev["kind"], "entry")
        lint = self.rendered_lint()
        self.assertEqual(lint["verdict"], "LINT_CLEAN", lint)
        self.assertIn("the gate misses X (round A1, important, evidence "
                      "probe, kind design) — basis: x", self.md.read_text())



class TestSettled(Fixture):
    """D6/D7: --settled on an INVALIDATED F, and the `settled` verb."""

    def settled(self):
        return self.store("settled", "--record", str(self.rec))

    def test_settled_refused_off_f_invalidated(self):
        self.init()
        v, _ = self.add("F", "VERIFIED", "f", "x", "--settled")
        self.assertEqual(v["verdict"], "REFUSED", v)
        self.assertIn("settled-tag", [p["code"] for p in v["problems"]])
        v, _ = self.add("D", "INVALIDATED", "d", "x", "--settled")
        self.assertIn("settled-class", [p["code"] for p in v["problems"]])
        self.assertEqual(len(self.rec.read_text().splitlines()), 2)

    def test_settled_stored_and_rendered(self):
        self.init()
        v, _ = self.add("F", "INVALIDATED", "claim", "misread: x", "--settled")
        self.assertEqual(v["verdict"], "ENTRY_WRITTEN", v)
        ev = json.loads(self.rec.read_text().splitlines()[-1])
        self.assertIs(ev["settled"], True)
        self.assertEqual(self.rendered_lint()["verdict"], "LINT_CLEAN")
        self.assertIn("- F1 [INVALIDATED] claim (settled) — basis: misread: x",
                      self.md.read_text())

    def test_settled_verb_lists_only_live_settled(self):
        self.init()
        self.add("F", "PENDING", "settled one", "x")               # F1
        self.add("F", "INVALIDATED", "never settled", "y")         # F2
        self.add("F", "PENDING", "retagged later", "x")            # F3
        self.add("F", "PENDING", "plain open", "x")                # F4
        self.add("F", "INVALIDATED", "settled one-late", "why1",
                 "--id", "F1", "--settled")
        self.add("F", "INVALIDATED", "r", "why3", "--id", "F3", "--settled")
        self.add("F", "PENDING", "r", "reopened", "--id", "F3")
        v, code = self.settled()
        self.assertEqual((v["verdict"], v["route"], code),
                         ("SETTLED_LISTED", "proceed", 0), v)
        self.assertEqual(v["findings"], [
            {"id": "F1", "finding": "settled one", "basis": "why1"}])
        self.assertTrue(v["next"].strip())

    def test_settled_empty_and_missing_and_corrupt(self):
        self.init()
        v, code = self.settled()
        self.assertEqual((v["verdict"], v["findings"], code),
                         ("SETTLED_LISTED", [], 0))
        v, _ = self.store("settled", "--record", str(self.dir / "no.jsonl"))
        self.assertEqual(v["verdict"], "RECORD_MISSING")
        with open(self.rec, "a") as f:
            f.write('{"seq": 99}\n')
        v, _ = self.settled()
        self.assertEqual(v["verdict"], "RECORD_CORRUPT")


class TestRoundGate(Fixture):
    """D4: the stop rule, `round-gate`, one arm per verdict plus the
    qualification boundaries."""

    def gate(self):
        return self.store("round-gate", "--record", str(self.rec))

    def rnd(self, n, tag):
        a = f"A{n}"
        self.add("A", "DISPATCHED", f"round {n}", "brief")
        if tag != "DISPATCHED":
            self.add("A", tag, f"round {n} returned", "report", "--id", a)

    def finding(self, rnd, sev="important", ev="probe", kind="design",
                tag="PENDING"):
        v, _ = self.add("F", "PENDING", "a finding", "x", "--round",
                        f"A{rnd}", "--severity", sev, "--evidence", ev,
                        "--kind", kind)
        self.assertEqual(v["verdict"], "ENTRY_WRITTEN", v)
        if tag != "PENDING":
            self.add("F", tag, "later", "y", "--id", v["id"])
        return v["id"]

    def expect(self, verdict, route, code):
        v, c = self.gate()
        self.assertEqual((v["verdict"], v["route"], c),
                         (verdict, route, code), v)
        self.assertTrue(v["next"].strip())
        return v

    def test_round_in_flight(self):
        self.init()
        self.rnd(1, "DISPATCHED")
        v = self.expect("ROUND_IN_FLIGHT", "barred", 2)
        self.assertEqual(v["round"], "A1")

    def test_round_in_flight_after_a_resolved_round(self):
        self.init()
        self.rnd(1, "BIT")
        self.rnd(2, "DISPATCHED")
        v = self.expect("ROUND_IN_FLIGHT", "barred", 2)
        self.assertEqual(v["round"], "A2")

    def test_stale_dispatch_below_resolved_round_is_not_in_flight(self):
        self.init()
        self.rnd(1, "DISPATCHED")
        self.rnd(2, "ZERO-DELTA")
        self.expect("DESIGN_CLOSED", "proceed", 0)

    def test_no_round_yet(self):
        self.init()
        self.expect("NO_ROUND_YET", "proceed", 0)
        self.rnd(1, "VOID")
        self.expect("NO_ROUND_YET", "proceed", 0)

    def test_round_owed(self):
        self.init()
        self.rnd(1, "BIT")
        f = self.finding(1)
        v = self.expect("ROUND_OWED", "repair-from-verdict", 0)
        self.assertEqual((v["round"], v["findings"]), ("A1", [f]))

    def test_rounds_spent(self):
        self.init()
        for n in (1, 2, 3):
            self.rnd(n, "ZERO-DELTA")
        self.rnd(4, "BIT")
        f = self.finding(4, sev="critical", ev="trace")
        v = self.expect("ROUNDS_SPENT", "surface", 2)
        self.assertEqual((v["round"], v["findings"], v["rounds_used"],
                          v["rounds_budget"]), ("A4", [f], 4, 4))

    def test_void_round_does_not_count_against_budget(self):
        self.init()
        for n in (1, 2, 3):
            self.rnd(n, "BIT")
        f = self.finding(3)
        self.rnd(4, "VOID")
        v = self.expect("ROUND_OWED", "repair-from-verdict", 0)
        self.assertEqual(v["findings"], [f])

    def test_design_closed_lists_open_below_bar(self):
        self.init()
        self.rnd(1, "BIT")
        minor = self.finding(1, sev="minor")
        shadow = self.finding(1, kind="shadow")
        self.finding(1, tag="INVALIDATED")
        v = self.expect("DESIGN_CLOSED", "proceed", 0)
        self.assertEqual((v["round"], v["open_below_bar"]),
                         ("A1", [minor, shadow]))

    def test_below_bar_findings_do_not_owe_a_round(self):
        for kw in ({"sev": "minor"}, {"kind": "shadow"}, {"kind": "record"},
                   {"ev": "judgment"}, {"ev": "contradiction"},
                   {"tag": "INVALIDATED"}):
            with self.subTest(kw=kw):
                self.rec.unlink(missing_ok=True)
                self.init()
                self.rnd(1, "BIT")
                self.finding(1, **kw)
                self.expect("DESIGN_CLOSED", "proceed", 0)

    def test_qualifying_bars_are_met_by_each_member(self):
        for kw in ({"sev": "critical"}, {"sev": "important", "ev": "trace"},
                   {"tag": "VERIFIED"}):
            with self.subTest(kw=kw):
                self.rec.unlink(missing_ok=True)
                self.init()
                self.rnd(1, "BIT")
                self.finding(1, **kw)
                self.expect("ROUND_OWED", "repair-from-verdict", 0)

    def test_earlier_round_finding_does_not_count_after_later_round(self):
        self.init()
        self.rnd(1, "BIT")
        self.finding(1)
        self.rnd(2, "ZERO-DELTA")
        v = self.expect("DESIGN_CLOSED", "proceed", 0)
        self.assertEqual(v["open_below_bar"], [])

    OWED_NEXT = ("repair each listed finding, re-lock (status [READY], "
                 "sweep, lock-check, lock-commit), then dispatch the next "
                 "attack round over the whole design at the new lock; fix "
                 "each open_below_bar finding with its own red-first test "
                 "in its unit")
    CLOSED_NEXT = ("record each unit 'unit U<k> CONVERGED at <round>' (add "
                   "--record-scope), set status in-progress and phase "
                   "implement, then dispatch units through closure --unit; "
                   "fix each open_below_bar finding with its own red-first "
                   "test in its unit")

    def test_i5_below_bar_survives_a_zero_delta_round(self):
        self.init()
        self.rnd(1, "BIT")
        f3 = self.finding(1, tag="VERIFIED")
        f4 = self.finding(1, ev="judgment", tag="VERIFIED")
        v = self.expect("ROUND_OWED", "repair-from-verdict", 0)
        self.assertEqual((v["findings"], v["open_below_bar"]), ([f3], [f4]))
        self.assertEqual(v["next"], self.OWED_NEXT)
        self.rnd(2, "ZERO-DELTA")
        v = self.expect("DESIGN_CLOSED", "proceed", 0)
        self.assertEqual(v["open_below_bar"], [f4])
        self.assertEqual(v["next"], self.CLOSED_NEXT)

    def test_i5_invalidated_below_bar_is_absent(self):
        self.init()
        self.rnd(1, "BIT")
        self.finding(1, ev="judgment", tag="INVALIDATED")
        self.rnd(2, "ZERO-DELTA")
        self.assertEqual(self.expect("DESIGN_CLOSED", "proceed", 0)
                         ["open_below_bar"], [])

    def test_i5_record_kind_is_absent(self):
        self.init()
        self.rnd(1, "BIT")
        self.finding(1, kind="record")
        self.rnd(2, "ZERO-DELTA")
        self.assertEqual(self.expect("DESIGN_CLOSED", "proceed", 0)
                         ["open_below_bar"], [])

    def test_i5_shadow_minor_is_present(self):
        self.init()
        self.rnd(1, "BIT")
        s = self.finding(1, sev="minor", kind="shadow")
        self.rnd(2, "ZERO-DELTA")
        self.assertEqual(self.expect("DESIGN_CLOSED", "proceed", 0)
                         ["open_below_bar"], [s])

    def test_i5_qualifying_earlier_round_in_neither_list(self):
        self.init()
        self.rnd(1, "BIT")
        self.finding(1)
        self.rnd(2, "ZERO-DELTA")
        v = self.expect("DESIGN_CLOSED", "proceed", 0)
        self.assertEqual(v["open_below_bar"], [])

    def test_i5_numeric_order(self):
        self.init()
        self.rnd(1, "BIT")
        ids = [self.finding(1, sev="minor") for _ in range(10)]
        self.rnd(2, "ZERO-DELTA")
        self.assertEqual(self.expect("DESIGN_CLOSED", "proceed", 0)
                         ["open_below_bar"], ids)

    def test_missing_and_corrupt(self):
        self.init()
        v, _ = self.store("round-gate", "--record",
                          str(self.dir / "no.jsonl"))
        self.assertEqual(v["verdict"], "RECORD_MISSING")
        with open(self.rec, "a") as f:
            f.write('{"seq": 99}\n')
        self.assertEqual(self.gate()[0]["verdict"], "RECORD_CORRUPT")


class TestLabelVerb(Fixture):
    """D12: `label` writes the label lines the gates read; each arm is
    checked against the real record tool over the rendered tracker."""

    def label(self, *args):
        return self.store("label", "--record", str(self.rec), *args)

    def sweep(self):
        self.store("render", "--record", str(self.rec), "--out",
                   str(self.md))
        return run(RECORD, ["sweep", "--tracker", str(self.md)], self.dir)[0]

    def codes_of(self, v):
        return [p["code"] for p in v.get("problems", [])]

    def test_intent_arm(self):
        self.init()
        v, code = self.label("--kind", "intent", "--text", "also do Y")
        self.assertEqual((v["verdict"], v["route"], code),
                         ("LABEL_WRITTEN", "proceed", 0), v)
        self.assertEqual(v["label"], "intent")
        self.assertTrue(v["next"].strip())
        sw = self.sweep()
        self.assertEqual(len(sw["late_intent"]), 1, sw)
        self.assertIn("\nINTENT: also do Y\n", self.md.read_text())
        self.assertEqual(self.rendered_lint()["verdict"], "LINT_CLEAN")

    def test_irreversible_arm(self):
        self.init()
        v, _ = self.label("--kind", "irreversible", "--unit", "U2",
                          "--text", "drops the table")
        self.assertEqual(v["verdict"], "LABEL_WRITTEN", v)
        sw = self.sweep()
        self.assertEqual([(x["unit"], x["effect"])
                          for x in sw["irreversible_units"]],
                         [("U2", "drops the table")], sw)

    def test_containment_arm(self):
        sys.path.insert(0, str(SCRIPTS))
        import statiker_record
        self.init()
        v, _ = self.label("--kind", "containment", "--text", "/tmp/scope")
        self.assertEqual(v["verdict"], "LABEL_WRITTEN", v)
        self.store("render", "--record", str(self.rec), "--out",
                   str(self.md))
        # no sweep verdict field exposes it: the regex is applied to the
        # rendered file, and the lint gate must stay clean
        hits = [l for l in self.md.read_text().split("\n")
                if statiker_record.CONTAINMENT_EXACT_RE.match(l)]
        self.assertEqual(hits, ["CONTAINMENT: /tmp/scope"])
        self.assertEqual(self.rendered_lint()["verdict"], "LINT_CLEAN")

    def test_landed_pair(self):
        self.init()
        v, _ = self.add("F", "VERIFIED", "UNIT_COMMITTED for unit U1 pasted",
                        "git tool output", "--record-scope")
        self.assertEqual(v["verdict"], "ENTRY_WRITTEN", v)
        before = self.sweep()
        self.assertIn("landing-missing", self.codes(before), before)
        v, _ = self.label("--kind", "landed", "--unit", "U1", "--sha",
                          "abc1234")
        self.assertEqual(v["verdict"], "LABEL_WRITTEN", v)
        after = self.sweep()
        self.assertNotIn("landing-missing", self.codes(after), after)
        self.assertIn("\n\n  unit U1 landed: abc1234\n",
                      self.md.read_text())
        self.assertEqual(self.rendered_lint()["verdict"], "LINT_CLEAN")

    def test_landed_already_present(self):
        self.init()
        self.add("F", "VERIFIED", "UNIT_COMMITTED for unit U1 pasted",
                 "git tool output", "--record-scope")
        v, _ = self.label("--kind", "landed", "--unit", "U1",
                          "--already-present")
        self.assertEqual(v["verdict"], "LABEL_WRITTEN", v)
        self.assertNotIn("landing-missing", self.codes(self.sweep()))
        self.assertIn("  unit U1 landed: already-present",
                      self.md.read_text())

    def test_all_four_render_in_order_and_lint_clean(self):
        self.init()
        self.label("--kind", "intent", "--text", "late words")
        self.add("F", "VERIFIED", "first", "x")
        self.label("--kind", "irreversible", "--unit", "U1", "--text", "e")
        self.label("--kind", "containment", "--text", "src/")
        self.label("--kind", "landed", "--unit", "U1", "--sha", "abcdef0")
        text_lint = self.rendered_lint()
        self.assertEqual(text_lint["verdict"], "LINT_CLEAN", text_lint)
        t = self.md.read_text()
        order = [t.index(x) for x in ("INTENT: late words", "- F1 [",
                                      "unit U1 irreversible: e",
                                      "CONTAINMENT: src/",
                                      "  unit U1 landed: abcdef0")]
        self.assertEqual(order, sorted(order))
        # a label before any cycle opens Cycle 1, as an entry does
        self.assertLess(t.index("## Cycle 1"), t.index("INTENT: late"))

    def test_irreversible_go_arm(self):
        self.init()
        v, rc = self.label("--kind", "irreversible-go", "--unit", "U2",
                           "--text", "go ahead, drop it [PENDING]")
        self.assertEqual((v["verdict"], rc), ("LABEL_WRITTEN", 0), v)
        self.assertEqual(v["label"], "irreversible-go")
        self.assertTrue(v["next"].strip())
        lint = self.rendered_lint()
        self.assertEqual(lint["verdict"], "LINT_CLEAN", lint)
        self.assertIn("\nunit U2 irreversible go: go ahead, drop it pending\n",
                      self.md.read_text())

    def test_irreversible_go_refusals(self):
        self.init()
        before = self.rec.read_bytes()
        for args, code in (
                (("--text", "go"), "label-missing"),
                (("--unit", "U1"), "text-empty"),
                (("--unit", "u1", "--text", "go"), "unit"),
                (("--unit", "U1", "--text", "a\nb"), "text-multiline"),
                (("--unit", "U1", "--text", "go", "--sha", "abc1234"),
                 "label-extra")):
            with self.subTest(args=args):
                v, rc = self.label("--kind", "irreversible-go", *args)
                self.assertEqual((v["verdict"], rc), ("REFUSED", 2), v)
                self.assertIn(code, self.codes_of(v))
                self.assertEqual(self.rec.read_bytes(), before)

    def test_label_closes_the_head(self):
        self.init()
        self.label("--kind", "intent", "--text", "x")
        v, _ = self.store("require", "--record", str(self.rec), "--text", "y")
        self.assertIn("head-closed", self.codes_of(v))

    def test_text_defanged_and_checked(self):
        self.init()
        self.label("--kind", "intent", "--text", "do [PENDING] thing")
        ev = json.loads(self.rec.read_text().splitlines()[-1])
        self.assertEqual((ev["kind"], ev["label"], ev["text"]),
                         ("label", "intent", "do [PENDING] thing"))
        self.assertEqual(self.rendered_lint()["verdict"], "LINT_CLEAN")
        self.assertIn("INTENT: do pending thing", self.md.read_text())

    def test_refusals_write_nothing(self):
        self.init()
        before = self.rec.read_bytes()
        cases = [
            (("--kind", "intent"), "text-empty"),
            (("--kind", "intent", "--text", "a\nb"), "text-multiline"),
            (("--kind", "intent", "--text", "a — basis: b"),
             "text-basis-token"),
            (("--kind", "intent", "--text", "x", "--unit", "U1"),
             "label-extra"),
            (("--kind", "intent", "--text", "x", "--sha", "abc1234"),
             "label-extra"),
            (("--kind", "irreversible", "--text", "x"), "label-missing"),
            (("--kind", "irreversible", "--unit", "U1"), "text-empty"),
            (("--kind", "irreversible", "--unit", "u1", "--text", "x"),
             "unit"),
            (("--kind", "containment"), "text-empty"),
            (("--kind", "containment", "--text", "p", "--unit", "U1"),
             "label-extra"),
            (("--kind", "landed", "--unit", "U1"), "landed-form"),
            (("--kind", "landed", "--sha", "abc1234"), "label-missing"),
            (("--kind", "landed", "--unit", "U1", "--sha", "abc1234",
              "--already-present"), "landed-form"),
            (("--kind", "landed", "--unit", "U1", "--sha", "xyz"),
             "landed-sha"),
            (("--kind", "landed", "--unit", "U1", "--sha", "abc12"),
             "landed-sha"),
            (("--kind", "landed", "--unit", "U1", "--sha", "a" * 41),
             "landed-sha"),
            (("--kind", "landed", "--unit", "U1", "--sha", "abc1234",
              "--text", "t"), "label-extra"),
            (("--kind", "bogus", "--text", "x"), "label-kind"),
        ]
        for args, code in cases:
            with self.subTest(args=args):
                v, rc = self.label(*args)
                self.assertEqual((v["verdict"], rc), ("REFUSED", 2), v)
                self.assertIn(code, self.codes_of(v))
                self.assertEqual(self.rec.read_bytes(), before)

    def test_landed_accepts_boundary_shas(self):
        self.init()
        for sha in ("abcdef0", "A" * 40):
            v, _ = self.label("--kind", "landed", "--unit", "U1", "--sha",
                              sha)
            self.assertEqual(v["verdict"], "LABEL_WRITTEN", (sha, v))


class TestAbsenceForm(Fixture):
    """D12: the one body-scope exemption, `unit U<k> ABSENCE — <reason>`
    with --record-scope; closure reads the unit as an absence unit."""

    def test_accepted_with_record_scope_and_renders(self):
        self.init()
        v, _ = self.add("F", "VERIFIED", "unit U1 ABSENCE — nothing to do",
                        "checked the tree", "--record-scope")
        self.assertEqual(v["verdict"], "ENTRY_WRITTEN", v)
        self.assertEqual(self.rendered_lint()["verdict"], "LINT_CLEAN")
        self.assertIn("- F1 [VERIFIED] record: unit U1 ABSENCE — nothing to "
                      "do — basis: checked the tree", self.md.read_text())

    def test_refusals(self):
        self.init()
        before = self.rec.read_bytes()
        for args, body in (
                ((), "unit U1 ABSENCE — nothing"),                # no scope
                (("--unit", "U1"), "unit U1 ABSENCE — nothing"),  # --unit
                (("--record-scope",), "unit U1 something else"),
                (("--record-scope",), "unit U1 ABSENCE —"),
                (("--record-scope",), "unit U1 ABSENCE - nothing"),
                (("--record-scope",), "unit U1 ABSENCE  — nothing"),
                (("--record-scope",), "unit U0 ABSENCE — nothing"),
                (("--record-scope",), "units U1 ABSENCE — nothing")):
            with self.subTest(args=args, body=body):
                v, _ = self.add("F", "VERIFIED", body, "x", *args)
                self.assertEqual(v["verdict"], "REFUSED", v)
                self.assertIn("body-scope",
                              [p["code"] for p in v["problems"]])
                self.assertEqual(self.rec.read_bytes(), before)

    def test_closure_shows_absence_unit(self):
        self.init()
        v, _ = self.add("D", "COMMITTED", "plan", "F1", "--unit", "U1")
        self.assertEqual(v["verdict"], "ENTRY_WRITTEN", v)
        self.add("F", "VERIFIED", "unit U1 ABSENCE — nothing to build",
                 "checked", "--record-scope")
        self.add("A", "DISPATCHED", "round 1", "brief")
        self.add("A", "ZERO-DELTA", "nothing", "report", "--id", "A1")
        self.store("render", "--record", str(self.rec), "--out",
                   str(self.md))
        v = run(RECORD, ["closure", "--tracker", str(self.md)], self.dir)[0]
        self.assertEqual(v["verdict"], "CLOSURE_LIVE", v)
        self.assertEqual(v["absence_units"], ["U1"], v)
        # control: the same design without the ABSENCE line lists none
        self.rec.unlink()
        self.init()
        v, _ = self.add("D", "COMMITTED", "plan", "F1", "--unit", "U1")
        self.assertEqual(v["verdict"], "ENTRY_WRITTEN", v)
        self.add("A", "DISPATCHED", "round 1", "brief")
        self.add("A", "ZERO-DELTA", "nothing", "report", "--id", "A1")
        self.store("render", "--record", str(self.rec), "--out",
                   str(self.md))
        v = run(RECORD, ["closure", "--tracker", str(self.md)], self.dir)[0]
        # without ABSENCE or CONVERGED the unit is unconverged: the
        # closure bars it (statiker_record.py unconverged_units_at_close)
        self.assertEqual((v["verdict"], v["unconverged"]),
                         ("ZERO_DELTA_UNCONVERGED", ["U1"]), v)


class TestConvergedForm(Fixture):
    """The second body-scope exemption: `unit U<k> CONVERGED at A<n>`
    with --record-scope, the per-unit record the closure reads before
    any unit dispatches (SKILL.md, The attack, stop rule)."""

    def closed_design(self):
        self.init()
        v, _ = self.add("D", "COMMITTED", "plan", "F1", "--unit", "U1")
        self.assertEqual(v["verdict"], "ENTRY_WRITTEN", v)
        self.add("A", "DISPATCHED", "round 1", "brief")
        self.add("A", "ZERO-DELTA", "nothing", "report", "--id", "A1")

    def closure(self):
        self.store("render", "--record", str(self.rec), "--out",
                   str(self.md))
        return run(RECORD, ["closure", "--tracker", str(self.md)],
                   self.dir)[0]

    def test_converged_clears_the_unconverged_hold(self):
        self.closed_design()
        self.assertEqual(self.closure()["verdict"], "ZERO_DELTA_UNCONVERGED")
        v, _ = self.add("F", "VERIFIED", "unit U1 CONVERGED at A1",
                        "round-gate DESIGN_CLOSED", "--record-scope")
        self.assertEqual(v["verdict"], "ENTRY_WRITTEN", v)
        self.assertEqual(self.closure()["verdict"], "CLOSURE_LIVE")
        self.assertEqual(self.rendered_lint()["verdict"], "LINT_CLEAN")

    def test_refusals(self):
        self.init()
        before = self.rec.read_bytes()
        for args, body in (
                ((), "unit U1 CONVERGED at A1"),
                (("--record-scope",), "unit U1 CONVERGED at A1 mostly"),
                (("--record-scope",), "unit U1 CONVERGED at"),
                (("--record-scope",), "unit U1 converged at A1"),
                (("--record-scope",), "unit U1 CONVERGED at A0")):
            with self.subTest(args=args, body=body):
                v, _ = self.add("F", "VERIFIED", body, "x", *args)
                self.assertEqual(v["verdict"], "REFUSED", v)
                self.assertEqual(self.rec.read_bytes(), before)


class TestVerdictContract(Fixture):
    """Every verdict carries a route from the shared closed vocabulary
    and a non-empty next action (change 4: the tool, not the page,
    says what follows)."""

    def test_every_registered_verdict(self):
        sys.path.insert(0, str(SCRIPTS))
        import statiker_emit
        import statiker_store
        for name, (route, _) in statiker_store.VERDICTS.items():
            self.assertIn(route, statiker_emit.ROUTE_VOCABULARY, name)

    def test_new_verdicts_carry_next(self):
        seen = []
        self.init()
        seen.append(self.store("settled", "--record", str(self.rec))[0])
        gate = lambda: self.store("round-gate", "--record", str(self.rec))[0]
        seen.append(gate())
        self.add("A", "DISPATCHED", "r", "b")
        seen.append(gate())
        self.add("A", "BIT", "r", "b", "--id", "A1")
        self.add("F", "PENDING", "f", "x", "--round", "A1", "--severity",
                 "important", "--evidence", "probe", "--kind", "design")
        seen.append(gate())
        for n in (2, 3, 4):
            self.add("A", "DISPATCHED", "r", "b")
            self.add("A", "BIT", "r", "b", "--id", f"A{n}")
        self.add("F", "PENDING", "f", "x", "--round", "A4", "--severity",
                 "important", "--evidence", "probe", "--kind", "design")
        seen.append(gate())
        self.add("A", "DISPATCHED", "r", "b")
        self.add("A", "ZERO-DELTA", "r", "b", "--id", "A5")
        seen.append(gate())
        for v in seen:
            self.assertTrue(v.get("next", "").strip(), v)
        self.assertEqual([v["verdict"] for v in seen],
                         ["SETTLED_LISTED", "NO_ROUND_YET", "ROUND_IN_FLIGHT",
                          "ROUND_OWED", "ROUNDS_SPENT", "DESIGN_CLOSED"])

    def test_emitted_verdicts_carry_next(self):
        seen = []
        self.init()
        seen.append(self.add("F", "PENDING", "a", "x")[0])
        seen.append(self.add("F", "NOPE", "a", "x")[0])
        seen.append(self.store("render", "--record", str(self.rec),
                               "--out", str(self.md))[0])
        seen.append(self.store("add", "--record", str(self.rec))[0])
        seen.append(self.store("cycle", "--record",
                               str(self.dir / "absent.jsonl"))[0])
        for v in seen:
            self.assertTrue(v.get("next", "").strip(), v)
        self.assertEqual([v["verdict"] for v in seen],
                         ["ENTRY_WRITTEN", "REFUSED", "RENDERED",
                          "USAGE_ERROR", "RECORD_MISSING"])

    def test_label_verdict_registered_with_next(self):
        sys.path.insert(0, str(SCRIPTS))
        import statiker_emit
        import statiker_store
        route, code = statiker_store.VERDICTS["LABEL_WRITTEN"]
        self.assertIn(route, statiker_emit.ROUTE_VOCABULARY)
        self.assertEqual((route, code), ("proceed", 0))
        self.init()
        v, _ = self.store("label", "--record", str(self.rec), "--kind",
                          "intent", "--text", "x")
        self.assertTrue(v.get("next", "").strip(), v)
        self.assertEqual(set(v) - {"verdict", "route", "next"},
                         {"label", "seq"})


if __name__ == "__main__":
    unittest.main()
