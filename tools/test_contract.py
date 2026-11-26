#!/usr/bin/env python3
"""Contract parity between the tools and SKILL.md — the check the
0.2.32 reviewer and attack 7 both ran by hand, mechanized.

Reach, stated honestly (attack-8 N4 corrected the 0.2.36 booking):
this instrument mechanizes VERDICT-NAME parity plus emit-position
discipline — it does not cover behavioral carry-across (a repair
landing at one seam and not its sibling); that class's mechanism is
the per-repair parallel-site test pair in the suites, plus the attack
rounds themselves.

Two directions (st-99 D9, docs/directives/2026-11-26-st99-rebuild-plan.md):
- every verdict a script emits carries `route` from the closed
  vocabulary and a non-empty `next` — at runtime over the battery
  below, and in the registries (statiker_emit.ROUTES/NEXT for the git
  and record tools, statiker_store.VERDICTS for the store, whose own
  suite drives its `next`). The page no longer has to name verdicts:
  a desk does what `next` says;
- every verdict-shaped token SKILL.md names is one a script emits
  (the store included), so the page cannot name a phantom.

Emitted verdicts are extracted from the AST at their EMIT POSITIONS
(finish()/Halt() args — positional OR keyword — the retry helper's
verdict arg, tuple-returning factory functions, and conduit-variable
assignments), not grepped from the whole file. Provenance: attack-8
showed the grep form blind to no-underscore names (V3), assembled
names (V4b), and its own NON_VERDICTS silencing lane (V6); attack-9
drove the first AST form past with keyword-arg emits (V7),
conduit-named locals (V8), and non-`_verdict` factories (V10b) — all
three closed here by construction (keyword args are read, conduit
assignments feed the emitted set or flag as offenders, ALL
tuple-returning functions are scanned).

Honest reach (attack-9 N1): a hand-rolled emit that rebuilds the
verdict line without finish/Halt (V9) is invisible to any call-site
analysis. The durable layer for that class now sits in this file as
the RUNTIME BATTERY below — it drives every subcommand of both tools
over real invocations (happy paths, usage errors, unreadable and
out-of-repo trackers, a malformed record, an in-repo artifact, stdin)
and checks the verdict names the processes ACTUALLY print. Its own
red arrangement: the committed battery run against a copy of
statiker_record.py carrying a planted hand-rolled emit — the AST
layer reports that copy clean (no offenders, the name unseen), the
battery names it. Reach still not covered by either layer: an emit on
a path no battery row drives.

Run: python3 tools/test_contract.py
"""

import ast
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL = REPO_ROOT / "plugin" / "skills" / "statiker" / "SKILL.md"
SCRIPTS = [
    REPO_ROOT / "plugin" / "skills" / "statiker" / "scripts" / "statiker_git.py",
    REPO_ROOT / "plugin" / "skills" / "statiker" / "scripts" / "statiker_record.py",
]
STORE = REPO_ROOT / "plugin" / "skills" / "statiker" / "scripts" / "statiker_store.py"

VERDICT_TOKEN_RE = re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b")
MORPHOLOGY = re.compile(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\Z")

# emit positions: callable name -> index of the verdict argument
EMIT_ARG_INDEX = {"finish": 0, "Halt": 0, "_index_write_with_retry": 1}
# sanctioned indirections: variables/attributes that CARRY a verdict
# from another checked emit position (their sources are the retry
# helper's literal args and the *_verdict factory returns below)
#
# False-fire class (lane G, BACKLOG.md E-K): this is a bare-name AST
# match, scope-unaware — any local or attribute sharing one of these
# names trips the exemption whether or not it carries a verdict (an
# ordinary local `name` in branch_state(), statiker_git.py, false-
# fired this way). Observed cure: rename the unrelated local. A
# scoped match (restrict to assignments reaching a finish()/say()
# call) was evaluated and deferred — it needs cross-referencing an
# assignment target against later call-argument uses within function
# scope, which the flat ast.walk() below does not provide.
EMIT_CONDUITS = {"failure_verdict", "name", "verdict"}


def _call_name(node):
    fn = node.func
    if isinstance(fn, ast.Name):
        return fn.id
    if isinstance(fn, ast.Attribute):
        return fn.attr
    return None


# keyword names under which the verdict may travel at each emit call
EMIT_KWARGS = {"finish": "verdict", "Halt": "verdict",
               "_index_write_with_retry": "failure_verdict"}


def _classify_emit_arg(a, literals, offenders, lineno):
    if isinstance(a, ast.Constant) and isinstance(a.value, str):
        if MORPHOLOGY.match(a.value):
            literals.add(a.value)
        else:
            offenders.append((lineno, repr(a.value)))
    elif isinstance(a, ast.Name) and a.id in EMIT_CONDUITS:
        pass
    elif isinstance(a, ast.Attribute) and a.attr in EMIT_CONDUITS:
        pass
    else:
        offenders.append((lineno, ast.dump(a)[:80]))


def emit_position_verdicts(source_text):
    """(literals, offenders) for one script's source. An offender is
    any emit-position argument — positional or keyword — that is
    neither a morphology-passing string literal nor a declared
    conduit, and any conduit assignment from a non-literal."""
    literals, offenders = set(), []
    tree = ast.parse(source_text)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _call_name(node)
            if name not in EMIT_ARG_INDEX:
                continue
            idx = EMIT_ARG_INDEX[name]
            if len(node.args) > idx:
                _classify_emit_arg(node.args[idx], literals, offenders,
                                   node.lineno)
                continue
            # keyword form (attack-9 V7: `continue` here was a silent
            # skip — a keyword emit went unchecked entirely)
            kw = next((k for k in node.keywords
                       if k.arg == EMIT_KWARGS[name]), None)
            if kw is not None:
                _classify_emit_arg(kw.value, literals, offenders,
                                   node.lineno)
            else:
                offenders.append(
                    (node.lineno,
                     f"{name}() carries its verdict neither "
                     f"positionally nor as {EMIT_KWARGS[name]}="))
        elif isinstance(node, ast.Assign):
            # a conduit assigned anywhere feeds the emitted set — or
            # flags (attack-9 V8: a local named `verdict` was waved
            # through with no check on what it carried)
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id in EMIT_CONDUITS:
                    v = node.value
                    if isinstance(v, ast.Constant) and \
                            isinstance(v.value, str) and \
                            MORPHOLOGY.match(v.value):
                        literals.add(v.value)
                    else:
                        # the factory idiom is a TUPLE unpack (`name,
                        # detail = ..._verdict(...)`), which never has
                        # a bare-Name target — so a single conduit
                        # Name assigned from anything non-literal is
                        # an offender, calls included
                        offenders.append(
                            (node.lineno,
                             f"conduit {tgt.id} assigned from "
                             f"{ast.dump(v)[:60]}"))
        elif isinstance(node, ast.FunctionDef):
            # EVERY tuple-returning function is scanned (attack-9
            # V10b: a factory not named *_verdict was invisible)
            for ret in ast.walk(node):
                if isinstance(ret, ast.Return) and \
                        isinstance(ret.value, ast.Tuple) and ret.value.elts:
                    e0 = ret.value.elts[0]
                    if isinstance(e0, ast.Constant) and \
                            isinstance(e0.value, str) and \
                            MORPHOLOGY.match(e0.value):
                        literals.add(e0.value)
                    elif node.name.endswith("_verdict"):
                        offenders.append((ret.lineno,
                                          "verdict factory returns "
                                          "non-literal name"))
    return literals, offenders


def emitted_verdicts():
    out = set()
    for script in SCRIPTS:
        lits, _ = emit_position_verdicts(
            script.read_text(encoding="utf-8"))
        out |= lits
    return out


def store_verdicts():
    """The store's registered verdicts (st-99): its own VERDICTS table
    is the registry its finish() reads, so a name outside it cannot be
    emitted without a KeyError."""
    sys.path.insert(0, str(STORE.parent))
    import statiker_store
    return set(statiker_store.VERDICTS)


def page_parity_emitted():
    return emitted_verdicts() | store_verdicts()


# P6: a record-line GRAMMAR token can be a compound ALL-CAPS word
# without being a verdict (SWEEP_EXEMPT's own two literal forms —
# SKILL.md, Stop rule): a backtick-opened token immediately followed
# by a colon is the label-declaration shape every record grammar
# label in this file uses when quoted (INTENT:, SKILL:, Status:,
# Phase: — the sibling forms). A real verdict name is never written
# this way here: SEAL_PATH and UNIT_START_MISMATCH each gloss with a
# trailing colon too, but in bare prose, never inside a backtick —
# so this excludes only the label shape, never a bare or
# colon-less backtick-quoted verdict (e.g. `` `HALT_STATE` ``), which
# stays reachable.
GRAMMAR_LABEL_RE = re.compile(r"`([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+): ")


def skill_named_verdicts(text=None):
    if text is None:
        text = SKILL.read_text(encoding="utf-8")
    labels = set(GRAMMAR_LABEL_RE.findall(text))
    return set(VERDICT_TOKEN_RE.findall(text)) - labels


# ------------------------------------------------------- runtime battery

# the layer the AST cannot reach (this file's own honest-reach note,
# attack-9 N1: "a hand-rolled emit that rebuilds the verdict line
# without finish/Halt (V9) is invisible to any call-site analysis; the
# durable layer for that class is the runtime battery — drive each
# subcommand's error paths, grep the ACTUAL emitted verdict lines").

def parser_subcommands(script):
    """The subcommands a tool actually ACCEPTS, asked of its own
    parser: an unknown subcommand makes argparse render its choice
    list, which both tools route as a USAGE_ERROR verdict. Derived
    rather than restated, because a restated set cannot go stale
    loudly — it stays green while the tool grows a lane no battery row
    drives, which is the one thing the coverage assertion exists to
    catch. An unparseable message raises here instead of yielding a
    thin set: a coverage test over an empty declaration passes
    vacuously."""
    p = subprocess.run(
        [sys.executable, str(script), "__no_such_subcommand__"],
        capture_output=True, text=True, timeout=60)
    m = re.search(r"invalid choice:.*?\(choose from ([^)]*)\)", p.stdout)
    if m is None:
        raise RuntimeError(
            f"{Path(script).name}: no argparse choice list in the usage "
            f"error — the derivation lost its source.\n"
            f"stdout:\n{p.stdout}\nstderr:\n{p.stderr}")
    subs = set(re.findall(r"'([^']+)'", m.group(1)))
    if not subs:
        raise RuntimeError(f"{Path(script).name}: empty choice list in "
                           f"{m.group(1)!r}")
    return subs


GIT_SUBCOMMANDS = parser_subcommands(SCRIPTS[0])
RECORD_SUBCOMMANDS = parser_subcommands(SCRIPTS[1])

VERDICT_LINE_RE = re.compile(r"^STATIKER-(?:GIT|RECORD) VERDICT: (.*)$")


def lint_stage_codes(source_text):
    """E-M (BACKLOG; dev-notes/OBSERVATIONS.md, "the sweep prescribes
    a repair its own token resolver refuses", commit 271a6bf):
    `apply_supersession` is invoked exactly once, inside
    `parse_tracker`, over the violations `parse_tracker` itself
    accumulates before returning — its own `viol()` call sites, plus
    every code `hold_violations`/`write_set_violations` return (both
    invoked from inside `parse_tracker`'s own scan). No other function
    can ever contribute to the `violated` map that resolver-reachable
    codes are: a code minted anywhere else (`sweep_checks`, for
    instance) is refused by construction.

    Derived by walking those three functions' own ASTs — never
    restated — because a restated list cannot go stale loudly: it
    stays green while a code silently migrates to a later stage,
    which is exactly this defect one level up. String-literal codes
    only (`viol(code, ...)`'s first positional arg; each helper's
    `return [...]` list elements) — a code assembled at runtime would
    escape this and every other set in this suite alike."""
    tree = ast.parse(source_text)
    funcs = {n.name: n for n in ast.walk(tree)
             if isinstance(n, ast.FunctionDef)}
    for name in ("parse_tracker", "hold_violations", "write_set_violations"):
        if name not in funcs:
            raise RuntimeError(
                f"lint_stage_codes: {name}() not found — the derivation "
                f"lost its source")
    codes = set()
    for node in ast.walk(funcs["parse_tracker"]):
        if isinstance(node, ast.Call) and _call_name(node) == "viol":
            if node.args and isinstance(node.args[0], ast.Constant) and \
                    isinstance(node.args[0].value, str):
                codes.add(node.args[0].value)
    for name in ("hold_violations", "write_set_violations"):
        for node in ast.walk(funcs[name]):
            if isinstance(node, ast.Return) and \
                    isinstance(node.value, ast.List):
                for elt in node.value.elts:
                    if isinstance(elt, ast.Constant) and \
                            isinstance(elt.value, str):
                        codes.add(elt.value)
    return codes


def split_lines(text):
    """Split a tool's own stdout on newlines ONLY, mirroring
    statiker_record.py's split_lines: str.splitlines() also breaks on
    U+000C, U+2028 and U+0085, fabricating a line the process never
    printed and shifting every later line's meaning (the splitlines
    CLASS, closed here to close the reader's own reach — 2eb6b59)."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return [l[:-1] if l.endswith("\r") else l for l in lines]

# The battery's frozen remainder: emitted verdicts no row drives, each
# with the reason it cannot be driven. Asserted set-exact below, so
# this list is the only silent-under-report exit and editing it is a
# deliberate act. Every entry here is red-proven at function level or
# by a planted-defect run instead (the suites' pure-function classes).
# (0.2.49/ES-11: ADD_FAILED and GIT_ERROR left this list — the
# attack-11 attacker MEASURED both reasons false and supplied the
# recipes, which are battery rows below.)
UNDRIVEN_REMAINDER = {
    "INTERNAL_ERROR": "the never-a-silent-death catch-all; reaching it "
                      "is itself a tool defect",
    "HALT_NO_PATHSPEC": "emptying the pathspec means dropping the "
                        "tracker, which halts on the tracker first",
    "LOCK_COMMITTED_EXTRAS": "git's own pathspec commit is not known to "
                             "produce extras (function-level red)",
    "UNIT_COMMITTED_EXTRAS": "same as the lock seam's extras: no git "
                             "state is known to produce them",
    # st-84: the tool's own served version derives from its install-
    # path ancestry (a semver-named directory in the plugin cache), and
    # the battery drives the checked-out script from this repo's own
    # tree, which carries no such ancestor — own_served_version()
    # returns None there, so the gate never fires under any battery
    # row. STATIKER_SERVED_VERSION exists to force it for the targeted
    # unit tests in test_statiker_record.py, but run_battery uses ONE
    # env dict for every row (battery_env(), function level): setting
    # the override for this row alone would leak it into every row
    # after it, since nothing resets it. Frozen here rather than
    # driven IN-BATTERY, never frozen in fact — TestSt84SkillVersionHold
    # drives all three arms as real subprocess invocations outside this
    # file, which is where the b76a30f warning ("freezing a reachable
    # verdict hides it from this file's own reach check") is answered.
    "SKILL_VERSION_HOLD": "own_served_version() returns None under the "
                          "battery's dev-checkout script path (no "
                          "semver ancestor directory); the override env "
                          "var that forces it for targeted unit tests "
                          "cannot be scoped to one battery row without "
                          "leaking into the rows after it. DRIVEN "
                          "ELSEWHERE, not undriven in fact: all three "
                          "arms (fires, equal, marker-less) run as real "
                          "subprocess invocations in "
                          "TestSt84SkillVersionHold, "
                          "tools/test_statiker_record.py, with "
                          "STATIKER_SERVED_VERSION set per-invocation",
}
# E-P: GATE_UNREADABLE retired from the remainder above — driven by
# run_battery's own substitute-record-tool rows (gate_unreadable_row),
# since a normal record-tool subprocess never produces it (the
# retired reason still holds for THAT path; the substitute path is
# what makes the verdict reachable at all).

TRACKER_REL = ".clippy/runs/t.md"
# the `## ` heading is load-bearing from 0.2.49 (ES-1): the
# requirement-head region runs from file start to the first one and
# parses no entries at all, so a heading-less fixture has no body.
CLOSED_TRACKER = """# Run: battery
Status: in-progress
Phase: implement

INTENT — battery fixture.

## Cycle 1
- D1 [COMMITTED] the design — basis: probe
- A1 [DISPATCHED] round 1 — basis: brief
- A1 [ZERO-DELTA] clean return — basis: report
"""


def battery_env():
    return {
        "PATH": os.environ["PATH"],
        "HOME": "/nonexistent",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_SYSTEM": "/dev/null",
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@t",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@t",
        "STATIKER_GIT_RETRY_BASE": "0.01",
        "LC_ALL": "C",
    }


def _payload(raw):
    """The verdict line's JSON, or None where it does not parse (a
    stderr-fallback or a torn line; the route/next test reports it)."""
    import json
    try:
        return json.loads(raw)
    except ValueError:
        return None


def route_next_defects(rows, vocabulary):
    """{verdict: argv} for every observed verdict line whose payload
    lacks a vocabulary `route` or a non-empty `next` (st-99 D9)."""
    bad = {}
    for row in rows:
        for v, pl in zip(row["verdicts"], row.get("payloads", [])):
            ok = (isinstance(pl, dict) and pl.get("route") in vocabulary
                  and isinstance(pl.get("next"), str)
                  and pl["next"].strip())
            if not ok:
                bad.setdefault(v, " ".join(row["argv"]))
    return bad


def run_battery(git_script, record_script, root):
    """Drive every subcommand of both tools over a table of real
    invocations — happy paths, usage errors, unreadable and
    out-of-repo trackers, a malformed record, an in-repo artifact,
    stdin — and return one row per invocation:
    {tool, sub, argv, verdicts, returncode}. `verdicts` is every
    literal verdict NAME the process actually printed.

    Parameterized on the script paths so the instrument itself can be
    driven against a planted copy (its red arrangement)."""
    env = battery_env()
    root = Path(root)
    # st-99 review I7: seal-path now creates its namespace directories
    # under HOME, so the battery's rows run with a writable HOME inside
    # its own temp root (still outside every repo and outside any
    # declared containment path, which the containment-hold row needs)
    (root / "home").mkdir(parents=True, exist_ok=True)
    env["HOME"] = str(root / "home")
    repo = root / "repo"
    (repo / ".clippy" / "runs").mkdir(parents=True)
    outside = root / "outside"          # deliberately NOT a repo
    outside.mkdir()

    def git(*a, cwd=repo, check=True):
        return subprocess.run(["git", *a], cwd=cwd, env=env,
                              capture_output=True, check=check)

    def scratch_repo(name, tracker=True):
        """A fresh repo with a base commit, for rows whose state would
        poison a shared one (staged collisions, halted operations,
        ignore rules, hooks, filters). The default tracker content is
        gate-clean (P2: lock-check/lock-commit now consult `sweep`
        BEFORE their own work, so a bare "# Run: t" tracker would halt
        LOCK_GATE_HOLDS before ever reaching the route each row
        exists to drive)."""
        d = root / name
        (d / ".clippy" / "runs").mkdir(parents=True)
        git("init", "-q", "-b", "main", cwd=d)
        (d / "base.txt").write_text("base\n")
        git("add", "base.txt", cwd=d)
        git("commit", "-m", "base", cwd=d)
        if tracker:
            (d / TRACKER_REL).write_text(
                "# Run: t\nStatus: in-progress\nPhase: implement\n")
        return d

    git("init", "-q", "-b", "main")
    (repo / "base.txt").write_text("base\n")
    git("add", "base.txt")
    git("commit", "-m", "base")
    (repo / TRACKER_REL).write_text(CLOSED_TRACKER)
    git("add", TRACKER_REL)
    git("commit", "-m", "lock")
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, env=env,
                         capture_output=True, text=True,
                         check=True).stdout.strip()
    # E-I: two dedicated pin fixtures, mutated on disk AFTER their own
    # commit — a genuine append (a real new line) and an IN-PLACE
    # status rewrite (the SAME line edited, B1's own red case:
    # SWEEP_CLEAN over a file `git diff --stat <pin>` reads 1+/1-)
    (repo / "pin_append.md").write_text(CLOSED_TRACKER)
    (repo / "pin_rewrite.md").write_text(
        CLOSED_TRACKER +
        "- F9 [PENDING] awaiting a leg — basis: dispatched\n")
    git("add", "pin_append.md", "pin_rewrite.md")
    git("commit", "-m", "pin fixtures")
    pin_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, env=env,
                             capture_output=True, text=True,
                             check=True).stdout.strip()
    # st-80: drives ARTIFACT_CONTAINMENT_HOLD — a mint's write-set has a
    # mandatory member nobody lists (dev-notes/OBSERVATIONS.md,
    # "st-74/st-64 mint": the driven-or-frozen contract couples a new
    # machine token to this file), and this verdict IS reachable, so it
    # is driven here rather than frozen. `scope` is a declared
    # containment path distinct from `outside` (already used by other
    # filter rows as a valid ARTIFACT_WRITTEN destination), so this row
    # cannot collide with them.
    scope = root / "scope"
    scope.mkdir()
    (repo / "containment.md").write_text(
        CLOSED_TRACKER + f"CONTAINMENT: {scope}\n")
    git("add", "containment.md")
    git("commit", "-m", "containment fixture")
    containment_sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, env=env,
        capture_output=True, text=True, check=True).stdout.strip()
    with (repo / "pin_append.md").open("a") as f:
        f.write("- F9 [VERIFIED] leg returned clean — basis: report\n")
    (repo / "pin_rewrite.md").write_text(
        CLOSED_TRACKER +
        "- F9 [VERIFIED] awaiting a leg — basis: dispatched\n")
    (repo / "docs").mkdir()
    (repo / "docs" / "a.txt").write_text("a\n")
    (repo / "holds.md").write_text(
        "# Run: h\nStatus: in-progress\nPhase: implement\n\n## Cycle 1\n"
        "- F1 [PENDING] awaiting a leg — basis: dispatched\n")
    (repo / "malformed.md").write_text(
        CLOSED_TRACKER +
        "- A2 BIT round 2 found the wrong mechanism — basis: report\n")
    (outside / "stray.md").write_text(
        "# Run: s\nStatus: in-progress\nPhase: implement\n\n## Cycle 1\n"
        "- F1 [VERIFIED] x — basis: y\n")
    (repo / "waves.md").write_text(
        CLOSED_TRACKER +
        "- F2 [VERIFIED] unit U1 write-set: src/a.txt — basis: design\n"
        "- F3 [VERIFIED] unit U2 write-set: src/b.txt — basis: design\n"
        "- F4 [VERIFIED] unit U3 write-set: src/a.txt — basis: design\n"
        "- D3 [AUTO-ACCEPTED] unit U4 gap: no write-set decided — "
        "basis: report\n")
    # st-99 review C1: an irreversible unit with no recorded go —
    # drives UNIT_IRREVERSIBLE
    (repo / "irrev.md").write_text(
        CLOSED_TRACKER +
        "- F2 [VERIFIED] unit U1 write-set: src/a.txt — basis: design\n"
        "unit U1 irreversible: drops prod table\n")
    tracker_abs = str(repo / TRACKER_REL)

    def append_tracker():
        with (repo / TRACKER_REL).open("a") as f:
            f.write("- D2 [COMMITTED] record: bookkeeping — basis: probe\n")

    def make_src():
        (repo / "src.txt").write_text("unit output\n")

    # -- constructed repos for the halt/collision routes ---------------
    # (recipes lifted from the suites' fixtures: a conflicted merge, an
    # ignored tracker dir, a staged tracker, the drop handshake's two
    # halves, an untracked draft on the write-set, a mid-unit stage, a
    # stale index.lock, a red pre-commit hook, a noisy clean filter)

    r_state = scratch_repo("r_state")
    (r_state / "c.txt").write_text("main\n")
    git("add", "c.txt", cwd=r_state)
    git("commit", "-m", "c-main", cwd=r_state)
    git("checkout", "-q", "-b", "side", "HEAD~1", cwd=r_state)
    (r_state / "c.txt").write_text("side\n")
    git("add", "c.txt", cwd=r_state)
    git("commit", "-m", "c-side", cwd=r_state)
    git("checkout", "-q", "main", cwd=r_state)
    assert git("merge", "side", cwd=r_state, check=False).returncode != 0

    r_ignore = scratch_repo("r_ignore")
    (r_ignore / ".gitignore").write_text(".clippy/\n")
    git("add", ".gitignore", cwd=r_ignore)
    git("commit", "-m", "gi", cwd=r_ignore)

    r_coll = scratch_repo("r_coll")
    git("add", TRACKER_REL, cwd=r_coll)
    git("commit", "-m", "tracker", cwd=r_coll)
    # P2: the staged edit's own on-disk content must stay gate-clean —
    # lock-check now consults sweep BEFORE its own tracker-collision
    # check, over whatever the tracker currently holds on disk.
    (r_coll / TRACKER_REL).write_text(
        "# Run: t\nStatus: in-progress\nPhase: implement\nedit\n")
    git("add", TRACKER_REL, cwd=r_coll)

    r_drops = scratch_repo("r_drops")
    (r_drops / "art.txt").write_text("operator staged\n")
    git("add", "art.txt", cwd=r_drops)

    r_stale = scratch_repo("r_stale")
    (r_stale / "art.txt").write_text("run content\n")

    r_repin = scratch_repo("r_repin")

    # P30: verify-gate's CLEAN/STALE pair — a fixed final state so
    # both rows are order-independent (neither row itself commits).
    r_verify_gate = scratch_repo("r_verify_gate")
    verify_gate_sha1 = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=r_verify_gate, env=env,
        capture_output=True, text=True, check=True).stdout.strip()
    (r_verify_gate / "extra.txt").write_text("landed during a verify leg\n")
    git("add", "extra.txt", cwd=r_verify_gate)
    git("commit", "-m", "landed during leg", cwd=r_verify_gate)
    verify_gate_sha2 = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=r_verify_gate, env=env,
        capture_output=True, text=True, check=True).stdout.strip()

    r_unit = scratch_repo("r_unit", tracker=False)
    (r_unit / ".gitignore").write_text("build/\n")
    (r_unit / "settled.txt").write_text("settled\n")
    git("add", ".gitignore", "settled.txt", cwd=r_unit)
    git("commit", "-m", "settled", cwd=r_unit)
    (r_unit / "draft.txt").write_text("operator draft\n")
    (r_unit / "staged.txt").write_text("OPERATOR PRECIOUS\n")
    git("add", "staged.txt", cwd=r_unit)
    r_unit_head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=r_unit, env=env,
        capture_output=True, text=True, check=True).stdout.strip()
    (r_unit / "units.md").write_text(
        CLOSED_TRACKER +
        "- F2 [VERIFIED] unit U1 write-set: draft.txt — basis: design\n"
        "- F3 [VERIFIED] unit U2 write-set: build/x.txt — basis: design\n"
        "- F4 [VERIFIED] unit U3 write-set: staged.txt — basis: design\n"
        "- F5 [VERIFIED] unit U4 write-set: settled.txt — basis: design\n")

    r_lock = scratch_repo("r_lock", tracker=False)
    (r_lock / "src.txt").write_text("unit output\n")
    (r_lock / ".git" / "index.lock").write_text("")
    r_lock_head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=r_lock, env=env,
        capture_output=True, text=True, check=True).stdout.strip()
    (r_lock / "unit.md").write_text(
        CLOSED_TRACKER +
        "- F2 [VERIFIED] unit U1 write-set: src.txt — basis: design\n")

    r_hook = scratch_repo("r_hook")
    hook = r_hook / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho 'pre-commit: suite failed' >&2\nexit 1\n")
    hook.chmod(0o755)

    def noisy(d):
        git("config", "filter.noisy.clean", "sh -c 'cat; date +%s%N'", cwd=d)
        (d / ".gitattributes").write_text("*.md filter=noisy\n")
        git("add", ".gitattributes", cwd=d)
        git("commit", "-m", "attr", cwd=d)

    r_noisy = scratch_repo("r_noisy")
    noisy(r_noisy)
    r_noisy_unit = scratch_repo("r_noisy_unit", tracker=False)
    noisy(r_noisy_unit)
    (r_noisy_unit / "note.md").write_text("unit output\n")
    r_noisy_unit_head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=r_noisy_unit, env=env,
        capture_output=True, text=True, check=True).stdout.strip()
    (r_noisy_unit / "unit.md").write_text(
        CLOSED_TRACKER +
        "- F2 [VERIFIED] unit U1 write-set: note.md — basis: design\n")

    # ES-11's unfrozen pair, on the attack-11 attacker's own recipes:
    # a path git refuses though containment accepts it (ADD_FAILED at
    # lock-check's dry-run adds), and a corrupt index (GIT_ERROR out
    # of preflight's dedicated, STRICT repo-health read)
    r_addfail = scratch_repo("r_addfail")
    (r_addfail / "realdir").mkdir()
    (r_addfail / "realdir" / "x.txt").write_text("run content\n")
    os.symlink("realdir", r_addfail / "linkdir")

    r_corrupt = scratch_repo("r_corrupt")
    (r_corrupt / ".git" / "index").write_bytes(b"GARBAGE-NOT-AN-INDEX")

    # the worktree lane: provisioning registers .git/worktrees state in
    # the repo it runs from, so it gets its own repo rather than
    # poisoning the shared one. The provisioned path is a SIBLING of
    # that repo — repo.outside() halts on anything under the top.
    r_wt = scratch_repo("r_wt", tracker=False)
    wt_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=r_wt, env=env,
                            capture_output=True, text=True,
                            check=True).stdout.strip()
    wt_path = str(root / "wt_r_wt")

    # -- record-side trackers, read-only rows over the main repo -------
    (repo / "absent.md").write_text(
        # P27: a bare [BIT] round with no design-amending disposition
        # grades SATISFIED — a trailing D-line change keeps this
        # fixture a genuine CLOSURE_ABSENT case
        "# Run: a\nStatus: in-progress\nPhase: implement\n\n## Cycle 1\n"
        "- A1 [DISPATCHED] round 1 — basis: brief\n"
        "- A1 [BIT] two findings — basis: report\n"
        "- D1 [INVALIDATED] the design changes — basis: F1\n")
    (repo / "void.md").write_text(
        CLOSED_TRACKER +
        "- F9 [INVALIDATED] the premise died — basis: probe\n")
    (repo / "held.md").write_text(
        CLOSED_TRACKER +
        "- D9 [AUTO-ACCEPTED] unit U2 held: x.txt — basis: F9\n")
    # a unit-scoped D-line BEFORE the closing [ZERO-DELTA], with no
    # CONVERGED/ABSENCE record — drives ZERO_DELTA_UNCONVERGED
    (repo / "unconv.md").write_text(
        CLOSED_TRACKER.replace("- D1 [COMMITTED] the design",
                               "- D1 [COMMITTED] unit U3 the design"))
    (repo / "leavings.md").write_text(
        CLOSED_TRACKER +
        "- F9 [VERIFIED] out-of-scope: spread CLV has never computed — "
        "basis: probe\n")
    (repo / "sustain_denied.md").write_text(
        "# Run: sd\nStatus: in-progress\nPhase: investigate-design\n\n"
        "## Cycle 1\n"
        "- A1 [DISPATCHED] round 1 — basis: brief\n"
        "- F1 [VERIFIED] record: a bookkeeping note — basis: probe\n"
        "- A1 [BIT] one record-class finding — basis: report\n")
    (repo / "sustain_ok.md").write_text(
        "# Run: so\nStatus: in-progress\nPhase: investigate-design\n\n"
        "## Cycle 1\n"
        "- A1 [DISPATCHED] round 1 — basis: brief\n"
        "- F1 [VERIFIED] a genuine design finding — basis: probe\n"
        "- A1 [BIT] one finding — basis: report\n")
    (repo / "tripwire.md").write_text(
        "# Run: tw\nStatus: in-progress\nPhase: investigate-design\n\n"
        "## Cycle 1\n"
        "- A1 [DISPATCHED] round 1 — basis: brief\n"
        "- A1 [BIT] one finding — basis: report\n"
        "- A2 [DISPATCHED] round 2 — basis: brief\n"
        "- A2 [BIT] one finding — basis: report\n"
        "- A3 [DISPATCHED] round 3 — basis: brief\n"
        "- A3 [BIT] one finding — basis: report\n")

    # -- P2 gate-seam fixtures: the record's declared write-set is now
    # the unit-seam source, consulted through the record-tool gate ----
    (repo / "unitgate.md").write_text(
        CLOSED_TRACKER +
        "- F2 [VERIFIED] unit U1 write-set: src.txt — basis: design\n"
        "- F3 [VERIFIED] unit U2 write-set: ../outside.py — basis: design\n"
        "- F4 [VERIFIED] unit U3 write-set: never-made.txt — basis: design\n"
        "- F5 [VERIFIED] unit U6 write-set: mismatch.txt — basis: design\n")
    (repo / "selfname.md").write_text(
        CLOSED_TRACKER +
        "- F2 [VERIFIED] unit U1 write-set: selfname.md — basis: design\n")
    # UNIT_START_MISMATCH's foreign touch: committed AFTER `sha` (the
    # start-sha the U1/U6 rows below reuse), so `git log sha..HEAD --
    # mismatch.txt` is non-empty by the time the mismatch row runs.
    (repo / "mismatch.txt").write_text("foreign touch\n")
    git("add", "mismatch.txt")
    git("commit", "-m", "foreign touch on mismatch.txt")

    # LOCK_GATE_HOLDS: a tracker sweep itself holds on (missing
    # Status/Phase) — own repo, since lock-check now consults sweep
    # BEFORE any of its own work.
    r_gate = scratch_repo("r_gate")
    (r_gate / TRACKER_REL).write_text("# Run: bad\n")

    # (tool, subcommand, argv, cwd, stdin, prep)
    table = [
        ("git", "state-gate", ["state-gate"], repo, None, None),
        # outside every repo: the NOT_A_REPO path
        ("git", "state-gate", ["state-gate"], outside, None, None),
        ("git", "preflight", ["preflight", "--tracker", TRACKER_REL],
         repo, None, None),
        ("git", "preflight", ["preflight"], repo, None, None),
        # st-74/st-64: drives PREFLIGHT_CONTAINMENT_HOLD. The declared
        # scope is the repo itself, which fires two axes at once under
        # battery_env: HOME=/nonexistent puts the seal and artifact
        # roots outside the declared path (out-of-repo-namespace), and
        # the repo is a repo, so no declared path lies outside every
        # repo (worktree-parent). Driven rather than frozen into
        # UNDRIVEN_REMAINDER — the verdict IS reachable, and freezing a
        # reachable verdict hides it from this file's own reach check.
        ("git", "preflight", ["preflight", "--tracker", TRACKER_REL,
                              "--containment", str(repo)],
         repo, None, None),
        ("git", "lock-check", ["lock-check", "--tracker", TRACKER_REL],
         repo, None, None),
        ("git", "lock-check", ["lock-check", "--tracker", TRACKER_REL,
                               "--lock-set", "docs"], repo, None, None),
        ("git", "lock-commit", ["lock-commit", "--tracker", TRACKER_REL,
                                "-m", "lock"], repo, None, append_tracker),
        ("git", "unit-start", ["unit-start", "--tracker",
                               str(repo / "unitgate.md"), "--unit", "U1"],
         repo, None, None),
        ("git", "unit-start", ["unit-start", "--tracker",
                               str(repo / "unitgate.md"), "--unit", "U2"],
         repo, None, None),
        ("git", "unit-commit", ["unit-commit", "--tracker",
                                str(repo / "unitgate.md"), "--unit", "U1",
                                "--start-sha", sha, "-m", "unit U1"],
         repo, None, make_src),
        ("git", "unit-commit", ["unit-commit", "--tracker",
                                str(repo / "unitgate.md"), "--unit", "U3",
                                "--start-sha", sha, "-m", "unit U3"],
         repo, None, None),
        # P2: UNIT_GATE_BLOCKED (a held unit), WRITE_SET_NAMES_TRACKER
        # (the declared write-set names the tracker itself),
        # UNIT_START_MISMATCH (a foreign commit touched the declared
        # write-set since the stale start-sha), SEAL_PATH (P1)
        ("git", "unit-start", ["unit-start", "--tracker",
                               str(repo / "held.md"), "--unit", "U2"],
         repo, None, None),
        ("git", "unit-start", ["unit-start", "--tracker",
                               str(repo / "selfname.md"), "--unit", "U1"],
         repo, None, None),
        ("git", "unit-commit", ["unit-commit", "--tracker",
                                str(repo / "unitgate.md"), "--unit", "U6",
                                "--start-sha", sha, "-m", "unit U6"],
         repo, None, None),
        ("git", "seal-path", ["seal-path", "--tracker", TRACKER_REL,
                              "--round", "A1"], repo, None, None),
        ("record", "lint", ["lint", "--tracker", tracker_abs],
         repo, None, None),
        ("record", "lint", ["lint", "--tracker", str(repo / "nope.md")],
         repo, None, None),
        ("record", "lint", ["lint", "--tracker", str(outside / "stray.md")],
         repo, None, None),
        ("record", "sweep", ["sweep", "--tracker", str(repo / "holds.md")],
         repo, None, None),
        ("record", "sweep", ["sweep"], repo, None, None),
        ("record", "closure", ["closure", "--tracker",
                               str(repo / "malformed.md")],
         repo, None, None),
        ("record", "closure", ["closure", "--tracker", tracker_abs],
         repo, None, None),
        ("record", "closure", ["closure", "--tracker", tracker_abs,
                               "--unit", "3"], repo, None, None),
        ("record", "closure", ["closure", "--tracker",
                               str(repo / "leavings.md")], repo, None, None),
        ("record", "filter", ["filter", "--tracker", tracker_abs,
                              "--sha", sha, "--out", str(repo / "art.md")],
         repo, None, None),
        ("record", "filter", ["filter", "--tracker", tracker_abs,
                              "--sha", sha,
                              "--out", str(outside / "art.md")],
         repo, None, None),
        ("record", "filter", ["filter", "--tracker", tracker_abs,
                              "--sha", "deadbeef",
                              "--out", str(outside / "art2.md")],
         repo, None, None),
        # st-80: ARTIFACT_CONTAINMENT_HOLD — `outside` lies outside the
        # declared `scope` (and outside every repo, clearing
        # ARTIFACT_IN_REPO first), so only the new containment check
        # fires.
        ("record", "filter", ["filter", "--tracker",
                              str(repo / "containment.md"),
                              "--sha", containment_sha,
                              "--out", str(outside / "containment_hold.md")],
         repo, None, None),
        ("record", "pinned", ["pinned", "--tracker",
                              str(repo / "pin_append.md"), "--sha", pin_sha],
         repo, None, None),
        ("record", "pinned", ["pinned", "--tracker",
                              str(repo / "pin_rewrite.md"), "--sha", pin_sha],
         repo, None, None),
        ("record", "quote", ["quote", "--label", "A1 quotes"], repo,
         "a report line holding [VERIFIED]\n", None),
        ("record", "verify-gate", ["verify-gate", "--tracker", TRACKER_REL,
                                   "--sha", verify_gate_sha2],
         r_verify_gate, None, None),
        ("record", "verify-gate", ["verify-gate", "--tracker", TRACKER_REL,
                                   "--sha", verify_gate_sha1],
         r_verify_gate, None, None),

        # -- the halt/collision routes, each in its own repo ----------
        ("git", "state-gate", ["state-gate"], r_state, None, None),
        ("git", "lock-check", ["lock-check", "--tracker", TRACKER_REL],
         r_state, None, None),
        ("git", "preflight", ["preflight", "--tracker", TRACKER_REL],
         r_ignore, None, None),
        ("git", "lock-check", ["lock-check", "--tracker", TRACKER_REL],
         r_ignore, None, None),
        ("git", "lock-check", ["lock-check", "--tracker", TRACKER_REL],
         r_coll, None, None),
        ("git", "lock-check", ["lock-check", "--tracker", TRACKER_REL,
                               "--lock-set", "art.txt"], r_drops, None, None),
        ("git", "lock-commit", ["lock-commit", "--tracker", TRACKER_REL,
                                "--lock-set", "art.txt", "-m", "lock"],
         r_drops, None, None),
        ("git", "lock-commit", ["lock-commit", "--tracker", TRACKER_REL,
                                "--lock-set", "art.txt", "--drop", "art.txt",
                                "-m", "lock"], r_stale, None, None),
        ("git", "lock-commit", ["lock-commit", "--tracker", TRACKER_REL,
                                "-m", "pin"], r_repin, None, None),
        ("git", "lock-commit", ["lock-commit", "--tracker", TRACKER_REL,
                                "-m", "pin again"], r_repin, None, None),
        ("git", "lock-commit", ["lock-commit", "--tracker", TRACKER_REL,
                                "-m", "lock"], r_hook, None, None),
        ("git", "lock-commit", ["lock-commit", "--tracker", TRACKER_REL,
                                "-m", "lock"], r_noisy, None, None),
        ("git", "lock-check", ["lock-check", "--tracker", TRACKER_REL],
         r_gate, None, None),
        ("git", "unit-start", ["unit-start", "--tracker",
                               str(r_unit / "units.md"), "--unit", "U1"],
         r_unit, None, None),
        ("git", "unit-start", ["unit-start", "--tracker",
                               str(r_unit / "units.md"), "--unit", "U2"],
         r_unit, None, None),
        ("git", "unit-commit", ["unit-commit", "--tracker",
                                str(r_unit / "units.md"), "--unit", "U3",
                                "--start-sha", r_unit_head, "-m", "unit U1"],
         r_unit, None, None),
        ("git", "unit-commit", ["unit-commit", "--tracker",
                                str(r_unit / "units.md"), "--unit", "U4",
                                "--start-sha", r_unit_head, "-m", "unit U2"],
         r_unit, None, None),
        ("git", "unit-commit", ["unit-commit", "--tracker",
                                str(r_lock / "unit.md"), "--unit", "U1",
                                "--start-sha", r_lock_head, "-m", "unit U1"],
         r_lock, None, None),
        ("git", "unit-commit", ["unit-commit", "--tracker",
                                str(r_noisy_unit / "unit.md"), "--unit", "U1",
                                "--start-sha", r_noisy_unit_head,
                                "-m", "unit U1"], r_noisy_unit, None, None),
        ("git", "lock-check", ["lock-check", "--tracker", TRACKER_REL,
                               "--lock-set", "linkdir/x.txt"],
         r_addfail, None, None),
        ("git", "preflight", ["preflight", "--tracker", TRACKER_REL],
         r_corrupt, None, None),

        # -- the worktree lane: add, remove, and the containment halt --
        # ordered: the remove row consumes the worktree the add row
        # provisions, and the halt row runs last on a path INSIDE r_wt
        ("git", "worktree-add", ["worktree-add", "--sha", wt_sha,
                                 "--path", wt_path], r_wt, None, None),
        ("git", "worktree-remove", ["worktree-remove", "--path", wt_path],
         r_wt, None, None),
        ("git", "worktree-add", ["worktree-add", "--sha", wt_sha,
                                 "--path", "inner-wt"], r_wt, None, None),

        # -- the record-side routes ----------------------------------
        ("record", "lint", ["lint", "--tracker", str(repo / "malformed.md")],
         repo, None, None),
        ("record", "sweep", ["sweep", "--tracker", tracker_abs],
         repo, None, None),
        ("record", "closure", ["closure", "--tracker",
                               str(repo / "absent.md")], repo, None, None),
        ("record", "closure", ["closure", "--tracker", str(repo / "void.md")],
         repo, None, None),
        ("record", "closure", ["closure", "--tracker", str(repo / "held.md"),
                               "--unit", "U2"], repo, None, None),
        # tracker_abs (CLOSED_TRACKER) scopes no unit at all — E-B:
        # U2 is therefore UNKNOWN here, not dispatchable
        ("record", "closure", ["closure", "--tracker", tracker_abs,
                               "--unit", "U2"], repo, None, None),
        # E-B: an id the tracker never scoped halts UNIT_UNKNOWN, kept
        # distinct from the row above (a different tracker, same class)
        ("record", "closure", ["closure", "--tracker", str(repo / "held.md"),
                               "--unit", "U9"], repo, None, None),
        # waves.md's U1 is a genuinely KNOWN, non-held unit — drives
        # UNIT_DISPATCHABLE now that an unscoped id no longer does
        ("record", "closure", ["closure", "--tracker", str(repo / "waves.md"),
                               "--unit", "U1"], repo, None, None),
        ("record", "closure", ["closure", "--tracker", str(repo / "irrev.md"),
                               "--unit", "U1"], repo, None, None),
        # unconv.md's pre-close unit D-line lacks a CONVERGED/ABSENCE
        # record — drives ZERO_DELTA_UNCONVERGED (st-85 tool half)
        ("record", "closure", ["closure", "--tracker",
                               str(repo / "unconv.md")], repo, None, None),
        ("record", "waves", ["waves", "--tracker", str(repo / "waves.md")],
         repo, None, None),
        ("record", "waves", ["waves", "--tracker",
                             str(repo / "malformed.md")], repo, None, None),
        ("record", "trend", ["trend", "--tracker", tracker_abs],
         repo, None, None),
        ("record", "trend", ["trend", "--tracker", str(repo / "holds.md")],
         repo, None, None),
        ("record", "trend", ["trend", "--tracker",
                             str(repo / "malformed.md")], repo, None, None),
        ("record", "sustain", ["sustain", "--tracker", tracker_abs],
         repo, None, None),
        ("record", "sustain", ["sustain", "--tracker",
                               str(repo / "sustain_denied.md")],
         repo, None, None),
        ("record", "sustain", ["sustain", "--tracker",
                               str(repo / "sustain_ok.md")], repo, None, None),
        ("record", "sustain", ["sustain", "--tracker",
                               str(repo / "malformed.md")], repo, None, None),
        ("record", "tripwire", ["tripwire", "--tracker",
                                str(repo / "tripwire.md"),
                                "--threshold", "2"], repo, None, None),
        ("record", "tripwire", ["tripwire", "--tracker",
                                str(repo / "tripwire.md"),
                                "--threshold", "20"], repo, None, None),
        ("record", "tripwire", ["tripwire", "--tracker",
                                str(repo / "malformed.md"),
                                "--threshold", "1"], repo, None, None),
    ]

    rows = []
    for tool, sub, argv, cwd, stdin, prep in table:
        if prep is not None:
            prep()
        script = git_script if tool == "git" else record_script
        p = subprocess.run([sys.executable, str(script), *argv],
                           cwd=str(cwd), env=env, input=stdin,
                           capture_output=True, text=True, timeout=60)
        verdicts, payloads = [], []
        for line in split_lines(p.stdout):
            m = VERDICT_LINE_RE.match(line)
            if m:
                verdicts.append(re.search(r'"verdict":\s*"([^"]+)"',
                                          m.group(1)).group(1))
                payloads.append(_payload(m.group(1)))
        rows.append({"tool": tool, "sub": sub, "argv": argv,
                     "verdicts": verdicts, "payloads": payloads,
                     "returncode": p.returncode,
                     "stdout": p.stdout, "stderr": p.stderr})

    # E-P: GATE_UNREADABLE is real only when gate_consult's own
    # subprocess path breaks — the record tool always emits a
    # well-formed verdict line by design (this file's own
    # UNDRIVEN_REMAINDER reason, now retired), so driving this route
    # needs a SUBSTITUTE record-tool path: `_RECORD_SCRIPT`
    # (statiker_git.py) resolves relative to the running git script's
    # OWN directory, so a scratch copy of the git tool beside a
    # stand-in statiker_record.py redirects it with no source change —
    # one stand-in prints garbage (no verdict line), the other an
    # unparseable verdict line; both drive lock-check's own sweep
    # consult, the only gate_consult call site.
    def gate_unreadable_row(name, stub_body):
        d = root / name
        d.mkdir()
        shutil.copy(git_script, d / "statiker_git.py")
        # statiker_git.py imports its sibling statiker_emit at
        # _SCRIPTS_DIR too — omitted, the scratch copy dies
        # ModuleNotFoundError before ever reaching gate_consult
        shutil.copy(git_script.parent / "statiker_emit.py",
                    d / "statiker_emit.py")
        (d / "statiker_record.py").write_text(stub_body)
        r = scratch_repo(f"{name}_repo")
        argv = ["lock-check", "--tracker", TRACKER_REL]
        p = subprocess.run(
            [sys.executable, str(d / "statiker_git.py"), *argv],
            cwd=str(r), env=env, capture_output=True, text=True, timeout=60)
        verdicts = []
        for line in split_lines(p.stdout):
            m = VERDICT_LINE_RE.match(line)
            if m:
                verdicts.append(re.search(r'"verdict":\s*"([^"]+)"',
                                          m.group(1)).group(1))
        rows.append({"tool": "git", "sub": "lock-check", "argv": argv,
                     "verdicts": verdicts, "returncode": p.returncode,
                     "stdout": p.stdout, "stderr": p.stderr})

    gate_unreadable_row(
        "gu_garbage",
        "#!/usr/bin/env python3\nprint('garbage, no verdict line here')\n")
    gate_unreadable_row(
        "gu_badjson",
        "#!/usr/bin/env python3\n"
        "print('STATIKER-RECORD VERDICT: {not valid json')\n")

    return rows


class TestRuntimeVerdictBattery(unittest.TestCase):
    """The emit contract checked at RUNTIME: whatever a process
    actually prints on a verdict line is a verdict SKILL.md routes.
    Call-site analysis cannot see a hand-rolled emit (this file's
    honest-reach note); driving the scripts can.

    Red arrangement (run once, not committed): a scratch copy of
    statiker_record.py with a hand-rolled
    `say(VERDICT_PREFIX + json.dumps({"verdict": "SECRET_UNROUTED"}))`
    planted on the TRACKER_UNREADABLE path, run_battery pointed at the
    copy — the battery reports SECRET_UNROUTED as unrouted. The
    committed battery drives the real scripts."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.rows = run_battery(SCRIPTS[0], SCRIPTS[1], cls._tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_every_observed_verdict_carries_route_and_next(self):
        sys.path.insert(0, str(SCRIPTS[1].parent))
        import statiker_emit
        bad = route_next_defects(self.rows, statiker_emit.ROUTE_VOCABULARY)
        self.assertEqual(
            bad, {},
            f"emitted at runtime without a vocabulary route or a "
            f"non-empty next: {bad}")

    def test_route_next_check_is_live(self):
        # instrument pair: a payload with no `next`, and one routed
        # `unrouted`, are both reported; a well-formed one is not
        vocab = {"proceed", "halt"}
        rows = [{"argv": ["a"], "verdicts": ["NO_NEXT"],
                 "payloads": [{"verdict": "NO_NEXT", "route": "halt"}]},
                {"argv": ["b"], "verdicts": ["UNROUTED"],
                 "payloads": [{"verdict": "UNROUTED", "route": "unrouted",
                               "next": "x"}]},
                {"argv": ["c"], "verdicts": ["FINE"],
                 "payloads": [{"verdict": "FINE", "route": "proceed",
                               "next": "go on"}]}]
        self.assertEqual(set(route_next_defects(rows, vocab)),
                         {"NO_NEXT", "UNROUTED"})
        self.assertTrue(any(r["payloads"] for r in self.rows))

    def test_every_invocation_emits_exactly_one_verdict_line(self):
        # not one row may go silent — a battery whose rows print
        # nothing would satisfy the routing assertion vacuously
        for row in self.rows:
            self.assertEqual(
                len(row["verdicts"]), 1,
                f"{row['tool']} {' '.join(row['argv'])} printed "
                f"{row['verdicts']}\nstdout:\n{row['stdout']}\n"
                f"stderr:\n{row['stderr']}")

    def test_the_battery_reader_survives_a_separator_in_the_verdict_json(self):
        # closes the splitlines CLASS in this file's own reader
        # (BACKLOG.md, "close the splitlines CLASS in the remaining
        # verdict readers"): the record tool's verdict JSON carries
        # violation text VERBATIM (ensure_ascii=False) — a U+2028 in a
        # tracker's own Status line reaches the verdict line raw, and
        # str.splitlines() would read it as a second physical line,
        # severing the JSON split_lines correctly keeps whole (mirrors
        # test_statiker_record.py's
        # test_the_fixture_reader_survives_a_separator_in_the_block).
        repo = Path(self._tmp.name) / "repo"
        tracker = repo / "u2028.md"
        tracker.write_text(
            "# Run: t\n"
            "Status: bogus status\n"
            "Phase: investigate-design\n"
            "Skill: statiker 0.2.60\n\n"
            "## Cycle 1\n")
        p = subprocess.run(
            [sys.executable, str(SCRIPTS[1]), "lint", "--tracker",
             str(tracker)],
            cwd=str(repo), env=battery_env(), capture_output=True,
            text=True, timeout=60)
        verdict_lines = [l for l in split_lines(p.stdout)
                         if l.startswith("STATIKER-RECORD VERDICT: ")]
        self.assertEqual(len(verdict_lines), 1, p.stdout)
        self.assertIn(" ", verdict_lines[0], verdict_lines[0])
        m = re.search(r'"verdict":\s*"([^"]+)"', verdict_lines[0])
        self.assertEqual(m.group(1), "LINT_VIOLATIONS", verdict_lines[0])

    def test_battery_covers_every_subcommand_of_both_tools(self):
        for tool, declared in (("git", GIT_SUBCOMMANDS),
                               ("record", RECORD_SUBCOMMANDS)):
            seen = {r["sub"] for r in self.rows if r["tool"] == tool}
            self.assertEqual(seen, declared,
                             f"{tool}: battery misses {declared - seen}")

    def test_every_emitted_verdict_is_driven_or_frozen(self):
        # the battery's own REACH, made enumerable: a verdict the AST
        # sees is either observed in a real subprocess run above or
        # named in the frozen remainder with the reason it cannot be.
        # Set-exact in both directions, so a newly added verdict fails
        # this test until it is consciously placed — the honest-reach
        # note's "an emit on a path no battery row drives" stops being
        # a paragraph and becomes a list someone has to edit.
        observed = {v for r in self.rows for v in r["verdicts"]}
        undriven = emitted_verdicts() - observed
        self.assertEqual(
            undriven, set(UNDRIVEN_REMAINDER),
            "undriven verdicts and the frozen remainder disagree — "
            "drive the new one with a battery row, or add it to "
            "UNDRIVEN_REMAINDER with the reason no row can")

    def test_battery_reaches_error_paths_not_only_happy_ones(self):
        # the instrument is live only if it drives the halt/usage
        # routes the AST-blind class hides on
        observed = {v for r in self.rows for v in r["verdicts"]}
        for expected in ("USAGE_ERROR", "NOT_A_REPO", "PATH_OUTSIDE_REPO",
                         "TRACKER_UNREADABLE", "PIN_UNREADABLE",
                         "ARTIFACT_IN_REPO", "CLOSURE_RECORD_MALFORMED"):
            self.assertIn(expected, observed)

    def test_gate_unreadable_drives_on_the_substitute_rows_only(self):
        # E-P: both garbage-output and unparseable-JSON stand-ins
        # must fire GATE_UNREADABLE; every OTHER row in the battery —
        # every ordinary lock-check/lock-commit against the real
        # record tool, "a healthy consult" — must not, including the
        # r_gate row that already halts LOCK_GATE_HOLDS on a
        # malformed tracker (a different, non-GATE_UNREADABLE defect)
        firing = [r for r in self.rows if "GATE_UNREADABLE" in r["verdicts"]]
        self.assertEqual(len(firing), 2, firing)
        for r in firing:
            self.assertEqual(r["tool"], "git")
            self.assertEqual(r["sub"], "lock-check")
        others = [r for r in self.rows if r not in firing]
        self.assertTrue(others)  # instrument check: the control set is real
        for r in others:
            self.assertNotIn("GATE_UNREADABLE", r["verdicts"], r)


def page_heading_names(text):
    """Every `## `-level heading's own name on the page — the part
    before any `:` or `(` — the ONE definition of "current heading"
    for this page. `section_pointers` and its own test battery both
    read this function rather than each restating the `## ` check, so
    the two heading-name sets cannot drift apart (st-45: the item's
    original three anchor-pin controls died silently when two of
    their names became real headings — a second, independently
    hand-written heading-detection predicate in the test is exactly
    the kind of copy that could itself have drifted from the real
    one, matching one heading level and missing another)."""
    return {re.split(r"[:(]", line[3:].strip())[0].strip()
            for line in text.split("\n") if line.startswith("## ")}


def section_pointers(text):
    """Every quoted section pointer on the page, and the unresolved ones.

    A pointer is `<Section>, "<phrase>")` inside parentheses, <Section>
    one of the page's own `## ` heading names (read at runtime, the part
    before any `:` or `(`). It resolves when the phrase, whitespace-
    normalized, occurs in that section's body. Reach: a pointer that
    names its own section resolves on its own quoted text, and bare
    `(Section)` pointers carry no phrase to check. st-36: the 0.2.88
    review's B1 dangled past the suite and skill-lint.

    st-44 (A2, Stage-2d replay finding, adjudicated 58f9300): the match
    pattern used to be built ONLY from CURRENT heading names, so a
    pointer naming a heading that was RENAMED stopped matching the
    pattern at all — it left `found` entirely instead of entering
    `unresolved`, and `assertTrue(found)` only catches TOTAL collapse,
    never a partial one. Same parentage class the corpus names: an
    expectation derived from the artifact it grades moves with the
    mutant. FIX: a second, name-independent extraction pass finds every
    pointer-shaped occurrence regardless of whether its name is still a
    valid heading; one whose name is not in the CURRENT heading-name set
    at all is a dangling reference and lands in `unresolved` directly —
    checked by exact membership (`name in names`), not `startswith`,
    because a rename that merely EXTENDS the old name as a prefix (e.g.
    "Implementation" -> "Implementation Renamed (...)") must still count
    as gone.

    Red arm (executed 2026-09-12, against HEAD before this fix): renaming
    the `## Implementation` heading in an in-memory copy of the page
    dropped `found` from 4 to 2 with `unresolved` still empty — the two
    pointers naming it vanished silently. Fixed: they land in
    `unresolved` (found stays 4).

    st-45: the generic pass above could not tell a pointer from an
    ordinary capitalized parenthetical quoting its own prose — a
    fresh `(Note, "the desk decides this one")`-shaped sentence has a
    name that is not a current heading either, and read as dangling.
    FIX: a pointer's phrase lives in its TARGET section, so it occurs
    on the page more than once (once at the pointer site, once where
    it is quoted from); prose quoting its own words occurs exactly
    once, at the pointer-shaped site itself. The generic branch
    appends a pair only when its normalized phrase's page-wide count
    exceeds 1. No second assertion is added and no existing property
    is dropped: the repo's own fixture (`(forms at Close, "no such
    phrase on this page")`) names a CURRENT heading (`Close`), so it
    is caught by the known-names pass above and never reaches the
    generic branch at all — narrowing the generic branch cannot drop
    it. Dedup fixed alongside: the generic branch used to dedup
    against `found`, which now also accumulates the generic branch's
    own appends mid-loop, so a dangling pair occurring twice on the
    page (identical name and phrase) counted once by accident of
    iteration order. `generic_seen` makes that dedup explicit — one
    entry per distinct (name, phrase) pair, independent of how many
    raw occurrences the regex finds."""
    def norm(s):
        return re.sub(r"\s+", " ", s).strip()
    sections, cur, buf = {}, None, []
    for line in text.split("\n"):
        if line.startswith("## "):
            if cur is not None:
                sections[cur] = norm(" ".join(buf))
            cur, buf = line[3:].strip(), []
        else:
            buf.append(line)
    if cur is not None:
        sections[cur] = norm(" ".join(buf))
    names_set = page_heading_names(text)
    names = sorted(names_set, key=len, reverse=True)
    normalized = norm(text)
    found = []
    if names:
        pattern = re.compile(
            "(" + "|".join(re.escape(n) for n in names) + r'),\s*"([^"]+)"\)')
        found = pattern.findall(normalized)
    unresolved = [(name, phrase) for name, phrase in found
                  if not any(norm(phrase) in body
                             for head, body in sections.items()
                             if head.startswith(name))]
    # A2's own pass: any pointer-shaped occurrence whose name is not a
    # current heading at all — the known-names pattern above can never
    # find these (its alternation IS the current heading-name set), so
    # they are found generically. st-45: a name absent from the page's
    # headings is necessary but not sufficient for "dangling pointer"
    # — ordinary prose matches the same shape. A real pointer's phrase
    # occurs more than once on the page (the pointer site, plus the
    # target section body it quotes); prose quoting its own words
    # occurs exactly once, at the pointer-shaped site itself. Counted
    # once per distinct (name, phrase) pair via `generic_seen`,
    # regardless of how many raw occurrences the regex finds.
    generic = re.compile(r'([A-Z][A-Za-z0-9 /_-]*?),\s*"([^"]+)"\)')
    generic_seen = set()
    for name, phrase in generic.findall(normalized):
        pair = (name, phrase)
        if pair in found or pair in generic_seen:
            continue
        generic_seen.add(pair)
        if name in names_set:
            continue
        if normalized.count(norm(phrase)) <= 1:
            continue
        found.append(pair)
        unresolved.append(pair)
    return found, unresolved


class TestSkillSectionPointersResolve(unittest.TestCase):
    def test_every_quoted_section_pointer_resolves(self):
        # liveness rides the constructed-pointer tests below: the
        # st-99 page carries no quoted section pointers of its own
        found, unresolved = section_pointers(SKILL.read_text())
        self.assertEqual(
            unresolved, [],
            f"quoted section pointers whose phrase is not in the named "
            f"section: {unresolved}")

    def test_a_dangling_pointer_is_caught(self):
        text = (SKILL.read_text()
                + '\n(forms at Composition, "no such phrase on this page")\n')
        _, unresolved = section_pointers(text)
        self.assertIn(("Composition", "no such phrase on this page"),
                      unresolved)

    def test_generic_pass_ignores_ordinary_prose_parentheticals(self):
        # st-45: the generic pass (any capitalized name + quoted
        # phrase whose name is not a current heading) could not tell
        # a dangling pointer from ordinary prose sharing the same
        # shape — reproduced at HEAD before the fix: each of these
        # three, appended singly, turned unresolved from 0 to 1.
        # ANCHOR PIN: these are valid controls only while their names
        # are NOT page headings — that is exactly how the item's
        # original three controls went silently inert (two of their
        # names became real headings between the item's opening and
        # this fix). Asserted here so a future heading addition fails
        # this loudly instead of going quiet.
        text = SKILL.read_text()
        names_set = page_heading_names(text)
        controls = [
            ("Note", "the desk decides this one"),
            ("Measured twice", "the lane halted correctly"),
            ("Convention", "a verdict carries its basis"),
        ]
        for name, phrase in controls:
            self.assertNotIn(
                name, names_set,
                f"control name {name!r} is now a page heading — this "
                f"control is dead, replace it with a fresh one")
            _, unresolved = section_pointers(
                text + f'\n({name}, "{phrase}")\n')
            self.assertEqual(
                unresolved, [],
                f"ordinary prose read as a dangling pointer: "
                f"{(name, phrase)}")

    def test_generic_pass_dedups_a_dangling_pointer_occurring_twice(self):
        # M3 (arc-close review, 2026-09-14): RE-LABELED — this is a
        # regression guard for the `generic_seen` dedup structure,
        # not evidence of a caught defect. Measured green against
        # the PRE-fix predicate too (the old branch already deduped
        # via `if (name, phrase) in found`), so it does not
        # discriminate the st-45 dedup change it was originally
        # framed as proving. Kept because it still pins real
        # behavior worth guarding: a dangling pair occurring twice
        # verbatim on the page must land in `unresolved` exactly
        # once, not twice (and not zero times: its own duplication
        # is what pushes its page-wide phrase count above the >1
        # threshold) — `generic_seen` is what a future refactor of
        # this branch could silently break.
        text = (SKILL.read_text()
                + '\n(Bogus Name, "a fabricated phrase repeated twice")\n'
                + '\n(Bogus Name, "a fabricated phrase repeated twice")\n')
        _, unresolved = section_pointers(text)
        self.assertEqual(
            unresolved.count(
                ("Bogus Name", "a fabricated phrase repeated twice")),
            1, unresolved)

    def test_a_renamed_heading_orphans_its_pointers_into_unresolved(self):
        # st-44 (A2): pointers naming a heading must not silently leave
        # `found` when that heading is renamed — they land in
        # `unresolved`. Red arm (pre-fix): found dropped 4 -> 2,
        # unresolved stayed empty. st-99: the page carries no pointers
        # of its own, so the arm runs on a constructed page.
        page = ("## Implementation (forcing point 4)\n"
                "Disjoint is a write-set answer, never a schedule.\n"
                "## Close\n"
                'See (Implementation, "Disjoint is a write-set answer").\n')
        found, unresolved = section_pointers(page)
        self.assertEqual(found, [("Implementation",
                                  "Disjoint is a write-set answer")])
        self.assertEqual(unresolved, [])
        renamed = page.replace("## Implementation (forcing point 4)",
                               "## Implementation Renamed (forcing point 4)")
        found, unresolved = section_pointers(renamed)
        self.assertEqual(len(found), 1, found)
        self.assertEqual(unresolved, [("Implementation",
                                       "Disjoint is a write-set answer")])

    # S1 (arc-close review, 2026-09-14): a whole section DELETED —
    # heading and body together — drops `found` silently, and the
    # rename test above cannot catch it: renaming only touches the
    # heading line, so the phrase still sits in the (now headingless)
    # body and the generic pass's page-wide count stays > 1, landing
    # it in `unresolved`. Deleting the body too removes the phrase's
    # only other occurrence, so the generic pass's own
    # `if normalized.count(...) <= 1: continue` guard skips it, and
    # the known-names pattern never saw it either (its alternation is
    # built from the current heading set, which no longer has the
    # deleted heading). The pointer vanishes from both `found` and
    # `unresolved` at once. Measured: deleting `## Stop rule` (heading
    # + its ~260-line body) drops found from 4 to 3 with unresolved
    # staying empty.
    #
    # RE-PIN PROCEDURE, when the page legitimately gains or drops a
    # quoted section pointer: re-run `section_pointers` against the
    # live page (e.g. the one-liner in this docstring's sibling
    # tests), read the new `found` list against the diff that
    # changed it — confirm the added/removed entry is the one the
    # edit intended, not a side effect — and replace GOLDEN_POINTERS
    # below with that new sorted list. Never hand-edit a single entry
    # in GOLDEN_POINTERS without that rerun: a hand-patched golden
    # list is the restated-basis this pin exists to replace.
    # st-99 cut-over (one commit with the new page): the page is
    # written without internal section pointers, re-pinned by the
    # procedure above (section_pointers over the live page: []).
    GOLDEN_POINTERS = []

    def test_pointer_inventory_is_pinned(self):
        found, _ = section_pointers(SKILL.read_text())
        self.assertEqual(
            sorted(found), self.GOLDEN_POINTERS,
            f"pointer inventory drifted from the pinned set — "
            f"found: {sorted(found)}")


class TestVerdictParity(unittest.TestCase):
    def test_every_skill_named_verdict_is_emitted(self):
        phantom = skill_named_verdicts() - page_parity_emitted()
        self.assertEqual(
            phantom, set(),
            f"named in SKILL.md, emitted by no script: {sorted(phantom)}")

    def test_backtick_quoted_grammar_token_is_not_a_phantom_verdict(self):
        # P6: SWEEP_EXEMPT is a record-line grammar label (SKILL.md,
        # Stop rule), not a verdict — its own two backtick-quoted
        # literal forms must not read as an unemitted verdict name
        self.assertNotIn("SWEEP_EXEMPT", skill_named_verdicts())

    def test_grammar_label_exclusion_is_shape_specific(self):
        # the fix's own red case: only the backtick-opened,
        # colon-suffixed LABEL shape is excluded — a verdict quoted
        # bare in backticks, or glossed with a trailing colon OUTSIDE
        # backticks (SEAL_PATH's and UNIT_START_MISMATCH's own real
        # shape), stays reachable; a real defect here would either
        # eat a genuine verdict or let a new grammar label back in as
        # a phantom
        named = skill_named_verdicts(
            "`BARE_VERDICT` stays. GLOSSED_VERDICT: outside "
            "backticks stays. `LABEL_FORM: <x>` excludes.")
        self.assertIn("BARE_VERDICT", named)
        self.assertIn("GLOSSED_VERDICT", named)
        self.assertNotIn("LABEL_FORM", named)

    def test_emit_positions_are_literal_verdicts(self):
        # attack-8 V3/V4b: a name assembled at emit time, or one
        # breaking verdict morphology, is invisible to name parity —
        # so the emit positions themselves are the checked surface
        for script in SCRIPTS:
            _, offenders = emit_position_verdicts(
                script.read_text(encoding="utf-8"))
            self.assertEqual(
                offenders, [],
                f"{script.name}: emit-position args that are not "
                f"morphology-passing literals or declared conduits")

    def test_subcommand_derivation_is_live(self):
        # instrument check on the pair: a lane the parser really
        # carries is present, and the probe's own sentinel is not — a
        # set derived from neither would satisfy the coverage
        # assertion whatever the tool offers
        self.assertIn("worktree-add", GIT_SUBCOMMANDS)
        self.assertNotIn("__no_such_subcommand__", GIT_SUBCOMMANDS)
        # the record tool registers four of its lanes from a LOOP
        # variable, so a source-literal scan would miss them; the
        # parser answers for those the same as for the rest
        self.assertLessEqual({"lint", "sweep", "waves", "trend", "quote"},
                             RECORD_SUBCOMMANDS)
        self.assertNotIn("__no_such_subcommand__", RECORD_SUBCOMMANDS)

    def test_extractor_is_live(self):
        # instrument check: the extractor matches known positives from
        # every source kind — direct finish, Halt raise, retry-helper
        # arg, and factory return
        got = emitted_verdicts()
        for known in ("USAGE_ERROR", "GIT_ERROR", "ADD_FAILED",
                      "LOCK_COMMITTED_EXTRAS", "CLOSURE_RECORD_MALFORMED"):
            self.assertIn(known, got)
        self.assertIn("LOCK_COMMITTED", skill_named_verdicts())
        self.assertIn("DESIGN_CLOSED", page_parity_emitted())


def _verdict_field(line, field):
    m = re.search(rf'"{field}":\s*"([^"]*)"', line)
    return m.group(1) if m else None


class TestRouteParity(unittest.TestCase):
    """The replacement contract (st-32 lap B, design §5:
    docs/directives/2026-09-12-st32-lapB-design-statiker-a5.md). The
    old `test_every_emitted_verdict_is_routed_in_skill` direction
    (deleted above) is replaced by a registry the tools themselves
    stamp into every verdict line — `statiker_emit.ROUTES` /
    `ROUTE_VOCABULARY`, the single home both scripts already import
    — for the UNDRIVEN verdicts only: `test_every_observed_verdict_
    is_routed_in_skill` (TestRuntimeVerdictBattery, above) still
    enforces page naming, at runtime, for every verdict the battery
    actually drives; only the frozen `UNDRIVEN_REMAINDER` names lost
    that enforcement and now rest on the registry alone.
    `test_every_skill_named_verdict_is_emitted` (TestVerdictParity,
    above) still catches page rot on the residual verdict set the
    page legitimately keeps naming; only that one direction moved
    here."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(SCRIPTS[1].parent))
        import statiker_emit
        cls.emit = statiker_emit

    def test_every_emitted_verdict_is_routed(self):
        missing = emitted_verdicts() - set(self.emit.ROUTES)
        self.assertEqual(
            missing, set(),
            f"emitted by a script, absent from ROUTES: {sorted(missing)}")

    def test_every_route_entry_is_emitted(self):
        phantom = set(self.emit.ROUTES) - emitted_verdicts()
        self.assertEqual(
            phantom, set(),
            f"in ROUTES, emitted by no script: {sorted(phantom)}")

    def test_route_values_are_the_closed_vocabulary(self):
        self.assertEqual(set(self.emit.ROUTES.values()),
                          self.emit.ROUTE_VOCABULARY)
        self.assertNotIn("unrouted", self.emit.ROUTES.values())

    def test_page_names_every_route_token(self):
        text = SKILL.read_text(encoding="utf-8")
        missing = [tok for tok in sorted(self.emit.ROUTE_VOCABULARY)
                   if f"`{tok}`" not in text]
        self.assertEqual(
            missing, [],
            f"route token(s) with no backtick-quoted literal on the "
            f"page: {missing}")

    def test_route_field_is_stamped_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(
                ["git", "init", "-q", "-b", "main"], cwd=repo,
                env=battery_env(), capture_output=True, check=True)
            tracker = repo / "t.md"
            tracker.write_text(
                "# Run: test\n"
                "Status: in-progress\n"
                "Phase: investigate-design\n"
                "Skill: statiker 0.2.33\n\n"
                "INTENT — do the thing.\n\n"
                "## Cycle 1\n"
                "- F1 [VERIFIED] a fact — basis: cmd output\n")
            p = subprocess.run(
                [sys.executable, str(SCRIPTS[1]), "lint", "--tracker",
                 str(tracker)],
                cwd=str(repo), env=battery_env(), capture_output=True,
                text=True, timeout=60)
        lines = [l for l in split_lines(p.stdout)
                 if l.startswith("STATIKER-RECORD VERDICT: ")]
        self.assertEqual(len(lines), 1, p.stdout)
        self.assertEqual(_verdict_field(lines[0], "verdict"), "LINT_CLEAN",
                          lines[0])
        self.assertEqual(_verdict_field(lines[0], "route"),
                          self.emit.ROUTES["LINT_CLEAN"], lines[0])

    def test_route_field_is_stamped_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run(
                [sys.executable, str(SCRIPTS[0]), "preflight", "--tracker",
                 "t.md"],
                cwd=tmp, env=battery_env(), capture_output=True, text=True,
                timeout=60)
        lines = [l for l in split_lines(p.stdout)
                 if l.startswith("STATIKER-GIT VERDICT: ")]
        self.assertEqual(len(lines), 1, p.stdout)
        self.assertEqual(_verdict_field(lines[0], "verdict"), "NOT_A_REPO",
                          lines[0])
        self.assertEqual(_verdict_field(lines[0], "route"),
                          self.emit.ROUTES["NOT_A_REPO"], lines[0])


def all_emitted_violation_codes(source_text):
    """Every violation `code` string the record tool's parser can
    produce — from `viol(code, ...)` calls, `return [...]` code lists
    (hold_violations/write_set_violations), and inline
    `{"code": ...}` dict literals (apply_supersession's own
    complaints: repair-tag-change, repair-scope-change,
    multi-corrects-token, corrects-nothing). Derived via AST rather
    than restated (the same discipline as `lint_stage_codes` above),
    so a code minted anywhere in the file and left out of
    RULE_MINT_VERSION fails loudly instead of riding either
    silently-forgiven-forever (a FORM code with no mint version never
    retro-nets) or silently unrecorded.

    REACH (st-30(5), 0.2.86 re-review finding 5): literal code strings
    at these three emission shapes only — a code assembled from a
    variable or expression, or returned inside a TUPLE rather than a
    `return [...]` LIST, is invisible to this walk (the List-only
    Return branch below matches no `ast.Tuple`; verified: a planted
    `return ('code',)` is invisible, a planted `return ['code']` is
    caught)."""
    tree = ast.parse(source_text)
    codes = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _call_name(node)
            if name == "viol" and node.args and \
                    isinstance(node.args[0], ast.Constant) and \
                    isinstance(node.args[0].value, str):
                codes.add(node.args[0].value)
        elif isinstance(node, ast.Return) and isinstance(node.value, ast.List):
            for elt in node.value.elts:
                if isinstance(elt, ast.Constant) and \
                        isinstance(elt.value, str):
                    codes.add(elt.value)
        elif isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if isinstance(k, ast.Constant) and k.value == "code" and \
                        isinstance(v, ast.Constant) and \
                        isinstance(v.value, str):
                    codes.add(v.value)
    return codes


def inline_repaired_codes(source_text):
    """Violation codes whose OWN dict literal carries a `repair` key
    beside `code` (freeze_breach_violations' shape: the violation
    prints its own terminating repair text rather than going through
    annotate_repairs/REPAIR_FORMS). Derived via AST rather than
    restated as a hardcoded exemption list — RN-f (0.2.84 re-review):
    a hardcoded list ages silently the day a second inline-repaired
    code is minted or an existing one stops being inline-repaired,
    exactly the drift class this suite's other derivations already
    guard against."""
    tree = ast.parse(source_text)
    codes = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            keys = {k.value for k in node.keys
                    if isinstance(k, ast.Constant) and
                    isinstance(k.value, str)}
            if "code" not in keys or "repair" not in keys:
                continue
            for k, v in zip(node.keys, node.values):
                if isinstance(k, ast.Constant) and k.value == "code" and \
                        isinstance(v, ast.Constant) and \
                        isinstance(v.value, str):
                    codes.add(v.value)
    return codes


class TestRNfRepairFormCoverage(unittest.TestCase):
    """0.2.84 re-review disposition RN-f (notable): B3's class (a
    violation code minted with no REPAIR_FORMS entry, falling through
    to annotate_repairs' "unclassified" placeholder — the desk reads
    no composable repair) had no detector; only the individual codes
    B3 found were fixed. The repair-coverage twin of
    TestP5RuleMintVersionCoverage's mint-registry check: every
    violation code the tool can emit either carries a REPAIR_FORMS
    entry or is inline-repaired (its own dict literal prints a
    `repair` key, freeze-breach's shape) — read from source via
    `inline_repaired_codes`, never a hardcoded exemption list, so a
    future inline-repaired code enters the exemption automatically and
    a code that stops being inline-repaired loses it the same way.
    0.2.85 checkpoint review T2 (nit; RN-f assurance wider than its
    predicate), widened by st-30(5) (0.2.86 re-review finding 5): this
    check's REACH is literal code strings at emission sites —
    `all_emitted_violation_codes`' own AST walk reads only
    `ast.Constant` string arguments/elements/dict values (above); a
    code assembled from a variable or expression at its emission
    site, OR a literal code returned inside a TUPLE rather than a
    `return [...]` LIST, is invisible to the derivation and so outside
    this check's coverage (T2: reviewer's planted variable-mutant;
    finding 5: a planted tuple return passes this check where a
    planted list return is caught — no live instance of either).
    st-34 (n3): two further shapes the same walk cannot see, named for
    completeness — a CONDITIONAL return whose immediate value is not
    itself a bare `ast.List` (`hold_violations`'s
    `return [] if tag == "AUTO-ACCEPTED" else ["hold-form"]`,
    statiker_record.py:785 — the ternary wraps the list, so the
    `ast.Return`/`ast.List` branch never matches this site; "hold-form"
    still resolves via that function's other, plain `return [...]`
    lines, so no code is silently unrecorded today), and a
    `dict(code=...)` CALL-form emission (only a `{"code": ...}` literal
    `ast.Dict` is read; no live instance)."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(SCRIPTS[1].parent))
        import statiker_record
        cls.record = statiker_record

    def test_every_emitted_code_carries_a_repair_form(self):
        source = SCRIPTS[1].read_text(encoding="utf-8")
        emitted = all_emitted_violation_codes(source)
        inline = inline_repaired_codes(source)
        missing = sorted(emitted - set(self.record.REPAIR_FORMS) - inline)
        self.assertEqual(
            missing, [],
            f"violation code(s) the tool can emit with no REPAIR_FORMS "
            f"entry and no inline repair: {missing} — annotate_repairs "
            f"falls through to the 'unclassified' placeholder for them")

    def test_instrument_is_live(self):
        # instrument check on the pair: a code the derivation really
        # carries as inline-repaired is present (freeze-breach), and a
        # sentinel it never emitted is absent — a set derived from
        # neither would satisfy the coverage assertion whatever the
        # tool offers
        source = SCRIPTS[1].read_text(encoding="utf-8")
        inline = inline_repaired_codes(source)
        self.assertIn("freeze-breach", inline)
        self.assertNotIn("__no_such_code__", inline)

    def test_dry_run_catches_a_constructed_missing_entry(self):
        # red-on-the-defect-it-was-built-for, dry-run form (Fixing:
        # "a criterion booked unexercised sharpens on first contact"):
        # a constructed REPAIR_FORMS missing one real, non-inline-
        # repaired code must be flagged by the SAME comparison the
        # live assertion above runs — proving the check discriminates
        # before trusting its clean read of the real tables
        source = SCRIPTS[1].read_text(encoding="utf-8")
        emitted = all_emitted_violation_codes(source)
        inline = inline_repaired_codes(source)
        real_repair_forms = dict(self.record.REPAIR_FORMS)
        self.assertIn("hold-form", real_repair_forms)  # a real, covered code
        mutated = dict(real_repair_forms)
        del mutated["hold-form"]
        missing_under_mutation = sorted(emitted - set(mutated) - inline)
        self.assertIn("hold-form", missing_under_mutation)
        # control: the unmutated table still reports clean
        missing_unmutated = sorted(emitted - set(real_repair_forms) - inline)
        self.assertEqual(missing_unmutated, [])


class TestP5RuleMintVersionCoverage(unittest.TestCase):
    """R10 (checkpoint review 2026-08-17): the reviewer's by-hand
    derivation check, graduated — every violation code the record
    tool can emit carries a RULE_MINT_VERSION entry, and every
    FORM_CODES_MINT_GATED member is among them, so a new code minted
    without its entry ages loudly (this test fails) instead of either
    over-forgiving (a FORM code with no mint version never grades
    RETRO, so P5's epoch-scoped sweep silently never applies to it)
    or riding the tool unrecorded in the version-attribution table.

    REACH (st-30(5), 0.2.86 re-review finding 5, same caveat as
    TestRNfRepairFormCoverage's — the two share `all_emitted_
    violation_codes`): literal code strings at emission sites only —
    a code assembled from a variable or expression, or returned
    inside a TUPLE rather than a `return [...]` LIST, is invisible to
    the derivation and so outside this check's coverage too. st-34
    (n3), same widening as that class's docstring: also a CONDITIONAL
    return whose immediate value is not itself a bare `ast.List`
    (`hold_violations`'s ternary at statiker_record.py:785; "hold-form"
    still resolves via that function's other plain `return [...]`
    lines, so no code is silently unrecorded today), and a
    `dict(code=...)` CALL-form emission (only a `{"code": ...}` literal
    `ast.Dict` is read; no live instance)."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(SCRIPTS[1].parent))
        import statiker_record
        cls.record = statiker_record

    def test_every_emitted_code_carries_a_mint_version(self):
        emitted = all_emitted_violation_codes(
            SCRIPTS[1].read_text(encoding="utf-8"))
        missing = sorted(emitted - set(self.record.RULE_MINT_VERSION))
        self.assertEqual(
            missing, [],
            f"violation code(s) the tool can emit with no "
            f"RULE_MINT_VERSION entry: {missing}")

    def test_every_form_code_carries_a_mint_version(self):
        missing = sorted(self.record.FORM_CODES_MINT_GATED -
                         set(self.record.RULE_MINT_VERSION))
        self.assertEqual(
            missing, [],
            f"FORM_CODES_MINT_GATED member(s) with no RULE_MINT_VERSION "
            f"entry — retro-netting silently never applies to them: "
            f"{missing}")

    def test_instrument_is_live(self):
        # instrument check on the pair: a code the derivation really
        # carries is present, and a sentinel it never emitted is
        # absent — a set derived from neither would satisfy the
        # coverage assertions whatever the tool offers
        emitted = all_emitted_violation_codes(
            SCRIPTS[1].read_text(encoding="utf-8"))
        self.assertIn("hold-form", emitted)
        self.assertIn("multi-corrects-token", emitted)
        self.assertNotIn("__no_such_code__", emitted)


class TestRepairFormReachability(unittest.TestCase):
    """E-M (BACKLOG; dev-notes/OBSERVATIONS.md 271a6bf): a
    REPAIR_FORMS entry that prints the `corrects line {n}` token
    promises the desk a repair `apply_supersession` can resolve — a
    promise only LINT-stage-reachable codes can keep, since that
    resolver's `violated` map is built once, from `parse_tracker`'s
    own scan, before any SWEEP-stage code (`sweep_checks`) exists.
    This suite's own reachable set is DERIVED (`lint_stage_codes`,
    above), never restated, so a code migrating stage in either
    direction moves this assertion with it rather than leaving it
    silently stale."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(SCRIPTS[1].parent))
        import statiker_record
        cls.record = statiker_record

    def test_corrects_token_only_on_lint_stage_reachable_codes(self):
        reachable = lint_stage_codes(SCRIPTS[1].read_text(encoding="utf-8"))
        unreachable = sorted(
            code for code, form in self.record.REPAIR_FORMS.items()
            if "corrects line {n}" in form and code not in reachable)
        self.assertEqual(
            unreachable, [],
            f"REPAIR_FORMS prints the `corrects line <n>` token on a "
            f"code apply_supersession's violated map can never contain "
            f"(computed at LINT stage only, before these codes exist): "
            f"{unreachable} — the printed repair can never resolve")

    def test_instrument_is_live(self):
        # instrument check on the pair: a code the derivation really
        # carries is present, and a sentinel it never emitted is
        # absent — a set derived from neither would satisfy the
        # reachability assertion whatever the tool offers
        reachable = lint_stage_codes(SCRIPTS[1].read_text(encoding="utf-8"))
        self.assertIn("hold-form", reachable)
        self.assertIn("write-set-near-miss", reachable)
        self.assertNotIn("__no_such_code__", reachable)


# ---------------- st-36: script->page pointers carry no line numbers
#
# `section_pointers` above covers page-INTERNAL pointers only. A line
# number into SKILL.md cited from a script or test goes stale on the
# next page edit (the 0.2.89 review's N1: five stale ones, repaired by
# hand at 3afb52e with nothing pinning the class). The pointer form is
# `SKILL.md (<Section>, "<phrase>")`: a `##` heading plus a phrase on
# one page line. The scan runs over comment-stripped, whitespace-
# collapsed text so a pointer wrapped across comment lines is seen; the
# patterns are built from pieces and this file is exempt by path (its
# own negative controls are deliberately bad pointers).
_SK = "SKILL" + r"\.md"
NUMERIC_POINTER_RES = [
    # SKILL.md :n  :n-m  L<n>  ~L<n>-<m>  (Section, :n-m)
    re.compile(_SK + r"[\s,]*(?:\([^()]{0,40},\s*)?(?::\s?\d|~?L\d)"),
    # SKILL.md ... (line ~n) within one sentence
    re.compile(_SK + r"[^.]{0,200}?\(line ~\d+\)"),
    # SKILL.md ...; the lock's own F-line sits at :n-m
    re.compile(_SK + r"[^.]{0,200}?\bat :\d"),
]
PAGE_POINTER_RE = re.compile(
    _SK + r"""\s\((?P<sec>[^,()"]+), "(?P<phrase>[^"]+)"\)""")
POINTER_SCAN_EXEMPT = {Path(__file__).resolve()}


def pointer_scan_text(raw):
    # a full-line comment loses its `#`; an inline comment (code, two or
    # more spaces, `#`) is reduced to the comment alone, so a pointer
    # wrapped around interleaved code is still one run of prose
    lines = []
    for line in raw.split("\n"):
        m = re.search(r"\S\s{2,}#", line)
        lines.append(line[m.end():] if m else re.sub(r"^\s*#", "", line))
    return re.sub(r"\s+", " ", " ".join(lines))


def tracked_py_files():
    out = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "ls-files", "plugin/*.py",
         "tools/*.py"], capture_output=True, text=True, check=True)
    return [REPO_ROOT / f for f in out.stdout.split()
            if (REPO_ROOT / f).resolve() not in POINTER_SCAN_EXEMPT]


def numeric_pointer_hits(raw):
    text = pointer_scan_text(raw)
    return [text[m.start():m.end()] for rx in NUMERIC_POINTER_RES
            for m in rx.finditer(text)]


def unresolved_page_pointers(raw, page):
    names = page_heading_names(page)
    flat = re.sub(r"\s+", " ", page)
    return [(m.group("sec"), m.group("phrase"))
            for m in PAGE_POINTER_RE.finditer(pointer_scan_text(raw))
            if m.group("sec") not in names
            or re.sub(r"\s+", " ", m.group("phrase")) not in flat]


class TestScriptToPagePointersCarryNoLineNumbers(unittest.TestCase):
    def test_no_numeric_pointer_into_the_page_in_tracked_python(self):
        files = tracked_py_files()
        self.assertTrue(files)  # instrument check: the scan has a corpus
        hits = {str(f.relative_to(REPO_ROOT)): numeric_pointer_hits(
                    f.read_text(encoding="utf-8")) for f in files}
        hits = {f: h for f, h in hits.items() if h}
        self.assertEqual(
            hits, {},
            f"numeric line pointers into SKILL.md (use `SKILL.md "
            f"(<Section>, \"<phrase>\")`): {hits}")

    def test_every_page_pointer_names_a_heading_and_a_present_phrase(self):
        page = SKILL.read_text()
        found = 0
        bad = {}
        for f in tracked_py_files():
            raw = f.read_text(encoding="utf-8")
            found += len(PAGE_POINTER_RE.findall(pointer_scan_text(raw)))
            u = unresolved_page_pointers(raw, page)
            if u:
                bad[str(f.relative_to(REPO_ROOT))] = u
        # st-99 cut-over: every pointer into the old page was re-aimed at
        # its tag, so the live population may be empty; the scanner's
        # liveness rides test_dangling_page_pointer_is_caught below
        self.assertEqual(bad, {}, f"unresolved script->page pointers: {bad}")

    def test_numeric_scan_matches_every_observed_spelling(self):
        # negative controls: constructed lines the scan MUST match, one
        # per spelling seen in the 05b7ef1 corpus, wrapped forms included
        for line in (
                "# the page (SKILL.md :112-113 names these)",
                "# see SKILL.md:729-733 for the tag",
                "# (SKILL.md L328, dev-notes)",
                "# close: SKILL.md ~L328-334 -- text",
                "# (SKILL.md, :114-117) routes",
                "# normative in SKILL.md (Implementation,\n#   :876-880);",
                "if m:   # label-line form (SKILL.md\n"
                "    xs.append(   # :730-731): a bare line",
                'ask" (line ~331), indistinguishable',
                "# SKILL.md says it; F-line sits at\n# :486-487 (note)"):
            raw = "x = 1\n" + line.replace("ask\"", "SKILL.md ask\"") + "\n"
            self.assertTrue(numeric_pointer_hits(raw), line)
        # must-not-fire controls (the converted form, a bare mention)
        for line in ('# SKILL.md (Implementation, "write-set: <path>")',
                     "# SKILL.md, The record, says so"):
            self.assertEqual(numeric_pointer_hits(line), [], line)

    def test_dangling_page_pointer_is_caught(self):
        page = SKILL.read_text()
        self.assertEqual(unresolved_page_pointers(
            '# SKILL.md (Implementation, "write-set: <path> \u2014 basis")',
            page), [] if "write-set: <path> \u2014 basis" in
            re.sub(r"\s+", " ", page) else [
                ("Implementation", "write-set: <path> \u2014 basis")])
        self.assertTrue(unresolved_page_pointers(
            '# SKILL.md (Implementation, "no such phrase anywhere")', page))
        self.assertTrue(unresolved_page_pointers(
            '# SKILL.md (No Such Section, "write-set: <path>")', page))


if __name__ == "__main__":
    unittest.main(verbosity=1)
