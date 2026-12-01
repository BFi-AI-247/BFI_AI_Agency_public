"""Test world for the skills mail and start: bare remotes and clones of K4, archive_repo and legacy-rules-repo in a tmp dir."""
import os
import subprocess
import sys

import pytest

SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
START = os.path.abspath(os.path.join(SCRIPTS, '..', '..', 'start', 'scripts'))
sys.path.insert(0, SCRIPTS)

NAMES = """# agents

## List of names

| Name | Group | File | Status | Old role file (repo `betrieb/rollen/`) |
|---|---|---|---|---|
| rule-keeper | 0 council | K4 `agents/` | written | `legacy-rules-repo` `regeln.md` |
| tool-master | 0 council | K4 `agents/` | written | `archive_repo` `tool-master.md` |
| runner | 0 council | K4 `agents/` | written | `archive_repo` `runner.md` |
| token-meter | 0 council | K4 `agents/` | written | `archive_repo` `token-meter.md` |
| project-agent-a | 2 project | `Project_Repo` `agents/` | – | `archive_repo` `project-agent-a.md` |
"""


def sh(*args, cwd=None):
    r = subprocess.run(list(args), cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def make_repo(tmp, name, files):
    bare = os.path.join(tmp, 'remote', name + '.git')
    sh('git', 'init', '-q', '--bare', '-b', 'main', bare)
    clone = os.path.join(tmp, name)
    sh('git', 'clone', '-q', bare, clone)
    for k, v in (('user.email', 't@t'), ('user.name', 't'), ('commit.gpgsign', 'false')):
        sh('git', 'config', k, v, cwd=clone)
    sh('git', 'checkout', '-q', '-B', 'main', cwd=clone)
    for rel, text in files.items():
        p = os.path.join(clone, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write(text)
    sh('git', 'add', '-A', cwd=clone)
    sh('git', 'commit', '-q', '-m', 'init', cwd=clone)
    sh('git', 'push', '-q', 'origin', 'main', cwd=clone)
    return bare, clone


def role(postfach):
    return 'ROLLE: x\nSTÄNDE:        Erfahrungsstand: neuester Eintrag in tool-master-erfahrungen.md\nPOSTFACH:      %s\nDIENST: –\n' % postfach


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setenv('TZ', 'UTC')
    tmp = str(tmp_path)
    k4b, k4 = make_repo(tmp, 'k4', {
        'agents/README.md': NAMES,
        'agents/runner.md': '---\nname: runner\n---\n\n**Status of this file:** IN FORCE for this agent since Run 016.\n',
        'agents/tool-master.md': '---\nname: tool-master\n---\n\n**Status of this file:** NOT IN FORCE before the go.\n',
        'agents/MODELS.md': '---\nversion: "0.1"\nfree:\n  models: [sonnet, opus]\n  efforts: [low, medium, high]\n---\n'
                            '| Sonnet | high |\n| Opus | high |\nNeeds approval: Haiku, Fable, xhigh, max.\n',
        'ops/state/runner.md': '# runner – state\n\n## What applies now\n- x\n',
        'ops/lessons/runner.md': '# runner – lessons\n\n## L-001 · a\n## L-002 · b\n',
    })
    c1b, c1 = make_repo(tmp, 'archive_repo', {
        'betrieb/rollen/tool-master.md': role('owner/archive_repo/post/tool_master/ (seit 20.11.2026)'),
        'betrieb/rollen/runner.md': role('keines – der Runner bearbeitet keine Nachrichten'),
        'betrieb/rollen/token-meter.md': role('owner/archive_repo/post/token_meter/'),
        'betrieb/rollen/project-agent-a.md': role('owner/archive_repo/post/project_agent_a/'),
        'betrieb/tool-master-erfahrungen.md': 'E-001 a\nE-007 b\n',
        'post/tool_master/051_von_x_auftrag.md': 'Nummer: 051\nArt: Auftrag\nThema: t\n',
    })
    dsb, ds = make_repo(tmp, 'legacy-rules-repo', {
        'betrieb/rollen/regeln.md': role('owner/archive_repo/post/regeln/ (bei jedem Start)'),
        'kanon/kanon_01_single_agent/regeln.md': 'STATUS: KANONISCH · Regelstand: kanon_01 3.4 (23.11.2026, L-080)\n',
        'kanon/AENDERUNGEN.md': 'L-084 x\nL-083 y\nL-001 z\n',
    })
    return dict(tmp=tmp, k4=k4, k4b=k4b, c1=c1, c1b=c1b, ds=ds, dsb=dsb, old='%s,%s' % (c1, ds))


def draft(path, body='Text <X>\n', postfach='tool_master', art='Information'):
    """A draft whose header passes checks/message-header.py after the go (mail.py 0.2.7, B3: An, RUN-ID, Antwort auf,
    Regelstand added; the Vorgänger-Hash line is dropped by send after the go and needed until the go)."""
    open(path, 'w', encoding='utf-8').write(
        'Nummer: <NNN>\nPostfach: %s\nVon: Test_1\nAn: x\nArt: %s\nThema: t\n'
        'Datum/Uhrzeit: <DATUM>\nRUN-ID: R-1\nAntwort auf: –\nRegelstand: 4.1 · Logstand: K-014 · Erfahrungsstand: E-000\n'
        'Vorgänger-Hash: <VORGAENGER-HASH>\n\n' % (postfach, art) + body + '<SIGNATUR>\n')
    return path


def commit_text(path, inst='Test_1', subject='post/tool_master <NNN>: t'):
    open(path, 'w', encoding='utf-8').write('%s\n\nInstanz: %s\n' % (subject, inst))
    return path
