import os
import subprocess
import sys
import unittest

from helpers import CHECKS, Repo

RUN_ALL = os.path.join(CHECKS, "run-all")
RUN = "Integrity_Keeper_Lauf_20261125-150217"
AGENT = "---\nname: integrity-keeper\nmaintains:\n  - checks/x.py\nwrites:\n  - checks/**\n  - ops/**\n---\n"
# since 2026-11-26 maintainers.py is part of run-all (In run-all: yes): the fixture repos must be consistent for it
CHECK_X = "# Maintained by: integrity-keeper\n"
# every option named in the usage of run-all; each check must accept it (V2, post/integrity_keeper/017)
PASSED_ON = ["--staged", "--message-file", "--repo", "--exempt-author", "--force", "--range", "--dir", "--agents-dir", "--all"]  # --range: see Usage line


def run_all(*args):
    r = subprocess.run([sys.executable, RUN_ALL] + list(args), capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


class Options(unittest.TestCase):
    def test_usage_names_the_options_this_test_passes_on(self):
        with open(RUN_ALL, encoding="utf-8") as f:
            doc = f.read().split('"""')[1]
        for option in PASSED_ON + ["--tests"]:
            self.assertIn(option, doc)

    def test_every_check_accepts_the_options_of_run_all(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        for name in sorted(f for f in os.listdir(CHECKS) if f.endswith(".py") and not f.startswith("_")):
            r = subprocess.run([sys.executable, os.path.join(CHECKS, name), "--dir", repo.path, "--force", "--exempt-author", "X",
                                "--repo", "", "--range", "HEAD", "--agents-dir", os.path.join(repo.path, "agents"), "--all"],
                               capture_output=True, text=True)
            self.assertNotIn("unrecognized arguments", r.stderr, name)


class OptOut(unittest.TestCase):
    """`In run-all: no (reason)` in the head of a check: run-all skips it and names it (maintainers.py, 28)."""

    def test_opted_out_check_is_skipped_and_named(self):
        import importlib.machinery
        import importlib.util
        loader = importlib.machinery.SourceFileLoader("run_all_mod", RUN_ALL)
        spec = importlib.util.spec_from_loader("run_all_mod", loader)
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.write("a.py", '"""x\nIn run-all: no (reason)\n"""\n')
        repo.write("b.py", '"""x\nIn run-all: yes\n"""\n')
        repo.write("c.py", "\n" * 45 + "In run-all: no\n")
        import os
        self.assertTrue(mod.opted_out(os.path.join(repo.path, "a.py")))
        self.assertFalse(mod.opted_out(os.path.join(repo.path, "b.py")))
        self.assertFalse(mod.opted_out(os.path.join(repo.path, "c.py")))  # beyond line 40

    def test_real_run_names_the_skipped_check(self):
        """A copy of run-all next to two stub checks: the one that opts out is not started and is named in the summary
        (until 2026-11-26 the real maintainers.py was the opted-out check; it is part of run-all now)."""
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(RUN_ALL, os.path.join(tmp, "run-all"))
            with open(os.path.join(tmp, "skipme.py"), "w", encoding="utf-8") as f:
                f.write('"""x\nIn run-all: no (reason)\n"""\nprint("skipme: RAN")\n')
            with open(os.path.join(tmp, "runme.py"), "w", encoding="utf-8") as f:
                f.write('"""x\nIn run-all: yes\n"""\nprint("runme: passed")\n')
            r = subprocess.run([sys.executable, os.path.join(tmp, "run-all"), "--dir", tmp], capture_output=True, text=True)
            out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, out)
        self.assertIn("skipme not in run-all", out)
        self.assertIn("runme: passed", out)
        self.assertNotIn("skipme: RAN", out)

    def test_maintainers_is_part_of_run_all(self):
        """order ops/mail/integrity-keeper/032 item 3: maintainers.py has `In run-all: yes` and run-all starts it."""
        import importlib.machinery
        import importlib.util
        loader = importlib.machinery.SourceFileLoader("run_all_mod2", RUN_ALL)
        mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("run_all_mod2", loader))
        loader.exec_module(mod)
        self.assertFalse(mod.opted_out(os.path.join(CHECKS, "maintainers.py")))
        code, out = run_all("--dir", Repo().path)
        self.assertIn("maintainers:", out.split("-- summary")[0])
        self.assertNotIn("maintainers not in run-all", out)


class Whole(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.cleanup)
        self.repo.commit("a\n\nInstanz: Role_Master_1", {"agents/integrity-keeper.md": AGENT})
        self.repo.commit("b\n\nInstanz: " + RUN, {"checks/x.py": CHECK_X, "ops/runs/integrity-keeper/%s.md" % RUN: "tokens: 1 (measured)\n"})

    def test_force_does_not_crash(self):
        code, out = run_all("--dir", self.repo.path, "--range", "HEAD~1..HEAD", "--force")
        self.assertNotIn("unrecognized arguments", out)
        self.assertEqual(code, 0, out)
        self.assertIn("run-cost passed", out)

    def test_agents_dir_of_another_repo_and_digit_segment(self):
        """post/integrity_keeper/021: run-all against a repo whose agents lie elsewhere (Project_Repo), Kennung ProjectMate_1C."""
        other, ny = Repo(), Repo()
        self.addCleanup(other.cleanup)
        self.addCleanup(ny.cleanup)
        other.write("agents/projectmate-1c.md", "---\nname: projectmate-1c\nmaintains: []\nwrites:\n  - ops/**\n---\n")
        run = "ProjectMate_1C_Lauf_20261125-164140"
        ny.commit("x\n\nInstanz: " + run, {"ops/state/projectmate-1c.md": "x", "ops/runs/projectmate-1c/%s.md" % run: "tokens: 1 (measured)\n"})
        folder = os.path.join(other.path, "agents")
        code, out = run_all("--dir", ny.path, "--range", "HEAD", "--force")
        self.assertEqual(code, 1, out)
        code, out = run_all("--dir", ny.path, "--range", "HEAD", "--force", "--agents-dir", folder + "=" + os.path.basename(ny.path))
        self.assertEqual(code, 0, out)
        self.assertNotIn("not a valid Kennung", out)

    def test_helper_is_not_run_as_a_check(self):
        code, out = run_all("--dir", self.repo.path, "--range", "HEAD~1..HEAD", "--force")
        self.assertNotIn("_kennung", out)

    def test_blocked_with_force_still_exit_one(self):
        self.repo.commit("c\n\nInstanz: Integrity_Keeper_Lauf_20261125-160000", {"checks/y.py": "x"})
        code, out = run_all("--dir", self.repo.path, "--range", "HEAD~1..HEAD", "--force")
        self.assertEqual(code, 1, out)
        self.assertIn("run-cost: BLOCKED", out)


if __name__ == "__main__":
    unittest.main()
