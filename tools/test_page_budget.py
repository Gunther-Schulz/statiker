#!/usr/bin/env python3
"""The page byte limit (st-99 rebuild, docs/directives/
2026-11-26-st99-rebuild-plan.md, "Target shape and byte budget").

SKILL.md is the desk's page only and stays at most 24,000 bytes; each
role file a lane reads stays at most 6,000 bytes. The limit is on the
total, never on a section. A clause that wants to return to the page
pays for itself inside the limit or lives in a role file, a tool verb
or a verdict's `next`.

Red arm, executed at the cut-over: the same test against the old page
(tag pre-radical-2026-11-06, 118,715 bytes) fails."""

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "plugin" / "skills" / "statiker"
PAGE = SKILL_DIR / "SKILL.md"
ROLES = SKILL_DIR / "references" / "roles"
PAGE_LIMIT = 24_000
ROLE_LIMIT = 6_000


def oversized(path, limit):
    size = len(path.read_bytes())
    return size if size > limit else None


class TestPageBudget(unittest.TestCase):
    def test_page_within_limit(self):
        size = len(PAGE.read_bytes())
        self.assertLessEqual(size, PAGE_LIMIT,
                             f"SKILL.md is {size} bytes, limit {PAGE_LIMIT}")

    def test_every_role_file_within_limit(self):
        roles = sorted(ROLES.glob("*.md"))
        self.assertTrue(roles, "no role files found")
        over = {p.name: oversized(p, ROLE_LIMIT) for p in roles}
        self.assertEqual({k: v for k, v in over.items() if v}, {})

    def test_every_role_file_the_page_names_exists(self):
        named = set(re.findall(r"references/roles/([a-z-]+\.md)",
                               PAGE.read_text(encoding="utf-8")))
        named |= set(re.findall(r"`([a-z-]+\.md)`",
                                PAGE.read_text(encoding="utf-8"))) & {
            "attacker.md", "implementer.md", "verifier.md"}
        self.assertEqual(named, {"attacker.md", "implementer.md",
                                 "verifier.md"})
        for name in named:
            self.assertTrue((ROLES / name).is_file(), name)

    def test_limit_check_is_live(self):
        # the instrument pair: an oversized file is reported, the page
        # as it stands is not
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".md") as f:
            f.write(b"x" * (PAGE_LIMIT + 1))
            f.flush()
            self.assertEqual(oversized(Path(f.name), PAGE_LIMIT),
                             PAGE_LIMIT + 1)
        self.assertIsNone(oversized(PAGE, PAGE_LIMIT))


if __name__ == "__main__":
    unittest.main()
