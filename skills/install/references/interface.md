moved from SKILL.md 0.2 draft (K4 07a6af2)

## The version file `agency-install.json` (target root)

One JSON object, English keys:

| Key | Value |
|---|---|
| `source` | the source repo as `owner/name` from `git remote get-url origin` of the source clone (`–` if it has no remote) |
| `commit` | the full hash of the source commit the copy was taken from |
| `commit_time` | the commit time of that commit, Europe/Berlin |
| `rules_version` | the value of the line `Version:` of `AGENTS.md` at that commit |
| `log_state` | the newest `K-NNN` of `CHANGELOG.md` at that commit |
| `installed` | the time of the install, Europe/Berlin, measured by the script |
| `instance` | `--instance` or `–` |
| `options` | `with_rationale` (true/false), `include` (list) |
| `files` | `{ "<target path>": "<sha256 of the bytes>" }` for every file the install brought, the version file excluded |
| `removed_in_source` | paths that an earlier install brought and that the source commit no longer has (kept, never deleted) |

## Interface of `scripts/install.py`

```text
python3 -I skills/install/scripts/install.py apply --source <K4 clone> --target <repo clone> [--rev <rev>]
        [--with-rationale] [--include <path> …] [--dry-run] [--instance <ID> --commit-text <file>] [--tries N]
python3 -I skills/install/scripts/install.py check --source <K4 clone> --target <repo clone> [--rev <rev>]
```

| Argument | Meaning |
|---|---|
| `--source` | the K4 clone; must contain `AGENTS.md` and `skills/` at `--rev` |
| `--target` | a git work tree; not the source, not inside the source (exit 2) |
| `--rev` | source revision, default `HEAD`; the files are read with `git ls-tree -r` / `git show <rev>:<path>`, never from the work tree. The output names the commit and whether it equals `origin/main` of the source clone (a fact, not a stop) |
| `--with-rationale`, `--include` | as in „What is copied“; `--include` of a path that does not exist at `--rev` → exit 2 |
| `--dry-run` | compute and print, write nothing |
| `--instance`, `--commit-text` | commit only the written paths and `agency-install.json` in the target through ~~`agencylib.commit_paths()` (the function of `mail.py commit`)~~ `commit_paths()` of `skills/mail/scripts/mail.py` (the function of `mail.py commit`; install.py imports it from there – no second git implementation), push, read back. Both or none; the commit text's line `Instanz:` must equal `--instance`, else exit 2. With `--commit-text` the target must be on branch `main`, else exit 2 (also with `--dry-run`) |
| `--tries` | push attempts, as in `mail` |

**Overwrite rule** – the script writes a target path only if it does not exist there, or if `agency-install.json` lists it
and the file's current SHA-256 equals the listed one. Every other existing path is a conflict. One conflict → nothing is
written at all (exit 1). A path the earlier install brought and the source no longer has is not deleted (rule 6): it goes to
`removed_in_source`.

The two strict cases – the overwrite rule is taken literally: an existing target path that `agency-install.json` does not
list is a conflict `not brought by install` even if its bytes equal the source; a listed path whose current SHA-256 differs
from the listed one is a conflict `changed in target` even if it now equals the source. A conflict is settled by a human,
never by the script.

A path that comes back – `files` lists only paths of the current source commit. A path an earlier install brought and the
source no longer has moves to `removed_in_source` and stays there while the source lacks it (each `apply` carries the list
on). If the source has the path again later, it leaves `removed_in_source`; the target file, if it is still there, is not
listed in `files` and counts as `not brought by install` – a conflict, nothing is written.

Sync before an apply with commit – `apply` with `--commit-text` and without `--dry-run` first brings the target up to
`origin/main` (`agencylib.sync()`: fetch, own unpushed commits rebased with `--autostash`; a rebase conflict is aborted →
exit 1, nothing written), so the overwrite rule is judged on the state of the server. Without `--commit-text`, and with
`--dry-run`, it does not sync – pull the target yourself first (SKILL.md, procedure step 1). `commit_paths()` syncs once
more right before its commit.

No rewrite when nothing changed – `apply` rewrites `agency-install.json` (with a new `installed`) only when it writes a file
or when one of `source`, `commit`, `options`, `files`, `removed_in_source` differs from the version file in the target. A
second `apply` with the same commit and nothing to write leaves it as it is (`version_file`: `unchanged`, nothing to
commit). A new source commit that changes none of the copied files rewrites it (new `commit`, `commit_time`, `log_state`).

File modes – a written file gets mode 755 if its mode in the source commit is `100755`, every other written file 644. A
file in `unchanged` keeps its mode.

**Output** – one line of JSON. `apply`: `source`, `commit`, `commit_is_origin_main`, `rules_version`, `log_state`,
`would_write` (dry run) or `written`, `unchanged`, `conflicts` (path and reason: `not brought by install` |
`changed in target`), `removed_in_source`, `committed` (`ja` | `nein` | `not asked`), `commits`, `on_server`. An empty list
is printed as an empty list. `check`: `installed_commit`, `source_commit`, `changed_in_source`, `new_in_source`,
`removed_in_source`, `changed_in_target`, `missing_in_target`; no version file → `"installed_commit": null` and exit 1.

Two more keys: `version_file` in every `apply` output – `written` | `unchanged` | `would write` | `would stay` (dry run) |
`not written (conflict)`; `hinweis` when a commit was asked and there is nothing to commit – `nothing to commit` (no path
touched; exit 0 if the target equals `origin/main`, else 1) or the `hinweis` of `commit_paths()` (`nothing to commit in
the given paths`). Without `--commit-text`, `committed` and `on_server` are `not asked` and `commits` is empty. On a
conflict `written` or `would_write` is empty. `check` without a version file also gives `hinweis` (`no
agency-install.json in the target`) and every list empty.

What `check` compares – it takes `with_rationale` and `include` from `options` of the version file; it has no such
arguments of its own. An include path that no longer exists at `--rev` is not exit 2 here: its files count as
`removed_in_source`. Exit 0 = all five lists are empty – also when `installed_commit` differs from `source_commit` (a newer
source commit that changed none of the copied files). A path in `removed_in_source` keeps `check` at exit 1 while the
source lacks it.

**Exit codes** – 0 done (apply: written or nothing to do, and on the server when a commit was asked; check: copy equals the
source) · 1 conflict, not on the server, or (check) the copy differs or is missing · 2 wrong usage, nothing done.
