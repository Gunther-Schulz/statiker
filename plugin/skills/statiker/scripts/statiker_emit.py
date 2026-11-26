#!/usr/bin/env python3
"""statiker_emit — the shared byte-level stderr fallback (E-J
extraction, BACKLOG). Both statiker_git.py and statiker_record.py's
closing-verdict stderr fallback must write the payload at the byte
level with surrogateescape fidelity: a text-mode print() cannot carry
a surrogateescape-decoded non-UTF-8 byte through stderr unchanged — it
either raises (strict encoding) or silently mints a second spelling
(errors='replace', the shape statiker_git.py's own reconfigured
stderr took: `caf\\xe9.txt` printed as `caf?.txt`), losing the byte the
desk needed. statiker_record.py's :351-356 was the source of truth
this mirrors; statiker_git.py's own _stderr_fallback carried the
text-mode form until E-J.

Both tools import this after inserting their own directory onto
sys.path (loader-robust: tests import tools by file path, which does
not put the scripts dir on sys.path)."""

import sys


def stderr_fallback(text):
    try:
        sys.stderr.buffer.write(text.encode("utf-8", "surrogateescape") + b"\n")
        sys.stderr.buffer.flush()
    except OSError:
        pass


# st-32 lap B: the route registry. Content copied verbatim from the
# settled design's §§1 and 3
# (docs/directives/2026-09-12-st32-lapB-design-statiker-a5.md) — do
# not re-derive by reading the scripts. Single home for both tools
# (statiker_git.py and statiker_record.py each import this module
# already); each script's `finish()` stamps `route` via one lookup
# against ROUTES, falling back to "unrouted" for a name the registry
# lacks (emission never fails on a registry gap — design §1). A name
# shared by both scripts (PATH_OUTSIDE_REPO, USAGE_ERROR, GIT_ERROR,
# INTERNAL_ERROR) is keyed once and shares one route — all four route
# `halt` today (design §2).

ROUTE_VOCABULARY = frozenset({
    "proceed", "book-and-continue", "repair-from-verdict", "barred",
    "narrow", "halt", "surface", "triage",
})

ROUTES = {
    # ---- git tool (44 emitted names) ----
    # proceed (9)
    "PREFLIGHT_OK": "proceed",
    "STATE_CLEAN": "proceed",
    "SEAL_PATH": "proceed",
    "WORKTREE_ADDED": "proceed",
    "WORKTREE_REMOVED": "proceed",
    "LOCK_CHECK_CLEAN": "proceed",
    "LOCK_COMMITTED": "proceed",
    "UNIT_START_CLEAN": "proceed",
    "UNIT_COMMITTED": "proceed",
    # book-and-continue (4)
    "LOCK_CHECK_DROPS": "book-and-continue",
    "LOCK_COMMITTED_EXTRAS": "book-and-continue",
    "UNIT_COMMITTED_EXTRAS": "book-and-continue",
    "UNIT_COMMITTED_RESIDUE": "book-and-continue",
    # repair-from-verdict (1)
    "LOCK_GATE_HOLDS": "repair-from-verdict",
    # barred (1)
    "STATE_IN_PROGRESS": "barred",
    # triage (1)
    "UNIT_NO_DIFF_VS_HEAD": "triage",
    # surface (2)
    "PREFLIGHT_UNPINNABLE_TRACKER": "surface",
    # st-74/st-64: only the operator can resolve a containment scope
    # that fails to cover the run's hooks/namespace/worktree-parent
    # requirements — same shape as PREFLIGHT_UNPINNABLE_TRACKER above.
    "PREFLIGHT_CONTAINMENT_HOLD": "surface",
    # halt (26; UNIT_GATE_BLOCKED, BLOCKED_CONTENTION and UNIT_COLLISION
    # moved here 0.2.89 fix — the fail-closed floor, dev-notes/
    # OBSERVATIONS.md "0.2.89 checkpoint-review dispositions")
    "HALT_STATE": "halt",
    "HALT_TRACKER_COLLISION": "halt",
    "HALT_TRACKER_UNPINNABLE": "halt",
    "HALT_DROPS_STALE": "halt",
    "HALT_DROPS_UNACKNOWLEDGED": "halt",
    "HALT_NO_CHANGES": "halt",
    "HALT_NO_PATHSPEC": "halt",
    "HALT_DIRECTORY_PATH": "halt",
    "HALT_MISSING_PATH": "halt",
    "HALT_RESIDUE_PERSISTS": "halt",
    "HALT_IGNORED_WRITESET": "halt",
    "UNIT_START_MISMATCH": "halt",
    "UNIT_COMMIT_COLLISION": "halt",
    "WRITE_SET_NAMES_TRACKER": "halt",
    "GATE_UNREADABLE": "halt",
    "ADD_FAILED": "halt",
    "COMMIT_FAILED": "halt",
    "NOT_A_REPO": "halt",
    "PATH_INSIDE_REPO": "halt",
    "PATH_OUTSIDE_REPO": "halt",
    "USAGE_ERROR": "halt",
    "GIT_ERROR": "halt",
    "INTERNAL_ERROR": "halt",
    "UNIT_GATE_BLOCKED": "halt",
    "BLOCKED_CONTENTION": "halt",
    "UNIT_COLLISION": "halt",

    # ---- record tool (37 emitted names; the 4 shared names above are
    # not repeated here) ----
    # proceed (14)
    "LINT_CLEAN": "proceed",
    "SWEEP_CLEAN": "proceed",
    "CLOSURE_LIVE": "proceed",
    "UNIT_DISPATCHABLE": "proceed",
    "WAVES_COMPUTED": "proceed",
    "TREND_COMPUTED": "proceed",
    "TREND_NO_ROUNDS": "proceed",
    "SUSTAIN_OK": "proceed",
    "SUSTAIN_NOT_APPLICABLE": "proceed",
    "TRIPWIRE_SILENT": "proceed",
    "ARTIFACT_WRITTEN": "proceed",
    "PINNED_APPEND_ONLY": "proceed",
    "VERIFY_COPY_CLEAN": "proceed",
    "QUOTE_BLOCK": "proceed",
    # repair-from-verdict (8)
    "LINT_VIOLATIONS": "repair-from-verdict",
    "SWEEP_HOLDS": "repair-from-verdict",
    "CLOSURE_RECORD_MALFORMED": "repair-from-verdict",
    "CLOSURE_LEAVINGS_HOLD": "repair-from-verdict",
    "WAVES_RECORD_MALFORMED": "repair-from-verdict",
    "TREND_RECORD_MALFORMED": "repair-from-verdict",
    "SUSTAIN_RECORD_MALFORMED": "repair-from-verdict",
    "TRIPWIRE_RECORD_MALFORMED": "repair-from-verdict",
    # barred (4; SUSTAIN_DENIED moved here 0.2.89 fix, B1 — NOT the
    # fail-closed floor: the floor breaks ties among a verdict's
    # differing SEAM dispositions, and SUSTAIN_DENIED has exactly one
    # (the never-sustain round-open gate, SKILL.md "sustain returns
    # SUSTAIN_OK / SUSTAIN_DENIED ..."). `narrow` was simply wrong —
    # the gate closes design, it does not re-scope the head — and the
    # gate's own shape is barred's: the tool ran, the denial is
    # computed from run state already in the record, and the page
    # books it by quoting the verdict in the round-open line rather
    # than as an F-line. dev-notes/OBSERVATIONS.md "0.2.89
    # checkpoint-review dispositions" and the 2026-09-12 desk ruling)
    "CLOSURE_ABSENT": "barred",
    "CLOSURE_VOID": "barred",
    "ZERO_DELTA_UNCONVERGED": "barred",
    "UNIT_HELD": "barred",
    "SUSTAIN_DENIED": "barred",
    # narrow (1)
    "TRIPWIRE_FIRES": "narrow",
    # triage (1)
    "VERIFY_COPY_STALE": "triage",
    # surface (1)
    "PINNED_REWRITTEN": "surface",
    # halt (8; 4 of these — PATH_OUTSIDE_REPO, USAGE_ERROR, GIT_ERROR,
    # INTERNAL_ERROR — are keyed above from the git tool's list)
    "UNIT_UNKNOWN": "halt",
    "ARTIFACT_IN_REPO": "halt",
    "PIN_UNREADABLE": "halt",
    "TRACKER_UNREADABLE": "halt",
    # st-80 (0.2.105, LEDGER.md 2026-09-29 decision): the runtime
    # containment check on artifact --out — same disposition as its
    # sibling ARTIFACT_IN_REPO just above (an --out placement the tool
    # itself enforces, not an operator-resolvable ambiguity like
    # PREFLIGHT_CONTAINMENT_HOLD's "surface").
    "ARTIFACT_CONTAINMENT_HOLD": "halt",
    # st-84 (0.2.105, LEDGER.md 2026-09-29 decision): an older desk
    # over a newer record — only a correctly-versioned successor (a
    # restart) resolves it, never a repair or an operator answer.
    # Eve review repair C2: `barred`, like ZERO_DELTA_UNCONVERGED —
    # the older desk neither proceeds nor surfaces a choice.
    "SKILL_VERSION_HOLD": "barred",
}


# st-99 D10: the `next` table beside ROUTES — one entry per ROUTES key
# (a test pins key equality), each a one-line imperative naming what the
# desk does after the verdict. Both old scripts' finish() stamp it
# right after `route`; a name the table lacks stamps "" (emission never
# fails on a registry gap, as with ROUTES).
NEXT = {
    # ---- proceed ----
    "PREFLIGHT_OK": "continue the run; the tracker is pinned and the repo state is clean",
    "STATE_CLEAN": "continue; no git operation is in progress",
    "SEAL_PATH": "use the printed path as the seal location and continue",
    "WORKTREE_ADDED": "work in the added worktree path and continue",
    "WORKTREE_REMOVED": "continue; the worktree is gone",
    "LOCK_CHECK_CLEAN": "run lock-commit with the checked pathspec",
    "LOCK_COMMITTED": "continue; the lock commit landed",
    "UNIT_START_CLEAN": "start the unit's work and keep the printed start_sha for unit-commit",
    "UNIT_COMMITTED": "continue; the unit commit landed",
    "LINT_CLEAN": "continue to the next record gate",
    "SWEEP_CLEAN": "continue to the next record gate",
    "CLOSURE_LIVE": "continue; the closure gate is open",
    "UNIT_DISPATCHABLE": "dispatch the unit",
    "WAVES_COMPUTED": "dispatch the listed waves in order",
    "TREND_COMPUTED": "read the trend and continue",
    "TREND_NO_ROUNDS": "continue; there are no rounds to trend yet",
    "SUSTAIN_OK": "the round may be sustained; continue",
    "SUSTAIN_NOT_APPLICABLE": "continue; the sustain gate does not apply here",
    "TRIPWIRE_SILENT": "continue; the tripwire did not fire",
    "ARTIFACT_WRITTEN": "use the written artifact and continue",
    "PINNED_APPEND_ONLY": "continue; the pinned text was only appended to",
    "VERIFY_COPY_CLEAN": "continue to verify on the copy",
    "QUOTE_BLOCK": "paste the quoted block where the record needs it and continue",
    # ---- book-and-continue ----
    "LOCK_CHECK_DROPS": "record the listed drops as an item, acknowledge them, and continue to lock-commit",
    "LOCK_COMMITTED_EXTRAS": "record the listed extras as an item and continue",
    "UNIT_COMMITTED_EXTRAS": "record the listed extras as an item and continue",
    "UNIT_COMMITTED_RESIDUE": "record the listed residue as an item and continue",
    # ---- repair-from-verdict ----
    "LOCK_GATE_HOLDS": "repair what the gate lists in the record and re-run lock-check",
    "LINT_VIOLATIONS": "repair each listed violation in the record and re-run lint",
    "SWEEP_HOLDS": "repair each listed hold in the record and re-run sweep",
    "CLOSURE_RECORD_MALFORMED": "repair the malformed record lines listed and re-run closure",
    "CLOSURE_LEAVINGS_HOLD": "repair the listed leavings in the record and re-run closure",
    "WAVES_RECORD_MALFORMED": "repair the malformed record lines listed and re-run waves",
    "TREND_RECORD_MALFORMED": "repair the malformed record lines listed and re-run trend",
    "SUSTAIN_RECORD_MALFORMED": "repair the malformed record lines listed and re-run sustain",
    "TRIPWIRE_RECORD_MALFORMED": "repair the malformed record lines listed and re-run tripwire",
    # ---- barred ----
    "STATE_IN_PROGRESS": "wait until the listed git operations finish or are resolved, then re-run",
    "CLOSURE_ABSENT": "write the closure record the gate requires before closing, then re-run closure",
    "CLOSURE_VOID": "re-open the work the post-closure invalidation voided and re-close it before relying on the closure",
    "ZERO_DELTA_UNCONVERGED": "do not close the cycle; produce a converging round or take the stall to the operator",
    "UNIT_HELD": "resolve the hold the verdict names before dispatching the unit",
    "SUSTAIN_DENIED": "do not sustain the round; quote the verdict in the round-open line and continue without sustaining",
    "SKILL_VERSION_HOLD": "stop this desk; restart on a skill version that matches the record's",
    # ---- narrow ----
    "TRIPWIRE_FIRES": "narrow the scope as the tripwire lists and continue on the narrower scope",
    # ---- triage ----
    "UNIT_NO_DIFF_VS_HEAD": "classify the case first: the unit changed nothing versus HEAD, so decide whether it was already done or failed to write",
    "VERIFY_COPY_STALE": "classify the case first: decide whether the copy is out of date or the source moved, then refresh the copy",
    # ---- surface ----
    "PREFLIGHT_UNPINNABLE_TRACKER": "take it to the operator: the tracker cannot be pinned; report the listed tracker path and wait",
    "PREFLIGHT_CONTAINMENT_HOLD": "take it to the operator: the containment scope does not cover the run's requirements; report the listed gap and wait",
    "PINNED_REWRITTEN": "take it to the operator: pinned text was rewritten, not appended; report what changed and wait",
    # ---- halt ----
    "HALT_STATE": "stop; finish or abort the listed git operations, then re-run",
    "HALT_TRACKER_COLLISION": "stop; the tracker path collides with the listed change, resolve it and re-run",
    "HALT_TRACKER_UNPINNABLE": "stop; the tracker path cannot be pinned, fix the path and re-run",
    "HALT_DROPS_STALE": "stop; re-run lock-check to get the current drops and acknowledge those",
    "HALT_DROPS_UNACKNOWLEDGED": "stop; acknowledge the live drops listed and re-run",
    "HALT_NO_CHANGES": "stop; the pathspec matches no changes, fix the pathspec and re-run",
    "HALT_NO_PATHSPEC": "stop; pass a pathspec and re-run",
    "HALT_DIRECTORY_PATH": "stop; pass file paths, not directories, and re-run",
    "HALT_MISSING_PATH": "stop; the listed path does not exist, fix it and re-run",
    "HALT_RESIDUE_PERSISTS": "stop; the listed residue commits persist, report them and clear them before re-running",
    "HALT_IGNORED_WRITESET": "stop; the listed write-set paths are git-ignored, fix the write-set and re-run",
    "UNIT_START_MISMATCH": "stop; HEAD is not the expected start commit, report the foreign commit and re-run unit-start",
    "UNIT_COMMIT_COLLISION": "stop; the listed entries collide with the unit's write-set, resolve them and re-run",
    "WRITE_SET_NAMES_TRACKER": "stop; remove the tracker from the write-set and re-run",
    "GATE_UNREADABLE": "stop; the record gate could not be read, fix the record or tool path and re-run",
    "ADD_FAILED": "stop; git add failed, report the error and fix the cause before re-running",
    "COMMIT_FAILED": "stop; the commit failed, report the error and fix the cause before re-running",
    "NOT_A_REPO": "stop; run from inside a git repository or pass the right path",
    "PATH_INSIDE_REPO": "stop; the path must lie outside the repository, choose another and re-run",
    "PATH_OUTSIDE_REPO": "stop; the path must lie inside the repository, choose another and re-run",
    "USAGE_ERROR": "stop; fix the invocation (`--help` lists the arguments) and re-run",
    "GIT_ERROR": "stop; a git command failed, report the error and fix its cause",
    "INTERNAL_ERROR": "stop and report the error; it is a tool defect, not the run's",
    "UNIT_GATE_BLOCKED": "stop; the unit's record gate is blocking, repair the record as the gate lists and re-run",
    "BLOCKED_CONTENTION": "stop; another git writer held the repo through every retry, wait for it to finish and re-run",
    "UNIT_COLLISION": "stop; the listed entries collide with the unit, resolve them and re-run unit-start",
    "UNIT_UNKNOWN": "stop; the named unit is not in the record, fix the unit id and re-run",
    "ARTIFACT_IN_REPO": "stop; write the artifact outside the repository and re-run",
    "PIN_UNREADABLE": "stop; the pin could not be read, restore it and re-run",
    "TRACKER_UNREADABLE": "stop; the tracker could not be read, fix the path or file and re-run",
    "ARTIFACT_CONTAINMENT_HOLD": "stop; place --out inside the permitted location and re-run",
}
