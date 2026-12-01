import os
import subprocess
import sys
import unittest

from helpers import CHECKS, Repo, load, run_main

check = load("agent-docs.py")
SCRIPT = os.path.join(CHECKS, "agent-docs.py")
BASE = "# Title\n\nplain text\n"


def run(repo, *args):
    return run_main(check, ["--dir", repo.path] + list(args))


class Lines(unittest.TestCase):
    """One case per rule, each with passing twins (code marks, code block, front matter)."""

    def rules(self, text, path="agents/x.md"):
        return check.line_problems(path, text)

    def test_d1_trailing_space_and_tab(self):
        self.assertEqual(self.rules("text  "), ["D1"])
        self.assertEqual(self.rules("text\t"), ["D1"])
        self.assertEqual(self.rules("text"), [])

    def test_d2_html_comment(self):
        self.assertEqual(self.rules("<!-- history -->"), ["D2"])
        self.assertEqual(self.rules("write `<!--` as code"), [])

    def test_d3_bold(self):
        self.assertEqual(self.rules("a **bold** word"), ["D3"])
        self.assertEqual(self.rules("paths under checks/** are free"), ["D3"])
        self.assertEqual(self.rules("paths under `checks/**` are free"), [])
        self.assertEqual(self.rules("a *single* star"), [])

    def test_d4_tag_or_placeholder(self):
        self.assertEqual(self.rules("send to <name> now"), ["D4"])
        self.assertEqual(self.rules("a <br> break"), ["D4"])
        self.assertEqual(self.rules("closing </div>"), ["D4"])
        self.assertEqual(self.rules("send to `<name>` now"), [])
        self.assertEqual(self.rules("send to ``<name>`` now"), [])

    def test_d4_leaves_arrows_and_comparisons(self):
        for text in ["a -> b", "a <- b", "a <= b", "a < b and c > d", "x<y and z>w", "2 > 1", "> quote"]:
            self.assertEqual(self.rules(text), [], text)

    def test_d2_wins_over_d4_on_the_same_line(self):
        self.assertEqual(self.rules("<!-- x -->"), ["D2"])

    def test_d5_only_in_agents_md(self):
        self.assertEqual(self.rules("1. first", "AGENTS.md"), ["D5"])
        self.assertEqual(self.rules("  12. nested", "AGENTS.md"), ["D5"])
        self.assertEqual(self.rules("1. first", "skills/a/SKILL.md"), [])
        self.assertEqual(self.rules("25.11.2026 is a date", "AGENTS.md"), [])
        self.assertEqual(self.rules("### Rule 1 - Title.", "AGENTS.md"), [])

    def test_strikethrough_and_german_quotes_pass(self):
        self.assertEqual(self.rules("~~replaced~~ and „quoted words“"), [])

    def test_operator_quote_may_hold_what_the_rules_block_outside(self):
        """Rule 4: his words are not improved - K-010 quotes „schützen <name> in jeder Ansicht“."""
        self.assertEqual(self.rules("Source: K-010 („Code-Zeichen um Pfade bleiben (schützen <name> in jeder Ansicht)“)."), [])
        self.assertEqual(self.rules("he said „a **b** <!-- c -->“ once"), [])
        self.assertEqual(self.rules("outside <name> „inside <name>“"), ["D4"])      # only the quote is exempt
        self.assertEqual(self.rules("quote „x“  "), ["D1"])                          # trailing space is never exempt
        self.assertEqual(check.bare_lines(["„a <b>“ c <d>"], set()), [" c <d>"])


class OldBeginning(unittest.TestCase):
    """Order 038: a line that is edited and keeps only an old beginning (`**Start:**`) - the beginning is old text, only the new part is judged."""

    OLD = "**Start:** Until the go Kanon 01 applies."

    def rules(self, new, old, path="agents/x.md"):
        return check.line_problems(path, new, old=old)

    def test_bold_prefix_that_stays_is_not_added(self):
        self.assertEqual(self.rules("**Start:** skill `start`, read the sheet.", self.OLD), [])
        self.assertEqual(self.rules(self.OLD + " Replaced 2026-11-26.", self.OLD), [])        # text appended to the old line
        self.assertEqual(self.rules("**Start:**", self.OLD), [])                               # shortened to the prefix

    def test_without_an_old_line_it_blocks_as_before(self):
        self.assertEqual(self.rules("**Start:** skill `start`.", None), ["D3"])
        self.assertEqual(check.line_problems("agents/x.md", "**Start:** x"), ["D3"])

    def test_bold_behind_the_old_beginning_is_new(self):
        self.assertEqual(self.rules("**Start:** skill `start`, **read** the sheet.", self.OLD), ["D3"])
        self.assertEqual(self.rules("**Start:** Until the go **now**.", self.OLD), ["D3"])

    def test_a_different_beginning_is_new(self):
        self.assertEqual(self.rules("**Begin:** skill `start`.", self.OLD), ["D3"])             # the bold is not in the common beginning
        self.assertEqual(self.rules("Start: **x**", self.OLD), ["D3"])
        self.assertEqual(self.rules("*Start:* x", self.OLD), [])                                # single stars were never blocked

    def test_beginning_cut_inside_the_bold_pair_does_not_hide_it(self):
        self.assertEqual(self.rules("**Start", "**Starting:** x"), [])                         # only an unclosed pair is left, nothing new
        self.assertEqual(self.rules("**Star:** x", "**Start:** x"), ["D3"])                    # the pair is closed behind the common beginning

    def test_trailing_space_always_counts(self):
        self.assertEqual(self.rules("**Start:** skill  ", self.OLD), ["D1"])
        self.assertEqual(self.rules(self.OLD + "  ", self.OLD), ["D1"])

    def test_d2_d4_d5_follow_the_same_rule(self):
        self.assertEqual(self.rules("send to <name> later", "send to <name> now"), [])
        self.assertEqual(self.rules("send to <name> and <other>", "send to <name> now"), ["D4"])
        self.assertEqual(self.rules("<!-- history --> new", "<!-- history --> old"), [])
        self.assertEqual(self.rules("<!-- history --> new <!-- more -->", "<!-- history --> old"), ["D2"])
        self.assertEqual(self.rules("1. first changed", "1. first", "AGENTS.md"), [])
        self.assertEqual(self.rules("1. first", "- first", "AGENTS.md"), ["D5"])
        self.assertEqual(self.rules("2. first", "1. first", "AGENTS.md"), ["D5"])               # the number itself changed: new

    def test_pair_lines_longest_beginning_each_old_line_once(self):
        old = ["**Start:** a", "**Status:** b", "plain"]
        self.assertEqual(check.pair_lines(old, ["**Status:** c", "**Start:** d"]), {0: "**Status:** b", 1: "**Start:** a"})
        self.assertEqual(check.pair_lines(["**Start:** a"], ["**Start:** b", "**Start:** c"]), {0: "**Start:** a"})   # one old line, one new
        self.assertEqual(check.pair_lines(["abc"], ["xyz"]), {})
        self.assertEqual(check.pair_lines([], ["x"]), {})

    def test_parse_patch_pairs_the_lines_of_a_hunk(self):
        patch = ("diff --git a/agents/a.md b/agents/a.md\n--- a/agents/a.md\n+++ b/agents/a.md\n@@ -3,2 +3,2 @@\n-**Start:** a\n-plain old\n"
                 "+plain new\n+**Start:** b\n@@ -9 +9,0 @@\n-gone\n@@ -12,0 +11 @@\n+brand new\n")
        changes, removed, olds = check.parse_patch(patch, "L")
        self.assertEqual(changes, [("L", "agents/a.md", [3, 4, 11])])
        self.assertEqual(olds, {("L", "agents/a.md", 3): "plain old", ("L", "agents/a.md", 4): "**Start:** a"})
        self.assertEqual(removed["L"], {"**Start:** a", "plain old", "gone"})


class Spans(unittest.TestCase):
    def test_code_span_over_two_lines_of_one_paragraph(self):
        lines = ["text `a <name>", "and **b** closes` then <x>", "", "next `<y>`"]
        bare = check.bare_lines(lines, set())
        self.assertEqual(len(bare), 4)
        self.assertNotIn("<name>", bare[0])
        self.assertNotIn("**", bare[1])
        self.assertIn("<x>", bare[1])              # outside the span: still judged
        self.assertEqual(bare[3], "next ")

    def test_span_does_not_run_over_a_blank_line_or_a_skipped_line(self):
        bare = check.bare_lines(["open ` here", "", "<x> `close`"], set())
        self.assertIn("<x>", bare[2])
        bare = check.bare_lines(["open ` here", "```", "<x> `close`"], {2})
        self.assertIn("<x>", bare[2])

    def test_added_second_line_of_a_span_is_not_blocked(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.commit("base", {"agents/a.md": "a `x\n"})
        repo.commit("add", {"agents/a.md": "a `x\n(all <n> files)` end\n"})
        code, out = run(repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)


class Skipped(unittest.TestCase):
    def test_front_matter_and_fenced_blocks(self):
        text = "---\nname: x   \nwrites: <a>  \n---\nbody  \n```text\ncode **  \n```\nafter  \n~~~\ntilde <x>\n~~~\n"
        self.assertEqual(sorted(check.skipped_lines(text)), [1, 2, 3, 4, 6, 7, 8, 10, 11, 12])

    def test_longer_fence_closes_only_with_enough_marks(self):
        text = "````\n```\ninner **\n```\n````\nout\n"
        self.assertEqual(sorted(check.skipped_lines(text)), [1, 2, 3, 4, 5])

    def test_no_front_matter_when_file_does_not_start_with_it(self):
        self.assertEqual(check.skipped_lines("text\n---\nmore\n"), set())


class Scope(unittest.TestCase):
    def test_in_scope(self):
        for path in ["AGENTS.md", "CLAUDE.md", "datamart/CLAUDE.md", "agents/a.md", "skills/s/SKILL.md", "skills/s/references/i.md",
                     "skills/s/references/deep/i.md", "skills/README.md", "checks/README.md", "ops/state/a.md", "ops/state/a-decisions.md"]:
            self.assertTrue(check.in_scope(path), path)

    def test_out_of_scope(self):
        for path in ["README.md", "ops/mail/a/001_von_x_t.md", "ops/mail/README.md", "docs/a/x.md", "docs/a/README.md", "CHANGELOG.md",
                     "RATIONALE.md", "skills/s/CHANGELOG.md", "agents/sub/a.md", "ops/runs/a/b.md", "ops/lessons/a.md", "skills/s/scripts/x.py"]:
            self.assertFalse(check.in_scope(path), path)

    def test_exclude(self):
        self.assertFalse(check.in_scope("datamart/README.md", ["datamart/*"]))
        self.assertTrue(check.in_scope("projectagenta/README.md", ["datamart/*"]))


class Git(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.cleanup)
        # an old file with every old form: it must never block while its old lines stay
        self.old = "# Old **bold**  \n<!-- old -->\n1. item <x>\n"
        self.repo.commit("base", {"agents/a.md": BASE, "AGENTS.md": self.old, "README.md": self.old, "docs/d/x.md": self.old,
                                   "ops/mail/a/001_von_x_t.md": self.old})

    def test_old_lines_and_out_of_scope_files_are_not_read(self):
        self.repo.commit("add", {"agents/a.md": BASE + "new plain line\n", "README.md": self.old + "more **x**\n",
                                  "docs/d/x.md": self.old + "more **x**\n", "ops/mail/a/002_von_x_t.md": "**x**  \n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)
        self.assertIn("1 added line(s) in 1 file(s)", out)

    def test_touching_a_file_with_old_lines_reads_only_the_added_line(self):
        self.repo.commit("add", {"AGENTS.md": self.old + "good line\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)

    def test_each_rule_blocks_with_file_line_and_fix(self):
        text = BASE + "bold **x**\ntrail  \n<!-- c -->\nsay <name>\n1. numbered\n"
        self.repo.commit("add", {"AGENTS.md": self.old + text})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 1, out)
        for rule, line in [("D3", 7), ("D1", 8), ("D2", 9), ("D4", 10), ("D5", 11)]:
            self.assertRegex(out, r"AGENTS\.md:%d: %s " % (line, rule))
        self.assertIn("write it in the form of skill agency-docs F4", out)
        self.assertIn("agency-docs F2", out)
        self.assertNotIn("AGENTS.md:1:", out)

    def test_passing_twins_in_new_lines(self):
        text = "---\nx: <a>  \n---\n`<name>` and `**` and ~~old~~ „quote“\n```text\n**  <x>\n```\n"
        self.repo.commit("add", {"agents/b.md": text})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)

    def test_new_file_counts_as_all_added(self):
        self.repo.commit("add", {"skills/s/SKILL.md": "# s\n\n**Gotcha 1** x\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("skills/s/SKILL.md:3: D3", out)

    def test_text_moved_word_for_word_inside_one_change_is_old_text(self):
        """A split of a SKILL.md into references/: the lines that the same change removes elsewhere are not added lines."""
        body = "# s\n\n**Gotcha 1** old form  \n<!-- note -->\nplain\n"
        self.repo.commit("skill", {"skills/s/SKILL.md": body})
        self.repo.commit("split", {"skills/s/SKILL.md": "# s\n\nsee references\n", "skills/s/references/build.md": body})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)
        code, out = run(self.repo, "--range", "-1 HEAD")           # each commit on its own: same result
        self.assertEqual(code, 0, out)
        self.repo.git("checkout", "-q", "HEAD~1", "--", "skills")
        self.repo.git("reset", "-q")
        self.repo.write("skills/s/SKILL.md", "# s\n\nsee references\n")
        self.repo.write("skills/s/references/build.md", body)
        self.repo.git("add", "-A")
        self.assertEqual(run(self.repo, "--staged")[0], 0)

    def test_moved_text_with_a_new_bad_line_still_blocks_that_line(self):
        body = "# s\n\n**Gotcha 1** old\n"
        self.repo.commit("skill", {"skills/s/SKILL.md": body})
        self.repo.commit("split", {"skills/s/SKILL.md": "# s\n", "skills/s/references/build.md": body + "new **bold**\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("skills/s/references/build.md:4: D3", out)
        self.assertNotIn("build.md:3:", out)

    def test_same_text_from_outside_the_change_counts_as_new(self):
        self.repo.commit("import", {"skills/s/references/build.md": "**Gotcha 1** old\n"})
        code, out = run(self.repo, "--range", "-1 HEAD")
        self.assertEqual(code, 1, out)

    def test_pure_rename_reads_nothing(self):
        self.repo.git("mv", "AGENTS.md", "CLAUDE.md")
        self.repo.git("commit", "-q", "-m", "mv")
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)
        self.assertIn("0 added line(s)", out)

    def test_net_change_of_a_range_ignores_a_line_fixed_inside_it(self):
        self.repo.commit("bad", {"agents/a.md": BASE + "bad **x**\n"})
        self.repo.commit("fixed", {"agents/a.md": BASE + "good x\n"})
        self.assertEqual(run(self.repo, "--range", "HEAD~2..HEAD")[0], 0)
        self.assertEqual(run(self.repo, "--range", "HEAD~2..HEAD~1")[0], 1)   # the first commit alone still carries it

    def test_single_rev_range_judges_each_commit(self):
        self.repo.commit("bad", {"agents/a.md": BASE + "bad **x**\n"})
        code, out = run(self.repo, "--range", "-1 HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("agents/a.md:4: D3", out)

    def test_whole_history_range(self):
        code, out = run(self.repo, "--range", "HEAD")
        self.assertEqual(code, 1, out)       # the base commit added the old AGENTS.md
        self.assertIn("AGENTS.md:1: D3", out)

    def test_default_is_the_last_commit_without_upstream(self):
        self.repo.commit("bad", {"agents/a.md": BASE + "bad **x**\n"})
        self.assertEqual(run(self.repo)[0], 1)
        self.repo.commit("ok", {"agents/a.md": BASE + "bad **x**\nfine\n"})
        self.assertEqual(run(self.repo)[0], 0)

    def test_staged(self):
        self.repo.write("agents/a.md", BASE + "bad **x**\n")
        self.repo.git("add", "-A")
        code, out = run(self.repo, "--staged")
        self.assertEqual(code, 1, out)
        self.assertIn("agents/a.md:4: D3", out)

    def test_all_reads_old_files_too(self):
        code, out = run(self.repo, "--all")
        self.assertEqual(code, 1, out)
        self.assertIn("AGENTS.md:1: D3", out)
        self.assertNotIn("README.md:1:", out.replace("AGENTS.md", ""))   # root README is the operator's
        self.assertNotIn("docs/", out)
        self.assertNotIn("ops/mail", out)

    def test_edited_line_that_keeps_its_old_bold_beginning_passes(self):
        """Run 027 order 038 (ops/mail/role-master/037, secretary/154 proposal 3): the bold `**Start:**` of the old line is old text."""
        self.repo.commit("old", {"agents/b.md": "# b\n\n**Start:** Until the go the old file applies.\nplain\n"})
        self.repo.commit("edit", {"agents/b.md": "# b\n\n**Start:** skill `start` since the go.\nplain\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)
        self.assertIn("1 added line(s)", out)
        self.assertEqual(run(self.repo, "--range", "-1 HEAD")[0], 0)          # each commit on its own
        self.assertEqual(run(self.repo)[0], 0)                                  # default: last commit (no upstream)

    def test_text_appended_to_an_old_bold_line_passes_but_new_bold_in_it_blocks(self):
        self.repo.commit("old", {"agents/b.md": "# b\n\n**Start:** old.\n"})
        self.repo.commit("append", {"agents/b.md": "# b\n\n**Start:** old. Changed 2026-11-26.\n"})
        self.assertEqual(run(self.repo, "--range", "HEAD~1..HEAD")[0], 0)
        self.repo.commit("bold", {"agents/b.md": "# b\n\n**Start:** old. Changed **2026-11-26**.\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("agents/b.md:3: D3", out)

    def test_staged_edit_keeps_old_beginning(self):
        self.repo.commit("old", {"agents/b.md": "# b\n\n**Start:** old.\n"})
        self.repo.write("agents/b.md", "# b\n\n**Start:** new.\n")
        self.repo.git("add", "-A")
        self.assertEqual(run(self.repo, "--staged")[0], 0)
        self.repo.write("agents/b.md", "# b\n\n**Start:** new **x**.\n")
        self.repo.git("add", "-A")
        self.assertEqual(run(self.repo, "--staged")[0], 1)

    def test_one_old_line_covers_one_new_line(self):
        """A line split in two: one keeps the old beginning, the second is a new bold line."""
        self.repo.commit("old", {"agents/b.md": "# b\n\n**Start:** old.\n"})
        self.repo.commit("split", {"agents/b.md": "# b\n\n**Start:** one.\n**Start:** two.\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 1, out)
        self.assertEqual(len([l for l in out.splitlines() if "agents/b.md:" in l]), 1, out)

    def test_old_line_in_another_hunk_or_file_does_not_cover(self):
        self.repo.commit("old", {"agents/b.md": "# b\n\n**Start:** old.\nmiddle\nend\n", "agents/c.md": "# c\n**Start:** x\n"})
        self.repo.commit("edit", {"agents/b.md": "# b\n\nplain old.\nmiddle\n**Start:** end moved.\n", "agents/c.md": "# c\nx\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("agents/b.md:5: D3", out)       # a bold line that is new in a hunk without an old bold line to replace

    def test_edit_with_rename_keeps_old_beginning(self):
        self.repo.commit("old", {"agents/b.md": "# b\n\n**Start:** old text of the file.\n" + "plain line of the file\n" * 8})
        self.repo.git("mv", "agents/b.md", "agents/d.md")
        self.repo.write("agents/d.md", "# b\n\n**Start:** new text of the file.\n" + "plain line of the file\n" * 8)
        self.repo.git("add", "-A")
        self.repo.git("commit", "-q", "-m", "mv and edit")
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)

    def test_not_a_repo_is_exit_2(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            code, out = run_main(check, ["--dir", d])
        self.assertEqual(code, 2, out)

    def test_options_of_run_all_are_accepted(self):
        r = subprocess.run([sys.executable, SCRIPT, "--dir", self.repo.path, "--range", "HEAD~1..HEAD", "--force", "--repo", "",
                            "--exempt-author", "X", "--agents-dir", "agents", "--message-file", "m"], capture_output=True, text=True)
        self.assertNotIn("unrecognized", r.stderr)


if __name__ == "__main__":
    unittest.main()
