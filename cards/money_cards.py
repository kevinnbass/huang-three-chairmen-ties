"""Cards drawn from the money and lobbying rows: the dot timeline, the list, the lobbying grid, how common, who gave."""
import csv, os, math, collections
from datetime import date, timedelta
import data as D
from kit import *

MONEY_RAW = os.path.join(D.ROWS_ROOT, 'money', 'raw')


def house_totals():
    """{bioguide: usd} for every serving House member (zeros included), from the counted lines and the roster."""
    ros = []
    with open(os.path.join(MONEY_RAW, 'congress', 'roster_serving.csv'), newline='') as f:
        lines = [l for l in f if not l.startswith('#')]
    for r in csv.DictReader(lines):
        if r['chamber'] in ('H', 'House', 'house') and r['member_bioguide'] != 'VACANT':
            ros.append(r['member_bioguide'])
    tot = dict.fromkeys(ros, 0.0)
    with open(os.path.join(MONEY_RAW, 'fec', 'all_members', 'counted_lines.tsv'), newline='') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            if r['bioguide'] in tot:
                tot[r['bioguide']] += float(r['usd'])
    return tot


def jfc_not_on_own(unit=None):
    """Employees' gifts given to a chairman's joint fundraising committee that are on none of his own committees' reports by the
    end of the records (Oct. 14, 2026): {unit: (given_to_jfc, not_on_own, still_held)} from where_it_went.tsv, asserted against
    employee_totals' jfc_reached_own_committees_usd (story reader 6 #3: a total that includes this money must not say "reached")."""
    out = {}
    for k in D.UNITS:
        rs = [r for r in D.rows('money', 'where_it_went', unit=k, kind='jfc_reach') if r['usd']]
        given = sum(D.num(r['usd']) for r in rs)
        reached = sum(D.num(r['reached_own_committees_usd'] or 0) for r in rs)
        assert abs(reached - D.num(D.total(k)['jfc_reached_own_committees_usd'] or 0)) < 0.01, k
        held = sum(D.num(r['usd']) - D.num(r['reached_own_committees_usd'] or 0) for r in rs if r['status'].startswith('not_public'))
        out[k] = (given, given - reached, held)
    return out if unit is None else out[unit]


def densest_window(g, days=21):
    """The window of at most `days` days holding the most dollars: (first, last, usd, n)."""
    g = sorted(g)
    best = None
    for i, (d0, *_rest) in enumerate(g):
        a = D2(d0)
        s, n, last = 0.0, 0, d0
        for d1, v, *_ in g[i:]:
            if (D2(d1) - a).days < days:
                s += v
                n += 1
                last = d1
        if best is None or s > best[2]:
            best = (d0, last, s, n)
    return best


def D2(iso):
    y, m, d = (int(x) for x in iso[:10].split('-'))
    return date(y, m, d)


def span_text(a, b):
    if a == b:
        return dfmt(a)
    A, B = D2(a), D2(b)
    if A.year == B.year and A.month == B.month:
        return '%s %d–%d, %d' % (MONTHS[A.month - 1], A.day, B.day, A.year)
    if A.year == B.year:
        return '%s–%s, %d' % (dfmt(a, False), dfmt(b, False), A.year)
    return '%s–%s' % (dfmt(a), dfmt(b))


def days_between(a, b):
    return (D2(b) - D2(a)).days + 1


def chip_bills(unit):
    """The member's bills that a lobbying report filed for Anthropic or Nvidia names, with his role."""
    out = []
    for r in D.rows('lobbying', 'bills', unit=unit, kind='bill_role'):
        if D.num(r['reports_anthropic']) or D.num(r['reports_nvidia']):
            out.append(r)
    return out


def reports_naming(unit, side, bill=None):
    rs = D.rows('lobbying', 'reports_naming_bills', unit=unit, side=side, status='found')
    if bill:
        rs = [r for r in rs if r['bill'] == bill]
    return rs


def votes(unit):
    return D.rows('lobbying', 'committee_actions', unit=unit, kind='committee_vote_record')
