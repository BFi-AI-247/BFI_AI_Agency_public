#!/usr/bin/env python3
"""weights.py 0.3.1 – the one factor table and the weighting of the skills `sign` and `run-cost` (maintainer: token-meter).

Taken over from legacy-rules-repo token-meter/lauf_messung.py 0.3.3 (FAKTOREN, gewichten, antworten_lesen); the numbers are
unchanged. `run-cost` imports this file; there is no second factor table.

Unit input = 1. Per model: input price USD per million tokens and the factors cache write 5 min, cache write 1 h, cache read,
output = price / input price. Key = part of the model id (field message.model), e.g. "sonnet-5-5" in "claude-sonnet-5-5".
Price list: https://platform.claude.com/docs/en/about-claude/pricing, fetched 2026-11-25 20:09 CET by
Token_Meter_Lauf_20261125-200639 (run AgencyRun-20261125-2005; one fetch approved by the operator, 25.11.2026 19:53:
"Freigabe für Kostenabruf für Toolkeeper."; post/token_meter/017). Earlier fetches: 2026-11-20 15:08 CET (first table, operator
20.11.2026 13:34: "Eingabe = 1 ist ok.") and 2026-11-20 before 16:08 CET (no change). All other rows were checked against the
2026-11-25 fetch: unchanged. A model missing here is "not weighted – model unknown", never a guessed factor.
Fallback model claude-opus-5 (run 005; SKILL.md Gotcha 5): factors since 0.2 from the price list row "Claude Opus 5" (input 5,
5 min write 6.25, 1 h write 10, cache read 0.50, output 25 USD/MTok). The page gives no API model ids; the id `claude-opus-5` is
the one seen in the field message.model of the agent file of run 005. Because "opus-5" is part of "claude-opus-5-5", a key only
matches when no "-<one or two digits>" follows it (model_key); other ids of the Opus 5 family stay unknown until their row exists.
"""
import re
import json
from collections import Counter
from datetime import datetime, timezone

PRICE_LIST = 'https://platform.claude.com/docs/en/about-claude/pricing, fetched 2026-11-25 20:09 CET'
FACTORS = {
    'fable-5-2':  {'input_usd': 8,    'cw5': 1.25, 'cw1h': 2, 'cr': 0.025, 'out': 5},
    'mythos-5-2': {'input_usd': 8,    'cw5': 1.25, 'cw1h': 2, 'cr': 0.025, 'out': 5},
    'opus-5-5':   {'input_usd': 4,    'cw5': 1.25, 'cw1h': 2, 'cr': 0.05,  'out': 5},
    'opus-5':     {'input_usd': 5,    'cw5': 1.25, 'cw1h': 2, 'cr': 0.1,   'out': 5},   # id claude-opus-5 (Opus 5, not 5.5)
    'sonnet-5-5': {'input_usd': 2,    'cw5': 1.25, 'cw1h': 2, 'cr': 0.05,  'out': 5},
    'haiku-5-5':  {'input_usd': 0.10, 'cw5': 1.25, 'cw1h': 2, 'cr': 0.1,   'out': 5},
}
HAIKU_LONG_USD = 0.50      # Haiku 5.5: input price when one request's prompt (input + cache write + cache read) exceeds
HAIKU_LONG_LIMIT = 100000  # 100,000 tokens; the factors stay the same, only the USD cost changes
FIELDS = ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'output_tokens')
LARGE_WRITE = 100000       # cache write of one answer from which it counts as "large" (pause note, hints)
PAUSE_MIN = 60             # minutes without an answer after which a large cache write is noted "after pause" (Gotcha 2)


def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else 0


def model_key(model):
    """(key, factors) for a model id, or (None, None) if the model is not in FACTORS.
    The key must not be followed by "-<one or two digits>" (so "opus-5" does not match "claude-opus-5-5" or a future
    "claude-opus-5-6"; a date suffix like "-20261001" is allowed)."""
    for k, v in FACTORS.items():
        if model and re.search(re.escape(k) + r'(?!-\d{1,2}(?!\d))', model):
            return k, v
    return None, None


def utc(t):
    try:
        return datetime.fromisoformat((t or '').replace('Z', '+00:00'))
    except ValueError:
        return None


def read_answers(path):
    """Answers of a session or agent file in the order they first appear: per message.id the last usage counts
    (the lines of one answer carry the same usage); model '<synthetic>' does not count.
    Returns a list of {'id', 'u', 'model', 't0', 't1'} and the timestamp of the last line."""
    seen, last = {}, None
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if not isinstance(d, dict):
                continue
            if d.get('timestamp'):
                last = d['timestamp']
            m = d.get('message')
            if not (isinstance(m, dict) and m.get('role') == 'assistant' and isinstance(m.get('usage'), dict)):
                continue
            if m.get('model') == '<synthetic>':
                continue
            k = m.get('id') or d.get('uuid')
            if k in seen:
                seen[k].update(u=m['usage'], model=m.get('model'), t1=d.get('timestamp') or seen[k]['t1'])
            else:
                seen[k] = {'id': k, 'u': m['usage'], 'model': m.get('model'), 't0': d.get('timestamp'), 't1': d.get('timestamp')}
    return list(seen.values()), last


def compaction_marks(path):
    """Lines whose top-level field marks a compaction (subtype "compact_boundary" or isCompactSummary true).
    The field format is an assumption: in the session files checked on 2026-11-25 (run AgencyRun-20261125-1501, six files,
    no compacted session among them) no such top-level field was found. No mark does not prove there was no compaction;
    the reliable sign is that the file no longer continues the previous row."""
    n, first = 0, None
    try:
        with open(path, encoding='utf-8') as f:
            for line in f:
                if 'ompact' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict) and (d.get('subtype') == 'compact_boundary' or d.get('isCompactSummary') is True):
                    n += 1
                    first = first or d.get('timestamp')
    except OSError:
        pass
    return n, first


def compaction_info(path):
    """Compaction marks of a session or agent file and where the file starts (0.3; Secretary_1 finding ops/mail/token-meter/021:
    after a compaction the same file holds only the lines from the compaction on – the older lines are gone).
    Returns {'marks': n, 'first': timestamp of the first mark|None, 'last': timestamp of the last mark|None,
    'first_ts': timestamp of the first record that has one|None, 'at_start': True if that first record is itself a mark,
    'boundaries': n} (0.3.1, order ops/mail/token-meter/023: `boundaries` counts only the records with subtype
    "compact_boundary" – the summary records of the same compactions (isCompactSummary true) are not counted a second time;
    it is the number sign.py uses for K).
    A mark = a record with subtype "compact_boundary" or isCompactSummary true (same assumption as compaction_marks; `marks`
    keeps this meaning – it decides only whether a file restarted at a compaction)."""
    info = {'marks': 0, 'first': None, 'last': None, 'first_ts': None, 'at_start': False, 'boundaries': 0}
    try:
        with open(path, encoding='utf-8') as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(d, dict):
                    continue
                mark = d.get('subtype') == 'compact_boundary' or d.get('isCompactSummary') is True
                ts = d.get('timestamp')
                if ts and info['first_ts'] is None:
                    info['first_ts'] = ts
                    info['at_start'] = bool(mark)
                if d.get('subtype') == 'compact_boundary':
                    info['boundaries'] += 1
                if mark:
                    info['marks'] += 1
                    info['first'] = info['first'] or ts
                    info['last'] = ts or info['last']
    except OSError:
        pass
    return info


def raw(answers):
    """Raw values (cumulative) of a list of answers."""
    r = {'requests': len(answers), 'input': 0, 'cw': 0, 'cw5': 0, 'cw1h': 0, 'cr': 0, 'out': 0}
    for a in answers:
        u = a['u']
        cc = u.get('cache_creation') if isinstance(u.get('cache_creation'), dict) else {}
        r['input'] += num(u.get('input_tokens'))
        r['cw'] += num(u.get('cache_creation_input_tokens'))
        r['cr'] += num(u.get('cache_read_input_tokens'))
        r['out'] += num(u.get('output_tokens'))
        r['cw5'] += num(cc.get('ephemeral_5m_input_tokens'))
        r['cw1h'] += num(cc.get('ephemeral_1h_input_tokens'))
    return r


def weigh(answers):
    """Weights each answer with the factors of its own model.

    Returns {'weighted': int|None, 'upper': bool, 'low': int, 'high': int, 'usd': float|None, 'unknown': {model: answers},
    'empty': {model: answers}, 'models': Counter}.
    - weighted: sum over the answers of known models; None if no answer with tokens has a known model.
    - upper: part of the cache write has no 5 min / 1 h split → counted as 1 hour (factor 2), the number is an upper bound;
      low/high give the span.
    - unknown: answers with tokens whose model has no factors – not weighted, not in the number (never guessed).
    - empty: answers without any token (all four values 0) – counted as requests, weigh 0, block nothing (E-006)."""
    low = high = usd = 0.0
    upper, known = False, 0
    unknown, empty, models = Counter(), Counter(), Counter()
    for a in answers:
        u, mod = a['u'], a.get('model')
        models[mod or '?'] += 1
        i, cw, cr, out = (num(u.get(x)) for x in FIELDS)
        if i + cw + cr + out == 0:
            empty[mod or '?'] += 1
            continue
        key, f = model_key(mod)
        if f is None:
            unknown[mod or '?'] += 1
            continue
        known += 1
        cc = u.get('cache_creation') if isinstance(u.get('cache_creation'), dict) else {}
        c5, c1 = num(cc.get('ephemeral_5m_input_tokens')), num(cc.get('ephemeral_1h_input_tokens'))
        rest = max(cw - c5 - c1, 0)
        if rest:
            upper = True
        fixed = i + c5 * f['cw5'] + c1 * f['cw1h'] + cr * f['cr'] + out * f['out']
        lo, hi = fixed + rest * f['cw5'], fixed + rest * f['cw1h']
        low += lo
        high += hi
        price = HAIKU_LONG_USD if key == 'haiku-5-5' and i + cw + cr > HAIKU_LONG_LIMIT else f['input_usd']
        usd += hi * price / 1e6
    res = {'upper': upper, 'low': round(low), 'high': round(high), 'unknown': dict(unknown), 'empty': dict(empty),
           'models': models, 'known_answers': known}
    if known == 0:
        res.update(weighted=None, usd=None)
    else:
        res.update(weighted=round(high), usd=round(usd, 4))
    return res


def weigh_sums(model, inp, cw, cr, out):
    """Weighting of the five sums of explain-usage (app chat): no split of the cache write → upper bound (all 1 hour).
    Returns the same fields as weigh(); weighted None if the model is unknown."""
    key, f = model_key(model)
    if f is None:
        return {'weighted': None, 'upper': True, 'low': None, 'high': None, 'usd': None, 'unknown': {model or '?': 1},
                'empty': {}, 'models': Counter({model or '?': 1}), 'known_answers': 0}
    lo = inp + cw * f['cw5'] + cr * f['cr'] + out * f['out']
    hi = inp + cw * f['cw1h'] + cr * f['cr'] + out * f['out']
    return {'weighted': round(hi), 'upper': True, 'low': round(lo), 'high': round(hi), 'usd': round(hi * f['input_usd'] / 1e6, 4),
            'unknown': {}, 'empty': {}, 'models': Counter({model: 1}), 'known_answers': 1}


def pauses(answers, start=0):
    """Answers from index `start` on that come more than PAUSE_MIN minutes after the previous answer and carry a large
    cache write (Gotcha 2, IDD_Paket_2 post/tool_master/048): list of (index, minutes). Whether the 1-hour assumption is
    the cause is not known; the note only marks the row."""
    out = []
    for n in range(max(start, 1), len(answers)):
        a, b = answers[n - 1], answers[n]
        t_prev, t_this = utc(a.get('t1') or a.get('t0')), utc(b.get('t0'))
        if t_prev is None or t_this is None:
            continue
        minutes = (t_this - t_prev).total_seconds() / 60
        if minutes > PAUSE_MIN and num(b['u'].get('cache_creation_input_tokens')) >= LARGE_WRITE:
            out.append((n, round(minutes)))
    return out


def dots(n):
    """German thousands separator: 1234567 → 1.234.567."""
    return '{:,}'.format(int(n)).replace(',', '.')


if __name__ == '__main__':
    print(json.dumps({'price_list': PRICE_LIST, 'factors': FACTORS}, indent=1))
