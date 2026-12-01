"""Test helpers for the checks (maintained by integrity-keeper). Standard library only."""
import contextlib
import importlib.util
import io
import os
import subprocess
import tempfile

CHECKS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(filename):
    """Import a check script by file name (names with hyphens cannot be imported normally)."""
    spec = importlib.util.spec_from_file_location(filename.replace("-", "_").replace(".py", ""),
                                                  os.path.join(CHECKS, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_main(mod, argv):
    """Run mod.main(argv); return (exit code, printed text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = mod.main(argv)
    return code, buf.getvalue()


class Repo:
    """A throw-away git repository."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = self._tmp.name
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")

    def git(self, *args):
        r = subprocess.run(["git", "-C", self.path] + list(args), capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stdout

    def write(self, rel, text):
        full = os.path.join(self.path, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)

    def commit(self, message, files=None, author=None):
        """Write files {rel: text}, commit them with the message; return the short hash."""
        for rel, text in (files or {"f.txt": message}).items():
            self.write(rel, text)
        self.git("add", "-A")
        args = ["commit", "-q", "-m", message]
        if author:
            args += ["--author", "%s <a@example.invalid>" % author]
        self.git(*args)
        return self.git("rev-parse", "--short", "HEAD").strip()

    def cleanup(self):
        self._tmp.cleanup()
