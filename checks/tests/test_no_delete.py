import os
import subprocess
import sys
import unittest

from helpers import CHECKS, Repo, load, run_main

check = load("planned/no-delete.py")
SCRIPT = os.path.join(CHECKS, "planned", "no-delete.py")
BODY = "".join("line %d of the file, long enough for rename detection\n" % i for i in range(30))


def make():
    repo = Repo()
    repo.commit("base", {"keep.md": BODY, "old.md": BODY + "extra\n", "dir/a.md": "A\n" * 20})
    return repo


class Deletion(unittest.TestCase):
    def test_deleted_file_blocks_and_names_the_file(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        repo.git("rm", "-q", "dir/a.md")
        repo.git("commit", "-q", "-m", "remove")
        code, out = run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("deleted", out)
        self.assertIn("dir/a.md", out)
        self.assertIn("rule 6", out)

    def test_pure_rename_is_no_deletion(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        repo.git("mv", "old.md", "moved.md")
        repo.git("commit", "-q", "-m", "move")
        code, out = run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])
        self.assertEqual((code, "passed" in out), (0, True))

    def test_rename_with_edits_is_no_deletion(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        os.makedirs(os.path.join(repo.path, "moved"))
        repo.git("mv", "old.md", "moved/new.md")
        repo.write("moved/new.md", BODY + "extra\nand one more line\n")
        repo.git("add", "-A")
        repo.git("commit", "-q", "-m", "move and edit")
        self.assertEqual(run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])[0], 0)

    def test_delete_plus_unrelated_new_file_is_a_deletion(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        repo.git("rm", "-q", "dir/a.md")
        repo.write("other.md", "completely different text\n" * 3)
        repo.git("add", "-A")
        repo.git("commit", "-q", "-m", "replace")
        code, out = run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("dir/a.md", out)

    def test_added_and_changed_files_pass(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        repo.commit("more", {"keep.md": BODY + "changed\n", "new.md": "new\n"})
        self.assertEqual(run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])[0], 0)

    def test_root_commit_passes(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.commit("first", {"a.md": "x\n"})
        self.assertEqual(run_main(check, ["--dir", repo.path, "--all"])[0], 0)

    def test_text_removed_inside_a_file_is_not_looked_at(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        repo.commit("shorten", {"keep.md": "only one line\n"})
        self.assertEqual(run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])[0], 0)


class Generated(unittest.TestCase):
    def test_python_cache_is_no_content(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.commit("with cache", {"s/__pycache__/m.cpython-313.pyc": "x\n", "s/t.pyc": "y\n", "s/m.py": "z\n"})
        repo.git("rm", "-q", "-r", "s/__pycache__", "s/t.pyc")
        repo.git("commit", "-q", "-m", "no caches")
        code, out = run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])
        self.assertEqual(code, 0)
        self.assertIn("2 generated cache file(s) not counted", out)

    def test_allow_glob_is_visible_in_the_call(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        repo.git("rm", "-q", "dir/a.md")
        repo.git("commit", "-q", "-m", "remove")
        self.assertEqual(run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])[0], 1)
        code, out = run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD", "--allow", "dir/**"])
        self.assertEqual(code, 0)
        self.assertIn("1 deletion(s) allowed by --allow", out)
        self.assertEqual(run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD", "--allow", "dir/*.txt"])[0], 1)

    def test_glob_star_stays_in_one_folder_level(self):
        self.assertTrue(check.glob_regex("a/*.md").match("a/x.md"))
        self.assertFalse(check.glob_regex("a/*.md").match("a/b/x.md"))
        self.assertTrue(check.glob_regex("a/**").match("a/b/x.md"))
        self.assertTrue(check.glob_regex("**/x.md").match("x.md"))


class Scope(unittest.TestCase):
    def test_default_is_the_last_commit_without_upstream(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        repo.git("rm", "-q", "dir/a.md")
        repo.git("commit", "-q", "-m", "remove")
        repo.commit("fine", {"x.md": "x\n"})
        code, out = run_main(check, ["--dir", repo.path])
        self.assertEqual((code, "1 commit(s)" in out), (0, True))

    def test_default_is_the_unpushed_commits(self):
        origin = Repo()
        self.addCleanup(origin.cleanup)
        origin.commit("base", {"a.md": "a\n" * 20, "b.md": "b\n" * 20})
        clone = Repo()
        self.addCleanup(clone.cleanup)
        clone.git("remote", "add", "origin", origin.path)
        clone.git("fetch", "-q", "origin")
        clone.git("checkout", "-q", "-B", "main", "origin/main")
        clone.git("branch", "-q", "--set-upstream-to=origin/main", "main")
        clone.git("rm", "-q", "b.md")
        clone.git("commit", "-q", "-m", "drop b")
        code, out = run_main(check, ["--dir", clone.path])
        self.assertEqual(code, 1)
        self.assertIn("b.md", out)

    def test_all_audits_the_whole_history(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        repo.git("rm", "-q", "dir/a.md")
        repo.git("commit", "-q", "-m", "remove")
        repo.commit("fine", {"x.md": "x\n"})
        self.assertEqual(run_main(check, ["--dir", repo.path])[0], 0)
        self.assertEqual(run_main(check, ["--dir", repo.path, "--all"])[0], 1)

    def test_exempt_author(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        repo.git("rm", "-q", "dir/a.md")
        repo.git("commit", "-q", "-m", "remove", "--author", "Operator <o@example.invalid>")
        self.assertEqual(run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD", "--exempt-author", "Operator"])[0], 0)

    def test_staged_deletion_blocks(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        repo.git("rm", "-q", "dir/a.md")
        code, out = run_main(check, ["--dir", repo.path, "--staged"])
        self.assertEqual(code, 1)
        self.assertIn("staged: dir/a.md", out)

    def test_staged_rename_passes(self):
        repo = make()
        self.addCleanup(repo.cleanup)
        repo.git("mv", "old.md", "moved.md")
        self.assertEqual(run_main(check, ["--dir", repo.path, "--staged"])[0], 0)

    def test_not_a_repo_is_exit_2(self):
        self.assertEqual(run_main(check, ["--dir", "/nonexistent-dir-for-test"])[0], 2)


class RunAllOptions(unittest.TestCase):
    def test_accepts_the_options_of_run_all(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.commit("first", {"a.md": "x\n"})
        r = subprocess.run([sys.executable, SCRIPT, "--dir", repo.path, "--force", "--exempt-author", "X", "--repo", "",
                            "--range", "HEAD", "--agents-dir", os.path.join(repo.path, "agents"), "--all",
                            "--message-file", "/nonexistent"], capture_output=True, text=True)
        self.assertNotIn("unrecognized arguments", r.stderr)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
