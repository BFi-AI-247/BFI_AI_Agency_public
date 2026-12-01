import os
import tempfile
import unittest

from helpers import Repo, load, run_main

check = load("commit-instance.py")


class Kennung(unittest.TestCase):
    def test_chat_and_run_pass(self):
        self.assertEqual(check.parse_kennung("Rule_Keeper_1")[:2], ("rule-keeper", "chat"))
        self.assertEqual(check.parse_kennung("Integrity_Keeper_Lauf_20261124-221350")[:2], ("integrity-keeper", "run"))
        self.assertEqual(check.parse_kennung("Secretary_1")[0], "secretary")
        self.assertEqual(check.parse_kennung("IDD_Paket_2")[0], "idd-paket")

    def test_camel_case_role_and_known_names(self):
        self.assertEqual(check.parse_kennung("ProjectAgentA_Lauf_20261125-150217")[:2], ("project-agent-a", "run"))
        self.assertEqual(check.parse_kennung("ProjectMate_Py_1", {"projectmate-py"})[0], "projectmate-py")

    def test_segment_with_leading_digit(self):
        """post/integrity_keeper/021 (E-004): ProjectMate_1C is the real Kennung of the agent projectmate-1c."""
        self.assertEqual(check.parse_kennung("ProjectMate_1C_Lauf_20261125-164140", {"projectmate-1c"}),
                         ("projectmate-1c", "run", None))
        self.assertEqual(check.parse_kennung("ProjectMate_1C_1", {"projectmate-1c"}), ("projectmate-1c", "chat", None))
        self.assertEqual(check.parse_kennung("ProjectMate_1C_1")[0], "project-mate-1c")
        msg = "s\n\nInstanz: ProjectMate_1C_Lauf_20261125-164140\n"
        self.assertEqual(check.message_problems(msg, {"projectmate-1c"}), [])
        self.assertIn("agents/projectmate-1c.md", check.message_problems(msg, {"rule-keeper"}, {"projectmate-1c"})[0])

    def test_bad_kennungen_blocked(self):
        for bad in ["Claude", "rule_keeper", "Rule_Keeper", "Rule_Keeper_", "Rule_Keeper_Lauf_2026",
                    "Rule_Keeper_Lauf_20261340-221350", "Rule_Keeper_Lauf_12345678", "Rule Keeper_1", "_1",
                    "Rule_1_2", "ProjectMate_1_Lauf_20261125-164140", "1C_1"]:
            self.assertIsNotNone(check.parse_kennung(bad)[2], bad)


class Message(unittest.TestCase):
    def test_camel_case_agent_checked_against_agent_files(self):
        msg = "s\n\nInstanz: ProjectAgentA_Lauf_20261125-150217\n"
        self.assertEqual(check.message_problems(msg, {"project-agent-a"}), [])
        self.assertIn("agents/project-agent-a.md", check.message_problems(msg, {"rule-keeper"})[0])

    def test_passed(self):
        self.assertEqual(check.message_problems("subject\n\nbody\nInstanz: Rule_Keeper_1\n", set()), [])

    def test_missing_line_blocked(self):
        self.assertIn("no line", check.message_problems("subject only\n", set())[0])

    def test_wrong_label_blocked(self):
        self.assertTrue(check.message_problems("subject\n\nInstance: Rule_Keeper_1\n", set()))
        self.assertTrue(check.message_problems("subject\n\n  Instanz: Rule_Keeper_1\n", set()))

    def test_empty_blocked(self):
        self.assertIn("empty", check.message_problems("s\n\nInstanz:\n", set())[0])

    def test_two_different_blocked_two_equal_passed(self):
        self.assertTrue(check.message_problems("s\n\nInstanz: A_1\nInstanz: B_1\n", set()))
        self.assertEqual(check.message_problems("s\n\nInstanz: A_1\nInstanz: A_1\n", set()), [])

    def test_unknown_agent_blocked_when_definitions_exist(self):
        self.assertTrue(check.message_problems("s\n\nInstanz: Ghost_1\n", {"rule-keeper"}))
        self.assertEqual(check.message_problems("s\n\nInstanz: Rule_Keeper_1\n", {"rule-keeper"}), [])


class Git(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.cleanup)

    def test_range_passed(self):
        self.repo.commit("one\n\nInstanz: Rule_Keeper_1")
        self.repo.commit("two\n\nInstanz: Integrity_Keeper_Lauf_20261124-221350", {"g.txt": "x"})
        code, out = run_main(check, ["--dir", self.repo.path, "--range", "HEAD"])
        self.assertEqual(code, 0, out)
        self.assertIn("2 commit(s)", out)

    def test_range_blocked_names_commit(self):
        self.repo.commit("one\n\nInstanz: Rule_Keeper_1")
        bad = self.repo.commit("two without it", {"g.txt": "x"})
        code, out = run_main(check, ["--dir", self.repo.path, "--range", "HEAD"])
        self.assertEqual(code, 1)
        self.assertIn(bad[:7], out)
        self.assertIn("BLOCKED", out)

    def test_default_is_last_commit_without_upstream(self):
        self.repo.commit("old without line")
        self.repo.commit("new\n\nInstanz: Rule_Keeper_1", {"g.txt": "x"})
        code, _ = run_main(check, ["--dir", self.repo.path])
        self.assertEqual(code, 0)

    def test_exempt_author(self):
        self.repo.commit("operator commit", author="Operator")
        self.assertEqual(run_main(check, ["--dir", self.repo.path, "--range", "HEAD"])[0], 1)
        self.assertEqual(run_main(check, ["--dir", self.repo.path, "--range", "HEAD", "--exempt-author", "Operator"])[0], 0)

    def test_agent_definitions_used_when_present(self):
        self.repo.commit("a\n\nInstanz: Ghost_1", {"agents/README.md": "x", "agents/rule-keeper.md": "---\n---\n"})
        code, out = run_main(check, ["--dir", self.repo.path, "--range", "HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("agents/ghost.md", out)

    def test_agents_dir_of_another_repo(self):
        """post/integrity_keeper/021: agent files of another repo (Project_Repo agents/) can be named with --agents-dir."""
        other = Repo()
        self.addCleanup(other.cleanup)
        other.write("agents/projectmate-1c.md", "---\n---\n")
        other.write("agents/README.md", "x")
        self.repo.commit("a\n\nInstanz: Rule_Keeper_1", {"agents/rule-keeper.md": "---\n---\n"})
        self.repo.commit("b\n\nInstanz: ProjectMate_1C_Lauf_20261125-164140", {"g.txt": "x"})
        args = ["--dir", self.repo.path, "--range", "HEAD"]
        code, out = run_main(check, args)
        self.assertEqual(code, 1)
        self.assertIn("agents/project-mate-1c.md", out)
        self.assertNotIn("not <Role>_<Nr>", out)
        code, out = run_main(check, args + ["--agents-dir", os.path.join(other.path, "agents")])
        self.assertEqual(code, 1)  # rule-keeper has no file in `other`: the own folder is not read when --agents-dir is given
        self.assertIn("rule-keeper", out)
        code, out = run_main(check, args + ["--agents-dir", os.path.join(self.repo.path, "agents"),
                                            "--agents-dir", os.path.join(other.path, "agents")])
        self.assertEqual(code, 0, out)

    def test_agent_file_in_a_clone_beside_is_found(self):
        """Run 026 wave 1 (036 item 2): K4 e3e1c16 - project_secretary_1 commits to K4; its definition is Project_Repo agents/project-secretary.md."""
        import subprocess
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        paths = {}
        for name in ("private-source-repo", "Project_Repo"):
            paths[name] = os.path.join(tmp.name, name)
            os.makedirs(paths[name])
            for cmd in (["init", "-q", "-b", "main"], ["config", "user.name", "T"], ["config", "user.email", "t@example.invalid"]):
                subprocess.run(["git", "-C", paths[name]] + cmd, check=True, capture_output=True)
        for rel, base in (("agents/rule-keeper.md", "private-source-repo"), ("agents/project-secretary.md", "Project_Repo")):
            full = os.path.join(paths[base], rel)
            os.makedirs(os.path.dirname(full))
            with open(full, "w", encoding="utf-8") as f:
                f.write("---\n---\n")
        k4 = paths["private-source-repo"]
        subprocess.run(["git", "-C", k4, "add", "-A"], check=True, capture_output=True)
        subprocess.run(["git", "-C", k4, "commit", "-q", "-m", "m\n\nInstanz: project_secretary_1"], check=True, capture_output=True)
        code, out = run_main(check, ["--dir", k4, "--range", "HEAD"])
        self.assertEqual(code, 0, out)
        os.rename(paths["Project_Repo"], paths["Project_Repo"] + "_gone")
        code, out = run_main(check, ["--dir", k4, "--range", "HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("has no definition agents/project-secretary.md", out)
        self.assertIn("--agents-dir", out)

    def test_bad_range_is_usage_error(self):
        self.repo.commit("a\n\nInstanz: Rule_Keeper_1")
        self.assertEqual(run_main(check, ["--dir", self.repo.path, "--range", "nonexistent..HEAD"])[0], 2)


class MessageFile(unittest.TestCase):
    def run_with(self, text):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "MSG")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            return run_main(check, ["--dir", d, "--message-file", path])[0]

    def test_file(self):
        self.assertEqual(self.run_with("s\n\nInstanz: Tool_Master_3\n"), 0)
        self.assertEqual(self.run_with("s\n"), 1)


if __name__ == "__main__":
    unittest.main()
