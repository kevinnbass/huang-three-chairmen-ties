"""Rows for the card sets: every number a card prints comes from here, read from the streams' rows/ tables.

ROWS_ROOT (env NV13_ROWS) holds money/rows, lobbying/rows, ties/ads_key/rows, ties/committees/rows (in the repository: data/rows/<stream>).
"""
import csv, os, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS_ROOT = os.environ.get('NV13_ROWS', os.path.dirname(HERE))
STREAMS = {'money': 'money/rows', 'lobbying': 'lobbying/rows', 'ads': 'ties/ads_key/rows', 'committees': 'ties/committees/rows'}
if 'NV13_ROWS' not in os.environ and os.path.isdir(os.path.join(os.path.dirname(HERE), 'data', 'money', 'rows')):
    # the published repository: data/<stream>/rows
    ROWS_ROOT = os.path.join(os.path.dirname(HERE), 'data')
    STREAMS = {'money': 'money/rows', 'lobbying': 'lobbying/rows', 'ads': 'ads_key/rows', 'committees': 'committees/rows'}
UNITS = ['mast', 'moolenaar', 'crawford']
WHO = {
    'mast': dict(name='Rep. Brian Mast', short='Mast', party='R-Fla.', district='FL-21', chair='House Foreign Affairs Committee',
                 chair_short='Foreign Affairs', bioguide='M001199'),
    'moolenaar': dict(name='Rep. John Moolenaar', short='Moolenaar', party='R-Mich.', district='MI-2',
                      chair='House Select Committee on the Chinese Communist Party', chair_short='the China committee', bioguide='M001194'),
    'crawford': dict(name='Rep. Rick Crawford', short='Crawford', party='R-Ark.', district='AR-1', chair='House Intelligence Committee',
                     chair_short='Intelligence', bioguide='C001087'),
    'all': dict(name='Three House chairmen', short='The three chairmen', party='', district='', chair='', chair_short='', bioguide=''),
}

_cache = {}


def table(stream, name):
    key = (stream, name)
    if key not in _cache:
        p = os.path.join(ROWS_ROOT, STREAMS[stream], name + '.tsv')
        if not os.path.exists(p):
            _cache[key] = []
        else:
            # the committees stream writes its tables without CSV quoting (a field may start with a quote mark); the others quote
            q = csv.QUOTE_NONE if stream == 'committees' else csv.QUOTE_MINIMAL
            with open(p, newline='') as f:
                _cache[key] = list(csv.DictReader(f, delimiter='\t', quoting=q))
    return _cache[key]


def rows(stream, name, **where):
    out = []
    for r in table(stream, name):
        ok = True
        for k, v in where.items():
            rv = r.get(k, '')
            if callable(v):
                ok = v(rv)
            elif isinstance(v, (list, tuple, set)):
                ok = rv in v
            else:
                ok = rv == v
            if not ok:
                break
        if ok:
            out.append(r)
    return out


def one(stream, name, **where):
    r = rows(stream, name, **where)
    if len(r) != 1:
        raise LookupError('%s/%s %r: %d rows' % (stream, name, where, len(r)))
    return r[0]


def num(v):
    return float(v) if v not in ('', None) else 0.0


def gifts(unit):
    """Counted employee gifts, (date, usd, person_id, committee, committee_kind)."""
    return [(r['date'], num(r['usd']), r['person_id'], r['committee'], r['committee_kind'])
            for r in rows('money', 'employee_gifts', unit=unit, kind='employee_gift', side='anthropic', status='found')]


def total(unit):
    return one('money', 'employee_totals', unit=unit, kind='employee_total')


def stream_ready(stream):
    return os.path.exists(os.path.join(ROWS_ROOT, os.path.dirname(STREAMS[stream]), 'DONE'))


def for_unit(stream, name, unit, shared=True, **where):
    """Rows naming the unit among space-separated units (e.g. "mast moolenaar crawford"); with shared, also rows for 'all' or blank."""
    out = []
    for r in rows(stream, name, **where):
        toks = (r.get('unit') or '').split()
        if unit in toks or (shared and (not toks or toks == ['all'])):
            out.append(r)
    return out

def saved_text(stream, relpath):
    """Round 27: a saved source's text (the stream's raw/ folder, beside its rows/), whitespace made single, for a card's gloss that
    rests on the source's own words (DESIGN_NOTE round 22 rule 2: describe a source from its own text)."""
    import re as _re
    p = os.path.join(ROWS_ROOT, STREAMS[stream].rsplit('/', 1)[0], 'raw', relpath)
    return _re.sub(r'\s+', ' ', open(p, encoding='utf-8', errors='replace').read())
