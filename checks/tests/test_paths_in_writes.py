import os
import tempfile
import unittest

from helpers import Repo, load, run_main

check = load("paths-in-writes.py")

AGENT = """---
name: integrity-keeper            # same as the file name
description: checks that the system fits together
model: sonnet
effort: high
writes:                          # paths this agent may change
  - checks/**
  - ops/state/integrity-keeper*.md
  - ops/runs/integrity-keeper/**
  - AGENTS.md
  - legacy-rules-repo:integritaet/**
  - 'archive_repo:post/*/*.md'
orders-from:
  - operator
---
Start text.
"""
KEEPER = AGENT.replace("integrity-keeper", "rule-keeper")


class Parse(unittest.TestCase):
    def test_writes_block_with_comments_and_quotes(self):
        self.assertEqual(check.writes_of(AGENT), [
            "checks/**", "ops/state/integrity-keeper*.md", "ops/runs/integrity-keeper/**", "AGENTS.md",
            "legacy-rules-repo:integritaet/**", "archive_repo:post/*/*.md"])

    def test_inline_list_and_missing(self):
        self.assertEqual(check.writes_of("---\nwrites: [a/**, 'b.md']\n---\n"), ["a/**", "b.md"])
        self.assertIsNone(check.writes_of("no front matter"))
        self.assertEqual(check.writes_of("---\nname: x\n---\n"), None)
        self.assertEqual(check.writes_of("---\nwrites:\norders-from:\n  - operator\n---\n"), [])

    def test_repo_entries(self):
        w = check.writes_of(AGENT)
        self.assertEqual(check.entries_for(w, ""), ["checks/**", "ops/state/integrity-keeper*.md",
                                                    "ops/runs/integrity-keeper/**", "AGENTS.md"])
        self.assertEqual(check.entries_for(w, "legacy-rules-repo"), ["integritaet/**"])
        self.assertEqual(check.entries_for(w, "other"), [])


class Glob(unittest.TestCase):
    def match(self, glob, path):
        return bool(check.glob_regex(glob).match(path))

    def test_double_star(self):
        self.assertTrue(self.match("checks/**", "checks/a.py"))
        self.assertTrue(self.match("checks/**", "checks/tests/a.py"))
        self.assertFalse(self.match("checks/**", "checksum/a.py"))
        self.assertFalse(self.match("checks/**", "other/checks/a.py"))
        self.assertTrue(self.match("**/README.md", "README.md"))
        self.assertTrue(self.match("**/README.md", "a/b/README.md"))

    def test_single_star_stays_in_folder(self):
        self.assertTrue(self.match("ops/state/rule-keeper*.md", "ops/state/rule-keeper.md"))
        self.assertTrue(self.match("ops/state/rule-keeper*.md", "ops/state/rule-keeper-decisions.md"))
        self.assertFalse(self.match("ops/state/rule-keeper*.md", "ops/state/rule-keeperx/a.md"))
        self.assertFalse(self.match("post/*/*.md", "post/a/b/c.md"))

    def test_literal_dot(self):
        self.assertTrue(self.match("AGENTS.md", "AGENTS.md"))
        self.assertFalse(self.match("AGENTS.md", "AGENTSxmd"))


class Git(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.cleanup)
        self.repo.commit("setup\n\nInstanz: Role_Master_1", {"agents/integrity-keeper.md": AGENT,
                                                                "agents/rule-keeper.md": KEEPER})

    def run_check(self, *extra):
        return run_main(check, ["--dir", self.repo.path, "--range", "HEAD~1..HEAD"] + list(extra))

    def test_inside_writes_passed(self):
        self.repo.commit("c\n\nInstanz: Integrity_Keeper_Lauf_20261124-221350",
                         {"checks/new.py": "x", "ops/state/integrity-keeper.md": "x", "ops/runs/integrity-keeper/a.md": "x"})
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_outside_writes_blocked_and_named(self):
        self.repo.commit("c\n\nInstanz: Integrity_Keeper_1", {"checks/new.py": "x", "AGENTS.draft.md": "x"})
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("AGENTS.draft.md is outside writes:", out)
        self.assertNotIn("checks/new.py", out)

    def test_camel_case_instance_finds_hyphenated_agent_file(self):
        self.repo.commit("c\n\nInstanz: ProjectAgentA_1", {"agents/project-agent-a.md": AGENT.replace("integrity-keeper", "project-agent-a")})
        self.repo.commit("d\n\nInstanz: ProjectAgentA_Lauf_20261125-150217", {"ops/runs/project-agent-a/a.md": "x"})
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_other_agents_files_blocked(self):
        self.repo.commit("c\n\nInstanz: Integrity_Keeper_1", {"ops/state/rule-keeper.md": "x"})
        self.assertEqual(self.run_check()[0], 1)

    def test_deletion_and_rename_count(self):
        self.repo.commit("c\n\nInstanz: Integrity_Keeper_1", {"checks/a.py": "x"})
        os.makedirs(os.path.join(self.repo.path, "docs"))
        self.repo.git("mv", "checks/a.py", "docs/a.py")
        self.repo.git("commit", "-q", "-m", "move\n\nInstanz: Integrity_Keeper_1")
        code, out = run_main(check, ["--dir", self.repo.path, "--range", "HEAD~1..HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("docs/a.py", out)

    def test_missing_agent_file_blocked_with_message(self):
        self.repo.commit("c\n\nInstanz: Ghost_Agent_1", {"x.md": "x"})
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("has no definition agents/ghost-agent.md", out)

    def test_segment_with_leading_digit_and_agents_dir_of_another_repo(self):
        """post/integrity_keeper/021 (E-004): ProjectMate_1C_Lauf_..., agent file in the agents/ of another repo."""
        other = Repo()
        self.addCleanup(other.cleanup)
        other.write("agents/projectmate-1c.md", AGENT.replace("integrity-keeper", "projectmate-1c"))
        folder = os.path.join(other.path, "agents")
        self.repo.commit("c\n\nInstanz: ProjectMate_1C_Lauf_20261125-164140",
                         {"ops/state/projectmate-1c.md": "x", "ops/runs/projectmate-1c/a.md": "x"})
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("agents/project-mate-1c.md", out)
        self.assertNotIn("not a valid Kennung", out)
        # the agent file lies in another clone: its entries without prefix mean that clone, so `DIR=NAME` says it holds the checked repo
        mine = folder + "=" + os.path.basename(self.repo.path)
        self.assertEqual(self.run_check("--agents-dir", mine)[0], 0)
        self.repo.commit("d\n\nInstanz: ProjectMate_1C_Lauf_20261125-164141", {"README.md": "x"})
        code, out = run_main(check, ["--dir", self.repo.path, "--range", "HEAD~1..HEAD", "--agents-dir", mine])
        self.assertEqual(code, 1)
        self.assertIn("README.md is outside writes: of projectmate-1c", out)

    def test_several_agents_dirs_first_file_counts(self):
        a, b = Repo(), Repo()
        self.addCleanup(a.cleanup)
        self.addCleanup(b.cleanup)
        a.write("agents/projectmate-1c.md", AGENT.replace("integrity-keeper", "projectmate-1c"))
        b.write("agents/role-master.md", AGENT.replace("integrity-keeper", "role-master"))
        self.repo.commit("c\n\nInstanz: Role_Master_Lauf_20261125-163223", {"checks/x.py": "x"})
        code, out = self.run_check("--agents-dir", os.path.join(a.path, "agents"))
        self.assertEqual(code, 1)
        self.assertIn("agents/role-master.md", out)
        code, out = self.run_check("--agents-dir", os.path.join(a.path, "agents"),
                                   "--agents-dir", os.path.join(b.path, "agents") + "=" + os.path.basename(self.repo.path))
        self.assertEqual(code, 0, out)

    def test_no_writes_list_blocked(self):
        self.repo.commit("c\n\nInstanz: Role_Master_1", {"agents/tool-master.md": "---\nname: tool-master\n---\n"})
        self.repo.commit("d\n\nInstanz: Tool_Master_1", {"skills/a.md": "x"})
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("no 'writes:' list", out)

    def test_no_instance_line_blocked(self):
        self.repo.commit("c without line", {"checks/a.py": "x"})
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("Instanz", out)

    def test_other_repo_entries(self):
        self.repo.commit("c\n\nInstanz: Integrity_Keeper_1", {"integritaet/berichte/a.md": "x", "checks/a.py": "x"})
        code, out = self.run_check("--repo", "legacy-rules-repo")
        self.assertEqual(code, 1)
        self.assertIn("checks/a.py", out)
        self.assertNotIn("integritaet/berichte/a.md is", out)

    def test_exempt_author(self):
        self.repo.commit("operator", {"README.md": "x"}, author="Operator")
        self.assertEqual(self.run_check()[0], 1)
        self.assertEqual(self.run_check("--exempt-author", "Operator")[0], 0)


class Staged(unittest.TestCase):
    def test_staged_with_message_file(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.commit("setup\n\nInstanz: Role_Master_1", {"agents/integrity-keeper.md": AGENT})
        repo.write("checks/x.py", "x")
        repo.write("README.md", "x")
        repo.git("add", "-A")
        with tempfile.TemporaryDirectory() as d:
            msg = os.path.join(d, "MSG")
            with open(msg, "w", encoding="utf-8") as f:
                f.write("s\n\nInstanz: Integrity_Keeper_1\n")
            code, out = run_main(check, ["--dir", repo.path, "--staged", "--message-file", msg])
        self.assertEqual(code, 1)
        self.assertIn("README.md", out)
        self.assertNotIn("checks/x.py is", out)

    def test_staged_needs_message(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        self.assertEqual(run_main(check, ["--dir", repo.path, "--staged"])[0], 2)


if __name__ == "__main__":
    unittest.main()


class HomeRepo(unittest.TestCase):
    """Run 026 wave 1 (ops/mail/integrity-keeper/036 items 1 and 2): an entry without prefix means the repo that holds the agent file."""

    def clone(self, parent, name, url=None):
        folder = os.path.join(parent, name)
        os.makedirs(folder)
        r = Repo.__new__(Repo)
        r._tmp = None
        r.path = folder
        subprocess_run(["git", "-C", folder, "init", "-q", "-b", "main"])
        subprocess_run(["git", "-C", folder, "config", "user.name", "Test"])
        subprocess_run(["git", "-C", folder, "config", "user.email", "t@example.invalid"])
        if url:
            subprocess_run(["git", "-C", folder, "remote", "add", "origin", url])
        return r

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.k4 = self.clone(self.tmp.name, "private-source-repo", "https://github.com/x/private-source-repo.git")
        self.ny = self.clone(self.tmp.name, "project_repo", "https://github.com/x/Project_Repo.git")
        self.ny.commit("agents", {"agents/project-secretary.md": "---\nname: project-secretary\nwrites:\n  - ops/state/project-secretary.md\n"
                                  "  - private-source-repo:ops/mail/secretary/**\n---\n"})
        self.k4.commit("agents", {"agents/tool-master.md": "---\nname: tool-master\nwrites:\n  - skills/**\n  - Project_Repo:checks/**\n---\n"})

    def test_project_agent_in_its_own_repo_with_repo_option(self):
        """The copy: `--repo Project_Repo` and entries without prefix of an agent whose file lies in Project_Repo."""
        self.ny.commit("c\n\nInstanz: project_secretary_1", {"ops/state/project-secretary.md": "x"})
        code, out = run_main(check, ["--dir", self.ny.path, "--range", "HEAD~1..HEAD", "--repo", "Project_Repo",
                                     "--agents-dir", os.path.join(self.ny.path, "agents")])
        self.assertEqual(code, 0, out)
        self.ny.commit("d\n\nInstanz: project_secretary_1", {"README.md": "x"})
        code, out = run_main(check, ["--dir", self.ny.path, "--range", "HEAD~1..HEAD", "--repo", "Project_Repo"])
        self.assertEqual(code, 1)
        self.assertIn("README.md is outside writes: of project-secretary", out)

    def test_repo_name_from_origin_without_option(self):
        self.ny.commit("c\n\nInstanz: project_secretary_1", {"ops/state/project-secretary.md": "x"})
        self.assertEqual(run_main(check, ["--dir", self.ny.path, "--range", "HEAD~1..HEAD"])[0], 0)

    def test_k4_agent_in_ny_repo_uses_prefixed_entries(self):
        """Tool_Master installs into Project_Repo: its entries `Project_Repo:...` apply, its entries without prefix (K4 paths) do not."""
        self.ny.commit("c\n\nInstanz: Tool_Master_Lauf_20261126-124258", {"checks/run-all": "x"})
        code, out = run_main(check, ["--dir", self.ny.path, "--range", "HEAD~1..HEAD"])  # K4 clone found next to it
        self.assertEqual(code, 0, out)
        self.ny.commit("d\n\nInstanz: Tool_Master_Lauf_20261126-124259", {"skills/x.md": "x"})
        code, out = run_main(check, ["--dir", self.ny.path, "--range", "HEAD~1..HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("skills/x.md is outside writes: of tool-master", out)

    def test_project_sender_in_k4_reads_its_file_in_the_ny_clone(self):
        """K4 e3e1c16: project_secretary_1 writes a message to secretary in K4; its definition is Project_Repo agents/project-secretary.md."""
        self.k4.commit("m\n\nInstanz: project_secretary_1", {"ops/mail/secretary/152_x.md": "x"})
        code, out = run_main(check, ["--dir", self.k4.path, "--range", "HEAD~1..HEAD"])
        self.assertEqual(code, 0, out)
        self.k4.commit("n\n\nInstanz: project_secretary_1", {"ops/state/project-secretary.md": "x"})
        code, out = run_main(check, ["--dir", self.k4.path, "--range", "HEAD~1..HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("ops/state/project-secretary.md is outside writes: of project-secretary", out)

    def test_no_clone_beside_names_the_way(self):
        lone = Repo()
        self.addCleanup(lone.cleanup)
        lone.commit("c\n\nInstanz: project_secretary_1", {"x.md": "x"})
        code, out = run_main(check, ["--dir", lone.path, "--range", "HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("has no definition agents/project-secretary.md", out)
        self.assertIn("--agents-dir", out)


def subprocess_run(args):
    import subprocess
    r = subprocess.run(args, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
