import os
import subprocess
import sys
import tempfile
import unittest

from helpers import CHECKS, Repo, load, run_main

check = load("planned/token-patterns.py")
SCRIPT = os.path.join(CHECKS, "planned", "token-patterns.py")

# Sample secrets are built at run time from fragments: this file holds no token pattern itself.
BODY = "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"           # 36 characters, mixed classes
PREFIXES = ["github" + "_pat_", "gh" + "p_", "gh" + "o_", "gp" + "o_", "gh" + "u_", "gh" + "s_", "gh" + "r_"]
KEY_HEAD = "-----" + "BEGIN"


def token(prefix, body=BODY):
    return prefix + body


def key(kind="RSA "):
    return "%s %sPRIVATE" % (KEY_HEAD, kind) + " KEY-----"


def rules(text):
    return [r for r, _ in check.findings_in(text)]


class Lines(unittest.TestCase):
    def test_each_prefix_blocks(self):
        for prefix in PREFIXES:
            self.assertEqual(rules("token = " + token(prefix)), ["T1"], prefix)

    def test_fine_grained_token_with_underscore_in_body(self):
        self.assertEqual(rules(token(PREFIXES[0], "11ABCDEFG0abcdef_1234567890ABCDEFGHIJKL")), ["T1"])

    def test_token_in_url_header_quotes(self):
        for text in ["https://user:%s@host/x.git", "Authorization: Bearer %s", 'TOKEN="%s"', "export T=%s;"]:
            self.assertEqual(rules(text % token(PREFIXES[1])), ["T1"], text)

    def test_private_key_headers(self):
        for kind in ["", "RSA ", "EC ", "OPENSSH ", "ENCRYPTED ", "DSA ", "PGP "]:
            self.assertEqual(rules(key(kind)), ["T2"], kind)
        self.assertEqual(rules(KEY_HEAD + " PRIVATE" + " KEY"), ["T2"], "without the closing dashes")

    def test_bare_prefix_in_prose_passes(self):
        for prefix in PREFIXES:
            self.assertEqual(rules("the prefix %s is named in the order" % prefix), [], prefix)
            self.assertEqual(rules("prefixes %s, and others" % prefix), [], prefix)

    def test_ellipsis_form_of_the_key_header_passes(self):
        self.assertEqual(rules(KEY_HEAD + " ... PRIVATE" + " KEY"), [])
        self.assertEqual(rules(KEY_HEAD + " … PRIVATE" + " KEY"), [])
        self.assertEqual(rules(KEY_HEAD + " <kind> PRIVATE" + " KEY"), [])
        self.assertEqual(rules(KEY_HEAD + " PUBLIC KEY-----"), [])
        self.assertEqual(rules(KEY_HEAD + " CERTIFICATE-----"), [])

    def test_placeholders_pass(self):
        for body in ["x" * 36, "X" * 36, "*" * 36, "0" * 36, "xxxxxxxxxxxxxxxxxxxx", "abcabcabcabcabcabcabcabc"]:
            self.assertEqual(rules(token(PREFIXES[1], body)), [], body)

    def test_name_with_a_prefix_passes(self):
        self.assertEqual(rules(token(PREFIXES[0], "rotation_policy_for_service_accounts")), [])
        self.assertEqual(rules(token(PREFIXES[2], "client_credentials_flow_helper")), [])

    def test_short_body_passes(self):
        self.assertEqual(rules(token(PREFIXES[1], BODY[:19])), [])
        self.assertEqual(rules(token(PREFIXES[1], BODY[:20])), ["T1"])

    def test_prefix_inside_a_longer_word_passes(self):
        self.assertEqual(rules("x" + token(PREFIXES[1])), [])
        self.assertEqual(rules("not-" + token(PREFIXES[1])), ["T1"])

    def test_classic_token_followed_by_an_identifier(self):
        self.assertEqual(rules(token(PREFIXES[1]) + "_suffix"), ["T1"])

    def test_findings_never_hold_the_match(self):
        for _, detail in check.findings_in(token(PREFIXES[1]) + " " + key()):
            self.assertNotIn(BODY, detail)
            self.assertNotIn(KEY_HEAD, detail)


class Own(unittest.TestCase):
    def test_source_and_test_hold_no_pattern(self):
        for path in (SCRIPT, os.path.abspath(__file__)):
            with open(path, encoding="utf-8") as f:
                for n, line in enumerate(f, 1):
                    self.assertEqual(rules(line), [], "%s:%d" % (path, n))


def run(repo, *args):
    return run_main(check, ["--dir", repo.path] + list(args))


class Git(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.cleanup)
        self.repo.commit("base\n\nInstanz: X_1", {"a.md": "plain\n"})

    def test_clean_commit_passes(self):
        self.repo.commit("two\n\nInstanz: X_1", {"a.md": "plain\nmore text\n", "b.py": "x = 1\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)
        self.assertIn("passed", out)

    def test_added_token_blocks_with_file_line_and_commit(self):
        sha = self.repo.commit("two\n\nInstanz: X_1", {"docs/n.md": "one\ntwo\ntoken: " + token(PREFIXES[1]) + "\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("docs/n.md:3", out)
        self.assertIn("T1", out)
        self.assertIn(sha, out)
        self.assertNotIn(BODY, out)

    def test_added_key_header_blocks(self):
        self.repo.commit("two\n\nInstanz: X_1", {"k.txt": key() + "\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("k.txt:1", out)
        self.assertIn("T2", out)
        self.assertNotIn(KEY_HEAD, out)

    def test_token_added_then_removed_in_the_range_still_blocks(self):
        self.repo.commit("two\n\nInstanz: X_1", {"a.md": "plain\n" + token(PREFIXES[3]) + "\n"})
        self.repo.commit("three\n\nInstanz: X_1", {"a.md": "plain\n"})
        code, out = run(self.repo, "--range", "HEAD~2..HEAD")
        self.assertEqual(code, 1, out)

    def test_old_lines_are_not_read_again(self):
        self.repo.commit("two\n\nInstanz: X_1", {"a.md": "plain\n" + token(PREFIXES[1]) + "\n"})
        self.repo.commit("three\n\nInstanz: X_1", {"a.md": "plain\n" + token(PREFIXES[1]) + "\nnew clean line\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)
        code, out = run(self.repo, "--all")
        self.assertEqual(code, 1, out)

    def test_untouched_old_token_does_not_block_a_later_commit(self):
        self.repo.commit("two\n\nInstanz: X_1", {"a.md": token(PREFIXES[2]) + "\n"})
        self.repo.commit("three\n\nInstanz: X_1", {"c.md": "clean\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)

    def test_token_in_the_commit_message_blocks(self):
        self.repo.commit("two %s\n\nInstanz: X_1" % token(PREFIXES[1]), {"c.md": "clean\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("commit message line 1", out)
        self.assertNotIn(BODY, out)

    def test_message_file_with_staged_changes(self):
        self.repo.write("c.md", "clean\n")
        self.repo.git("add", "-A")
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("subject\n\nbody " + token(PREFIXES[1]) + "\n")
        self.addCleanup(os.unlink, f.name)
        code, out = run(self.repo, "--staged", "--message-file", f.name)
        self.assertEqual(code, 1, out)
        self.assertIn("message file", out)

    def test_staged_token_blocks_and_clean_staged_passes(self):
        self.repo.write("c.md", "clean\n")
        self.repo.git("add", "-A")
        code, out = run(self.repo, "--staged")
        self.assertEqual(code, 0, out)
        self.repo.write("d.md", "x\n" + token(PREFIXES[4]) + "\n")
        self.repo.git("add", "-A")
        code, out = run(self.repo, "--staged")
        self.assertEqual(code, 1, out)
        self.assertIn("d.md:2", out)

    def test_default_reads_the_last_commit_without_upstream(self):
        self.repo.commit("two\n\nInstanz: X_1", {"c.md": token(PREFIXES[5]) + "\n"})
        code, out = run(self.repo)
        self.assertEqual(code, 1, out)

    def test_binary_file_is_not_read(self):
        with open(os.path.join(self.repo.path, "bin.dat"), "wb") as f:
            f.write(b"\x00\x01\x02" + token(PREFIXES[1]).encode() + b"\x00")
        self.repo.git("add", "-A")
        self.repo.git("commit", "-q", "-m", "binary\n\nInstanz: X_1")
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)

    def test_rename_without_change_is_not_read_again(self):
        body = "".join("line %d, long enough for rename detection\n" % i for i in range(30))
        self.repo.commit("two\n\nInstanz: X_1", {"old.md": body})
        self.repo.git("mv", "old.md", "new.md")
        self.repo.git("commit", "-q", "-m", "rename\n\nInstanz: X_1")
        code, out = run(self.repo, "--range", "HEAD~1..HEAD")
        self.assertEqual(code, 0, out)

    def test_run_all_options_are_accepted_and_excuse_nothing(self):
        self.repo.commit("two\n\nInstanz: X_1", {"c.md": token(PREFIXES[1]) + "\n"})
        code, out = run(self.repo, "--range", "HEAD~1..HEAD", "--force", "--exempt-author", "Test", "--repo", "x",
                        "--agents-dir", "a", "--exclude", "c.md")
        self.assertEqual(code, 1, out)

    def test_bad_range_is_exit_two(self):
        code, out = run(self.repo, "--range", "nonexistent..HEAD")
        self.assertEqual(code, 2, out)
        self.assertIn("cannot read", out)

    def test_script_runs_as_a_program(self):
        self.repo.commit("two\n\nInstanz: X_1", {"c.md": token(PREFIXES[1]) + "\n"})
        r = subprocess.run([sys.executable, SCRIPT, "--dir", self.repo.path, "--range", "HEAD~1..HEAD"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertNotIn(BODY, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
