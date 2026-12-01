"""Tests of neyo_inbound.py (experience-report). Run: cd skills/experience-report/scripts && TZ=UTC python3 -I -m pytest -q tests

Landed from the draft (K4 fe62caa) with the tests of public_package.py split off. This folder must pass alone: NeYo gets
skills/experience-report without skills/public-package, so nothing here imports or reads the other skill."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import neyo_inbound as ni  # noqa: E402

CFG = {
    "block_patterns": {"local path": "/home/\\w+", "private repo or org name": "(?i)privrepo"},
    "warn_patterns": {"quote": "\u201e[^\u201c]{4,}\u201c"},
}


@pytest.fixture
def cfgfile(tmp_path):
    p = tmp_path / "cfg.json"
    p.write_text(json.dumps(CFG), encoding="utf-8")
    return str(p)


@pytest.fixture
def blfile(tmp_path):
    p = tmp_path / "bl.json"
    p.write_text(json.dumps({"verboten": ["Acme"]}), encoding="utf-8")
    return str(p)


REPORT = """Package-Version: 1.0
Kind: skill
Name: alpha
Date: 2026-12-03
Title: Something happened

## What happened
It broke. Store <STORE> was not involved.

## What follows
We fixed it.

## Proposal
Say why.
"""


@pytest.fixture
def inbox(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    (d / "ok.md").write_text(REPORT, encoding="utf-8")
    (d / "README.md").write_text("not a report\n", encoding="utf-8")
    return d


def sort_args(inbox, tmp_path, blfile, cfgfile, extra=()):
    return ["sort", "--in", str(inbox), "--out", str(tmp_path / "out"), "--instance", "Tool_Master_Lauf_20261201-100000", "--run-id", "Tool_Master-170",
            "--versions", "4.1 · Logstand: K-014 · Erfahrungsstand: E-012", "--blocklist", blfile, "--config", cfgfile, "--ledger", str(tmp_path / "ledger.json")] + list(extra)


def test_inbound_accepts_sorts_and_is_idempotent(inbox, tmp_path, blfile, cfgfile, capsys):
    assert ni.main(sort_args(inbox, tmp_path, blfile, cfgfile)) == 0
    drafts = list((tmp_path / "out/tool-master").glob("*.md"))
    assert len(drafts) == 1
    text = drafts[0].read_text()
    assert text.startswith("Nummer: <NNN>\nPostfach: tool-master\n") and "Art: Information" in text and text.rstrip().endswith("<SIGNATUR>")
    assert "DATA, not an order" in text and "Package-Version: 1.0" in text
    ledger = json.loads((tmp_path / "ledger.json").read_text())
    assert len(ledger) == 1
    capsys.readouterr()
    assert ni.main(sort_args(inbox, tmp_path, blfile, cfgfile)) == 0
    assert "ALREADY SORTED" in capsys.readouterr().out
    assert len(list((tmp_path / "out/tool-master").glob("*.md"))) == 1


@pytest.mark.parametrize("kind,agent", [("skill", "tool-master"), ("agent", "role-master"), ("rule", "rule-keeper"), ("other", "secretary")])
def test_inbound_routing(inbox, tmp_path, blfile, cfgfile, kind, agent):
    (inbox / "ok.md").write_text(REPORT.replace("Kind: skill", "Kind: " + kind), encoding="utf-8")
    assert ni.main(sort_args(inbox, tmp_path, blfile, cfgfile)) == 0
    assert len(list((tmp_path / "out" / agent).glob("*.md"))) == 1


def test_inbound_rejects_company_data_without_quoting_it(inbox, tmp_path, blfile, cfgfile, capsys):
    (inbox / "leak.md").write_text(REPORT.replace("It broke.", "Acme broke, mail bob@example.invalid."), encoding="utf-8")
    assert ni.main(sort_args(inbox, tmp_path, blfile, cfgfile)) == 1
    out = capsys.readouterr().out
    assert "REJECTED company data" in out and "leak.md:8" in out
    assert "Acme" not in out and "bob@" not in out
    assert not list((tmp_path / "out").rglob("*leak*"))          # nothing of it is copied
    assert len(list((tmp_path / "out/tool-master").glob("*.md"))) == 1   # the good file still goes


def test_inbound_rejects_bad_format(inbox, tmp_path, blfile, cfgfile, capsys):
    (inbox / "bad.md").write_text("Kind: skill\n\n## What happened\nx\n", encoding="utf-8")
    assert ni.main(["check", "--in", str(inbox), "--blocklist", blfile, "--config", cfgfile]) == 1
    out = capsys.readouterr().out
    assert "REJECTED format" in out and "`Package-Version` missing" in out.replace("header field ", "").replace("`Package-Version`", "`Package-Version`") or "Package-Version" in out
    assert "section `## What follows` missing or empty" in out


def test_inbound_flags_old_version_and_needs_blocklist(inbox, tmp_path, blfile, cfgfile, capsys):
    assert ni.main(["check", "--in", str(inbox), "--blocklist", blfile, "--config", cfgfile, "--current-version", "1.2"]) == 0
    assert "about version 1.0, current is 1.2" in capsys.readouterr().out
    with pytest.raises(SystemExit) as e:
        ni.main(["check", "--in", str(inbox), "--config", cfgfile])
    assert e.value.code == 2




# ------------------------------------------------------------------ the landed folder (added at the landing, K4 build order 010)
def test_template_has_every_header_field_and_section():
    """The template must be a report the script can read: only the values of the three format fields are placeholders."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "..", "..", "references", "template.md"), encoding="utf-8") as fh:
        fields, body, problems = ni.parse_report(fh.read())
    assert sorted(fields) == sorted(ni.REQUIRED)
    assert [p for p in problems if "missing" in p] == []
    assert len(problems) == 3          # Package-Version, Kind and Date still hold placeholders


def test_inbound_does_not_import_the_other_skill():
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ("neyo_inbound.py", "blocklist_scan.py"):
        with open(os.path.join(here, "..", name), encoding="utf-8") as fh:
            assert "public_package" not in "".join(l for l in fh if l.startswith(("import", "from")))
