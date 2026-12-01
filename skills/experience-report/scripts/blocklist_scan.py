#!/usr/bin/env python3
"""blocklist_scan.py 0.2 - the shared blocklist code of public_package.py and neyo_inbound.py.

One place for: Unicode NFC, the blocklist files (format of the legacy rules repo .github/oeffentlich.json: "verboten" words, "intern_muster"
regexes, "ausnahmen" per path, "erlaubt" words to skip, plus "ersetzen" pairs), the generic block patterns of a config, and the scanner.
Company, person and place words never live in K4: they come from the file the operator or rule-keeper hands in.
0.2: the config key `allow_exact` (list of {"path", "text"}) lets one exact matched text through in one exact file for the generic
`block_patterns` and the foreign-URL rule (order ops/mail/tool-builder/011, allowance A3); nothing else is let through by it.
This file exists twice, byte for byte: skills/public-package/scripts/ and skills/experience-report/scripts/ (NeYo installs the second
skill without the first); a test in skills/public-package/scripts/tests holds them equal. Change both or neither.
"""
import json
import re
import sys
import unicodedata
import hashlib


def die(msg, code=2):
    print("public_package: " + msg, file=sys.stderr)
    sys.exit(code)


def nfc(text):
    """Unicode NFC: a word typed with a combining diaeresis (NFD) must meet the same word typed as one character."""
    return unicodedata.normalize("NFC", text)


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def is_text(path, data):
    if b"\0" in data[:4096]:
        return False
    return True


def load_blocklists(files):
    words, intern, exceptions, allowed, replace = [], [], {}, set(), []
    for f in files:
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError) as e:
            die("cannot read blocklist %s: %s" % (f, e))
        words += [nfc(w) for w in d.get("verboten", []) if w.strip()]
        intern += [nfc(p) for p in d.get("intern_muster", [])]
        for k, v in d.get("ausnahmen", {}).items():
            exceptions.setdefault(k, []).extend(nfc(x) for x in v)
        allowed |= {nfc(w).lower() for w in d.get("erlaubt", [])}
        replace += [(re.compile(nfc(p)), nfc(r)) for p, r in d.get("ersetzen", [])]
    words = [w for w in words if w.lower() not in allowed]
    return {"words": words, "intern": intern, "exceptions": exceptions, "replace": replace}


class Scanner:
    def __init__(self, cfg, external):
        self.rules = []  # (label, compiled, secret_label)
        for name, pat in cfg.get("block_patterns", {}).items():
            self.rules.append((name, re.compile(pat)))
        for i, w in enumerate(external["words"], 1):
            self.rules.append(("blocklist word #%d" % i, re.compile(r"(?<![\w])" + re.escape(w) + r"(?![\w])", re.I), w))
        for i, p in enumerate(external["intern"], 1):
            self.rules.append(("blocklist pattern #%d" % i, re.compile(p), p))
        self.exceptions = external["exceptions"]
        self.allow_urls = [re.compile(p) for p in cfg.get("allow_urls", [])]
        self.allow_exact = {(nfc(e["path"]), nfc(e["text"])) for e in cfg.get("allow_exact", [])}
        self.warn = [(n, re.compile(p)) for n, p in cfg.get("warn_patterns", {}).items()]

    def scan(self, files, url_check=True):
        """Return (hits, warnings): lists of (path, line_no, label, term_or_None, line_text)."""
        hits, warns = [], []
        for path, data in sorted(files.items()):
            if not is_text(path, data):
                continue
            ex = [e.lower() for e in self.exceptions.get(path, [])]
            for no, line in enumerate(nfc(data.decode("utf-8", errors="replace")).split("\n"), 1):
                for rule in self.rules:
                    label, rx = rule[0], rule[1]
                    term = rule[2] if len(rule) > 2 else None
                    if term is None:  # a generic pattern of the config: every match counts unless allow_exact names it for this file
                        if any((path, m.group(0)) not in self.allow_exact for m in rx.finditer(line)):
                            hits.append((path, no, label, None, line))
                        continue
                    m = rx.search(line)
                    if not m:
                        continue
                    if m.group(0).lower() in ex:
                        continue
                    hits.append((path, no, label, term, line))
                for m in (re.finditer(r"https?://[^\s)>\]\"'`]+", line) if url_check else ()):
                    if (path, m.group(0)) in self.allow_exact:
                        continue
                    if not any(a.search(m.group(0)) for a in self.allow_urls):
                        hits.append((path, no, "foreign URL", None, line))
                for label, rx in self.warn:
                    if rx.search(line):
                        warns.append((path, no, label, None, line))
        return hits, warns


def format_hits(hits, show_terms, limit=400):
    out = []
    for path, no, label, term, line in hits[:limit]:
        extra = ""
        if show_terms:
            extra = "  [%s]" % (term if term else line.strip()[:100])
        out.append("- `%s:%d` %s%s" % (path, no, label, extra))
    if len(hits) > limit:
        out.append("- ... %d more" % (len(hits) - limit))
    return out


