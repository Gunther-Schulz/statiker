#!/usr/bin/env python3
"""statiker-store — the tool-written run record (st-99, rebuild core).

The record is DATA: an append-only JSONL file, one event per line.
Verbs validate each event at the write, so a malformed entry never
exists. `render` writes the markdown tracker people read, in the
grammar `statiker_record.py` parses, so the existing gates (lint,
sweep, closure, pinned) read the rendered tracker unchanged while the
rebuild proceeds.

  init     --record P --title T --intent-file F --skill V
           [--mode attended] [--budget "cycles 7 / rounds 4 / verify 3"]
  require  --record P --text T        a head requirement, R<n>.
  cycle    --record P                 opens the next `## Cycle <n>`
  add      --record P --class F|D|R|A|V --tag TAG --body B --basis X
           [--id <C><n>] [--unit U<k> | --record-scope]
                (--record-scope also takes the bodies
                 `unit U<k> ABSENCE — <why>` and
                 `unit U<k> CONVERGED at A<n>`)
           [--round A<n> --severity critical|important|minor
            --evidence probe|trace|contradiction|judgment
            --kind design|record|shadow]    a NEW F finding's fields,
                                            all four or none
           [--settled]                      F INVALIDATED only
  label    --record P --kind intent --text T          INTENT: <T>
           --kind irreversible --unit U<k> --text T   unit U<k> irreversible: <T>
           --kind irreversible-go --unit U<k> --text T
                                   unit U<k> irreversible go: <T>
                                   (the operator's words)
           --kind containment --text <path>           CONTAINMENT: <path>
           --kind landed --unit U<k>
                (--sha <7-40 hex> | --already-present)
                                   blank line, then `  unit U<k> landed: <..>`
                                   (the label lines the gates read)
  status   --record P [--status S] [--phase P]
  settled  --record P                 lists the settled findings
  round-gate --record P               the stop rule over the attack rounds
  render   --record P --out T         writes the tracker

Every invocation ends in exactly one line
`STATIKER-STORE VERDICT: {json}` carrying `verdict`, `route` and
`next` (the action that follows). Exit 0 proceed, 2 refused,
3 usage or internal error.
"""

import argparse
import fcntl
import json
import os
import re
import sys

VERDICT_PREFIX = "STATIKER-STORE VERDICT: "
SCHEMA = 1

CLASS_TAGS = {
    "F": ("VERIFIED", "PENDING", "INVALIDATED", "AUTO-ACCEPTED"),
    "D": ("PENDING", "COMMITTED", "INVALIDATED", "AUTO-ACCEPTED"),
    "R": ("AMENDED", "PENDING", "INVALIDATED", "AUTO-ACCEPTED"),
    "A": ("DISPATCHED", "BIT", "ZERO-DELTA", "VOID"),
    "V": ("PASSED", "ISSUES FOUND"),
}
STATUS_ENUM = ("in-progress", "[READY]", "PASSED", "FAILED", "COMPLETE")
PHASE_ENUM = ("investigate-design", "implement", "verify")
DEFAULT_BUDGET = "cycles 7 / rounds 4 / verify 3"

# Every bracketed tag literal the stats reader or the record tool
# counts. Text keeps them verbatim in the data; render defangs them
# (brackets dropped, lowercased), the one sanctioned mutation.
_ALL_TAGS = sorted({t for ts in CLASS_TAGS.values() for t in ts} | {"READY"},
                   key=len, reverse=True)
TAG_LITERAL_RE = re.compile(
    r"\[\s*(" + "|".join(map(re.escape, _ALL_TAGS)) + r")\s*\]", re.I)
SCOPE_OPENER_RE = re.compile(r"(?i)^\s*(units?\s+U\d|record\s*:)")
# the two record-scoped unit forms closure reads (statiker_record.py
# RECORD_ABSENCE_RE, RECORD_CONVERGED_RE): the only bodies that may open
# `unit U<k>` under --record-scope
ABSENCE_BODY_RE = re.compile(r"^unit U[1-9]\d* ABSENCE — \S"
                             r"|^unit U[1-9]\d* CONVERGED at A[1-9]\d*$")
SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
LABEL_KINDS = ("intent", "irreversible", "irreversible-go", "containment",
               "landed")
UNIT_RE = re.compile(r"^U[1-9]\d*$")
ID_RE = re.compile(r"^([FDRAV])([1-9]\d*)$")
BUDGET_RE = re.compile(
    r"^cycles [1-9]\d* / rounds [1-9]\d* / verify [1-9]\d*"
    r"(?: / tripwire [1-9]\d*)?$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
SEVERITIES = ("critical", "important", "minor")
EVIDENCES = ("probe", "trace", "contradiction", "judgment")
KINDS = ("design", "record", "shadow")

# verdict -> (route, exit code). Routes use the shared closed
# vocabulary (statiker_emit.ROUTE_VOCABULARY).
VERDICTS = {
    "INITIALIZED": ("proceed", 0),
    "REQUIREMENT_WRITTEN": ("proceed", 0),
    "CYCLE_OPENED": ("proceed", 0),
    "ENTRY_WRITTEN": ("proceed", 0),
    "LABEL_WRITTEN": ("proceed", 0),
    "STATUS_WRITTEN": ("proceed", 0),
    "RENDERED": ("proceed", 0),
    "SETTLED_LISTED": ("proceed", 0),
    "ROUND_IN_FLIGHT": ("barred", 2),
    "NO_ROUND_YET": ("proceed", 0),
    "ROUNDS_SPENT": ("surface", 2),
    "ROUND_OWED": ("repair-from-verdict", 0),
    "DESIGN_CLOSED": ("proceed", 0),
    "REFUSED": ("repair-from-verdict", 2),
    "RECORD_EXISTS": ("barred", 2),
    "RECORD_MISSING": ("halt", 3),
    "RECORD_CORRUPT": ("surface", 3),
    "USAGE_ERROR": ("halt", 3),
    "INTERNAL_ERROR": ("halt", 3),
}


def finish(verdict, next_action, **fields):
    route, code = VERDICTS[verdict]
    payload = {"verdict": verdict, "route": route, "next": next_action}
    payload.update(fields)
    sys.stdout.write(VERDICT_PREFIX
                     + json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()
    sys.exit(code)


class Refusal(Exception):
    def __init__(self, problems):
        super().__init__("refused")
        self.problems = problems  # list of {code, says, fix}


def problem(code, says, fix):
    return {"code": code, "says": says, "fix": fix}


# ---------------------------------------------------------------- data

def read_events(path):
    """Every event, validated as a sequence. Raises ValueError naming
    the first bad line: a record that does not parse is never written
    to and never rendered."""
    events = []
    with open(path, "r", encoding="utf-8") as f:
        for n, raw in enumerate(f, 1):
            if not raw.endswith("\n"):
                raise ValueError(f"line {n} has no newline (torn write)")
            try:
                ev = json.loads(raw)
            except json.JSONDecodeError as e:
                raise ValueError(f"line {n} is not JSON: {e}") from None
            if not isinstance(ev, dict) or ev.get("seq") != n:
                raise ValueError(f"line {n} carries seq {ev.get('seq')!r}, "
                                 f"expected {n}")
            if n == 1 and ev.get("kind") != "init":
                raise ValueError("line 1 is not the init event")
            events.append(ev)
    if not events:
        raise ValueError("record is empty")
    return events


class State:
    def __init__(self, events):
        self.events = events
        self.init = events[0]
        self.requirements = [e for e in events if e["kind"] == "requirement"]
        self.entries = [e for e in events if e["kind"] == "entry"]
        self.cycles = sum(1 for e in events if e["kind"] == "cycle")
        self.head_closed = any(e["kind"] in ("cycle", "entry", "label")
                               for e in events)
        self.status, self.phase = "in-progress", "investigate-design"
        for e in events:
            if e["kind"] == "status":
                self.status = e.get("status") or self.status
                self.phase = e.get("phase") or self.phase

    def ids(self, cls):
        return {int(ID_RE.match(e["id"]).group(2))
                for e in self.entries if e["class"] == cls}

    def next_id(self, cls):
        return f"{cls}{max(self.ids(cls), default=0) + 1}"


def check_text(field, value, problems):
    """A single-line text value the render can place in a tag-first
    line without changing how the record tool parses it."""
    if value is None or not value.strip():
        problems.append(problem(
            f"{field}-empty", f"--{field} is empty",
            f"give --{field} text; a basis you have not checked is "
            f"written as the word unverified"))
        return
    if "\n" in value or "\r" in value:
        problems.append(problem(
            f"{field}-multiline", f"--{field} spans several lines",
            "one entry is one line; split it into several entries"))
    if "— basis:" in value or "-- basis:" in value:
        problems.append(problem(
            f"{field}-basis-token", f"--{field} contains a basis clause",
            "put the basis in --basis only"))
    if re.search(r"(?i)corrects\s+line", value):
        problems.append(problem(
            f"{field}-line-reference", f"--{field} names a tracker line",
            "the record corrects by id: add a new line under the same "
            "--id; tracker line numbers are a rendering detail"))


def build_entry(state, a):
    problems = []
    cls = a.cls
    if cls not in CLASS_TAGS:
        problems.append(problem(
            "class", f"class {cls!r} is not one of F, D, R, A, V",
            "use F (finding), D (decision), R (requirement amendment), "
            "A (attack round) or V (verify verdict)"))
        raise Refusal(problems)
    tag = (a.tag or "").strip().strip("[]").strip().upper()
    if tag not in CLASS_TAGS[cls]:
        problems.append(problem(
            "tag", f"tag {a.tag!r} is not a {cls} tag",
            f"use one of: {', '.join(CLASS_TAGS[cls])}"))
    check_text("body", a.body, problems)
    check_text("basis", a.basis, problems)
    absence = bool(a.record_scope and a.body
                   and ABSENCE_BODY_RE.match(a.body.strip()))
    if a.body and SCOPE_OPENER_RE.match(a.body) and not absence:
        problems.append(problem(
            "body-scope", "--body opens with a scope word",
            "drop it from --body and pass --unit U<k> or --record-scope"))
    scope = None
    if a.unit and a.record_scope:
        problems.append(problem(
            "scope-both", "--unit and --record-scope together",
            "an entry has one scope; pick one"))
    elif a.unit:
        if not UNIT_RE.match(a.unit):
            problems.append(problem(
                "unit", f"unit {a.unit!r} is not U<k>",
                "write the unit as U1, U2, ..."))
        else:
            scope = f"unit {a.unit}"
    elif a.record_scope:
        scope = "record"
    if a.id:
        m = ID_RE.match(a.id)
        if not m or m.group(1) != cls:
            problems.append(problem(
                "id", f"id {a.id!r} is not a {cls}<n> id",
                f"write it as {cls}<n>, or omit --id for a new entry"))
        elif cls == "R":
            known = {int(e["n"]) for e in state.requirements} | state.ids("R")
            if int(m.group(2)) not in known:
                problems.append(problem(
                    "id-unknown", f"{a.id} names no requirement",
                    "an R entry amends a head requirement; see the "
                    "R<n>. lines the record holds"))
        elif int(m.group(2)) not in state.ids(cls):
            problems.append(problem(
                "id-unknown", f"{a.id} does not exist yet",
                "omit --id to create a new entry; --id is for a new "
                "status line on an existing one"))
        entry_id = a.id
    elif cls == "R":
        problems.append(problem(
            "id-missing", "an R entry needs --id R<n>",
            "name the head requirement it amends"))
        entry_id = None
    else:
        entry_id = state.next_id(cls)
    fields = check_finding_fields(state, a, cls, problems)
    if a.settled:
        if cls != "F":
            problems.append(problem(
                "settled-class", "--settled is for findings (--class F)",
                "drop --settled"))
        elif tag != "INVALIDATED":
            problems.append(problem(
                "settled-tag", "--settled needs --tag INVALIDATED",
                "a settled finding is an invalidated one; drop --settled "
                "or invalidate the finding"))
        else:
            fields["settled"] = True
    if problems:
        raise Refusal(problems)
    return {"kind": "entry", "id": entry_id, "class": cls, "tag": tag,
            "scope": scope, "body": a.body.strip(),
            "basis": a.basis.strip(), **fields}


def check_finding_fields(state, a, cls, problems):
    """D5: the round, severity, evidence and kind of a NEW finding,
    given together or not at all. Returns the keys to store."""
    given = {"severity": a.severity, "evidence": a.evidence,
             "kind": a.kind}
    if a.round is None:
        stray = [f"--{k}" for k, v in given.items() if v is not None]
        if stray:
            problems.append(problem(
                "round-missing", f"{', '.join(stray)} given without --round",
                "name the attack round with --round A<n>, or drop them"))
        return {}
    if cls != "F":
        problems.append(problem(
            "round-class", "--round is for findings (--class F)",
            "drop --round, --severity, --evidence and --kind"))
    if a.id:
        problems.append(problem(
            "round-existing", "--round is for a NEW finding, not --id",
            "the fields were stored when the finding was created; drop "
            "them"))
    m = ID_RE.match(a.round)
    if not m or m.group(1) != "A" or int(m.group(2)) not in state.ids("A"):
        problems.append(problem(
            "round-unknown", f"{a.round!r} names no attack round in the "
            "record", "record the round first (`add --class A --tag "
            "DISPATCHED`), then give its A<n> id"))
    absent = [f"--{k}" for k, v in given.items() if v is None]
    if absent:
        problems.append(problem(
            "round-fields-missing", f"--round without {', '.join(absent)}",
            "a round-tagged finding carries severity, evidence and kind"))
    for k, v, allowed in (("severity", a.severity, SEVERITIES),
                          ("evidence", a.evidence, EVIDENCES),
                          ("kind", a.kind, KINDS)):
        if v is not None and v not in allowed:
            problems.append(problem(
                f"{k}-value", f"--{k} {v!r} is not allowed",
                f"use one of: {', '.join(allowed)}"))
    if problems:
        return {}
    return {"round": a.round, "severity": a.severity,
            "evidence": a.evidence, "finding_kind": a.kind}


def build_label(a):
    """D12: a label line the record gates read, validated at the write."""
    problems = []
    kind = a.label_kind
    if kind not in LABEL_KINDS:
        problems.append(problem(
            "label-kind", f"kind {kind!r} is not a label kind",
            f"use one of: {', '.join(LABEL_KINDS)}"))
        raise Refusal(problems)
    allowed = {"intent": {"text"}, "irreversible": {"unit", "text"},
               "irreversible-go": {"unit", "text"},
               "containment": {"text"},
               "landed": {"unit", "sha", "already_present"}}[kind]
    given = {"text": a.text, "unit": a.unit, "sha": a.sha,
             "already_present": a.already_present or None}
    extra = [f"--{k.replace('_', '-')}" for k, v in given.items()
             if v is not None and k not in allowed]
    if extra:
        problems.append(problem(
            "label-extra", f"{', '.join(extra)} does not belong to a "
            f"{kind} label", "drop it"))
    if kind in ("irreversible", "irreversible-go", "landed"):
        if a.unit is None:
            problems.append(problem(
                "label-missing", f"a {kind} label needs --unit U<k>",
                "name the unit"))
        elif not UNIT_RE.match(a.unit):
            problems.append(problem(
                "unit", f"unit {a.unit!r} is not U<k>",
                "write the unit as U1, U2, ..."))
    event = {"kind": "label", "label": kind}
    if kind != "landed":
        check_text("text", a.text, problems)
        if a.text is not None:
            event["text"] = a.text.strip()
    else:
        if a.sha is not None and a.already_present:
            problems.append(problem(
                "landed-form", "--sha and --already-present together",
                "give exactly one"))
        elif a.sha is None and not a.already_present:
            problems.append(problem(
                "landed-form", "a landed label needs --sha or "
                "--already-present", "give exactly one"))
        elif a.sha is not None and not SHA_RE.match(a.sha):
            problems.append(problem(
                "landed-sha", f"{a.sha!r} is not a 7-40 character hex sha",
                "paste the commit sha from the git tool's verdict"))
        event["sha"] = a.sha if a.sha is not None else "already-present"
    if a.unit is not None and kind in ("irreversible", "irreversible-go",
                                       "landed"):
        event["unit"] = a.unit
    if problems:
        raise Refusal(problems)
    return event


def field_suffix(e):
    if not e.get("round"):
        return ""
    return (f" (round {e['round']}, {e['severity']}, evidence "
            f"{e['evidence']}, kind {e['finding_kind']})")


# ------------------------------------------------------------- writing

def append(path, make_event):
    """Read, validate, build and append under one exclusive lock, so
    two writers cannot allocate the same seq or id."""
    fd = os.open(path, os.O_RDWR | os.O_APPEND)
    with os.fdopen(fd, "r+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            events = read_events(path)
        except ValueError as e:
            finish("RECORD_CORRUPT",
                   "stop: the record does not parse, so nothing was "
                   "written; the operator decides how it is repaired",
                   record=path, error=str(e))
        event = make_event(State(events))
        event = {"v": SCHEMA, "seq": len(events) + 1, **event}
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return event


def require_record(path):
    if not os.path.isfile(path):
        finish("RECORD_MISSING",
               "stop: create the record with `init` first, or fix the "
               "--record path", record=path)


def cmd_init(a):
    if os.path.exists(a.record):
        finish("RECORD_EXISTS",
               "never overwrite a run's record; resume it, or pick a new "
               "path", record=a.record)
    problems = []
    check_text("title", a.title, problems)
    try:
        with open(a.intent_file, "r", encoding="utf-8") as f:
            intent = f.read().rstrip("\n")
    except OSError as e:
        intent = None
        problems.append(problem("intent-file", f"cannot read: {e}",
                                "give the file holding the operator's "
                                "request verbatim"))
    if intent is not None and not intent.strip():
        problems.append(problem("intent-empty", "the intent file is empty",
                                "write the operator's request into it"))
    if not VERSION_RE.match(a.skill or ""):
        problems.append(problem("skill", f"version {a.skill!r} is not x.y.z",
                                "read it off the Skill injection's base "
                                "directory line"))
    if not BUDGET_RE.match(a.budget):
        problems.append(problem("budget", f"budget {a.budget!r} malformed",
                                f"write it as {DEFAULT_BUDGET!r}, "
                                "optionally ' / tripwire <n>'"))
    if problems:
        finish("REFUSED", "fix the listed problems and re-run init",
               problems=problems)
    event = {"v": SCHEMA, "seq": 1, "kind": "init", "title": a.title.strip(),
             "intent": intent, "skill": a.skill, "mode": a.mode,
             "budget": a.budget}
    fd = os.open(a.record, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
    finish("INITIALIZED",
           "add the derived requirements with `require`, then open the "
           "first cycle", record=a.record)


def cmd_require(a):
    require_record(a.record)

    def make(state):
        problems = []
        if state.head_closed:
            problems.append(problem(
                "head-closed", "the head closed when the first cycle or "
                "entry was written",
                "amend a requirement with `add --class R --id R<n>`"))
        check_text("text", a.text, problems)
        if problems:
            raise Refusal(problems)
        return {"kind": "requirement", "n": len(state.requirements) + 1,
                "text": a.text.strip()}
    ev = guarded(a.record, make)
    finish("REQUIREMENT_WRITTEN",
           "add further requirements, or open the first cycle",
           id=f"R{ev['n']}", seq=ev["seq"])


def cmd_cycle(a):
    require_record(a.record)
    ev = guarded(a.record, lambda s: {"kind": "cycle", "n": s.cycles + 1})
    finish("CYCLE_OPENED", "record this cycle's findings and decisions "
           "with `add`", cycle=ev["n"], seq=ev["seq"])


def cmd_add(a):
    require_record(a.record)
    ev = guarded(a.record, lambda s: build_entry(s, a))
    finish("ENTRY_WRITTEN", "continue; render before a lock or a read",
           id=ev["id"], tag=ev["tag"], seq=ev["seq"])


def cmd_label(a):
    require_record(a.record)
    ev = guarded(a.record, lambda s: build_label(a))
    finish("LABEL_WRITTEN", "render before a gate reads it",
           label=ev["label"], seq=ev["seq"])


def cmd_status(a):
    require_record(a.record)

    def make(state):
        problems = []
        if a.status is None and a.phase is None:
            problems.append(problem("status-none", "nothing to change",
                                    "pass --status, --phase, or both"))
        if a.status is not None and a.status not in STATUS_ENUM:
            problems.append(problem("status", f"{a.status!r} not a status",
                                    f"use one of: {', '.join(STATUS_ENUM)}"))
        if a.phase is not None and a.phase not in PHASE_ENUM:
            problems.append(problem("phase", f"{a.phase!r} not a phase",
                                    f"use one of: {', '.join(PHASE_ENUM)}"))
        if problems:
            raise Refusal(problems)
        return {"kind": "status", "status": a.status, "phase": a.phase}
    ev = guarded(a.record, make)
    finish("STATUS_WRITTEN", "render to update the tracker header",
           seq=ev["seq"])


def guarded(path, make):
    try:
        return append(path, make)
    except Refusal as r:
        finish("REFUSED", "nothing was written; fix the listed problems "
               "and re-run", problems=r.problems)


# ----------------------------------------------------------- rendering

def defang(text):
    return TAG_LITERAL_RE.sub(lambda m: m.group(1).lower(), text)


def render(events):
    st = State(events)
    i = st.init
    out = [f"# Run: {defang(i['title'])}",
           f"Status: {st.status}",
           f"Phase: {st.phase}",
           f"Skill: statiker {i['skill']}"]
    if i.get("mode"):
        out.append(f"Mode: {i['mode']}")
    out += [f"Budget: {i['budget']}", "", "## Requirement head", "",
            "INTENT (operator, verbatim):", ""]
    # indented: an intent line can then never read as a heading, a
    # quote block, an R-line or an entry, whatever the operator wrote
    out += [("    " + defang(l)) if l.strip() else ""
            for l in i["intent"].split("\n")]
    out.append("")
    for r in st.requirements:
        out.append(f"R{r['n']}. {defang(r['text'])}")
    cycle_open = False
    for e in events:
        if e["kind"] == "cycle":
            out += ["", f"## Cycle {e['n']}", ""]
            cycle_open = True
        elif e["kind"] == "label":
            if not cycle_open:
                out += ["", "## Cycle 1", ""]
                cycle_open = True
            k = e["label"]
            if k == "intent":
                out.append(f"INTENT: {defang(e['text'])}")
            elif k == "irreversible":
                out.append(f"unit {e['unit']} irreversible: "
                           f"{defang(e['text'])}")
            elif k == "irreversible-go":
                out.append(f"unit {e['unit']} irreversible go: "
                           f"{defang(e['text'])}")
            elif k == "containment":
                out.append(f"CONTAINMENT: {defang(e['text'])}")
            else:
                out += ["", f"  unit {e['unit']} landed: {e['sha']}"]
        elif e["kind"] == "entry":
            if not cycle_open:
                out += ["", "## Cycle 1", ""]
                cycle_open = True
            body = defang(e["body"])
            if e["scope"] == "record":
                body = f"record: {body}"
            elif e["scope"]:
                body = f"{e['scope']} {body}"
            body += field_suffix(e)
            if e.get("settled"):
                body += " (settled)"
            out.append(f"- {e['id']} [{e['tag']}] {body} — basis: "
                       f"{defang(e['basis'])}")
    return "\n".join(out) + "\n"


def cmd_render(a):
    require_record(a.record)
    try:
        events = read_events(a.record)
    except ValueError as e:
        finish("RECORD_CORRUPT", "stop: the record does not parse; the "
               "operator decides how it is repaired",
               record=a.record, error=str(e))
    text = render(events)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, a.out)
    finish("RENDERED", "the tracker is current; run the record gates "
           "over it", out=a.out, events=len(events),
           entries=sum(1 for e in events if e["kind"] == "entry"))


def load_state(path):
    require_record(path)
    try:
        return State(read_events(path))
    except ValueError as e:
        finish("RECORD_CORRUPT", "stop: the record does not parse; the "
               "operator decides how it is repaired",
               record=path, error=str(e))


def by_id(state, cls):
    """{id: [events in order]} for one class, ids in numeric order."""
    groups = {}
    for e in state.entries:
        if e["class"] == cls:
            groups.setdefault(e["id"], []).append(e)
    return dict(sorted(groups.items(),
                       key=lambda kv: int(kv[0][1:])))


def cmd_settled(a):
    st = load_state(a.record)
    findings = [{"id": i, "finding": evs[0]["body"],
                 "basis": evs[-1]["basis"]}
                for i, evs in by_id(st, "F").items()
                if evs[-1]["tag"] == "INVALIDATED" and evs[-1].get("settled")]
    finish("SETTLED_LISTED",
           "carry this list verbatim into the next attack round's brief "
           "as the settled list", findings=findings)


BUDGET_ROUNDS_RE = re.compile(r"rounds ([1-9]\d*)")


def qualifies(first, last):
    return (first.get("severity") in ("critical", "important")
            and first.get("finding_kind") == "design"
            and first.get("evidence") in ("probe", "trace")
            and last["tag"] != "INVALIDATED")


def cmd_round_gate(a):
    st = load_state(a.record)
    rounds = {i: evs[-1]["tag"] for i, evs in by_id(st, "A").items()}
    num = lambda i: int(i[1:])
    resolved = [i for i, t in rounds.items() if t in ("BIT", "ZERO-DELTA")]
    latest = max(resolved, key=num, default=None)
    floor = num(latest) if latest else 0
    flying = [i for i, t in rounds.items()
              if t == "DISPATCHED" and num(i) > floor]
    if flying:
        finish("ROUND_IN_FLIGHT",
               f"record round {flying[-1]}'s return (BIT, ZERO-DELTA or "
               "VOID) before asking the gate", round=flying[-1])
    if latest is None:
        finish("NO_ROUND_YET", "dispatch attack round 1 over the whole "
               "design")
    qualifying, below = [], []
    for fid, evs in by_id(st, "F").items():
        first, last = evs[0], evs[-1]
        if not first.get("round") or last["tag"] == "INVALIDATED":
            continue
        if qualifies(first, last):
            if first["round"] == latest:
                qualifying.append(fid)
        elif first.get("finding_kind") in ("design", "shadow"):
            below.append(fid)
    used = sum(1 for t in rounds.values() if t != "VOID")
    budget = int(BUDGET_ROUNDS_RE.search(st.init["budget"]).group(1))
    if qualifying and used >= budget:
        finish("ROUNDS_SPENT", "stop and report to the operator: the round "
               "budget is spent with an Important design finding open",
               round=latest, findings=qualifying, rounds_used=used,
               rounds_budget=budget)
    if qualifying:
        finish("ROUND_OWED", "repair each listed finding, re-lock (status "
               "[READY], sweep, lock-check, lock-commit), then dispatch "
               "the next attack round over the whole design at the new "
               "lock; fix each open_below_bar finding with its own "
               "red-first test in its unit",
               round=latest, findings=qualifying, open_below_bar=below)
    finish("DESIGN_CLOSED", "record each unit 'unit U<k> CONVERGED at "
           "<round>' (add --record-scope), set status in-progress and "
           "phase implement, then dispatch units through closure --unit; "
           "fix each open_below_bar finding with its own red-first test "
           "in its unit", round=latest, open_below_bar=below)


# ---------------------------------------------------------------- main

class Parser(argparse.ArgumentParser):
    def error(self, message):
        finish("USAGE_ERROR", "fix the invocation; `--help` lists the "
               "verbs and their arguments", error=message)


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = Parser(prog="statiker-store", description=__doc__,
                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True, parser_class=Parser)
    p = sub.add_parser("init")
    p.add_argument("--record", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--intent-file", required=True)
    p.add_argument("--skill", required=True)
    p.add_argument("--mode", choices=["attended"])
    p.add_argument("--budget", default=DEFAULT_BUDGET)
    p = sub.add_parser("require")
    p.add_argument("--record", required=True)
    p.add_argument("--text", required=True)
    p = sub.add_parser("cycle")
    p.add_argument("--record", required=True)
    p = sub.add_parser("add")
    p.add_argument("--record", required=True)
    p.add_argument("--class", dest="cls", required=True)
    p.add_argument("--tag", required=True)
    p.add_argument("--body", required=True)
    p.add_argument("--basis", required=True)
    p.add_argument("--id")
    p.add_argument("--unit")
    p.add_argument("--record-scope", action="store_true")
    p.add_argument("--round")
    p.add_argument("--severity")
    p.add_argument("--evidence")
    p.add_argument("--kind")
    p.add_argument("--settled", action="store_true")
    p = sub.add_parser("label")
    p.add_argument("--record", required=True)
    p.add_argument("--kind", dest="label_kind", required=True)
    p.add_argument("--text")
    p.add_argument("--unit")
    p.add_argument("--sha")
    p.add_argument("--already-present", action="store_true")
    p = sub.add_parser("status")
    p.add_argument("--record", required=True)
    p.add_argument("--status")
    p.add_argument("--phase")
    p = sub.add_parser("settled")
    p.add_argument("--record", required=True)
    p = sub.add_parser("round-gate")
    p.add_argument("--record", required=True)
    p = sub.add_parser("render")
    p.add_argument("--record", required=True)
    p.add_argument("--out", required=True)
    a = ap.parse_args()
    handlers = {"init": cmd_init, "require": cmd_require, "cycle": cmd_cycle,
                "add": cmd_add, "label": cmd_label, "status": cmd_status, "render": cmd_render,
                "settled": cmd_settled, "round-gate": cmd_round_gate}
    try:
        handlers[a.cmd](a)
    except SystemExit:
        raise
    except Exception as e:  # never a silent death
        finish("INTERNAL_ERROR", "stop and report the error",
               error=f"{type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
