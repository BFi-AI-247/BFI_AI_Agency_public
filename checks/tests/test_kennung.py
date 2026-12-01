import os
import unittest

from helpers import CHECKS, Repo, load

kennung = load("_kennung.py")


class AgentName(unittest.TestCase):
    def test_derived_without_known_names(self):
        self.assertEqual(kennung.agent_name("Integrity_Keeper"), "integrity-keeper")
        self.assertEqual(kennung.agent_name("ProjectAgentA"), "project-agent-a")
        self.assertEqual(kennung.agent_name("IDD_Paket"), "idd-paket")
        self.assertEqual(kennung.agent_name("Secretary"), "secretary")
        self.assertEqual(kennung.agent_name("project_secretary"), "project-secretary")

    def test_known_name_wins(self):
        self.assertEqual(kennung.agent_name("ProjectMate_Py", {"projectmate-py"}), "projectmate-py")
        self.assertEqual(kennung.agent_name("Tool_Master", {"tool-master", "toolmaster-x"}), "tool-master")
        self.assertEqual(kennung.agent_name("Mistral_2", {"mistral-2"}), "mistral-2")

    def test_not_matching_known_name_is_derived(self):
        self.assertEqual(kennung.agent_name("ProjectAgentA", {"rule-keeper"}), "project-agent-a")


class Pattern(unittest.TestCase):
    """Segments that start with a digit (post/integrity_keeper/021: ProjectMate_1C)."""

    def test_digit_segments_accepted(self):
        for ok in ("ProjectMate_1C_Lauf_20261125-164140", "ProjectMate_1C_1", "ProjectMate_1C_12", "Role_2FA_3",
                   "Rule_Keeper_1", "Integrity_Keeper_Lauf_20261124-221350", "IDD_Paket_2", "Role1_2"):
            self.assertIsNotNone(kennung.KENNUNG.match(ok), ok)

    def test_role_part_is_the_part_before_the_number(self):
        m = kennung.KENNUNG.match("ProjectMate_1C_Lauf_20261125-164140")
        self.assertEqual((m.group("role"), m.group("ts")), ("ProjectMate_1C", "20261125-164140"))
        self.assertEqual(kennung.KENNUNG.match("ProjectMate_1C_7").group("role"), "ProjectMate_1C")
        self.assertEqual(kennung.KENNUNG.match("Rule_Keeper_1").group("role"), "Rule_Keeper")

    def test_digits_alone_are_no_segment(self):
        for bad in ("Rule_1_2", "ProjectMate_1_Lauf_20261125-164140", "1C_1", "_1C_1", "ProjectMate_1C", "ProjectMate_1C_",
                    "ProjectMate__1C_1", "Project-Mate_1"):
            self.assertIsNone(kennung.KENNUNG.match(bad), bad)

    def test_derived_name_keeps_digit_with_its_letter(self):
        self.assertEqual(kennung.agent_name("ProjectMate_1C"), "project-mate-1c")
        self.assertEqual(kennung.agent_name("ProjectMate_1C", {"projectmate-1c"}), "projectmate-1c")
        self.assertEqual(kennung.agent_name("Role_2FA"), "role-2fa")


class AgentsDirs(unittest.TestCase):
    def test_dirs_default_and_given(self):
        self.assertEqual(kennung.agent_dirs("/r"), ["/r/agents"])
        self.assertEqual(kennung.agent_dirs("/r", ["/x/agents", "/y"]), ["/x/agents", "/y"])

    def test_union_and_first_file_wins(self):
        a, b = Repo(), Repo()
        self.addCleanup(a.cleanup)
        self.addCleanup(b.cleanup)
        a.write("agents/rule-keeper.md", "A")
        a.write("agents/README.md", "| Name |\n|---|\n| projectmate-1c | 2 |\n")
        b.write("agents/projectmate-1c.md", "B")
        b.write("agents/rule-keeper.md", "B")
        b.write("agents/MODELS.md", "x")
        dirs = [os.path.join(a.path, "agents"), os.path.join(b.path, "agents")]
        self.assertEqual(kennung.agent_files(dirs), {"rule-keeper", "projectmate-1c"})
        self.assertEqual(kennung.known_in(dirs), {"rule-keeper", "projectmate-1c"})
        self.assertEqual(kennung.agent_file(dirs, "rule-keeper"), os.path.join(dirs[0], "rule-keeper.md"))
        self.assertEqual(kennung.agent_file(dirs, "projectmate-1c"), os.path.join(dirs[1], "projectmate-1c.md"))
        self.assertIsNone(kennung.agent_file(dirs, "ghost"))
        self.assertEqual(kennung.agent_files([os.path.join(a.path, "missing")]), set())


class KnownNames(unittest.TestCase):
    def test_files_table_and_folders(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.write("agents/rule-keeper.md", "x")
        repo.write("agents/MODELS.md", "x")
        repo.write("agents/README.md", "| Name | Group |\n|---|---|\n| project-agent-a | 2 |\n| not a row | x |\n")
        repo.write("ops/runs/runner/a.md", "x")
        repo.write("ops/runs/README.md", "x")
        agents = os.path.join(repo.path, "agents")
        self.assertEqual(kennung.known_names(agents), {"rule-keeper", "project-agent-a"})
        self.assertEqual(kennung.known_names(agents, [os.path.join(repo.path, "ops", "runs")]),
                         {"rule-keeper", "project-agent-a", "runner"})
        self.assertEqual(kennung.known_names(os.path.join(repo.path, "missing")), set())


if __name__ == "__main__":
    unittest.main()
