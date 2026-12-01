import os
import subprocess
import sys
import tempfile
import unittest

from helpers import CHECKS, Repo, load, run_main

check = load("planned/model-allowed.py")
SCRIPT = os.path.join(CHECKS, "planned", "model-allowed.py")

MODELS = """---
version: "0.1"
free:                            # rule 14
  models: [sonnet, opus]
  efforts: [low, medium, high]
---

# Models that may be chosen freely
"""


def agent(model="sonnet", effort="high", mcomment="", ecomment="", extra=""):
    m = "model: %s" % model + ("   # %s" % mcomment if mcomment else "")
    e = "effort: %s" % effort + ("   # %s" % ecomment if ecomment else "")
    return "---\nname: x\ndescription: d\n%s\n%s\n%swrites:\n  - a/**\n---\n\n# x\n" % (m, e, extra)


def make(files):
    repo = Repo()
    base = {"agents/MODELS.md": MODELS, "agents/README.md": "# agents\n"}
    base.update(files)
    repo.commit("base", base)
    return repo


def audit(repo, *extra):
    return run_main(check, ["--dir", repo.path, "--all"] + list(extra))


class Model(unittest.TestCase):
    def test_free_models_pass(self):
        repo = make({"agents/a.md": agent("sonnet", "high"), "agents/b.md": agent("opus", "low"),
                     "agents/c.md": agent("claude-sonnet-5-5", "medium"), "agents/d.md": agent("Claude Opus 5.5", "high")})
        self.addCleanup(repo.cleanup)
        code, out = audit(repo)
        self.assertEqual((code, "4 agent file(s)" in out), (0, True), out)

    def test_unknown_is_a_value_of_rule_14(self):
        repo = make({"agents/a.md": agent("unknown", "unknown"), "agents/b.md": agent("opus", "unknown")})
        self.addCleanup(repo.cleanup)
        self.assertEqual(audit(repo)[0], 0)

    def test_model_outside_the_list_blocks(self):
        repo = make({"agents/a.md": agent("mistral-large-4-0", "high")})
        self.addCleanup(repo.cleanup)
        code, out = audit(repo)
        self.assertEqual(code, 1)
        self.assertIn("agents/a.md", out)
        self.assertIn("mistral-large-4-0", out)
        self.assertIn("approval", out)

    def test_haiku_is_not_sonnet_or_opus(self):
        repo = make({"agents/a.md": agent("haiku", "high"), "agents/b.md": agent("opusx", "high")})
        self.addCleanup(repo.cleanup)
        code, out = audit(repo)
        self.assertEqual(code, 1)
        self.assertIn("agents/a.md", out)
        self.assertIn("agents/b.md", out)

    def test_approval_in_the_comment_of_the_model_line_passes(self):
        text = agent("mistral-large-4-0", "high",
                     mcomment="approved for this agent by the operator, 26.11.2026 16:51 (chat Secretary_1): „Ja. Freigeben.“")
        repo = make({"agents/a.md": text, "agents/b.md": agent("fable", "unknown", mcomment="the operator's own choice 24.11.2026 10:21 (outside the free choice of rule 14)")})
        self.addCleanup(repo.cleanup)
        self.assertEqual(audit(repo)[0], 0)

    def test_approval_needs_operator_word_and_date(self):
        for comment in ["approved, 26.11.2026", "by the operator", "approved by the operator", "the operator 26.11.2026",
                        "last run used it", ""]:
            repo = make({"agents/a.md": agent("fable", "high", mcomment=comment)})
            self.addCleanup(repo.cleanup)
            self.assertEqual(audit(repo)[0], 1, comment)
        for comment in ["Betreiber, Freigabe 26.11.", "approval of the operator on 2026-11-26"]:
            repo = make({"agents/a.md": agent("fable", "high", mcomment=comment)})
            self.addCleanup(repo.cleanup)
            self.assertEqual(audit(repo)[0], 0, comment)

    def test_comment_line_after_model_is_not_read(self):
        """A `# REPLACED ... operator ... approved 26.11.2026` history line below the model line is no approval."""
        text = agent("fable", "high", extra="  # REPLACED 2026-11-26: operator approved\n")
        text = text.replace("effort: high", "  # REPLACED 2026-11-26 by the operator, approved\neffort: high")
        repo = make({"agents/a.md": text})
        self.addCleanup(repo.cleanup)
        self.assertEqual(audit(repo)[0], 1)

    def test_hash_inside_a_value_without_space_is_no_comment(self):
        self.assertEqual(check.split_comment("opus#2  # note"), ("opus#2", "note"))
        self.assertEqual(check.split_comment("# only a comment"), ("", "only a comment"))


class Effort(unittest.TestCase):
    def test_effort_above_high_blocks(self):
        repo = make({"agents/a.md": agent("opus", "xhigh"), "agents/b.md": agent("sonnet", "max")})
        self.addCleanup(repo.cleanup)
        code, out = audit(repo)
        self.assertEqual(code, 1)
        self.assertIn("effort `xhigh`", out)
        self.assertIn("effort `max`", out)

    def test_effort_approval_in_either_comment(self):
        ok = "approved by the operator 26.11.2026"
        repo = make({"agents/a.md": agent("opus", "xhigh", ecomment=ok), "agents/b.md": agent("opus", "max", mcomment=ok)})
        self.addCleanup(repo.cleanup)
        self.assertEqual(audit(repo)[0], 0)

    def test_missing_lines_block(self):
        text = "---\nname: x\nmodel: opus\nwrites: []\n---\n"
        repo = make({"agents/a.md": text, "agents/b.md": text.replace("model: opus", "effort: high")})
        self.addCleanup(repo.cleanup)
        code, out = audit(repo)
        self.assertEqual(code, 1)
        self.assertIn("no `effort:` line", out)
        self.assertIn("no `model:` line", out)

    def test_no_front_matter_blocks(self):
        repo = make({"agents/a.md": "# no head\n"})
        self.addCleanup(repo.cleanup)
        self.assertIn("no front matter", audit(repo)[1])


APPROVED = MODELS.replace("---\n\n#", """approved:                        # rule 14
  - agent: secretary
    model: mistral-large-4-0     # operator 26.11.2026 16:51 „1. Ja. Freigeben.“
  - agent: idd-paket
    model: fable
    effort: xhigh
---

#""", 1)


class Approved(unittest.TestCase):
    def test_list_is_parsed(self):
        self.assertEqual(check.approved_list(APPROVED), [("secretary", "mistral-large-4-0", ""), ("idd-paket", "fable", "xhigh")])
        self.assertEqual(check.approved_list(MODELS), [])

    def test_listed_agent_and_model_pass_without_a_comment(self):
        repo = make({"agents/secretary.md": agent("mistral-large-4-0", "high"), "agents/idd-paket.md": agent("fable", "xhigh")})
        self.addCleanup(repo.cleanup)
        repo.write("agents/MODELS.md", APPROVED)
        code, out = audit(repo)
        self.assertEqual((code, "2 agent file(s)" in out), (0, True), out)

    def test_an_approval_is_for_one_agent_and_one_model(self):
        repo = make({"agents/other.md": agent("mistral-large-4-0", "high"), "agents/secretary.md": agent("fable", "high")})
        self.addCleanup(repo.cleanup)
        repo.write("agents/MODELS.md", APPROVED)
        code, out = audit(repo)
        self.assertEqual(code, 1)
        self.assertIn("agents/other.md", out)
        self.assertIn("agents/secretary.md", out)

    def test_effort_without_an_entry_effort_still_blocks(self):
        repo = make({"agents/secretary.md": agent("mistral-large-4-0", "xhigh")})
        self.addCleanup(repo.cleanup)
        repo.write("agents/MODELS.md", APPROVED)
        code, out = audit(repo)
        self.assertEqual(code, 1)
        self.assertIn("effort `xhigh`", out)
        self.assertNotIn("model `mistral", out)

    def test_the_real_list_of_k4_is_readable(self):
        path = os.path.join(os.path.dirname(CHECKS), "agents", "MODELS.md")
        if not os.path.isfile(path):
            self.skipTest("no agents/MODELS.md in this checkout")
        with open(path, encoding="utf-8") as f:
            self.assertIsInstance(check.approved_list(f.read()), list)


class FreeList(unittest.TestCase):
    def test_list_is_read_from_models_md(self):
        repo = make({"agents/a.md": agent("haiku", "xhigh")})
        self.addCleanup(repo.cleanup)
        repo.write("agents/MODELS.md", MODELS.replace("[sonnet, opus]", "[sonnet, opus, haiku]").replace("[low, medium, high]", "[low, medium, high, xhigh]"))
        self.assertEqual(audit(repo)[0], 0)

    def test_missing_or_unreadable_list_is_exit_2(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.commit("a", {"agents/a.md": agent()})
        self.assertEqual(audit(repo)[0], 2)
        repo.commit("b", {"agents/MODELS.md": "# no front matter\n"})
        code, out = audit(repo)
        self.assertEqual(code, 2)
        self.assertIn("cannot read", out)

    def test_the_real_list_of_k4_is_readable(self):
        path = os.path.join(os.path.dirname(CHECKS), "agents", "MODELS.md")
        if not os.path.isfile(path):
            self.skipTest("no agents/MODELS.md in this checkout")
        with open(path, encoding="utf-8") as f:
            models, efforts = check.free_list(f.read())
        self.assertIn("sonnet", models)
        self.assertIn("high", efforts)


class Scope(unittest.TestCase):
    def test_only_changed_agent_files_are_judged_by_default(self):
        """E-011: an old defect of somebody else's file does not block the next commit of another agent."""
        repo = make({"agents/old.md": agent("fable", "high"), "agents/new.md": agent("opus", "high")})
        self.addCleanup(repo.cleanup)
        repo.commit("edit new", {"agents/new.md": agent("sonnet", "high")})
        code, out = run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])
        self.assertEqual(code, 0)
        self.assertIn("1 agent file(s) checked", out)
        self.assertIn("1 unchanged file(s) not judged", out)
        self.assertEqual(audit(repo)[0], 1)

    def test_a_changed_agent_file_with_a_defect_blocks(self):
        repo = make({"agents/a.md": agent("opus", "high")})
        self.addCleanup(repo.cleanup)
        repo.commit("edit", {"agents/a.md": agent("fable", "high")})
        self.assertEqual(run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])[0], 1)

    def test_changing_the_list_judges_every_agent_file(self):
        repo = make({"agents/a.md": agent("haiku", "high"), "agents/b.md": agent("opus", "high")})
        self.addCleanup(repo.cleanup)
        repo.commit("list", {"agents/MODELS.md": MODELS.replace("[sonnet, opus]", "[sonnet, opus, haiku]")})
        self.assertEqual(run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])[0], 0)
        repo.commit("list back", {"agents/MODELS.md": MODELS})
        code, out = run_main(check, ["--dir", repo.path, "--range", "HEAD~1..HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("agents/a.md", out)

    def test_default_without_upstream_is_the_last_commit(self):
        repo = make({"agents/a.md": agent("fable", "high")})
        self.addCleanup(repo.cleanup)
        repo.commit("other file", {"x.md": "x\n"})
        self.assertEqual(run_main(check, ["--dir", repo.path])[0], 0)

    def test_staged_agent_file(self):
        repo = make({"agents/a.md": agent("opus", "high")})
        self.addCleanup(repo.cleanup)
        repo.write("agents/a.md", agent("fable", "high"))
        repo.git("add", "agents/a.md")
        self.assertEqual(run_main(check, ["--dir", repo.path, "--staged"])[0], 1)

    def test_other_repos_agent_folder_is_judged_only_with_all(self):
        other = make({"agents/a.md": agent("fable", "high")})
        self.addCleanup(other.cleanup)
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.commit("x", {"agents/MODELS.md": MODELS, "y.md": "y\n"})
        args = ["--dir", repo.path, "--agents-dir", os.path.join(repo.path, "agents"), "--agents-dir", os.path.join(other.path, "agents")]
        self.assertEqual(run_main(check, args)[0], 0)
        code, out = run_main(check, args + ["--all"])
        self.assertEqual(code, 1)
        self.assertIn(os.path.join(other.path, "agents", "a.md"), out)

    def test_agents_dir_with_repo_name_suffix(self):
        repo = make({"agents/a.md": agent("opus", "high")})
        self.addCleanup(repo.cleanup)
        self.assertEqual(run_main(check, ["--dir", repo.path, "--all", "--agents-dir", os.path.join(repo.path, "agents") + "=private-source-repo"])[0], 0)


class RunAllOptions(unittest.TestCase):
    def test_accepts_the_options_of_run_all(self):
        repo = make({"agents/a.md": agent()})
        self.addCleanup(repo.cleanup)
        r = subprocess.run([sys.executable, SCRIPT, "--dir", repo.path, "--force", "--exempt-author", "X", "--repo", "",
                            "--range", "HEAD", "--agents-dir", os.path.join(repo.path, "agents"), "--all", "--message-file", "/nonexistent"],
                           capture_output=True, text=True)
        self.assertNotIn("unrecognized arguments", r.stderr)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
