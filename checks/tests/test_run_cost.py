import os
import unittest

from helpers import Repo, load, run_main

check = load("run-cost.py")
RUN = "Integrity_Keeper_Lauf_20261124-221350"


class Parse(unittest.TestCase):
    def test_cost_lines(self):
        self.assertTrue(check.has_cost_line("# run\n\ntokens: 12345 (measured, weighted)\n"))
        self.assertTrue(check.has_cost_line("2026-11-24 22:20 · Tokens 1.200 · source: explain-usage"))
        self.assertTrue(check.has_cost_line("tokens: not measured - no source in this environment"))
        self.assertTrue(check.has_cost_line("Not measured."))

    def test_not_cost_lines(self):
        self.assertFalse(check.has_cost_line(""))
        self.assertFalse(check.has_cost_line("# tokens 123\n"))  # heading only
        self.assertFalse(check.has_cost_line("tokens will be added later\n"))
        self.assertFalse(check.has_cost_line("run finished, 123 files\n"))

    def test_instances_of(self):
        self.assertEqual(check.instances_of("s\n\nInstanz: " + RUN), [("integrity-keeper", RUN)])
        self.assertEqual(check.instances_of("s\n\nInstanz: Claude"), [])


class AgentName(unittest.TestCase):
    """V1 (post/integrity_keeper/017): the agent comes from the known names, not from lowercasing the role part."""

    def test_camel_case_role_gets_hyphen(self):
        for kennung in ("ProjectAgentA_Lauf_20261125-150217", "ProjectAgentA_3"):
            self.assertEqual(check.instances_of("s\n\nInstanz: " + kennung), [("project-agent-a", kennung)])

    def test_known_name_decides(self):
        self.assertEqual(check.instances_of("s\n\nInstanz: ProjectMate_Py_1", {"projectmate-py"}), [("projectmate-py", "ProjectMate_Py_1")])
        self.assertEqual(check.instances_of("s\n\nInstanz: ProjectMate_Py_1"), [("project-mate-py", "ProjectMate_Py_1")])
        self.assertEqual(check.instances_of("s\n\nInstanz: IDD_Paket_2"), [("idd-paket", "IDD_Paket_2")])

    def test_segment_with_leading_digit(self):
        """post/integrity_keeper/021 (E-004): ProjectMate_1C_Lauf_... is a valid Kennung of the agent projectmate-1c."""
        run = "ProjectMate_1C_Lauf_20261125-164140"
        self.assertEqual(check.instances_of("s\n\nInstanz: " + run, {"projectmate-1c"}), [("projectmate-1c", run)])
        self.assertEqual(check.instances_of("s\n\nInstanz: ProjectMate_1C_1"), [("project-mate-1c", "ProjectMate_1C_1")])
        self.assertEqual(check.instances_of("s\n\nInstanz: Rule_1_2"), [])

    def test_known_names_from_name_table_and_run_folders(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.write("agents/README.md", "| Name | Group |\n|---|---|\n| projectmate-py | 2 |\n| project-agent-a | 2 |\n")
        repo.write("ops/runs/project-secretary/x.md", "tokens: 1\n")
        known = check._kennung.known_names(os.path.join(repo.path, "agents"), [os.path.join(repo.path, "ops", "runs")])
        self.assertEqual(known, {"projectmate-py", "project-agent-a", "project-secretary"})


class Git(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.cleanup)

    def run_check(self, *extra):
        return run_main(check, ["--dir", self.repo.path, "--range", "HEAD"] + list(extra))

    def test_not_in_force_before_go(self):
        self.repo.commit("a\n\nInstanz: " + RUN, {"AGENTS.draft.md": "draft"})
        code, out = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("not in force", out)
        self.assertEqual(self.run_check("--force")[0], 1)

    def test_passed_with_cost_file(self):
        self.repo.commit("a\n\nInstanz: " + RUN, {"AGENTS.md": "x",
                                                   "ops/runs/integrity-keeper/%s.md" % RUN: "tokens: 4711 (measured)\n"})
        code, out = self.run_check()
        self.assertEqual(code, 0, out)
        self.assertIn("1 instance(s)", out)

    def test_blocked_without_file(self):
        self.repo.commit("a\n\nInstanz: " + RUN, {"AGENTS.md": "x"})
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("ops/runs/integrity-keeper/%s.md" % RUN, out)

    def test_blocked_with_empty_file_and_foreign_file(self):
        self.repo.commit("a\n\nInstanz: " + RUN, {"AGENTS.md": "x",
                                                   "ops/runs/integrity-keeper/%s.md" % RUN: "# only a heading\n",
                                                   "ops/runs/rule-keeper/Rule_Keeper_1.md": "tokens: 1\n"})
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("no cost line", out)

    def test_each_instance_needs_its_own_file(self):
        self.repo.commit("a\n\nInstanz: Rule_Keeper_1", {"AGENTS.md": "x", "ops/runs/rule-keeper/Rule_Keeper_1.md": "tokens: 1\n"})
        self.repo.commit("b\n\nInstanz: Rule_Keeper_2", {"b.txt": "x"})
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("Rule_Keeper_2", out)
        self.assertNotIn("Rule_Keeper_1:", out)

    def test_project_agent_a_cost_file_found(self):
        run = "ProjectAgentA_Lauf_20261125-150217"
        self.repo.commit("a\n\nInstanz: " + run, {"AGENTS.md": "x", "ops/runs/project-agent-a/%s.md" % run: "tokens: 4711 (measured)\n"})
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_project_agent_a_missing_file_names_right_folder(self):
        run = "ProjectAgentA_Lauf_20261125-150217"
        self.repo.commit("a\n\nInstanz: " + run, {"AGENTS.md": "x"})
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("ops/runs/project-agent-a/%s.md" % run, out)
        self.assertNotIn("projectagenta", out)

    def test_projectmate_1c_cost_file_found(self):
        run = "ProjectMate_1C_Lauf_20261125-164140"
        self.repo.commit("a\n\nInstanz: " + run, {"agents/projectmate-1c.md": "x", "ops/runs/projectmate-1c/%s.md" % run: "tokens: 4711 (measured)\n"})
        code, out = self.run_check("--force")
        self.assertEqual(code, 0, out)
        self.assertIn("1 instance(s)", out)

    def test_agents_dir_of_another_repo_names_the_agent(self):
        other = Repo()
        self.addCleanup(other.cleanup)
        other.write("agents/projectmate-py.md", "x")
        self.repo.commit("a\n\nInstanz: ProjectMate_Py_1", {"f.txt": "x"})
        code, out = self.run_check("--force")
        self.assertEqual(code, 1)
        self.assertIn("ops/runs/project-mate-py/ProjectMate_Py_1.md", out)
        code, out = self.run_check("--force", "--agents-dir", os.path.join(other.path, "agents"))
        self.assertEqual(code, 1)
        self.assertIn("ops/runs/projectmate-py/ProjectMate_Py_1.md", out)

    def test_exempt_author(self):
        self.repo.commit("a\n\nInstanz: Rule_Keeper_1", {"AGENTS.md": "x"}, author="Operator")
        self.assertEqual(self.run_check("--exempt-author", "Operator")[0], 0)


if __name__ == "__main__":
    unittest.main()


class CostFileInTheHomeRepo(unittest.TestCase):
    """Run 026 wave 1 (036 item 1): the cost file of an instance lies in the repo that holds its agent file."""

    def test_install_commit_of_a_k4_agent_in_a_copy(self):
        import tempfile
        import subprocess
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        k4 = Repo.__new__(Repo)
        ny = Repo.__new__(Repo)
        for r, name in ((k4, "private-source-repo"), (ny, "project_repo")):
            r._tmp = None
            r.path = os.path.join(tmp.name, name)
            os.makedirs(r.path)
            for cmd in (["init", "-q", "-b", "main"], ["config", "user.name", "T"], ["config", "user.email", "t@example.invalid"]):
                subprocess.run(["git", "-C", r.path] + cmd, check=True, capture_output=True)
        k4.commit("agents", {"agents/tool-master.md": "---\nname: tool-master\nwrites: []\n---\n"})
        run = "Tool_Master_Lauf_20261126-124258"
        ny.write("AGENTS.md", "x")
        ny.commit("install\n\nInstanz: " + run, {"checks/run-all": "x"})
        code, out = run_main(check, ["--dir", ny.path, "--range", "HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("no cost file ops/runs/tool-master/%s.md (also looked in %s)" % (run, k4.path), out)
        k4.commit("cost", {"ops/runs/tool-master/%s.md" % run: "tokens: 1 (measured)\n"})
        code, out = run_main(check, ["--dir", ny.path, "--range", "HEAD"])
        self.assertEqual(code, 0, out)
