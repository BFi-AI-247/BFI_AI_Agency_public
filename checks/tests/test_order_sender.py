import os
import subprocess
import sys
import unittest

from helpers import CHECKS, Repo, load, run_main

check = load("planned/order-sender.py")
SCRIPT = os.path.join(CHECKS, "planned", "order-sender.py")


def agent(name, orders_from=("operator", "secretary"), inline=False, field=True):
    if not field:
        body = ""
    elif inline:
        body = "orders-from: [%s]   # who may give an order\n" % ", ".join(orders_from)
    else:
        body = "orders-from:                     # who may give this agent an order (rule 3)\n" + "".join(
            "  - %s                  # why, with the operator's words\n" % o for o in orders_from)
    return "---\nname: %s\ndescription: d\nmodel: opus\neffort: high\nwrites:\n  - a/**\n%s---\n\n# %s\n" % (name, body, name)


def message(n, von, art="Auftrag", when="2026-11-26 10:00:00 CET (gemessen)", inbox="tool-master"):
    return ("Nummer: %03d\nPostfach: %s\nVon: %s\nAn: %s\nArt: %s\nThema: t\nDatum/Uhrzeit: %s\nRUN-ID: –\nAntwort auf: –\n"
            "Regelstand: 4.1 · Logstand: K-014 · Erfahrungsstand: E-013\n\n```text\nBLOCK A\n```\n" % (n, inbox, von, inbox, art, when))


def put(repo, n, von, inbox="tool-master", **kw):
    rel = "ops/mail/%s/%03d_von_x_t.md" % (inbox, n)
    repo.write(rel, message(n, von, inbox=inbox, **kw))
    return rel


def make(**agents):
    repo = Repo()
    files = {"agents/README.md": "# agents\n"}
    for name, text in agents.items():
        files["agents/%s.md" % name.replace("_", "-")] = text
    repo.commit("base", files)
    return repo


def audit(repo, *extra):
    return run_main(check, ["--dir", repo.path, "--all"] + list(extra))


def commit_all(repo, msg="m"):
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", msg)


class Sender(unittest.TestCase):
    def setUp(self):
        self.repo = make(tool_master=agent("tool-master"), role_master=agent("role-master", ("operator",)),
                         secretary=agent("secretary", ("operator",)), project_agent_a=agent("project-agent-a", ("operator", "secretary", "project-secretary")))
        self.addCleanup(self.repo.cleanup)

    def test_listed_sender_passes(self):
        put(self.repo, 1, "Secretary_2")
        put(self.repo, 2, "Secretary_1", inbox="tool-master")
        commit_all(self.repo)
        code, out = audit(self.repo)
        self.assertEqual((code, "2 order(s) checked" in out), (0, True), out)

    def test_run_kennung_and_camel_case_roles(self):
        put(self.repo, 1, "project_secretary_1", inbox="project-agent-a")
        put(self.repo, 2, "Secretary_Lauf_20261126-100000", inbox="tool-master")
        commit_all(self.repo)
        self.assertEqual(audit(self.repo)[0], 0)

    def test_unlisted_sender_blocks_with_a_reason(self):
        put(self.repo, 1, "Tool_Master_Lauf_20261126-151238", inbox="role-master")
        commit_all(self.repo)
        code, out = audit(self.repo)
        self.assertEqual(code, 1)
        self.assertIn("role-master/001_von_x_t.md", out)
        self.assertIn("sender 'tool-master'", out)
        self.assertIn("orders-from:", out)
        self.assertIn("rule 3", out)

    def test_operator_counts_when_listed(self):
        put(self.repo, 1, "Betreiber")
        put(self.repo, 2, "operator (chat)", inbox="role-master")
        put(self.repo, 3, "Operator", inbox="secretary")
        commit_all(self.repo)
        self.assertEqual(audit(self.repo)[0], 0)

    def test_operator_blocks_when_not_listed(self):
        repo = make(rule_keeper=agent("rule-keeper", ("secretary",)))
        self.addCleanup(repo.cleanup)
        put(repo, 1, "Betreiber", inbox="rule-keeper")
        commit_all(repo)
        code, out = audit(repo)
        self.assertEqual(code, 1)
        self.assertIn("sender 'operator'", out)

    def test_secretary_is_not_listed_everywhere(self):
        """Rule-keeper's definition does not name secretary (operator 24.11.2026 14:56: all agents except rule-keeper)."""
        repo = make(rule_keeper=agent("rule-keeper", ("operator",)))
        self.addCleanup(repo.cleanup)
        put(repo, 1, "Secretary_1", inbox="rule-keeper")
        commit_all(repo)
        self.assertEqual(audit(repo)[0], 1)

    def test_unreadable_sender_blocks(self):
        put(self.repo, 1, "somebody")
        put(self.repo, 2, "Rule_1_2", inbox="role-master")
        commit_all(self.repo)
        code, out = audit(self.repo)
        self.assertEqual(code, 1)
        self.assertEqual(out.count("is no Kennung"), 2)

    def test_sender_words_after_the_kennung_are_ignored(self):
        put(self.repo, 1, "Secretary_2 (Mistral, on the operator's word)")
        commit_all(self.repo)
        self.assertEqual(audit(self.repo)[0], 0)

    def test_lauf_alone_is_no_agent(self):
        put(self.repo, 1, "Lauf_20261126-100000")
        commit_all(self.repo)
        self.assertEqual(audit(self.repo)[0], 1)


class Kinds(unittest.TestCase):
    def setUp(self):
        self.repo = make(tool_master=agent("tool-master", ("operator",)))
        self.addCleanup(self.repo.cleanup)

    def test_other_kinds_are_no_orders(self):
        for i, art in enumerate(["Anfrage", "Befund", "Quittung", "Lieferung", "Information", "Berichtigung", "Werkzeug-Erfahrung"], 1):
            put(self.repo, i, "Integrity_Keeper_Lauf_20261126-100000", art=art)
        commit_all(self.repo)
        code, out = audit(self.repo)
        self.assertEqual((code, "0 order(s) checked" in out), (0, True), out)

    def test_auftrag_with_a_text_after_the_kind_counts(self):
        put(self.repo, 1, "Secretary_2", art="Auftrag (Run 028 – wave 1)")
        commit_all(self.repo)
        self.assertEqual(audit(self.repo)[0], 1)

    def test_a_kind_that_only_starts_like_auftrag_is_not_one(self):
        put(self.repo, 1, "Secretary_2", art="Auftragsbestätigung")
        commit_all(self.repo)
        self.assertEqual(audit(self.repo)[0], 0)


class AgentFile(unittest.TestCase):
    def test_inline_list_and_comments(self):
        repo = make(tool_master=agent("tool-master", ("operator", "secretary"), inline=True))
        self.addCleanup(repo.cleanup)
        put(repo, 1, "Secretary_1")
        commit_all(repo)
        self.assertEqual(audit(repo)[0], 0)

    def test_comment_lines_between_entries(self):
        text = ("---\nname: tool-master\norders-from:\n  - operator\n  # a comment line\n  - secretary   # note\n"
                "writes:\n  - secretary_not_here\n---\n")
        repo = make(tool_master=text)
        self.addCleanup(repo.cleanup)
        put(repo, 1, "Secretary_1")
        commit_all(repo)
        self.assertEqual(audit(repo)[0], 0)
        self.assertEqual(check.orders_from(text), ["operator", "secretary"])

    def test_entries_of_the_next_key_are_not_senders(self):
        text = "---\nname: tool-master\norders-from:\n  - operator\nwrites:\n  - secretary\n---\n"
        self.assertEqual(check.orders_from(text), ["operator"])

    def test_no_orders_from_blocks_orders_only(self):
        repo = make(tool_master=agent("tool-master", field=False))
        self.addCleanup(repo.cleanup)
        put(repo, 1, "Secretary_1", art="Quittung")
        commit_all(repo)
        self.assertEqual(audit(repo)[0], 0)
        put(repo, 2, "Secretary_1")
        commit_all(repo)
        code, out = audit(repo)
        self.assertEqual(code, 1)
        self.assertIn("no `orders-from:` list", out)

    def test_inbox_without_agent_file_blocks_orders_only(self):
        repo = make(tool_master=agent("tool-master"))
        self.addCleanup(repo.cleanup)
        put(repo, 1, "Secretary_1", inbox="nobody", art="Information")
        commit_all(repo)
        self.assertEqual(audit(repo)[0], 0)
        put(repo, 2, "Secretary_1", inbox="nobody")
        commit_all(repo)
        code, out = audit(repo)
        self.assertEqual(code, 1)
        self.assertIn("has no agents/nobody.md", out)

    def test_agent_of_another_folder(self):
        other = make(project_secretary=agent("project-secretary", ("operator",)), project_agent_a=agent("project-agent-a", ("operator", "project-secretary")))
        self.addCleanup(other.cleanup)
        repo = Repo()
        self.addCleanup(repo.cleanup)
        put(repo, 1, "project_secretary_1", inbox="project-agent-a")
        commit_all(repo)
        code, out = audit(repo)
        self.assertEqual(code, 1)  # no agent file known
        self.assertEqual(audit(repo, "--agents-dir", os.path.join(other.path, "agents"))[0], 0)


class Scope(unittest.TestCase):
    def setUp(self):
        self.repo = make(tool_master=agent("tool-master", ("operator",)))
        self.addCleanup(self.repo.cleanup)

    def test_archive_before_the_go_is_counted_not_checked(self):
        put(self.repo, 1, "Tool_Master_1", when="2026-11-25 19:55:59 CET (gemessen)")
        commit_all(self.repo)
        code, out = audit(self.repo)
        self.assertEqual((code, "1 archive message(s)" in out), (0, True), out)
        self.assertEqual(audit(self.repo, "--archive")[0], 1)

    def test_the_go_minute_is_new(self):
        put(self.repo, 1, "Tool_Master_1", when="2026-11-25 19:56:00 CET (gemessen)")
        commit_all(self.repo)
        self.assertEqual(audit(self.repo)[0], 1)

    def test_old_messages_do_not_block_a_later_commit(self):
        put(self.repo, 1, "Tool_Master_1")
        commit_all(self.repo, "old message")
        self.repo.commit("other", {"x.md": "x\n"})
        code, out = run_main(check, ["--dir", self.repo.path])
        self.assertEqual((code, "0 order(s) checked" in out), (0, True), out)
        self.assertEqual(audit(self.repo)[0], 1)

    def test_range_and_default_read_the_changed_messages(self):
        put(self.repo, 1, "Tool_Master_1")
        commit_all(self.repo, "bad order")
        self.assertEqual(run_main(check, ["--dir", self.repo.path])[0], 1)
        self.assertEqual(run_main(check, ["--dir", self.repo.path, "--range", "HEAD~1..HEAD"])[0], 1)
        self.repo.commit("other", {"x.md": "x\n"})
        self.assertEqual(run_main(check, ["--dir", self.repo.path, "--range", "HEAD~1..HEAD"])[0], 0)

    def test_staged(self):
        put(self.repo, 1, "Secretary_1")
        self.repo.git("add", "-A")
        self.assertEqual(run_main(check, ["--dir", self.repo.path, "--staged"])[0], 1)

    def test_readme_and_files_without_a_number_are_skipped(self):
        self.repo.write("ops/mail/tool-master/README.md", "Art: Auftrag\nVon: Secretary_1\n")
        self.repo.write("ops/mail/tool-master/notes.md", "Art: Auftrag\n")
        commit_all(self.repo)
        self.assertEqual(audit(self.repo)[0], 0)

    def test_legacy_markdown_is_archive(self):
        self.repo.write("ops/mail/tool-master/015_von_x_t.md", "# 015 · post/tool_master/\n\n- **Art:** Auftrag\n- **Von:** Secretary_1\n")
        commit_all(self.repo)
        self.assertEqual(audit(self.repo)[0], 0)

    def test_it_reads_the_header_like_message_header(self):
        self.assertEqual(check.MH.header_of("Von: A_1\nArt: Auftrag\n\nbody\n"), {"Von": "A_1", "Art": "Auftrag"})


class RunAllOptions(unittest.TestCase):
    def test_accepts_the_options_of_run_all(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.commit("first", {"a.md": "x\n"})
        r = subprocess.run([sys.executable, SCRIPT, "--dir", repo.path, "--force", "--exempt-author", "X", "--repo", "",
                            "--range", "HEAD", "--agents-dir", os.path.join(repo.path, "agents"), "--all", "--message-file", "/nonexistent"],
                           capture_output=True, text=True)
        self.assertNotIn("unrecognized arguments", r.stderr)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
