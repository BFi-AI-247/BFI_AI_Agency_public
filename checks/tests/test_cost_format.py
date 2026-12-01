import os
import subprocess
import sys
import unittest

from helpers import CHECKS, Repo, load, run_main

check = load("cost-format.py")
K4 = os.path.dirname(CHECKS)
COLS = "| " + " | ".join(check.COLUMNS) + " |\n|" + "---|" * 15 + "\n"
SUMCOLS = "| " + " | ".join(check.SUMMARY) + " |\n|" + "---|" * 9 + "\n"
AGENTS = "| Name | Group |\n|---|---|\n| token-meter | 0 |\n| rule-keeper | 0 |\n| project-agent-a | 2 |\n| runner | 0 |\n| projectmate-py | 2 |\n"
RUN = "AgencyRun-20261126-0625"
TM = "Token_Meter_Lauf_20261126-062722"
RAW = "46 | 92 | 281687 | 0 | 8718137 | 90654"


def run_row(raw=RAW, call="1241378", total="1241378", usd="2.4828", note="without final answer", model="claude-sonnet-5-5 (46)"):
    return "| – | 2026-11-26 06:39:05 CET | run-end | %s | %s | %s | %s | %s | – | %s |\n" % (model, raw, call, total, usd, note)


def run_file(inst=TM, agent="token-meter", row=None, tokens=None, head=None, title=None):
    return ((title or "# %s – cost" % inst) + "\n" + (head or "Agent: %s · kind: run · model: sonnet · effort: high · run: %s · format: 1" % (agent, RUN))
            + "\n\n" + COLS + (row or run_row()) + "\n"
            + (tokens or "Tokens: call ≈ 1241378 · agent total ≈ 1241378 (measured, weighted, without final answer; source agent file a.jsonl, 06:39:05) · decisions 0") + "\n")


def chat_row(n, call="100", total="100", raw="2 | 4 | 0 | 2500 | 20000 | 200", kind="answer", note="–", usd="0.0100", model="claude-opus-5-5 (2)"):
    return "| %s | 2026-11-26 06:30:00 CET | %s | %s | %s | %s | %s | %s | – | %s |\n" % (n, kind, model, raw, call, total, usd, note)


def chat_file(rows, tokens="Tokens: call ≈ 100 · agent total ≈ 100 (measured, weighted; source session file s.jsonl, 06:30:00)", inst="Rule_Keeper_1"):
    return ("# %s – cost\nAgent: rule-keeper · kind: chat · model: claude-opus-5-5 · effort: high · run: – · format: 1\n\n" % inst
            + COLS + "".join(rows) + "\n" + tokens + "\n")


class Base(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.cleanup)
        self.repo.write("AGENTS.md", "x\n")
        self.repo.write("agents/README.md", AGENTS)

    def check_text(self, rel, text, *extra):
        """File in a throw-away dir, not in Git: checked from line 1."""
        self.repo.write(rel, text)
        return run_main(check, ["--dir", self.repo.path, "--file", os.path.join(self.repo.path, rel)] + list(extra))

    def blocked(self, rel, text, rule, *extra):
        code, out = self.check_text(rel, text, *extra)
        self.assertEqual(code, 1, out)
        self.assertIn(" " + rule + " ", out)
        return out

    def passes(self, rel, text, *extra):
        code, out = self.check_text(rel, text, *extra)
        self.assertEqual(code, 0, out)


class Passing(Base):
    def test_run_file(self):
        self.passes("ops/runs/token-meter/%s.md" % TM, run_file())

    def test_chat_file_with_zero_row_and_upper_bound_and_gap(self):
        r1, r2, r3 = "2 | 4 | 0 | 2500 | 20000 | 200", "3 | 6 | 0 | 3500 | 30000 | 300", "4 | 8 | 0 | 4500 | 40000 | 400"
        rows = [chat_row("402", "7004", "7004", raw=r1), chat_row("403", "0", "7004", raw=r1, note="no new answer since #402", model="–", usd="0.0000"),
                chat_row("404", "≤ 3002", "≤ 10006", raw=r2, note="upper bound"), chat_row("405", "5 + gap", "≤ 10011 + gap", raw=r3)]
        self.passes("ops/runs/rule-keeper/Rule_Keeper_1.md", chat_file(rows, tokens="Tokens: call ≈ 5 + gap · agent total ≤ 10011 + gap (measured; s)"))

    def test_not_measured_row(self):
        row = "| – | 2026-11-26 06:39:05 CET | run-end | – | – | – | – | – | – | – | – | – | – | – | not measured – no agent file |\n"
        self.passes("ops/runs/token-meter/%s.md" % TM, run_file(row=row, tokens="Tokens: not measured – no agent file"))

    def test_project_agent_a_and_other_repo_agent(self):
        inst = "ProjectAgentA_Lauf_20261126-062722"
        self.passes("ops/runs/project-agent-a/%s.md" % inst, run_file(inst, "project-agent-a"))
        ny = Repo()
        self.addCleanup(ny.cleanup)
        ny.write("agents/projectmate-py.md", "---\nname: projectmate-py\n---\n")
        ny.write("AGENTS.md", "x\n")
        inst = "ProjectMate_Py_Lauf_20261126-062722"
        ny.write("ops/runs/projectmate-py/%s.md" % inst, run_file(inst, "projectmate-py"))
        code, out = run_main(check, ["--dir", ny.path, "--force", "--file", os.path.join(ny.path, "ops/runs/projectmate-py/%s.md" % inst),
                                     "--agents-dir", os.path.join(ny.path, "agents")])
        self.assertEqual(code, 0, out)

    def test_runner_file(self):
        inst = "Runner_Lauf_20261125-150106"
        text = (run_file(inst, "runner", tokens="Tokens: z").split("\nTokens:")[0] + "\n\n## Run " + RUN + "\n\n" + SUMCOLS
                + "| tool-master | Tool_Master_Lauf_20261125-150217 | 1 | opus / high | claude-sonnet-5-5 (1) | 1 | 2252 | 0.0045 | – |\n"
                + "| role-master | Role_Master_Lauf_20261125-150217 | 1 | sonnet / high | claude-sonnet-5-5 (2) | 2 | 4504 | 0.0090 | – |\n"
                + "| agents total | – | – | – | – | 3 | 6756 | 0.0135 | – |\n"
                + "| runner | %s | – | unknown / unknown | claude-opus-5-5 (46) | 46 | 1241378 | 2.4828 | without final answer |\n" % inst
                + "| run total | – | – | – | – | 49 | 1248134 | 2.4963 | – |\n\nTokens: run total ≈ 1248134 · agents ≈ 6756 · runner ≈ 1241378 (measured, weighted; 06:30:00)\n")
        self.passes("ops/runs/runner/%s.md" % inst, text)
        self.runner_text = text

    def test_not_in_force_before_the_go(self):
        os.remove(os.path.join(self.repo.path, "AGENTS.md"))
        code, out = self.check_text("ops/runs/token-meter/%s.md" % TM, "garbage\n")
        self.assertEqual(code, 0)
        self.assertIn("not in force", out)

    def test_options_of_run_all_are_accepted(self):
        code, out = run_main(check, ["--dir", self.repo.path, "--force", "--exempt-author", "X", "--repo", "", "--staged", "--message-file", "m", "--all"])
        self.assertEqual(code, 0, out)


class Blocked(Base):
    P = "ops/runs/token-meter/%s.md" % TM

    def test_c1_path_agent_and_kennung(self):
        self.blocked("ops/runs/token-meter/Foo.md", run_file("Foo"), "C1")
        self.blocked("ops/runs/nobody/Nobody_Lauf_20261126-062722.md", run_file("Nobody_Lauf_20261126-062722", "nobody"), "C1")
        self.blocked("ops/runs/rule-keeper/%s.md" % TM, run_file(), "C1")
        self.blocked("somewhere/%s.md" % TM, run_file(), "C1")

    def test_c2_head_rules(self):
        self.blocked(self.P, run_file(title="# wrong"), "C2")
        self.blocked(self.P, run_file(head="Agent: token-meter · kind: run · model: sonnet · effort: high · run: – · format: 1"), "C2")  # run –
        self.blocked(self.P, run_file(head="Agent: token-meter · kind: run · model: – · effort: high · run: %s · format: 1" % RUN), "C2")
        self.blocked(self.P, run_file(head="Agent: token-meter · kind: run · model: sonnet · effort: huge · run: %s · format: 1" % RUN), "C2")
        self.blocked(self.P, run_file(head="Agent: token-meter · kind: chat · model: sonnet · effort: high · run: – · format: 1"), "C2")  # kind vs ID
        self.blocked(self.P, run_file(head="Agent: rule-keeper · kind: run · model: sonnet · effort: high · run: %s · format: 1" % RUN), "C2")
        self.blocked("ops/runs/rule-keeper/Rule_Keeper_1.md", chat_file([chat_row("402")]).replace("run: –", "run: AgencyRun-20261126-0625"), "C2")

    def test_c3_state_line(self):
        self.repo.write("ops/state/token-meter.md", "## Active\n- %s · run · since 2026-11-26 06:27:22 CET (measured) · model opus · effort high · run %s\n" % (TM, RUN))
        self.blocked(self.P, run_file(), "C3")
        self.repo.write("ops/state/token-meter.md", "## Active\n- %s · run · since 2026-11-26 06:27:22 CET (measured) · model sonnet · effort high · run %s\n" % (TM, RUN))
        self.passes(self.P, run_file())

    def test_c4_tables(self):
        self.blocked(self.P, run_file().replace("| Note |", "| Remark |"), "C4")
        self.blocked(self.P, run_file().replace("| 281687 |", ""), "C4")
        self.blocked(self.P, run_file() + "\n" + COLS + run_row(), "C4")
        self.blocked("ops/runs/runner/Runner_Lauf_20261125-150106.md", run_file("Runner_Lauf_20261125-150106", "runner"), "C4")  # no summary
        self.blocked(self.P, run_file() + "\n## Run %s\n\n%s" % (RUN, SUMCOLS), "C4")  # summary in a non-runner file

    def test_c5_rows(self):
        self.blocked("ops/runs/rule-keeper/Rule_Keeper_1.md", chat_file([chat_row("402"), chat_row("404")]), "C5")
        self.blocked("ops/runs/rule-keeper/Rule_Keeper_1.md", chat_file([chat_row("402", kind="message")]), "C5")
        self.blocked("ops/runs/rule-keeper/Rule_Keeper_1.md", chat_file([chat_row("42")]), "C5")
        self.blocked(self.P, run_file(row=run_row() + run_row()), "C5")
        self.blocked(self.P, run_file(row=run_row().replace("| – | 2026-11-26", "| 001 | 2026-11-26")), "C5")
        self.blocked(self.P, run_file(row=run_row().replace("run-end", "message")), "C5")

    def test_c6_cells(self):
        self.blocked(self.P, run_file(row=run_row(call="1.241.378", total="1.241.378")), "C6")  # German separator
        self.blocked(self.P, run_file(row=run_row(raw="46 | 92 | 281,687 | 0 | 8718137 | 90654")), "C6")  # English separator
        self.blocked(self.P, run_file(row=run_row(usd="2.48")), "C6")
        self.blocked(self.P, run_file(row=run_row(usd="2,4828")), "C6")
        self.blocked(self.P, run_file(row=run_row(call="–")), "C6")  # dash without a note
        self.blocked(self.P, run_file(row=run_row(model="–")), "C6")
        self.blocked(self.P, run_file(row=run_row().replace("06:39:05 CET", "6:39 Uhr")), "C6")
        self.blocked(self.P, run_file(row=run_row().replace("| 46 | 92 |", "| – | 92 |")), "C6")
        self.passes(self.P, run_file(row=run_row(call="–", usd="–", note="not weighted – model unknown: x"),
                                      tokens="Tokens: call not weighted – model unknown · agent total ≈ 1241378 (measured)"))

    def test_c7_copied_row_needs_zero(self):
        raw = "2 | 4 | 0 | 2500 | 20000 | 200"
        self.blocked("ops/runs/rule-keeper/Rule_Keeper_1.md", chat_file([chat_row("403", raw=raw), chat_row("404", "7004", "14008", raw=raw)],
                                                                          tokens="Tokens: call ≈ 7004 · agent total ≈ 14008 (m)"), "C7")
        self.passes("ops/runs/rule-keeper/Rule_Keeper_1.md", chat_file([chat_row("403", raw=raw), chat_row("404", "0", "100", raw=raw, note="no new answer since #403", model="–")],
                                                                        tokens="Tokens: call ≈ 0 · agent total ≈ 100 (m)"))

    def test_c8_tokens_line(self):
        self.blocked(self.P, run_file(tokens="Tokens: call ≈ 999 · agent total ≈ 1241378 (m)"), "C8")
        self.blocked(self.P, run_file(tokens="Tokens: call ≈ 1.241.378 · agent total ≈ 1.241.378 (m)"), "C8")
        self.blocked(self.P, run_file(tokens="Tokens: not measured – none"), "C8")          # last row is measured
        self.blocked(self.P, run_file(tokens="Tokens: call ≈ 1241378 · agent total ≈ 1241378 (m)\nTokens: call ≈ 1241378 · agent total ≈ 1241378 (m)"), "C8")
        self.blocked(self.P, run_file().replace("Tokens: call", "Total: call"), "C10")        # no Tokens line and other text

    def test_c10_other_text(self):
        self.blocked(self.P, run_file() + "\nNotes: all fine\n", "C10")

    def test_c9_runner_totals(self):
        inst = "Runner_Lauf_20261125-150106"
        base = Passing("test_runner_file")
        base.setUp()
        base.test_runner_file()
        text = base.runner_text
        base.tearDown() if hasattr(base, "tearDown") else None
        self.blocked("ops/runs/runner/%s.md" % inst, text.replace("| 3 | 6756 | 0.0135 |", "| 3 | 6700 | 0.0135 |"), "C9")
        self.blocked("ops/runs/runner/%s.md" % inst, text.replace("| 49 | 1248134 | 2.4963 |", "| 49 | 1248134 | 9.9999 |"), "C9")
        self.blocked("ops/runs/runner/%s.md" % inst, text.replace("| 46 | 1241378 | 2.4828 |", "| 46 | 1241377 | 2.4828 |"), "C9")


class OldFiles(Base):
    """Files before format 1 (--since): old ones pass, an old chat file that goes on is checked from its last head."""

    def setUp(self):
        super().setUp()
        self.old = "ops/runs/secretary/Secretary_1.md"
        self.repo.write("agents/README.md", AGENTS + "| secretary | 0 |\n")
        self.since = self.repo.commit("old files", {self.old: "# Secretary_1 – cost\n\n| # | Tokens |\n|---|---|\n| 157 | 1.058.419 |\n\nTokens: 1.058.419\n",
                                                    "ops/runs/token-meter/%s.md" % TM: "# %s\n\nTokens 1.241.378\n" % TM,
                                                    "AGENTS.md": "x\n", "agents/README.md": AGENTS + "| secretary | 0 |\n"})

    def run_range(self, *args):
        return run_main(check, ["--dir", self.repo.path, "--since", self.since, "--range", "%s..HEAD" % self.since] + list(args))

    def test_old_file_passes_and_all_mode_counts_it(self):
        code, out = run_main(check, ["--dir", self.repo.path, "--since", self.since, "--all"])
        self.assertEqual(code, 0, out)
        self.assertIn("2 of them old", out)

    def test_old_file_with_appended_format1_part_is_checked_from_its_head(self):
        old = open(os.path.join(self.repo.path, self.old), encoding="utf-8").read()
        rows = [chat_row("158")]
        new = old + "\n" + chat_file(rows, inst="Secretary_1").split("\n", 1)[1].replace("rule-keeper", "secretary")
        self.repo.commit("append", {self.old: new})
        code, out = self.run_range()
        self.assertEqual(code, 0, out)
        self.repo.commit("break", {self.old: new.replace("| 158 |", "| 160 |", 1).replace("| 158 | 2026", "| 160 | 2026") + chat_row("158")})
        code, out = self.run_range()
        # the old table above the head is not checked, the new one is
        self.assertEqual(code, 1, out)
        self.assertIn("C4", out)

    def test_new_file_without_head_is_blocked(self):
        self.repo.commit("new", {"ops/runs/token-meter/Token_Meter_Lauf_20261126-070000.md": "# Token_Meter_Lauf_20261126-070000\n\nTokens 1.241.378\n"})
        code, out = self.run_range()
        self.assertEqual(code, 1, out)
        self.assertIn("C2", out)

    def test_unknown_since_is_a_usage_error_and_default_outside_history_passes(self):
        code, out = run_main(check, ["--dir", self.repo.path, "--since", "deadbeef", "--all"])
        self.assertEqual(code, 2)
        code, out = run_main(check, ["--dir", self.repo.path, "--all"])   # FORMAT1_SINCE is not in this repository
        self.assertEqual(code, 0)
        self.assertIn("not in force here", out)

    def test_changed_files_of_the_range_only(self):
        self.repo.commit("new", {"ops/runs/token-meter/Token_Meter_Lauf_20261126-070000.md": run_file("Token_Meter_Lauf_20261126-070000")})
        code, out = self.run_range()
        self.assertEqual(code, 0, out)
        self.assertIn("1 file(s) checked", out)


class Real(unittest.TestCase):
    """The real K4: fixtures of token-meter (S8) and the files of this repository that exist."""

    def run_file(self, rel):
        path = os.path.join(K4, rel)
        if not os.path.isfile(path):
            self.skipTest("%s not present" % rel)
        r = subprocess.run([sys.executable, os.path.join(CHECKS, "cost-format.py"), "--file", path], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_old_and_continued_files_pass(self):
        for rel in ("ops/runs/secretary/Secretary_1.md", "ops/runs/rule-keeper/Rule_Keeper_1.md", "ops/runs/integrity-keeper/Integrity_Keeper_1.md",
                    "ops/runs/token-meter/Token_Meter_Lauf_20261125-200639.md"):
            with self.subTest(rel):
                self.run_file(rel)

    def test_files_written_by_the_new_scripts_pass(self):
        for rel in ("ops/runs/token-meter/Token_Meter_Lauf_20261126-062722.md", "ops/runs/tool-master/Tool_Master_Lauf_20261126-064026.md",
                    "ops/runs/zwei-kanal-format/Zwei_Kanal_Format_Lauf_20261126-064026.md"):
            with self.subTest(rel):
                self.run_file(rel)
