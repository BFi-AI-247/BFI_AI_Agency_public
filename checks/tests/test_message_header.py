import os
import subprocess
import tempfile
import unittest

from helpers import Repo, load, run_main

check = load("message-header.py")

HASH = "e3" * 32
GOOD = """Nummer: 004
Postfach: rule-keeper
Von: Secretary_1
An: Rule_Keeper
  (wrapped value)
Art: Auftrag (Secretary gibt Aufträge, Betreiber 14:56)
Thema: A sentence
Datum/Uhrzeit: 2026-11-24 17:20:55 CET (gemessen)
RUN-ID: Secretary-033
Antwort auf: post/x/012_von_y_z.md
Vorgänger-Hash: sha256 %s
Regelstand: kanon_01 3.4 · Logstand: L-084 · Rollen-Log: R-023 · Erfahrungsstand: E-008 · Format: Zwei-Kanal-Format 1.3

```text
BLOCK A
```
""" % HASH

GOOD_NEW = """Nummer: 004
Postfach: rule-keeper
Von: Secretary_1
An: rule-keeper
Art: Auftrag
Thema: A sentence
Datum/Uhrzeit: 2026-11-25 20:41:13 CET (gemessen)
RUN-ID: Secretary-078
Antwort auf: –
Regelstand: 4.0 · Logstand: K-008 · Erfahrungsstand: E-011

```text
BLOCK A
```
"""

PATH = "/m/rule_keeper/004_von_secretary_1_thema.md"


def without(text, key):
    return "".join(l for l in text.splitlines(True) if not l.startswith(key + ":"))


def replaced(text, key, value):
    return "".join("%s: %s\n" % (key, value) if l.startswith(key + ":") else l for l in text.splitlines(True))


class Header(unittest.TestCase):
    def test_complete_header_passed(self):
        self.assertEqual(check.problems_of(PATH, GOOD), [])

    def test_wrapped_value_is_read(self):
        self.assertIn("wrapped value", check.header_of(GOOD)["An"])

    def test_each_missing_field_blocked(self):
        for key in check.REQUIRED:
            out = check.problems_of(PATH, without(GOOD, key))
            self.assertTrue(any("'%s' is missing" % key in x for x in out), key)

    def test_empty_field_blocked(self):
        self.assertIn("field 'Thema' is empty", check.problems_of(PATH, replaced(GOOD, "Thema", "")))

    def test_number_must_match_file_name(self):
        self.assertTrue(check.problems_of(PATH, replaced(GOOD, "Nummer", "005")))

    def test_inbox_must_match_folder(self):
        self.assertTrue(check.problems_of(PATH, replaced(GOOD, "Postfach", "website")))
        self.assertEqual(check.problems_of(PATH, replaced(GOOD, "Postfach", "rule_keeper")), [])

    def test_type_values(self):
        for ok in ["Befund", "Quittung (Empfang)", "Werkzeug-Erfahrung", "Information"]:
            self.assertEqual(check.problems_of(PATH, replaced(GOOD, "Art", ok)), [], ok)
        for bad in ["Antwort", "Info", "Auftragsbuch", "Mitteilung"]:
            self.assertTrue(check.problems_of(PATH, replaced(GOOD, "Art", bad)), bad)

    def test_time_must_be_measured_format(self):
        self.assertTrue(check.problems_of(PATH, replaced(GOOD, "Datum/Uhrzeit", "17.11.2026, 17:38 Uhr")))
        self.assertTrue(check.problems_of(PATH, replaced(GOOD, "Datum/Uhrzeit", "2026-11-24 17:20:55 CET")))
        self.assertEqual(check.problems_of(PATH, replaced(GOOD, "Datum/Uhrzeit",
                                                          "2026-11-24 17:20:55 CEST (Kontextangabe, nicht gemessen)")), [])

    def test_hash_values(self):
        self.assertEqual(check.problems_of(PATH, replaced(GOOD, "Vorgänger-Hash", "–")), [])
        self.assertTrue(check.problems_of(PATH, replaced(GOOD, "Vorgänger-Hash", "sha256 abc")))
        self.assertTrue(check.problems_of(PATH, replaced(GOOD, "Vorgänger-Hash", "sha256 sha256 " + HASH)))

    def test_state_line(self):
        self.assertTrue(check.problems_of(PATH, replaced(GOOD, "Regelstand", "kanon_01 3.4")))
        self.assertEqual(check.problems_of(PATH, replaced(GOOD, "Regelstand",
                                                          "kanon_01 3.4 · Logstand: L-084 · Erfahrungsstand: –")), [])

    def test_optional_fields_relaxed(self):
        text = without(without(GOOD, "Vorgänger-Hash"), "Regelstand")
        self.assertEqual(len(check.problems_of(PATH, text)), 2)
        self.assertEqual(check.problems_of(PATH, text, {"Vorgänger-Hash", "Regelstand"}), [])

    def test_no_header_and_bad_file_name(self):
        self.assertIn("no header", check.problems_of(PATH, "# Title\n\ntext")[0])
        self.assertIn("file name", check.problems_of("/m/a/notes.md", GOOD)[0])


class AfterGo(unittest.TestCase):
    """Form after the go (Kanon 4.0): no Vorgänger-Hash, Regelstand 4.0 with K-NNN, An required."""

    def test_complete_header_passed(self):
        self.assertEqual(check.problems_of(PATH, GOOD_NEW), [])

    def test_form_is_chosen_by_time(self):
        self.assertEqual(check.form_of(check.header_of(GOOD)), "archive")
        self.assertEqual(check.form_of(check.header_of(GOOD_NEW)), "new")
        edge = replaced(GOOD_NEW, "Datum/Uhrzeit", "2026-11-25 19:56:00 CET (gemessen)")
        self.assertEqual(check.form_of(check.header_of(edge)), "new")
        before = replaced(GOOD_NEW, "Datum/Uhrzeit", "2026-11-25 19:55:59 CET (gemessen)")
        self.assertEqual(check.form_of(check.header_of(before)), "archive")

    def test_unreadable_time_is_strict_unless_old_regelstand(self):
        text = replaced(GOOD_NEW, "Datum/Uhrzeit", "gestern")
        self.assertEqual(check.form_of(check.header_of(text)), "new")
        self.assertTrue(check.problems_of(PATH, text))
        old = replaced(GOOD, "Datum/Uhrzeit", "gestern")
        self.assertEqual(check.form_of(check.header_of(old)), "archive")

    def test_each_missing_field_blocked(self):
        for key in check.REQUIRED_NEW:
            out = check.problems_of(PATH, without(GOOD_NEW, key))
            self.assertTrue(any("'%s' is missing" % key in x for x in out), key)

    def test_vorgaenger_hash_is_not_allowed(self):
        header = GOOD_NEW.replace("Antwort auf: –\n", "Antwort auf: –\nVorgänger-Hash: sha256 %s\n" % HASH)
        self.assertTrue(any("must not" in x for x in check.problems_of(PATH, header)))
        self.assertEqual(check.problems_of(PATH, header, {"Vorgänger-Hash"}), [])

    def test_regelstand_forms(self):
        for ok in ["4.0 · Logstand: K-008 · Erfahrungsstand: E-011", "4.1 · Logstand: K-012 · Erfahrungsstand: –",
                   "4.0 · Logstand: K-008 · Erfahrungsstand: E-000"]:
            self.assertEqual(check.problems_of(PATH, replaced(GOOD_NEW, "Regelstand", ok)), [], ok)
        for bad in ["kanon_01 3.4 · Logstand: L-084 · Erfahrungsstand: E-008", "4.0", "4.0 · Logstand: L-084 · Erfahrungsstand: E-001",
                    "4.0 · Logstand: K-008"]:
            self.assertTrue(check.problems_of(PATH, replaced(GOOD_NEW, "Regelstand", bad)), bad)

    def test_type_and_inbox_as_before(self):
        self.assertTrue(check.problems_of(PATH, replaced(GOOD_NEW, "Art", "Antwort")))
        self.assertTrue(check.problems_of(PATH, replaced(GOOD_NEW, "Postfach", "regeln")))
        self.assertTrue(check.problems_of(PATH, replaced(GOOD_NEW, "Nummer", "005")))

    def test_go_can_be_moved(self):
        text = replaced(GOOD_NEW, "Datum/Uhrzeit", "2026-11-25 20:41:13 CET (gemessen)")
        self.assertEqual(check.form_of(check.header_of(text), "2026-11-26 00:00:00"), "archive")


class Folder(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.cleanup)

    def test_empty_mail_dir_passed(self):
        self.repo.commit("x\n\nInstanz: A_1", {"ops/mail/README.md": "no header here"})
        code, out = run_main(check, ["--dir", self.repo.path])
        self.assertEqual(code, 0, out)
        self.assertIn("0 message(s)", out)

    def test_missing_mail_dir_passed(self):
        self.assertEqual(run_main(check, ["--dir", self.repo.path])[0], 0)

    def test_blocked_names_file(self):
        self.repo.commit("x\n\nInstanz: A_1", {"ops/mail/rule_keeper/004_von_a_1_t.md": GOOD_NEW,
                                                 "ops/mail/rule_keeper/005_von_a_1_t.md": without(GOOD_NEW, "Thema")})
        code, out = run_main(check, ["--dir", self.repo.path])
        self.assertEqual(code, 1)
        self.assertIn("rule_keeper/005_von_a_1_t.md: field 'Thema' is missing", out)
        self.assertNotIn("004_von", out)

    def test_range_looks_only_at_changed_messages(self):
        self.repo.commit("old\n\nInstanz: A_1", {"ops/mail/rule_keeper/005_von_a_1_t.md": without(GOOD_NEW, "Thema")})
        self.repo.commit("new\n\nInstanz: A_1", {"ops/mail/rule_keeper/004_von_a_1_t.md": GOOD_NEW})
        code, out = run_main(check, ["--dir", self.repo.path, "--range", "HEAD~1..HEAD"])
        self.assertEqual(code, 0, out)
        self.assertIn("1 message(s)", out)
        self.assertEqual(run_main(check, ["--dir", self.repo.path, "--all"])[0], 1)

    def test_mail_dir_option_and_optional(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "post", "rule_keeper"))
            with open(os.path.join(d, "post", "rule_keeper", "004_von_s_t.md"), "w", encoding="utf-8") as f:
                f.write(without(GOOD, "Vorgänger-Hash"))
            args = ["--dir", d, "--mail-dir", os.path.join(d, "post"), "--archive"]
            self.assertEqual(run_main(check, args)[0], 1)
            self.assertEqual(run_main(check, args + ["--optional", "Vorgänger-Hash"])[0], 0)

    def test_archive_messages_counted_not_checked(self):
        self.repo.commit("x\n\nInstanz: A_1", {"ops/mail/rule_keeper/004_von_a_1_t.md": without(GOOD, "Thema"),
                                                 "ops/mail/rule_keeper/005_von_a_1_t.md": GOOD_NEW.replace("004", "005")})
        code, out = run_main(check, ["--dir", self.repo.path])
        self.assertEqual(code, 0, out)
        self.assertIn("1 message(s) checked", out)
        self.assertIn("1 archive message(s) before the go not checked", out)

    def test_archive_option_checks_old_rules(self):
        self.repo.commit("x\n\nInstanz: A_1", {"ops/mail/rule_keeper/004_von_a_1_t.md": without(GOOD, "Thema")})
        code, out = run_main(check, ["--dir", self.repo.path, "--archive"])
        self.assertEqual(code, 1)
        self.assertIn("field 'Thema' is missing", out)

    def test_legacy_markdown_message_is_archive(self):
        legacy = "# 015 · post/review_projectmate/\n\n- **Von:** Mistral_project\n- **Art:** Zwischenstand\n"
        self.repo.commit("x\n\nInstanz: A_1", {"ops/mail/rule_keeper/004_von_a_1_t.md": legacy,
                                                 "ops/mail/rule_keeper/005_von_a_1_t.md": "# Title\n\ntext"})
        code, out = run_main(check, ["--dir", self.repo.path])
        self.assertEqual(code, 1)
        self.assertIn("005_von_a_1_t.md: no header", out)
        self.assertNotIn("004_von", out)
        code, out = run_main(check, ["--dir", self.repo.path, "--archive"])
        self.assertIn("004_von_a_1_t.md: no header (legacy Markdown form", out)

    def test_old_form_after_the_go_is_blocked(self):
        text = replaced(GOOD, "Datum/Uhrzeit", "2026-11-26 09:00:00 CET (gemessen)")
        self.repo.commit("x\n\nInstanz: A_1", {"ops/mail/rule_keeper/004_von_a_1_t.md": text})
        code, out = run_main(check, ["--dir", self.repo.path])
        self.assertEqual(code, 1)
        self.assertIn("must not be there after the go", out)
        self.assertIn("Regelstand: must be '<x.y> · Logstand: K-NNN", out)


class DefaultRange(unittest.TestCase):
    """order ops/mail/integrity-keeper/035 item 2 (P3): without a range the check reads what the commits not yet pushed change;
    a message already on main is not judged again, `--all` audits the whole folder."""

    def setUp(self):
        import subprocess
        self.origin = Repo()
        self.addCleanup(self.origin.cleanup)
        # an old message on main that the rules of today would block (a kind that was written before the check knew it)
        self.origin.commit("old\n\nInstanz: A_1", {"ops/mail/rule_keeper/005_von_a_1_t.md": replaced(GOOD_NEW, "Art", "Nachtrag (addendum) to order 004")})
        self.clone = tempfile.TemporaryDirectory()
        self.addCleanup(self.clone.cleanup)
        self.path = os.path.join(self.clone.name, "c")
        subprocess.run(["git", "clone", "-q", self.origin.path, self.path], check=True)
        for k, v in (("user.name", "T"), ("user.email", "t@example.invalid")):
            subprocess.run(["git", "-C", self.path, "config", k, v], check=True)

    def commit(self, files):
        for rel, text in files.items():
            full = os.path.join(self.path, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(text)
        subprocess.run(["git", "-C", self.path, "add", "-A"], check=True)
        subprocess.run(["git", "-C", self.path, "commit", "-q", "-m", "n\n\nInstanz: A_1"], check=True)

    def test_old_message_on_main_is_not_judged_again(self):
        self.commit({"ops/mail/rule_keeper/006_von_a_1_t.md": GOOD_NEW.replace("004", "006")})
        code, out = run_main(check, ["--dir", self.path])
        self.assertEqual(code, 0, out)
        self.assertIn("1 message(s) checked", out)
        self.assertIn("--all audits the whole folder", out)

    def test_new_bad_message_is_blocked(self):
        self.commit({"ops/mail/rule_keeper/006_von_a_1_t.md": without(GOOD_NEW.replace("004", "006"), "Thema")})
        code, out = run_main(check, ["--dir", self.path])
        self.assertEqual(code, 1, out)
        self.assertIn("006_von_a_1_t.md: field 'Thema' is missing", out)
        self.assertNotIn("005_von", out)

    def test_nothing_unpushed_checks_nothing(self):
        code, out = run_main(check, ["--dir", self.path])
        self.assertEqual(code, 0, out)
        self.assertIn("0 message(s) checked", out)

    def test_all_audits_the_old_message_too(self):
        self.commit({"ops/mail/rule_keeper/006_von_a_1_t.md": GOOD_NEW.replace("004", "006")})
        code, out = run_main(check, ["--dir", self.path, "--all"])
        self.assertEqual(code, 1, out)
        self.assertIn("005_von_a_1_t.md: Art: must start with one of", out)

    def test_run_all_exits_zero_with_old_message_on_main(self):
        import subprocess
        import sys
        self.commit({"ops/mail/rule_keeper/006_von_a_1_t.md": GOOD_NEW.replace("004", "006")})
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "message-header.py"),
                            "--dir", self.path, "--force", "--repo", "", "--exempt-author", "X"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
