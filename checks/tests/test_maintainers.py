import os
import unittest

from helpers import Repo, load, run_main

check = load("maintainers.py")

AGENT = "---\nname: %s\nmaintains: %s\nwrites:\n  - ops/**\n---\n"
README = ("# agents\n\n| Name | Group | Status | Maintains |\n|---|---|---|---|\n%s\n\nafter the table\n")
SKILL = "---\nname: %s\nmaintainer: %s          # comment\n---\n# skill\n"
CHECK = '#!/usr/bin/env python3\n"""Check: x\n\nMaintained by: %s\n"""\n'


def build(agents, skills=None, checks=None, rows=None):
    """agents {name: maintains-text}; skills {name: maintainer}; checks {file: maintainer}; rows {name: cell}."""
    repo = Repo()
    repo.write("AGENTS.md", "# Kanon\n")
    for n, m in agents.items():
        repo.write("agents/%s.md" % n, AGENT % (n, m))
    for n, m in (skills or {}).items():
        repo.write("skills/%s/SKILL.md" % n, SKILL % (n, m))
    for n, m in (checks or {}).items():
        repo.write("checks/%s" % n, CHECK % m)
    rows = rows if rows is not None else {n: "none" for n in agents}
    repo.write("agents/README.md", README % "\n".join("| %s | 0 | written | %s |" % (n, c) for n, c in rows.items()))
    return repo


def run(repo, *extra):
    return run_main(check, ["--dir", repo.path] + list(extra))


class Passing(unittest.TestCase):
    def test_consistent_state_passes(self):
        repo = build({"alpha": "[]", "beta": "\n  - skills/s1   # comment\n  - checks/c1.py\n  - checks/run-all"},
                     {"s1": "beta"}, {"c1.py": "beta", "run-all": "beta"},
                     {"alpha": "none (mail → beta)", "beta": "`skills/s1`, `c1.py`, `run-all`"})
        self.addCleanup(repo.cleanup)
        code, out = run(repo)
        self.assertEqual(code, 0, out)
        self.assertIn("1 skill(s), 2 check(s), 2 agent file(s)", out)

    def test_inline_list_and_folder_shorthand_with_count(self):
        repo = build({"alpha": "[skills/s1, checks/c1.py]"}, {"s1": "alpha"}, {"c1.py": "alpha"}, {"alpha": "`skills/s1`, `checks/` (all one files)"})
        self.addCleanup(repo.cleanup)
        # "all one files" - folder shorthand holds one file; the skill is named separately
        self.assertEqual(run(repo)[0], 0)

    def test_bare_names_in_readme_are_read(self):
        repo = build({"alpha": "\n  - skills/s1\n  - skills/s2"}, {"s1": "alpha", "s2": "alpha"}, {}, {"alpha": "`skills/s1`, `s2`"})
        self.addCleanup(repo.cleanup)
        self.assertEqual(run(repo)[0], 0)

    def test_not_in_force_before_the_go(self):
        repo = build({"alpha": "[]"}, {"s1": "nobody"})
        self.addCleanup(repo.cleanup)
        os.remove(os.path.join(repo.path, "AGENTS.md"))
        code, out = run(repo)
        self.assertEqual(code, 0)
        self.assertIn("not in force", out)
        self.assertEqual(run(repo, "--force")[0], 1)

    def test_no_agents_folder_passes(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.write("AGENTS.md", "x")
        code, out = run(repo)
        self.assertEqual((code, "nothing to check" in out), (0, True))

    def test_options_of_run_all_are_accepted(self):
        repo = build({"alpha": "[]"})
        self.addCleanup(repo.cleanup)
        self.assertEqual(run(repo, "--range", "HEAD", "--staged", "--repo", "", "--exempt-author", "X", "--force")[0], 0)


class Blocked(unittest.TestCase):
    def blocked(self, repo, *needles):
        self.addCleanup(repo.cleanup)
        code, out = run(repo)
        self.assertEqual(code, 1, out)
        for n in needles:
            self.assertIn(n, out)

    def test_m1_field_missing(self):
        repo = build({"alpha": "[]"})
        repo.write("agents/beta.md", "---\nname: beta\nwrites:\n  - ops/**\n---\n")
        repo.write("agents/README.md", README % "| alpha | 0 | w | none |\n| beta | 0 | w | none |")
        self.blocked(repo, "agents/beta.md: M1 no field `maintains:`")

    def test_m1_entry_does_not_exist_or_has_wrong_form(self):
        repo = build({"alpha": "\n  - skills/gone\n  - checks/gone.py\n  - docs/x"}, rows={"alpha": "none"})
        self.blocked(repo, "'skills/gone' does not exist", "'checks/gone.py' does not exist", "'docs/x' is not")

    def test_m2_no_or_unknown_or_several_maintainers(self):
        repo = build({"alpha": "[]"}, {"s1": "ghost"}, {"c1.py": "alpha"})
        repo.write("skills/s2/SKILL.md", "---\nname: s2\n---\n")
        repo.write("skills/s3/SKILL.md", "---\nname: s3\nmaintainer: alpha\nmaintainer: alpha\n---\n")
        repo.write("checks/c2.py", '"""Check without a maintainer"""\n')
        repo.write("checks/c3.py", '"""x\nMaintained by: alpha\nMaintained by: alpha\n"""\n')
        self.blocked(repo, "skills/s1/SKILL.md: M2 maintainer 'ghost'", "skills/s2/SKILL.md: M2 no `maintainer:`",
                     "skills/s3/SKILL.md: M2 several", "checks/c2.py: M2 no `Maintained by:`", "checks/c3.py: M2 several")

    def test_m2_two_names_in_one_value(self):
        repo = build({"alpha": "[]", "beta": "[]"}, {"s1": "alpha, beta"})
        self.blocked(repo, "M2 maintainer 'alpha, beta' is not one known agent name")

    def test_m3_maintainer_does_not_list_it(self):
        repo = build({"alpha": "[]", "beta": "[]"}, {"s1": "alpha"})
        self.blocked(repo, "skills/s1: M3 maintainer is alpha but alpha lists it in no `maintains:`")

    def test_m3_listed_by_someone_else_or_by_two(self):
        repo = build({"alpha": "\n  - skills/s1", "beta": "\n  - skills/s1\n  - skills/s2"}, {"s1": "alpha", "s2": "alpha"},
                     rows={"alpha": "`skills/s1`", "beta": "`skills/s1`, `skills/s2`"})
        self.blocked(repo, "skills/s1: M3 maintainer is alpha but it is also listed by beta", "skills/s2: M3 maintainer is alpha but it is listed by beta")

    def test_m4_readme_differs(self):
        repo = build({"alpha": "\n  - skills/s1"}, {"s1": "alpha"}, rows={"alpha": "none"})
        self.blocked(repo, "M4 row alpha: column \"Maintains\" has none, agents/alpha.md `maintains:` has ['skills/s1']")

    def test_m4_folder_count_stale(self):
        repo = build({"alpha": "\n  - checks/c1.py\n  - checks/c2.py"}, None, {"c1.py": "alpha", "c2.py": "alpha"},
                     {"alpha": "`checks/` (all six files)"})
        self.blocked(repo, "all six files) but checks/ holds 2 files")

    def test_m4_unreadable_cells(self):
        for cell, needle in (("–", "names no entry"), ("", "names no entry"), ("`mystery`", "neither a skill nor a check")):
            repo = build({"alpha": "[]"}, rows={"alpha": cell})
            self.blocked(repo, needle)

    def test_m4_row_missing(self):
        repo = build({"alpha": "[]", "beta": "[]"}, rows={"alpha": "none"})
        self.blocked(repo, "no row for beta")


class Parsers(unittest.TestCase):
    def test_maintains_of_forms(self):
        self.assertEqual(check.maintains_of("---\nname: a\nmaintains: []   # none\nwrites:\n  - x\n---\n"), [])
        self.assertEqual(check.maintains_of("---\nmaintains:\n  - skills/a  # c\n  - checks/b.py\nwrites:\n  - x\n---\n"), ["skills/a", "checks/b.py"])
        self.assertEqual(check.maintains_of("---\nmaintains: [skills/a, checks/b.py]\n---\n"), ["skills/a", "checks/b.py"])
        self.assertIsNone(check.maintains_of("---\nname: a\nwrites:\n  - maintains: x\n---\n"))
        self.assertIsNone(check.maintains_of("no front matter"))

    def test_check_head_beyond_40_lines_is_not_read(self):
        self.assertEqual(check.maintainers_of_check("\n" * 41 + "Maintained by: alpha\n"), [])
        self.assertEqual(check.maintainers_of_check("# Maintained by: alpha\n"), ["alpha"])


class Real(unittest.TestCase):
    """The repo this check lives in (state after wave 1 of Run 022 passes once the new file is named)."""

    def test_readme_table_reads_all_rows(self):
        text = "| Name | Group | Maintains |\n|---|---|---|\n| a | 0 | none |\n| b | 0 | `skills/x` |\n\n| Other | Col |\n|---|---|\n| z | y |\n"
        self.assertEqual(check.readme_table(text), {"a": "none", "b": "`skills/x`"})


if __name__ == "__main__":
    unittest.main()


class AnnouncedBeforeItLands(unittest.TestCase):
    """Run 026 wave 1 (ops/mail/integrity-keeper/036 item 3, role-master's proposal 1 of secretary/147): the entry may come before the file."""

    def test_planned_entry_without_file_passes_and_is_named(self):
        repo = build({"alpha": "\n  - checks/new.py   # planned - order ops/mail/alpha/1"}, None, None, {"alpha": "`checks/new.py`"})
        self.addCleanup(repo.cleanup)
        code, out = run(repo)
        self.assertEqual(code, 0, out)
        self.assertIn("announced, file not written yet: checks/new.py", out)

    def test_entry_without_file_and_without_marker_still_blocks(self):
        repo = build({"alpha": "\n  - checks/new.py   # typo"}, None, None, {"alpha": "`checks/new.py`"})
        self.addCleanup(repo.cleanup)
        code, out = run(repo)
        self.assertEqual(code, 1)
        self.assertIn("M1 entry 'checks/new.py' does not exist", out)
        self.assertIn("# planned", out)

    def test_planned_skill_and_the_file_landing_later(self):
        repo = build({"alpha": "\n  - skills/s9   # planned"}, None, None, {"alpha": "`skills/s9`"})
        self.addCleanup(repo.cleanup)
        self.assertEqual(run(repo)[0], 0)
        repo.write("skills/s9/SKILL.md", SKILL % ("s9", "alpha"))
        code, out = run(repo)
        self.assertEqual(code, 0, out)
        self.assertNotIn("announced", out)

    def test_file_without_entry_still_blocks_m3(self):
        repo = build({"alpha": "[]"}, None, {"new.py": "alpha"}, {"alpha": "none"})
        self.addCleanup(repo.cleanup)
        code, out = run(repo)
        self.assertEqual(code, 1)
        self.assertIn("M3", out)

    def test_planned_entry_must_still_be_in_the_readme_cell(self):
        repo = build({"alpha": "\n  - checks/new.py   # planned"}, None, None, {"alpha": "none"})
        self.addCleanup(repo.cleanup)
        code, out = run(repo)
        self.assertEqual(code, 1)
        self.assertIn("M4 row alpha", out)


class InstalledCopy(unittest.TestCase):
    """Run 026 wave 1 (036 item 1): in a copy (agency-install.json) the maintainers are K4's business."""

    def test_copy_is_not_judged(self):
        repo = build({"alpha": "[]"}, {"s1": "nobody"}, {"c.py": "nobody"}, {"alpha": "none"})
        self.addCleanup(repo.cleanup)
        self.assertEqual(run(repo)[0], 1)
        repo.write("agency-install.json", "{}")
        code, out = run(repo)
        self.assertEqual(code, 0, out)
        self.assertIn("installed copy", out)
        self.assertEqual(run(repo, "--force")[0], 1)

    def test_readme_with_the_column_is_read_wherever_it_lies(self):
        """A second agents folder (K4) whose README has the column: the first folder's README without it does not hide that one."""
        a = build({"alpha": "[]"}, None, None, {"alpha": "none"})
        self.addCleanup(a.cleanup)
        b = Repo()
        self.addCleanup(b.cleanup)
        b.write("agents/README.md", "# agents\n\n| Name | File |\n|---|---|\n| beta | `agents/beta.md` |\n")
        b.write("agents/beta.md", AGENT % ("beta", "[]"))
        code, out = run(a, "--agents-dir", os.path.join(b.path, "agents"), "--agents-dir", os.path.join(a.path, "agents"))
        self.assertEqual(code, 1, out)
        self.assertIn("M4 no row for beta", out)  # a's README (with the column) was read, it has no row for beta
