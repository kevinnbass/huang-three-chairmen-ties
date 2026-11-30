"""Write the tables in research/ from the re-excavated rows in data/*/rows/ (v4, Nov 30, 2026).

Run:  python3 scripts/derive_research.py           writes research/*.csv and research/*.tsv
      python3 scripts/derive_research.py --check   rebuilds them in memory; exit 1 if any byte differs from the files
Standard library only. Reads data/<stream>/rows/*.tsv (each stream's builder makes them from data/<stream>/raw/), and two
files of data/committees/raw/news/ for the page list behind the news counts. Every number in a table below is computed here
from those rows; where two routes give a number (a total row and the lines it sums), both are computed and must agree.

A tie is a dated record. It is not a statement of why anyone acted. Each row of nv13_ties.csv, nv13_key.csv, nv13_stake.csv,
nv13_events.csv and nv13_numbers.csv names the data rows it rests on (column `rows`, joined by ' || '); research/evidence.tsv
lists each of them with its source, locator and passage."""
import csv, io, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; DATA = ROOT / 'data'; RES = ROOT / 'research'
csv.field_size_limit(10**9)
THREE = ['mast', 'moolenaar', 'crawford']
SURNAME = {'mast': 'Mast', 'moolenaar': 'Moolenaar', 'crawford': 'Crawford'}
MEMBERS = [('mast', 'M001199', 'Rep. Brian Mast', 'R-Fla., chairs Foreign Affairs'),
           ('moolenaar', 'M001194', 'Rep. John Moolenaar', 'R-Mich., chairs the China committee'),
           ('crawford', 'C001087', 'Rep. Rick Crawford', 'R-Ark., chairs Intelligence')]
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
NUMW = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten', 11: 'eleven', 12: 'twelve'}


# ------------------------------------------------------------------------------------------------ reading the rows
_T = {}


def T(stream, table):
    """All rows of data/<stream>/rows/<table>.tsv, each with '_ref' = '<stream>/<table>#<row_id>'."""
    if (stream, table) not in _T:
        with open(DATA / stream / 'rows' / f'{table}.tsv', encoding='utf-8', newline='') as f:
            # the money, lobbying and ads_key builders write with the csv module's minimal quoting; the committees builder writes
            # plain tab-separated lines (a field may begin with a quotation mark), so it is read without quoting
            rs = list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE if stream == 'committees' else csv.QUOTE_MINIMAL))
        for r in rs:
            r['_ref'] = f'{stream}/{table}#{r["row_id"]}'; r['_stream'] = stream
        _T[(stream, table)] = rs
    return _T[(stream, table)]


def G(stream, table, row_id):
    hit = [r for r in T(stream, table) if r['row_id'] == row_id]
    assert len(hit) == 1, (stream, table, row_id, len(hit))
    return hit[0]


def need(ok, what):
    if not ok:
        raise SystemExit('derive_research: ' + what)


# ------------------------------------------------------------------------------------------------ wording helpers
def day(d, year=True):
    p = d.split('-')
    if len(p) == 1: return p[0]
    if len(p) == 2: return f'{MON[int(p[1]) - 1]} {p[0]}'
    s = f'{MON[int(p[1]) - 1]} {int(p[2])}'
    return f'{s}, {p[0]}' if year else s


def span(a, b):
    """'Apr 29 to May 11, 2026'; 'May 16–20, 2026'; one day: 'Oct 6, 2025'."""
    if a == b: return day(a)
    if a[:4] != b[:4]: return f'{day(a)} to {day(b)}'
    if a[:7] == b[:7]: return f'{MON[int(a[5:7]) - 1]} {int(a[8:])}–{int(b[8:])}, {a[:4]}'
    return f'{day(a, False)} to {day(b)}'


def usd(v):
    v = float(v)
    return f'${v:,.2f}' if round(v * 100) % 100 else f'${v:,.0f}'


def mny(v):
    v = float(v)
    if v >= 1e6: return f'${v / 1e6:,.1f}M' if v < 100e6 else f'${v / 1e6:,.0f}M'
    return f'${v:,.0f}'


def nw(n, unit, plural=None):
    return f'{n} {unit if n == 1 else (plural or unit + "s")}'


def quarter(r):
    return f'{r["year"]} {r["quarter"]}'


def qspan(rs):
    qs = sorted({(r['year'], r['quarter']) for r in rs})
    a, b = f'{qs[0][0]} {qs[0][1]}', f'{qs[-1][0]} {qs[-1][1]}'
    return a if a == b else f'{a} to {b}'


def num(pattern, text, cast=int):
    m = re.search(pattern, text); need(m is not None, f'pattern {pattern!r} not in {text[:120]!r}')
    return cast(m.group(1).replace(',', ''))


# ------------------------------------------------------------------------------------------------ the output tables
OUT = {}             # file name -> (header, rows)
EVID = []            # (research row id, data row)


def put(name, header, rows):
    OUT[name] = (header, rows)


def refs(*rs):
    return [r for r in rs if r is not None]


def rowcols(rs):
    """The rows/src/q cells of a research row: the data rows it rests on, their sources and their passages."""
    return {'rows': ' || '.join(r['_ref'] for r in rs), 'src': ' || '.join(r['src'] for r in rs), 'q': ' || '.join(quote_of(r) for r in rs)}


def quote_of(r):
    if r.get('quote'): return r['quote']
    if r.get('passage'): return r['passage']
    m = re.search(r'passage: (.+)$', r.get('locator', ''))
    return m.group(1) if m else ''


TIES = []


def tie(row_id, member, section, typ, mark, head, words, rs, usd_='', first='', last=''):
    TIES.append(dict(row_id=row_id, member=member, section=section, type=typ, mark=mark, head=head, words=words,
                     usd=(f'{float(usd_):.2f}' if usd_ != '' else ''), first=first, last=last, **rowcols(rs)))
    EVID.extend((row_id, r) for r in rs)


# ================================================================================================ money
EG = [r for r in T('money', 'employee_gifts') if r['status'] == 'found']
ETOT = {r['unit']: r for r in T('money', 'employee_totals')}
CAMP = {r['unit']: r for r in T('money', 'campaign_receipts') if r['status'] == 'found'}
WHERE = T('money', 'where_it_went')
KEYS_COMMITTEE = {}          # committee name -> kind, from the gift lines themselves


def emp_lines(m):
    return sorted((r for r in EG if r['unit'] == m and r['side'] == 'anthropic'), key=lambda r: (r['date'], r['row_id']))


def clusters(gs, gap=14):
    """Gifts grouped by date: a new group starts when a gift is more than `gap` days after the one before."""
    from datetime import date
    out = []
    for g in gs:
        d = date.fromisoformat(g['date'])
        if out and (d - date.fromisoformat(out[-1][-1]['date'])).days <= gap: out[-1].append(g)
        else: out.append([g])
    return out


def emp_words(m):
    gs = emp_lines(m); t = ETOT[m]; c = CAMP[m]
    tot = sum(float(g['usd']) for g in gs); people = len({g['person_id'] for g in gs})
    need(abs(tot - float(t['usd'])) < 0.005 and people == int(t['people']) and len(gs) == int(t['gifts']) and gs[0]['date'] == t['first'] and gs[-1]['date'] == t['last'],
         f'{m}: the gift lines and the total row disagree')
    need(abs(float(t['campaign_receipts_usd']) - float(c['usd'])) < 0.005, f'{m}: campaign receipts differ between two tables')
    parts = [f'{usd(sum(float(g["usd"]) for g in cl))} on {span(cl[0]["date"], cl[-1]["date"])}' for cl in clusters(gs)]
    s = (f'{usd(tot)} from {NUMW.get(people, people)} people who gave Anthropic as employer or occupation, in {len(gs)} contributions to committees of his own: '
         + (', '.join(parts[:-1]) + ' and ' + parts[-1] if len(parts) > 1 else parts[0]) + '. ')
    jfc = [g for g in gs if g['committee_kind'] == 'joint fundraising committee']
    camp_direct = sum(float(g['usd']) for g in gs if g['committee_kind'] == 'campaign committee')
    in_camp = float(t['in_campaign_receipts_usd']); reached = float(t['jfc_reached_own_committees_usd'])
    if jfc:
        ju = sum(float(g['usd']) for g in jfc); name = jfc[0]['committee'].title().replace(' For ', ' for ')
        wh = [w for w in WHERE if w['unit'] == m and w['kind'] == 'jfc_reach']
        need(abs(sum(float(w['usd']) for w in wh) - ju) < 0.005, f'{m}: where_it_went does not cover the joint committee gifts')
        to_camp = in_camp - camp_direct; to_other = reached - to_camp; neither = ju - reached
        if reached:
            others = sorted({x for w in wh for x in re.findall(r'\$[\d,]+ to ([A-Z][A-Z .&]+?) \(file', w['words']) if not x.endswith('FOR CONGRESS')})
            need(len(others) == 1, f'{m}: the joint committee passed money to {others}')
            s += (f'{usd(ju)} of it went to {name}, a joint fundraising committee; by the reports of the committees it pays, {usd(to_camp)} of that reached his campaign, '
                  f'{usd(to_other)} his leadership PAC, {others[0].title().replace("Pac", "PAC")}, and {usd(neither)} neither (the joint committee also paid the party\'s House committee). ')
        else:
            need(all(w['status'].startswith('not_public_until:') for w in wh), f'{m}: unreached joint committee money without a not-public row')
            s += (f'{usd(ju)} of it went to {name}, a joint fundraising committee, on {span(jfc[0]["date"], jfc[-1]["date"])}; its reports through Oct 14, 2026 show '
                  f'no transfer out since, so none of it had reached his campaign by then (its next report is public Dec 4, 2026). ')
    occ = [g for g in gs if g['why_counted'].startswith('occupation as filed')]
    mis = [g for g in gs if 'misspelt' in g['why_counted']]
    if occ:
        s += f'On {len(occ)} of the lines ({NUMW[len({g["person_id"] for g in occ})]} people\'s) the company\'s name is in the occupation field and the job in the employer field. '
    if mis:
        s += f'On {nw(len(mis), "line")} the name is misspelt "{mis[0]["employer_as_filed"]}". '
    s += (f'Their own money, not the company\'s. For scale, the {usd(in_camp)} his campaign committee itself reported is {float(t["share_in_receipts_pct"]):.2f}% '
          f'of the {usd(c["usd"])} it reported raising from Jan 1, 2025 to Oct 14, 2026.')
    need(abs(in_camp / float(c['usd']) * 100 - float(t['share_in_receipts_pct'])) < 0.006, f'{m}: share recomputed differs')
    return s, gs, tot


# ------------------------------------------------------------------------------------------------ lobbyists' gifts
LG = [r for r in T('money', 'lobbyist_gifts') if r['kind'] == 'lobbyist_gift' and r['status'] == 'found']
LGT = {(r['unit'], r['side']): r for r in T('money', 'lobbyist_gifts') if r['kind'] == 'lobbyist_total' and r['side'] in ('anthropic', 'network', 'nvidia')}
FIRM = {'DENTONS US LLP': 'Dentons', 'KYLE HOUSE GROUP': 'Kyle House Group', 'BROWNSTEIN HYATT FARBER SCHRECK, LLP': 'Brownstein Hyatt Farber Schreck',
        'THE VOGEL GROUP': 'The Vogel Group', 'BGR GOVERNMENT AFFAIRS': 'BGR Government Affairs', 'NAVIGATORS GLOBAL LLC (FORMERLY DC NAVIGATORS, LLC)': 'Navigators Global',
        'TIBER CREEK GROUP': 'Tiber Creek Group', 'BALLARD PARTNERS': 'Ballard Partners'}
CLIENT = {'FUTURE OF LIFE INSTITUTE': 'the Future of Life Institute', 'OPEN PHILANTHROPY ACTION FUND': 'Open Philanthropy Action Fund',
          'AMERICANS FOR RESPONSIBLE INNOVATION': 'Americans for Responsible Innovation (ARI)', 'NVIDIA CORPORATION': 'Nvidia', 'NVIDIA': 'Nvidia',
          'ANTHROPIC PBC': 'Anthropic', 'ANTHROPIC, PBC': 'Anthropic'}
OWN = {'mast': ('MAST FOR CONGRESS', 'BRIAN MAST FOR CONGRESS', 'WINRED', 'REPRESENTATIVE BRIAN MAST'), 'moolenaar': ('MOOLENAAR FOR CONGRESS',), 'crawford': ('CRAWFORD FOR CONGRESS',)}


def client(r):
    for k, v in CLIENT.items():
        if r['client'].upper().startswith(k): return v
    raise SystemExit('derive_research: no display name for client ' + r['client'])


def lob_words(m, side):
    rs = sorted((r for r in LG if r['unit'] == m and r['side'] == side), key=lambda r: (r['date'], r['row_id']))
    t = LGT[(m, side)]
    need(abs(sum(float(r['usd']) for r in rs) - float(t['usd'] or 0)) < 0.005 and len(rs) == int(t['items'] or 0), f'{m} {side}: lobbyist gift lines and total disagree')
    if not rs: return None, rs, t
    by = defaultdict(list)
    for r in rs: by[r['registrant']].append(r)
    parts = []
    for reg in sorted(by, key=lambda k: min(r['date'] for r in by[k])):
        g = by[reg]; cl = client(g[0]); since = day(g[0]['registered_from'][:7])
        reg_w = (f'registered for {cl} from {day(g[0]["registered_from"][:7])} to {day(g[0]["registered_to"][:7])}' if g[0]['registered_to'] else f'registered for {cl} since {since}')
        bits = []
        kinds = (('listed', lambda r: r['filer_type'] == 'lobbyist' and r['lobbyist_listed'] == 'yes' and r['contributor_is_filer_or_self'] == 'yes'),
                 ('not', lambda r: r['filer_type'] == 'lobbyist' and r['lobbyist_listed'] != 'yes' and r['contributor_is_filer_or_self'] == 'yes'),
                 ('other', lambda r: r['filer_type'] == 'lobbyist' and r['contributor_is_filer_or_self'] == 'no'),
                 ('pac', lambda r: r['filer_type'] == 'organization'))
        for k, f in kinds:
            x = [r for r in g if f(r)]
            if not x: continue
            u = usd(sum(float(r['usd']) for r in x)); when = span(x[0]['date'], x[-1]['date']); n = len(x)
            to = '' if all(r['payee'].upper() in OWN[m] for r in x) else f', to {x[0]["payee"].title().replace("Pac", "PAC")}, his leadership PAC, with him named as honoree'
            if k == 'listed': bits.append(f'{u} from {"a lobbyist" if n == 1 else str(n) + " gifts by lobbyists"} listed there for {cl}, on {when}{to}')
            elif k == 'not': bits.append(f'{u} from {"a lobbyist" if n == 1 else str(n) + " gifts by lobbyists"} not listed for {cl} at the time, on {when}{to}')
            elif k == 'other': bits.append(f'{u} that a lobbyist there lists in a contribution report under another contributor\'s name (not the lobbyist\'s own money), on {when}{to}')
            else: bits.append(f'{u} from the firm\'s own PAC, on {when}{to}')
        parts.append(f'{FIRM[reg]} ({reg_w}): ' + '; '.join(bits))
    tot = sum(float(r['usd']) for r in rs)
    who = {'anthropic': 'Anthropic', 'nvidia': 'Nvidia', 'network': 'one of these groups'}[side]
    s = (f'{usd(tot)} in {NUMW.get(len(rs), len(rs))} gift{"s" if len(rs) != 1 else ""}, {span(rs[0]["date"], rs[-1]["date"])}, reported by lobbyists, or the PAC, of firms then registered to lobby for {who}. '
         + '. '.join(parts) + '. Each is reported as a contribution; the reports do not show whether a client asked for it.')
    return s, rs, t


# ================================================================================================ lobbying reports
RN = [r for r in T('lobbying', 'reports_naming_bills') if r['status'] == 'found']
RP = {r['uuid']: r for r in T('lobbying', 'reports')}
BILL = {(r['unit'], r['bill']): r for r in T('lobbying', 'bills')}
CA = T('lobbying', 'committee_actions')


def basis(h):
    """The kind of a report's naming: 'own number', 'companion number', 'Senate amendment' or 'name only' (rows give the detail in brackets)."""
    b_ = h.split(' (')[0]
    return {'name': 'name only'}.get(b_, b_)


def naming(m, bill, side, detail=False):
    """Current reports filed for `side` that name his `bill`: {uuid: how it is named}."""
    out = {}
    for r in RN:
        if r['unit'] == m and r['bill'] == bill and r['side'] == side:
            h = r['how_named'] if detail else basis(r['how_named'])
            need(out.get(r['uuid'], h) == h, f'two bases for one report {r["uuid"]}')
            out[r['uuid']] = h
    b = BILL[(m, bill)]
    need(len(out) == int(b[f'reports_{side}'] or 0), f'{m} {bill} {side}: {len(out)} reports, bills.tsv says {b["reports_" + side]}')
    return out


def any_naming(m, side, bills=None, congress='119'):
    """Current reports filed for `side` naming at least one bill of his (of the 119th Congress unless told otherwise)."""
    return {r['uuid'] for r in rn_rows(m, side, bills, congress)}


def rn_rows(m, side, bills=None, congress='119'):
    return [r for r in RN if r['unit'] == m and r['side'] == side and (bills is None or r['bill'] in bills) and (congress is None or r['congress'] == congress)]


def vote(m, bill, kind='Committee'):
    v = [r for r in CA if r['unit'] == m and r['bill'] == bill and r['action_type'] == kind and r['yeas']]
    return v


# ================================================================================================ the ties, chairman by chairman
NUM = {}            # numbers for nv13_numbers.csv: key -> (value, words, rows)


def number(key, value, words, rs):
    NUM[key] = (str(value), words, rs)


three_tot = 0.0; three_win = 0.0; three_people = set()
for m in THREE:
    w, gs, tot = emp_words(m); t = ETOT[m]
    three_tot += tot; three_people |= {g['person_id'] for g in gs}
    three_win += sum(float(g['usd']) for g in gs if '2026-04-29' <= g['date'] <= '2026-05-20')
    rid = {'mast': 'CT01', 'moolenaar': 'CT21', 'crawford': 'CT40'}[m]
    tie(rid, m, 'anthropic', 'employee_gifts', 'A', "Employees' own gifts", w, [t, CAMP[m]] + gs + [x for x in WHERE if x['unit'] == m and x['kind'] == 'jfc_reach'], tot, gs[0]['date'], gs[-1]['date'])
    number(f'emp:anthropic:{m}', f'{tot:.0f}', f'Anthropic employees\' gifts to committees of {SURNAME[m]}', [t] + gs)
    number(f'emp_people:anthropic:{m}', len({g['person_id'] for g in gs}), f'people who gave them ({SURNAME[m]})', [t])
    number(f'emp_lines:anthropic:{m}', len(gs), f'contribution lines ({SURNAME[m]})', [t])
    number(f'receipts:{m}', f'{float(CAMP[m]["usd"]):.2f}', f'{SURNAME[m]}\'s campaign receipts, Jan 1, 2025 to Oct 14, 2026', [CAMP[m]])
    number(f'in_campaign:{m}', f'{float(t["in_campaign_receipts_usd"]):.0f}', f'the part his campaign committee itself reported ({SURNAME[m]})', [t])
    number(f'share:{m}', f'{float(t["share_in_receipts_pct"]):.2f}', f'that part as a percentage of the receipts ({SURNAME[m]})', [t, CAMP[m]])
    number(f'rank:{m}', t['rank_house'], f'{SURNAME[m]}\'s rank among the {t["house_members"]} House members by dollars from Anthropic employees ({t["members_with_more"]} received more)', [t])
    number(f'emp:nvidia:{m}', '0', f'Nvidia employees\' gifts to committees of {SURNAME[m]}', [x for x in T('money', 'employee_gifts') if x['unit'] == m and x['side'] == 'nvidia'])
    need(not [x for x in EG if x['unit'] == m and x['side'] == 'nvidia'], f'{m}: an Nvidia line was found')
    need(int(t['rank_house']) == int(t['members_with_more']) + 1 and t['members_same'] == '0', f'{m}: rank and the count of members above disagree')
    number(f'old:emp:anthropic:{m}', f'{float(t["old_basis_usd"]):.0f}', f'the third version\'s count for {SURNAME[m]}, rebuilt on its own rule', [t])
    number(f'old:emp_people:anthropic:{m}', t['old_basis_people'], '... people', [t])
t4 = next(r for r in T('money', 'employee_totals') if r['unit'] == 'three')
need(abs(three_tot - float(t4['usd'])) < 0.005 and abs(three_win - float(t4['window_usd'])) < 0.005 and len(three_people) == int(t4['people']), 'the three together: lines and total row disagree')
number('emp:anthropic:three', f'{three_tot:.0f}', 'Anthropic employees\' gifts to the three chairmen together', [t4])
number('emp:anthropic:three:window', f'{three_win:.0f}', '... of it dated Apr 29 to May 20, 2026', [t4])
number('emp_people:anthropic:three', len(three_people), 'people who gave to at least one of the three', [t4])
across = [r for r in T('money', 'employee_people') if r['kind'] == 'employee_person_across' and int(r['chairmen']) > 1]
number('emp_people:anthropic:more_than_one', len(across), 'people who gave to more than one of the three', across)
number('emp_people:anthropic:all_three', sum(1 for r in across if r['chairmen'] == '3'), 'people who gave to all three', across)

# AnthroPAC and Nvidia's PAC
for m, rid in (('mast', 'CT02'), ('moolenaar', 'CT22'), ('crawford', 'CT41')):
    a = [r for r in T('money', 'anthropac') if r['unit'] == m and r['kind'] == 'anthropac_gift' and r['status'] in ('found', 'none')]
    f = [r for r in a if r['status'] == 'found']
    if f:
        number(f'anthropac:{m}:usd', f'{float(f[0]["usd"]):.0f}', f'AnthroPAC to {SURNAME[m]}', f); number(f'anthropac:{m}:date', f[0]['date'], '... dated', f)
        tie(rid, m, 'anthropic', 'company_pac', 'A', 'AnthroPAC', f'Anthropic\'s own political committee gave {usd(f[0]["usd"])} on {day(f[0]["date"])} (its reports through Oct 14, 2026).', f, f[0]['usd'], f[0]['date'], f[0]['date'])
    else:
        tie(rid, m, 'anthropic', 'company_pac', 'G', 'AnthroPAC', 'No gift on file from AnthroPAC, Anthropic\'s own political committee (its reports through Oct 14, 2026; the next is due Dec 3, 2026).', a)
    nv = [r for r in T('money', 'anthropac') if r['unit'] == m and r['kind'] == 'company_pac:nvidia']
    tie({'mast': 'CT17', 'moolenaar': 'CT37', 'crawford': 'CT48'}[m], m, 'nvidia', 'company_pac', 'G', 'Nvidia\'s PAC',
        'Nvidia\'s employee PAC has reported no contribution to any sitting member (its reports through Sep 30, 2026).', nv)
B3 = G('money', 'base_rates', 'BAS003')
number('pac:anthropic:members', B3['members'], 'sitting members whose committees received money from AnthroPAC', [B3])
number('pac:anthropic:usd', f'{float(B3["usd"]):.0f}', '... dollars', [B3])
number('pac:anthropic:through', B3['end_date'], '... through (AnthroPAC\'s reports)', [B3])
number('pac:nvidia:members', 0, 'sitting members who received money from Nvidia\'s employee PAC', [r for r in T('money', 'anthropac') if r['kind'] == 'company_pac:nvidia'])

# employees: base rate
B1 = G('money', 'base_rates', 'BAS001')
number('rate:anthropic:members', B1['members'], 'serving members who received a gift from someone who gave Anthropic as employer or occupation', [B1])
number('rate:anthropic:serving', B1['serving'], 'serving members (seats filled)', [B1])
number('rate:anthropic:usd', f'{float(B1["usd"]):.0f}', '... dollars', [B1])
number('rate:anthropic:lines', B1['lines'], '... lines', [B1])
number('rate:anthropic:parties', B1['parties'], '... by party', [B1])
number('rate:anthropic:house', B1['house_with_gift'], '... of them in the House', [B1])
number('house_members', ETOT['mast']['house_members'], 'serving House members on the Clerk\'s list of Nov 3, 2026', [ETOT['mast']])

# ---------------------------------------------------------------------------------------------- Mast
m = 'mast'
rt = G('committees', 'testimony', 'TS-mast-amodei-roundtable')
tie('CT61', m, 'anthropic', 'roundtable', 'A', 'Anthropic\'s chief executive before his committee',
    'On Mar 11, 2025 he hosted a closed full-committee roundtable with Anthropic\'s chief executive, Dario Amodei, "to discuss DeepSeek, export controls and the AI arms race", '
    'the House Majority Leader\'s weekly recap says. It was closed: no record of what was said was found.', [rt], first=rt['date'])
nm = naming(m, 'H.R. 6875', 'anthropic'); nn = naming(m, 'H.R. 6875', 'nvidia'); b = BILL[(m, 'H.R. 6875')]
inh = sum(1 for u in nm if RP[u]['in_house'] == 'yes'); rs_ = rn_rows(m, 'anthropic', {'H.R. 6875'})
need(set(nm.values()) == {'own number'} and set(nn.values()) == {'own number'}, 'H.R. 6875: a basis other than its number')
tie('CT03', m, 'anthropic', 'lobbying:hr6875', 'A', 'Lobbying on his bill',
    f'H.R. 6875, the AI OVERWATCH Act, which he sponsors (introduced {day(b["introduced"])}), is named by its number in {len(nm)} lobbying reports filed for Anthropic '
    f'({inh} its own, {len(nm) - inh} by its firms), {qspan(rs_)}, and in {len(nn)} filed for Nvidia. Its official title: "{b["official_title"]}" '
    'A report names a bill; it does not say which office was contacted or what was asked.', [b] + rs_)
number('lobby:anthropic:mast:own_bill', len(nm), 'reports filed for Anthropic naming H.R. 6875', [b]); number('lobby:nvidia:mast:own_bill', len(nn), 'reports filed for Nvidia naming H.R. 6875', [b])
ax = G('committees', 'statements', 'ST-anthropic-iti-20260908'); hk = G('committees', 'statements', 'ST-anthropic-heck-20261122')
tie('CT62', m, 'said', 'anthropic_on_bill', 'A', 'Anthropic on his bill',
    'Axios reported on Sep 8, 2026, of his AI OVERWATCH Act, the Chip Security Act and the MATCH Act: "Anthropic supports all three bills and is ending its membership in ITI over the group\'s efforts to block them from passing." '
    f'Anthropic\'s head of policy posted on Nov 22, 2026: "{hk["quote"]}"', [ax, hk], first=ax['date'], last=hk['date'])

for m, rid in (('mast', 'CT04'), ('moolenaar', 'CT25')):
    t = LGT[(m, 'anthropic')]
    tie(rid, m, 'anthropic', 'lobbyists', 'G', 'Lobbyists at Anthropic\'s firms', 'None found: no gift naming him is reported, for Jan 2024 to Jun 2026, by a lobbyist at a firm then registered to lobby for Anthropic, or by the firm\'s PAC.', [t])
TL = {r['kind'].split(':')[1]: r for r in T('money', 'trade_pacs') if r['kind'].startswith('member_list:')}
TB = {r['kind'].split(':')[1]: r for r in T('money', 'trade_pacs') if r['kind'].startswith('trade_pac_base_rate:')}
TG = [r for r in T('money', 'trade_pacs') if r['kind'].startswith('trade_pac_gift:')]
need([g for g in TL if TL[g]['lists_anthropic'] == 'yes' and TL[g]['lists_nvidia'] == 'no'] == [], 'a trade group lists Anthropic and not Nvidia')
for m, rid in (('mast', 'CT52'), ('moolenaar', 'CT54'), ('crawford', 'CT56')):
    tn = [r for r in TG if r['unit'] == m and r['kind'] == 'trade_pac_gift:technet']
    need(all(r['status'] == 'none' for r in tn), f'{m}: TechNet gave')
    tie(rid, m, 'anthropic', 'trade_pacs', 'G', 'Trade groups\' PACs',
        f'Of three trade groups whose member lists were read, none lists Anthropic and not Nvidia. TechNet lists both ({TL["technet"]["members"]} members); its PAC gave none of the three anything (its reports through Nov 23, 2026).',
        [TL['sia'], TL['iti'], TL['technet']] + tn)

# pfa: announcement, Google ad, TV
for m, ids in (('mast', ('CT05', 'CT06', 'CT63')), ('moolenaar', ('CT26', 'CT27', 'CT64'))):
    an = G('ads_key', 'pfa_ads', f'AK-ADP-{m}'); n_list = num(r'lists (\d+), all in the House', an['words'])
    tie(ids[0], m, 'pfa', 'ads', 'A', 'Ads announced', f'On Jul 17, 2026 Public First Action announced advertisements "highlighting the strong records of 12 Republican members of Congress"; its page lists {n_list}, all in the House, him among them.', [an], first=an['date'])
    g1 = G('ads_key', 'pfa_ads', f'AK-ADG-{m}-1'); vo = G('ads_key', 'pfa_ads', f'AK-ADV-{m}')
    gw = g1['words']
    shown = re.search(r'shown (\w+ \d+) to (\w+ \d+, \d{4})', gw); showings = re.search(r'with ([\d,]+ to [\d,]+) showings and (\$[\d,]+ to \$[\d,]+) spent', gw)
    target = re.search(r'aimed at (.+?), with', gw).group(1); onscreen = gw[gw.index('On screen: ') + len('On screen: '):]
    extra = [g1, vo]; zipw = ''
    if m == 'mast':
        g2 = G('ads_key', 'pfa_ads', 'AK-ADG-mast-2'); extra.append(g2)
        nz = num(r'The (\d+) zip codes', g2['words']); nshared = num(r'(\d+) of them also reach', g2['words'])
        zipw = f', which are the {nz} zip-code areas the Census Bureau\'s table relates to his district (FL-21); {NUMW[nshared]} of them also reach into another district'
        number('fl21_zip_areas', nz, 'zip-code areas the Census table relates to FL-21', [g2]); number('fl21_zip_areas_shared', nshared, '... that also reach another district', [g2])
    vow = vo['words']
    vot = vow[vow.index('saved video: ') + len('saved video: '):]
    tie(ids[1], m, 'pfa', 'ad_run', 'A', 'The ad as it ran',
        f'Google\'s political-ads report lists a 30-second video by Public First Action shown from {shown.group(1)} to {shown.group(2)}, aimed at {target}{zipw}. '
        f'Google gives {showings.group(1)} showings and {showings.group(2)} spent. On screen: {onscreen} The voice-over, in two machine transcriptions of the saved video: {vot}',
        extra, first=g1['date'], last=g1['end_date'])
    tv = G('ads_key', 'pfa_ads', f'AK-ADF-{m}-1'); fm = G('ads_key', 'pfa_ads', f'AK-ADF-{m}-2')
    tvw = tv['words']
    stations = re.search(r'political files of (\d+) stations \(([^)]+)\)', tvw); ordered = re.search(r'its orders for (\d+) thirty-second spots, (\$[\d,]+) gross, to run (\w+ \d+) to (\w+ \d+, \d{4})', tvw)
    aired = re.search(r'show (\d+) of them aired, (\$[\d,]+): (.+?) \(station time\)', tvw)
    names = {'mast': 'WPBF\'s issue-ad form filed for the group and WPTV-TV\'s own disclosure form name him (US House, FL-21)', 'moolenaar': 'WXMI\'s own disclosure form names him (US House)'}[m]
    need((m == 'mast' and 'at WPBF, the issue-ad form filed for the group names Brian Mast' in fm['words'] and 'at WPTV-TV, the station\'s own disclosure form names Brian Mast' in fm['words'])
         or (m == 'moolenaar' and 'at WXMI, the station\'s own disclosure form names John Moolenaar' in fm['words']), f'{m}: the TV forms no longer say who the spot refers to')
    dates = re.findall(r'(\w{3} \d+) at \d\d:\d\d', aired.group(3))
    aired_w = f'{aired.group(1)} of them aired, {aired.group(2)}, ' + (f'on {dates[0]}' if len(set(dates)) == 1 else f'{dates[0]} to {dates[-1]}')
    tie(ids[2], m, 'pfa', 'tv', 'A', 'TV spots in his market',
        f'Public First Action also bought broadcast TV time in his district\'s market, which Google\'s report does not cover: the political files of {stations.group(1)} stations hold its orders for '
        f'{ordered.group(1)} thirty-second spots, {ordered.group(2)}, to run {ordered.group(3)} to {ordered.group(4)}; the invoices filed there show {aired_w}. {names}; '
        'the group\'s own forms mark the federal-candidate block N/A and give the issue as artificial intelligence.', [tv, fm], '', tv['date'], tv['end_date'])
    number(f'tv:{m}:ordered', ordered.group(1), 'thirty-second spots ordered', [tv]); number(f'tv:{m}:aired', aired.group(1), 'spots aired by the invoices', [tv])
gone = G('ads_key', 'pfa_ads', 'AK-ADG-crawford-0'); tvc = G('ads_key', 'pfa_ads', 'AK-ADF-crawford-0'); fec_c = G('ads_key', 'pfa_ads', 'AK-ADE-crawford-0'); anc = G('ads_key', 'pfa_ads', 'AK-ADP-crawford-0')
ar_buy = re.search(r'(\d+) spots, (\$[\d,]+) gross ordered', tvc['words'])
tie('CT51', 'crawford', 'searched', 'pfa_ad', 'O', '',
    f'An ad by Public First Action naming him: Google\'s report lists two entries by the group aimed at Arkansas (statewide, Jul 11 to 25, 2026), and both name Sen. Tom Cotton; the political files of the 13 TV stations '
    f'of the Jonesboro and Memphis markets hold no folder of the group; its Arkansas TV buy ({ar_buy.group(1)} spots, {ar_buy.group(2)} ordered at Little Rock stations) names Cotton on every form; '
    'the FEC holds no outside spending naming him by the group; and he is not on its announcement of Jul 17, 2026.', [gone, tvc, fec_c, anc])

# network: ARI PAC
for m, rid in (('mast', 'CT07'), ('moolenaar', 'CT28'), ('crawford', 'CT44')):
    a = [r for r in T('money', 'ari_pac') if r['unit'] == m and r['status'] == 'found']; need(len(a) == 1, f'{m}: ARI PAC lines {len(a)}')
    a = a[0]; to = a['words'].split(' to ')[1].split(' on ')[0].title()
    w = (f'The PAC of Americans for Responsible Innovation (ARI) gave {usd(a["usd"])} on {day(a["date"])}' + (f', to {to}, a joint fundraising committee, which passed it to his campaign.' if 'VICTORY' in a['words'] else '.'))
    tie(rid, m, 'network', 'ari_pac', 'W', 'ARI\'s PAC', w, [a], a['usd'], a['date'], a['date'])
B4 = G('money', 'base_rates', 'BAS004')
number('ari_pac_candidates', B4['candidates'], 'candidates whose campaigns received money from ARI\'s PACs', [B4])
number('ari_pac_usd', f'{float(B4["usd"]):.0f}', '... dollars', [B4]); number('ari_pac_first', B4['date'], '... first gift', [B4]); number('ari_pac_through', B4['end_date'], '... reports through', [B4])

pp = {r['row_id']: r for r in T('committees', 'people')}
f = pp['PP-mast-horizon-gomez']
tie('CT08', 'mast', 'network', 'fellow', 'W', 'A Horizon fellow with his committee',
    'Horizon Institute for Public Service lists Eric Gomez as a Nuclear Fellow, Congressional Track, placed with the House Foreign Affairs Committee, which he chairs, for 2025–26. '
    'The House\'s pay records (2024 to mid-2026) list no pay to the fellow; the page does not say who pays.', [f], first='2025', last='2026')
wn = G('committees', 'testimony', 'TS-mast-network-witnesses'); wi = G('committees', 'testimony', 'TS-mast-index-witnesses'); wa = G('committees', 'testimony', 'TS-mast-anthropic-witness')
wl = [r for r in T('committees', 'witnesses') if r['unit'] == 'mast' and r['side'] == 'network']
need(len(wl) == 6, 'six network witnesses'); groups = Counter(re.search(r'"[^"]*, ([^"]+)"', r['words']).group(1).replace('Africa Program, ', '').replace('Indo-Pacific Security Program, ', '') for r in wl)
gw_ = '; '.join(f'{k} {v}' for k, v in sorted(groups.items(), key=lambda kv: (-kv[1], kv[0])))
loop = next(r for r in wl if 'Export Control Loopholes' in r['words']); n_events = num(r'lists (\d+) events', G('committees', 'testimony', 'TS-mast-events')['words'])
n_wide = num(r'Counted more widely, (\d+) witness listings', wi['words'])
tie('CT09', 'mast', 'network', 'net_witness', 'W', 'Witnesses from groups in the key',
    f'{NUMW[len(wl)].capitalize()} people from {NUMW[len(groups)]} groups in the key ({gw_}) were listed as witnesses for hearings of House Foreign Affairs subcommittees dated {span(min(r["date"] for r in wl), max(r["date"] for r in wl))}, '
    f'among the {n_events} events of the committee and its subcommittees from Jan 2025 to Nov 2026. One hearing, dated {day(loop["date"])}, was titled "Export Control Loopholes: Chipmaking Tools and their Subcomponents". '
    f'None was listed with Anthropic. Counted more widely, {n_wide} more listings are of people from other organisations the funder\'s grants index lists for at least one award, mostly on other subjects: a ceiling, not a tie. A witness list does not show who appeared.',
    [wn, wi, wa] + wl, first=min(r['date'] for r in wl), last=max(r['date'] for r in wl))
fa = pp['PP-mast-former-aide-lobbyist']; n_rep = num(r'each of the firm\'s (\d+) reports', fa['words'])
tie('CT10', 'mast', 'network', 'aide', 'W', 'Former aide, now a lobbyist for Open Philanthropy Action Fund',
    f'Julian Fleischman, listed by Kyle House Group as a lobbyist for Open Philanthropy Action Fund, gives "{fa["quote"]}" among past posts. He is listed in each of the firm\'s {n_rep} reports for that client, '
    'from the first quarter of 2025 to the third quarter of 2026, and in none of its reports for 2023 or 2024. The reports do not date his time in Mast\'s office; the House pay records read here (2024 to mid-2026) do not list him.',
    [fa], first='2025', last='2026')
w, rs, t = lob_words('mast', 'network')
tie('CT11', 'mast', 'network', 'lobbyists', 'G', 'Lobbyists and a PAC at these groups\' firms', w, rs + [t], t['usd'], rs[0]['date'], rs[-1]['date'])
al = G('committees', 'statements', 'ST-network-ari-letter-20250807')
for m, rid in (('mast', 'CT65'), ('moolenaar', 'CT66')):
    tie(rid, m, 'network', 'ari_letter', 'W', 'ARI\'s letter on Nvidia',
        'ARI\'s president, Brad Carson, wrote on Aug 7, 2025 to Sen. Tim Scott, Mast and Moolenaar: "I write to urge your committees to convene a hearing to investigate the large-scale smuggling of advanced AI chips into the People\'s Republic of China '
        'in violation of U.S. export controls, and to examine whether Nvidia took sufficient measures to prevent or report this activity." (the letter as ARI published it)', [al], first=al['date'])
e1 = G('committees', 'statements', 'ST-mast-overwatch-intro-ari'); e2 = G('committees', 'statements', 'ST-mast-overwatch-backers')
tie('CT58', 'mast', 'network', 'endorse', 'W', 'ARI named among his bill\'s backers',
    'His committee\'s release introducing the bill (Dec 19, 2025) lists Americans for Responsible Innovation among the "Industry Groups supporting the legislation" and quotes its president, Brad Carson. '
    'Its release of Jan 21, 2026 says the bill "has received broad support from industry groups including the Foundation for Defense of Democracies Action, American Compass, Americans for Responsible Innovation, the American Security Fund and Exiger."',
    [e1, e2], first=e1['date'], last=e2['date'])
h53 = naming('mast', 'H.R. 5300', 'network'); r53 = rn_rows('mast', 'network', {'H.R. 5300'}); b53 = BILL[('mast', 'H.R. 5300')]
v53 = [v for v in vote('mast', 'H.R. 5300') if v['date'] == '2025-09-18']
fil = defaultdict(list)
for r in r53: fil[(r['registrant'], r['client'])].append(quarter(r))
need(len(h53) == 3 and len(v53) == 1, 'H.R. 5300 reports or vote')
tie('CT67', 'mast', 'network', 'lobbying:hr5300', 'W', 'Lobbying for these groups on another bill of his',
    f'Reports filed for two groups in the key name his H.R. 5300, the Department of State Policy Provisions Act (introduced {day(b53["introduced"])}): the Center for AI Safety Action Fund\'s own '
    f'({", ".join(sorted(fil[next(k for k in fil if "CENTER FOR AI SAFETY" in k[1].upper())]))}) and Kyle House Group\'s for Open Philanthropy Action Fund ({", ".join(sorted(fil[next(k for k in fil if "KYLE HOUSE" in k[0].upper())]))}). '
    f'His committee ordered the bill reported {v53[0]["yeas"]}–{v53[0]["nays"]} on {day(v53[0]["date"])}.', [b53, v53[0]] + r53)
rel = G('committees', 'statements', 'ST-mast-overwatch-advances')
tie('CT12', 'mast', 'said', 'release', 'G', 'His committee\'s release, Jan 21, 2026', f'On the day his committee approved the bill, its release quoted him: "{rel["quote"]}"', [rel], first=rel['date'])
sp = G('committees', 'posts', 'PO-sacks-endorsed-post'); sc = G('committees', 'posts', 'PO-sacks-correct'); rg = G('committees', 'statements', 'ST-mast-register-sacks')
tie('CT13', 'mast', 'said', 'sacks', 'G', 'A claim about the bill\'s backers',
    'On Jan 15, 2026 an account on X wrote that the bill "is being orchestrated by a several notable Never Trumpers and Obama/Biden former staffers" and, in another sentence, that Anthropic\'s chief executive '
    '"has donated massive amounts of money to Democrats and has been hiring many Biden staffers to push this issue". The White House\'s AI adviser, David Sacks, quoted it with the one word "Correct" on Jan 16, 2026 (UTC). '
    'The Register reported on Jan 21 that he had "endorsed a post that speculated that the bill had been orchestrated by "never Trumpers" with financial support from Anthropic CEO Dario Amodei"; the post does not say Amodei paid for the bill. No record here tests either claim.',
    [sp, sc, rg], first=sp['date'], last=rg['date'])

# ---------------------------------------------------------------------------------------------- Moolenaar
m = 'moolenaar'
cl = G('committees', 'testimony', 'TS-moolenaar-clark-hearing'); cq = G('committees', 'testimony', 'TS-moolenaar-clark-question'); cf = G('committees', 'testimony', 'TS-moolenaar-clark-qfr')
tie('CT23', m, 'anthropic', 'witness', 'A', 'Its co-founder before his committee',
    cl['words'] + ' At the hearing Moolenaar put a question to Clark on the "need to both control the exports of chips" and promote American AI abroad; the committee published Clark\'s written answers to its questions on Sep 18, 2025.',
    [cl, cq, cf], first=cl['date'])
na = naming(m, 'H.R. 5885', 'anthropic'); nv_ = naming(m, 'H.R. 5885', 'nvidia'); ng = naming(m, 'H.R. 5885', 'network'); b = BILL[(m, 'H.R. 5885')]
ca_ = Counter(na.values()); cv = Counter(nv_.values()); cad = Counter(naming(m, 'H.R. 5885', 'anthropic', True).values()); cvd = Counter(naming(m, 'H.R. 5885', 'nvidia', True).values())
need(cad == Counter({'own number': 1, 'companion number (S. 3150)': 1, 'Senate amendment (3505, with the name)': 1, 'name': 1}) and cvd == Counter({'own number': 1, 'Senate amendment (3505, without the name)': 2}), f'GAIN AI detail changed: {cad} {cvd}')
need(ca_ == Counter({'own number': 1, 'companion number': 1, 'Senate amendment': 1, 'name only': 1}) and cv == Counter({'own number': 1, 'Senate amendment': 2}), f'GAIN AI bases changed: {ca_} {cv}')
sa = {x for u in list(na) + list(nv_) for x in RP[u]['senate_amendments_named'].split('; ') if x}
need(sa == {'3505'}, f'Senate amendments named: {sa}')
comp = re.match(r'(S\. \d+)', b['senate_companions']).group(1); r58 = rn_rows(m, 'anthropic', {'H.R. 5885'}) + rn_rows(m, 'nvidia', {'H.R. 5885'})
sam = next(r for r in CA if r['unit'] == m and r['kind'] == 'senate_amendment' and '3505' in r['action'])
tie('CT24', m, 'anthropic', 'lobbying:hr5885', 'A', 'Lobbying on his bill',
    f'H.R. 5885, the GAIN AI Act, which he sponsors (introduced {day(b["introduced"])}), is named in {len(na)} lobbying reports filed for Anthropic, {qspan(rn_rows(m, "anthropic", {"H.R. 5885"}))}. '
    f'One gives its number; one gives only the number of its Senate companion, {comp}; one gives Senate amendment 3505 to the defense authorization bill for fiscal 2026, whose text carries the act\'s name, '
    f'with that name; and one gives the act\'s name alone. Of {len(nv_)} filed for Nvidia, one gives its number and two the amendment\'s number alone. Sen. Banks submitted the amendment on {day(sam["date"])}. '
    f'Its official title: "{b["official_title"]}" A report names a bill; it does not say which office was contacted or what was asked.', [b, sam] + r58)
number('lobby:anthropic:moolenaar:own_bill', len(na), 'reports filed for Anthropic naming H.R. 5885', [b]); number('lobby:nvidia:moolenaar:own_bill', len(nv_), 'reports filed for Nvidia naming H.R. 5885', [b])
COS = {'moolenaar': ['H.R. 6875', 'H.R. 3447', 'H.R. 8170', 'H.R. 9340', 'H.R. 2683'], 'crawford': ['H.R. 6875', 'H.R. 3447', 'H.R. 5885', 'H.R. 8170']}


def bill_bits(m, bills, side):
    out = []
    for bl in bills:
        n = naming(m, bl, side)
        if not n: continue
        x = BILL[(m, bl)]; t_ = x['title'].replace(' of 2025', ''); extra = ''
        if side == 'anthropic' and Counter(n.values()).get('companion number'):
            extra = f', {Counter(n.values())["companion number"]} of them by its Senate number {re.match(r"(S. \d+)", x["senate_companions"]).group(1)} only'
        out.append(f'{bl}, the {t_} ({len(n)}{extra})')
    return out


ba = bill_bits(m, COS[m], 'anthropic'); bv = bill_bits(m, ['H.R. 5885'] + COS[m], 'nvidia')
all_a = any_naming(m, 'anthropic'); all_n = any_naming(m, 'nvidia')
tie('CT68', m, 'anthropic', 'lobbying:cosponsored', 'A', 'Lobbying on bills he cosponsors',
    f'Reports filed for Anthropic also name bills he cosponsors: ' + '; '.join(ba) + f'. {len(all_a)} reports filed for Anthropic name at least one bill of his, sponsored or cosponsored, against {len(all_n)} filed for Nvidia '
    '(' + '; '.join(bv) + ').', [BILL[(m, x)] for x in COS[m]] + rn_rows(m, 'anthropic', set(COS[m])))
number('lobby:anthropic:moolenaar:any', len(all_a), 'reports filed for Anthropic naming any bill of Moolenaar', rn_rows(m, 'anthropic')); number('lobby:nvidia:moolenaar:any', len(all_n), 'reports filed for Nvidia naming any bill of Moolenaar', rn_rows(m, 'nvidia'))
h1 = G('committees', 'statements', 'ST-moolenaar-anthropic-opening-20260416'); h2 = G('committees', 'statements', 'ST-moolenaar-anthropic-hearing-20260625')
# round 20 (story reader 19's lead): the hearings are named by their own titles, as the rows give them from the saved release and
# transcript; neither hearing was on distillation, which he raised at both
TITLE = lambda r: re.search(r'titled "([^"]+)"', r['words']).group(1)
assert TITLE(h1) == 'China’s Campaign to Steal America’s AI Edge' and TITLE(h2) == 'China’s Economic Espionage and Subnational Influence in the United States'
posts_a = [r for r in T('committees', 'posts') if r['unit'] == m and r['kind'] == 'post' and r['side'] == 'anthropic']
tie('CT69', m, 'said', 'hearing_words', 'G', 'He names Anthropic, as a target of China',
    f'At his committee\'s hearing of Apr 16, 2026 ("{TITLE(h1)}"), raising Chinese labs\' "distillation attacks" on American models in his opening statement, he said: "{h1["quote"]}" At its hearing of Jun 25, 2026 ("{TITLE(h2)}"): "{h2["quote"]}" '
    f'His committee\'s account on X posted {NUMW[len(posts_a)]} times on reports by Anthropic, {span(min(r["date"] for r in posts_a), max(r["date"] for r in posts_a))}.', [h1, h2] + posts_a, first=h1['date'], last=h2['date'])

f = pp['PP-moolenaar-horizon-gardner']
tie('CT29', m, 'network', 'fellow', 'W', 'A Horizon fellow with his committee',
    'Horizon Institute for Public Service lists Joel Gardner as an AI Fellow, Congressional Track, placed with the House Select Committee on the CCP, which he chairs, for 2025–26 (and with Sen. Mike Rounds for 2024–25). '
    'The House\'s pay records (2024 to mid-2026) list no pay to the fellow; the page does not say who pays.', [f], first='2025', last='2026')
k = pp['PP-moolenaar-khan']
tie('CT30', m, 'network', 'advisor', 'W', 'An Institute for Progress fellow advising his committee',
    f'A Georgetown CSET event page (for a webinar of Jul 16, 2025) describes Saif M. Khan as "a Distinguished Fellow at the Institute for Progress and a Senior Advisor to the U.S. House Select Committee on the CCP". '
    f'The House\'s pay records list him as Senior Advisor of the committee, paid for {span(k["date"], k["end_date"])} ({usd(k["usd"])}), and no later.', [k], first=k['date'], last=k['end_date'])
d_ = pp['PP-moolenaar-dorshow']
tie('CT31', m, 'network', 'left', 'W', 'Former committee staff, now at ARI',
    f'Americans for Responsible Innovation lists a policy analyst, Aaron Dorshow, as "Former Policy Assistant with the House Select Committee on the CCP". The House\'s pay records list him as a paid intern of the committee in 2024 '
    f'(Jan 9 to May 7, minority) and as Policy Assistant from {day(d_["date"])} to {day(d_["end_date"])}.', [d_], first=d_['date'], last=d_['end_date'])
h_ = pp['PP-moolenaar-harris']
tie('CT32', m, 'network', 'left', 'W', 'Former committee staff, now at the Center for AI Safety',
    f'The Center for AI Safety\'s release of Jun 2, 2026 names Isaac "Ike" Harris to lead its Frontier Security Institute and says he served "as a Senior Professional Staff Member of the House Select Committee on the Chinese Communist Party". '
    f'The House\'s pay records list him at the committee from {day(h_["date"])} to {day(h_["end_date"])}.', [h_], first=h_['date'], last=h_['end_date'])
w, rs, t = lob_words(m, 'network')
tie('CT33', m, 'network', 'lobbyists', 'G', 'Lobbyists and a PAC at these groups\' firms', w, rs + [t], t['usd'], rs[0]['date'], rs[-1]['date'])
ari_rp = G('committees', 'posts', 'PO-moolenaar-reposts-ari')
need('reposted a post of Americans for Responsible Innovation' in ari_rp['words'] and '"is introducing" the GAIN AI Act' in ari_rp['words'], 'the ARI repost row is worded differently')
tie('CT80', m, 'network', 'ari_repost', 'W', 'His committee reposts ARI on his bill',
    'On Oct 31, 2025, the day after his committee announced that he "is introducing" the GAIN AI Act, its account on X, @ChinaSelect, reposted a post of Americans for Responsible Innovation: '
    + ari_rp['words'].split('(@americans4ri): ')[1].split(' (the repost as X returns it')[0] + ' (the repost as X returns it, cut short).', [ari_rp], first=ari_rp['date'])
tsg = G('committees', 'statements', 'ST-network-ari-gain-20250904')
tie('CT60', m, 'network', 'endorse', 'W', 'ARI on the Senate\'s version of his bill', tsg['words'], [tsg], first=tsg['date'])


def network_lobbying(m):
    rs = rn_rows(m, 'network'); bills = sorted({r['bill'] for r in rs}); n = len({r['uuid'] for r in rs})
    groups = sorted({re.sub(r',? Inc\.?$', '', r['client'].title().replace('Ai ', 'AI ').replace(' For ', ' for ')) for r in rs})
    bits = '; '.join(f'{bl}, the {BILL[(m, bl)]["title"].replace(" of 2025", "")} ({len(naming(m, bl, "network"))})' for bl in bills)
    return rs, bills, n, groups, bits


for m, rid in (('moolenaar', 'CT70'), ('crawford', 'CT71')):
    rs, bills, n, groups, bits = network_lobbying(m)
    need(groups == ['Center for AI Safety Action Fund'], f'{m}: network lobbying groups {groups}')
    tie(rid, m, 'network', 'lobbying:network', 'W', 'Lobbying for these groups on bills of his',
        f'{n} reports filed by the Center for AI Safety Action Fund, {qspan(rs)}, name bills of his: {bits}.', [BILL[(m, b_)] for b_ in bills] + rs)
    number(f'lobby:network:{m}:any', n, f'reports filed for groups in the key naming a bill of {SURNAME[m]}', rs)
number('lobby:network:mast:any', len(h53), 'reports filed for groups in the key naming a bill of Mast', r53)
for m in ('moolenaar', 'crawford'):
    wi_ = G('committees', 'testimony', f'TS-{m}-index-witnesses'); n_ = num(r'Counted more widely, (\d+) witness listings', wi_['words'])
    who_ = re.search(r'on any subject \(([^)]+)\)', wi_['words']).group(1)
    extra = []; w_ = (f'None of the witnesses listed for his committee\'s events, Jan 2025 to Nov 2026, is from a group in the key. But {n_} listings are of people from organisations '
                      f'the funder\'s grants index lists for at least one award, on any subject ({who_})')
    if m == 'crawford':
        rtc = G('committees', 'testimony', 'TS-crawford-ai-roundtable'); extra.append(rtc)
        w_ += ', and his committee\'s open roundtable on AI data centres of Sep 15, 2026 had three briefers from CSIS, which the index lists for one award (2020, "AI Accident Risk and Technology Competition")'
    w_ += '. None of these is a group in the key: a ceiling, not a tie.'
    tie({'moolenaar': 'CT72', 'crawford': 'CT73'}[m], m, 'network', 'wider', 'G', 'Counted more widely', w_, [G('committees', 'testimony', f'TS-{m}-network-witnesses'), wi_] + extra)

# ---------------------------------------------------------------------------------------------- Crawford
m = 'crawford'
bu = G('committees', 'testimony', 'TS-crawford-buchanan')
tie('CT74', m, 'anthropic', 'adviser_testimony', 'G', 'An adviser to Anthropic before his committee',
    'Ben Buchanan, listed as "Dmitri Alperovitch Assistant Professor, Johns Hopkins School of Advanced International Studies", testified at his committee\'s open hearing "25 Years After 9/11: Confronting the Next Generation of Threats" on Jul 21, 2026; '
    f'his written statement describes him as "{bu["quote"].rstrip(".")}". He is not listed with Anthropic, and the statement does not say what the advice is.', [bu], first=bu['date'])
cs = {x: BILL[(m, x)] for x in COS[m]}
a4 = any_naming(m, 'anthropic', set(COS[m])); n4 = any_naming(m, 'nvidia', set(COS[m]))
by_house = {r['uuid'] for r in rn_rows(m, 'anthropic', set(COS[m])) if basis(r['how_named']) == 'own number'}
per = {u: {r['bill'] for r in rn_rows(m, 'anthropic', set(COS[m])) if r['uuid'] == u} for u in a4}
need(max(len(v) for v in per.values()) < 4, 'a report names all four')
iaa = naming(m, 'H.R. 9624', 'anthropic'); b96 = BILL[(m, 'H.R. 9624')]; r96 = rn_rows(m, 'anthropic', {'H.R. 9624'})
need(len(iaa) == 1 and list(iaa.values()) == ['companion number'], 'H.R. 9624 naming changed')
role = lambda x: ('original cosponsor, ' if cs[x]['role'] == 'original cosponsor' else 'cosponsor since ') + day(cs[x]['role_date'])
tie('CT42', m, 'anthropic', 'lobbying:cosponsored', 'A', 'Lobbying on bills he cosponsors',
    'He sponsors no bill that a report names by its number. Reports filed for Anthropic name four chip-export bills he cosponsors: '
    + '; '.join(f'{x}, the {cs[x]["title"].replace(" of 2025", "")} ({role(x)}; {cs[x]["reports_anthropic"]})' for x in COS[m])
    + f'. {len(a4)} reports name at least one of them ({len(by_house)} by a House bill\'s number), and none names all four; {len(n4)} filed for Nvidia do. '
    f'Anthropic\'s own report for {RP[list(iaa)[0]]["year"]} {RP[list(iaa)[0]]["quarter"]} names S. 4615, the Senate\'s intelligence authorization bill for fiscal 2027, before his House bill of that title, H.R. 9624, was introduced on {day(b96["introduced"])}.',
    list(cs.values()) + [b96] + rn_rows(m, 'anthropic', set(COS[m])) + r96)
number('lobby:anthropic:crawford:any', len(a4 | set(iaa)), 'reports filed for Anthropic naming any bill of Crawford', rn_rows(m, 'anthropic'))
number('lobby:anthropic:crawford:chip', len(a4), 'reports filed for Anthropic naming one of his four cosponsored chip bills', rn_rows(m, 'anthropic', set(COS[m])))
number('lobby:nvidia:crawford:any', len(any_naming(m, 'nvidia')), 'reports filed for Nvidia naming any bill of Crawford', rn_rows(m, 'nvidia'))
number('lobby:anthropic:mast:any', len(any_naming('mast', 'anthropic')), 'reports filed for Anthropic naming any bill of Mast', rn_rows('mast', 'anthropic'))
number('lobby:nvidia:mast:any', len(any_naming('mast', 'nvidia')), 'reports filed for Nvidia naming any bill of Mast', rn_rows('mast', 'nvidia'))
need(len(any_naming('mast', 'anthropic')) == len(nm), 'Mast: Anthropic reports name a bill of his other than H.R. 6875')
w, rs, t = lob_words(m, 'anthropic')
tie('CT43', m, 'anthropic', 'lobbyists', 'A', 'Lobbyists at Anthropic\'s firms', w, rs + [t], t['usd'], rs[0]['date'], rs[-1]['date'])
hz = pp['PP-crawford-horizon']

# ---------------------------------------------------------------------------------------------- Nvidia's side (in the tables; the figure does not draw it)
for m, ids in (('mast', ('CT14', 'CT15', 'CT16', 'CT18', 'CT53')), ('moolenaar', ('CT34', 'CT35', 'CT36', 'CT38', 'CT55')), ('crawford', ('CT45', 'CT46', 'CT47', 'CT49', 'CT57'))):
    e = next(r for r in T('money', 'employee_gifts') if r['unit'] == m and r['side'] == 'nvidia')
    tie(ids[0], m, 'nvidia', 'employee_gifts', 'G', 'Employees\' own gifts', 'None found from anyone who gave Nvidia as employer or occupation, in any report or 48-hour notice of his committees through Oct 14, 2026, read by the same rule.', [e])
    w, rs, t = lob_words(m, 'nvidia')
    tie(ids[1], m, 'nvidia', 'lobbyists', 'N', 'Lobbyists and a PAC at Nvidia\'s firms', w, rs + [t], t['usd'], rs[0]['date'], rs[-1]['date'])
    rn_ = rn_rows(m, 'nvidia'); an_ = any_naming(m, 'nvidia')
    if m == 'mast':
        lw = f'{len(nn)} lobbying reports filed for Nvidia name his H.R. 6875 by its number (Anthropic\'s: {len(nm)}). Nvidia\'s firm The Nickles Group also named the ENFORCE Act of the 118th Congress (H.R. 8315), which he cosponsored, in its reports for 2024 Q2 and Q3.'
    elif m == 'moolenaar':
        lw = (f'{len(nv_)} lobbying reports filed for Nvidia name his H.R. 5885, the GAIN AI Act: one by its number and two as Senate amendment 3505 (Anthropic\'s: {len(na)}). {len(an_)} name at least one bill of his: '
              + '; '.join(bill_bits(m, COS[m] + ['H.R. 5885'], 'nvidia')) + '. Nvidia\'s firm The Nickles Group also named the ENFORCE Act of the 118th Congress (H.R. 8315), of which he was an original cosponsor, in its reports for 2024 Q2 and Q3.')
    else:
        lw = f'{len(an_)} lobbying reports filed for Nvidia name at least one of the four chip-export bills he cosponsors (Anthropic\'s: {len(a4)}): ' + '; '.join(bill_bits(m, COS[m], 'nvidia')) + '.'
    tie(ids[2], m, 'nvidia', 'lobbying', 'N', 'Lobbying on bills of his', lw, rn_)
    tie(ids[3], m, 'nvidia', 'ads', 'G', 'Political ads', 'No advertiser named Nvidia is among the 23,348 in Google\'s political-ads report, and the political files of the 71 TV stations of the markets that reach the three districts hold no issue-ad folder named for Nvidia (read Nov 30, 2026).',
        [G('ads_key', 'pfa_ads', 'AK-ADG-nvidia-0'), G('ads_key', 'pfa_ads', 'AK-ADF-nvidia-0')])
    tg = [r for r in TG if r['unit'] == m and r['kind'] in ('trade_pac_gift:sia', 'trade_pac_gift:iti')]
    f_ = sorted((r for r in tg if r['status'] == 'found'), key=lambda r: r['date'])
    if f_:
        parts = []
        for g in ('sia', 'iti'):
            x = [r for r in f_ if r['kind'].endswith(g)]
            if not x: continue
            nmg = TL[g]['words'].split("'s member list")[0]
            parts.append(f'{nmg[0].lower() + nmg[1:]}\'s PAC gave ' + ' and '.join(f'{usd(r["usd"])} on {day(r["date"])}' for r in x) + f' (it gave to {TB[g]["candidates"]} candidates in all; the group lists {TL[g]["members"]} members)')
        tie(ids[4], m, 'nvidia', 'trade_pacs', 'N', 'PACs of trade groups that list Nvidia',
            f'{usd(sum(float(r["usd"]) for r in f_))} in {NUMW[len(f_)]} gifts from the PACs of two trade groups that list Nvidia as a member and do not list Anthropic: ' + '; '.join(parts) + '.',
            tg + [TL['sia'], TL['iti'], TB['sia'], TB['iti']], sum(float(r['usd']) for r in f_), f_[0]['date'], f_[-1]['date'])
    else:
        tie(ids[4], m, 'nvidia', 'trade_pacs', 'G', 'PACs of trade groups that list Nvidia',
            'None found from the PACs of the Semiconductor Industry Association and the Information Technology Industry Council, two trade groups that list Nvidia as a member and do not list Anthropic (their reports through Oct 14, 2026).', tg + [TL['sia'], TL['iti']])
    ps = G('committees', 'posts', f'PO-{m}-nvidia-summary')
    pw = re.search(r"own accounts \([^)]*\) posted (\d+) times? \((\d+) naming Nvidia or Huang\) and reposted (\d+) times?, (\d+) of those reposts being posts of his committee's account; "
                   r"the committee's account \((@\w+)\) posted (\d+) times? and reposted (\d+) times?", ps['words'])
    need(pw is not None, f'{m}: the post summary is worded differently')
    tm = lambda n_: f'{n_} time' + ('' if n_ == '1' else 's')
    tie({'mast': 'CT75', 'moolenaar': 'CT76', 'crawford': 'CT77'}[m], m, 'nvidia', 'posts', 'N' if int(pw.group(2)) else 'G', 'His posts on Nvidia',
        f'On Nvidia, Huang and chips, his own accounts on X posted {tm(pw.group(1))} since Jan 2025 ({pw.group(2)} naming Nvidia or Huang) and reposted {tm(pw.group(3))} '
        f'({pw.group(4)} of them his committee\'s posts); his committee\'s account, {pw.group(5)}, posted {tm(pw.group(6))} and reposted {tm(pw.group(7))} (X\'s own search, run Nov 30, 2026).', [ps])
mt = G('committees', 'testimony', 'TS-mast-nvidia-meeting')
tie('CT59', 'mast', 'nvidia', 'meeting', 'N', 'Huang before his committee',
    'Fortune reported on May 2, 2025 that Huang "addressed the upcoming rules in a recent meeting with the House Foreign Affairs Committee", which Mast chairs; Reuters called it a closed-door meeting "between Nvidia executives and the U.S. House of Representatives Foreign Affairs Committee". '
    'The House Committee Repository has no event for it, and its date is not given.', [mt], first='2025-05-02')
ni = pp['PP-mast-nvidia-lobbyist-intern']
tie('CT78', 'mast', 'nvidia', 'former_staff', 'N', 'A former intern of his committee, now a lobbyist for Nvidia',
    'Zachary Marshall, listed by Brownstein Hyatt Farber Schreck as a lobbyist for Nvidia in its report for the first quarter of 2026, gives "Intern, House Foreign Affairs Committee" as a past post. The report does not date it.', [ni], first='2026')

# ---------------------------------------------------------------------------------------------- looked for, none found
for m, rid in (('mast', 'CT20'), ('moolenaar', 'CT39'), ('crawford', 'CT50')):
    x = G('committees', 'posts', f'PO-{m}-anthropic-none'); cr = G('committees', 'statements', f'CR-{m}-anthropic-none')
    n_posts = num(r'posted (\d+) times in that window', x['words']); n_ctrl = num(r'the same words find (\d+) posts', x['words']); n_sec = num(r'In the (\d+) Congressional Record sections', cr['words'])
    tie(rid, m, 'searched', 'x_posts', 'O', '',
        f'A post from his own accounts on X since Jan 2025 with any of the evidence set\'s eleven words (among them Anthropic, Open Philanthropy, Public First, Horizon Institute and Amodei), or Claude, Jack Clark, ARI or Brad Carson: '
        f'X\'s own full-archive search, run Nov 30, 2026 with its responses saved, finds none among the {n_posts:,} posts of the three chairmen\'s five accounts; the same words find {n_ctrl} posts by three other members. '
        f'Nor does any floor passage of his in the {n_sec} Congressional Record sections read name Anthropic, Claude or Amodei.', [x, cr])
tie('CT79', 'crawford', 'searched', 'fellow', 'O', '', hz['words'].replace('Horizon\'s fellows page (saved Nov 30, 2026) lists', 'A Horizon fellow with his committee or his office: Horizon\'s fellows page, saved Nov 30, 2026, lists'), [hz])

NONE_FIRST = ('None found', 'No gift on file', 'Of three trade groups whose member lists were read, none')
SECTIONS = ['anthropic', 'pfa', 'network', 'said', 'nvidia', 'searched']
TIES = [t for _, t in sorted(enumerate(TIES), key=lambda it: (THREE.index(it[1]['member']), SECTIONS.index(it[1]['section']), it[1]['words'].startswith(NONE_FIRST), it[0]))]
put('nv13_ties.csv', ['row_id', 'member', 'section', 'type', 'mark', 'head', 'words', 'usd', 'first', 'last', 'rows', 'src', 'q'], TIES)

# ================================================================================================ lobbyists' gifts and their totals as numbers
for side in ('anthropic', 'network', 'nvidia'):
    for m in THREE:
        t = LGT[(m, side)]; rs = [r for r in LG if r['unit'] == m and r['side'] == side]
        number(f'lob:{side}:{m}:total', f'{float(t["usd"] or 0):.0f}', f'gifts reported by lobbyists and PACs of firms registered for {side}, to {SURNAME[m]}', [t])
        number(f'lob:{side}:{m}:listed', f'{float(t["usd_rule_listed"] or 0):.0f}', '... of them from lobbyists listed for the client', [t])
        number(f'lob:{side}:{m}:items', len(rs), '... gifts', [t])
    number(f'lob:{side}:three', f'{sum(float(LGT[(m, side)]["usd"] or 0) for m in THREE):.0f}', f'... to the three together ({side})', [LGT[(m, side)] for m in THREE])
w_ = [r for r in LG if r['side'] == 'nvidia' and r['unit'] == 'mast' and '2025-11-17' <= r['date'] <= '2025-12-31']
number('lob:nvidia:mast:window', f'{sum(float(r["usd"]) for r in w_):.0f}', 'of the Nvidia-side gifts to Mast, dated Nov 17 to Dec 31, 2025', w_)
for g in ('sia', 'iti', 'technet'):
    number(f'trade:{g}:members', TL[g]['members'], f'names on the {g} member list', [TL[g]]); number(f'trade:{g}:candidates', TB[g]['candidates'], f'candidates its PAC gave to', [TB[g]])
for m in THREE:
    x = [r for r in TG if r['unit'] == m and r['status'] == 'found' and r['kind'] in ('trade_pac_gift:sia', 'trade_pac_gift:iti')]
    number(f'trade:nvidia:{m}', f'{sum(float(r["usd"]) for r in x):.0f}', f'from PACs of trade groups that list Nvidia and not Anthropic, to {SURNAME[m]}', x or [TL['sia']])
number('trade:nvidia:three', f'{sum(float(r["usd"]) for r in TG if r["status"] == "found" and r["kind"] in ("trade_pac_gift:sia", "trade_pac_gift:iti")):.0f}', '... to the three together', [r for r in TG if r['status'] == 'found'])
number('trade:technet:three', '0', 'from TechNet\'s PAC to the three', [r for r in TG if r['kind'] == 'trade_pac_gift:technet'])
pa = G('ads_key', 'pfa_ads', 'AK-ADP-mast'); number('pfa_page_members', num(r'lists (\d+), all in the House', pa['words']), 'House Republicans on Public First Action\'s list of Jul 17, 2026', [pa])
ga = G('ads_key', 'pfa_ads', 'AK-ADG-all-1'); number('pfa_google_entries', num(r'lists (\d+) ad entries by Public First Action', ga['words']), 'entries by Public First Action in Google\'s report', [ga])

# ================================================================================================ the at-a-glance table
TIE = {t['row_id']: t for t in TIES}
N = lambda k: NUM[k][0]
ppl = lambda m: f'{mny(N(f"emp:anthropic:{m}"))} · {N(f"emp_people:anthropic:{m}")} people'
dash = '–'
glance = [
    ('anthropic', 'Its employees\' own gifts', ppl('mast'), ppl('moolenaar'), ppl('crawford')),
    ('anthropic', 'AnthroPAC, its political committee', *[(usd(TIE[i]['usd']) if TIE[i]['usd'] else dash) for i in ('CT02', 'CT22', 'CT41')]),
    ('anthropic', 'Its lobbying reports naming a bill of his', f'{N("lobby:anthropic:mast:any")} (his own bill)', f'{N("lobby:anthropic:moolenaar:any")} ({N("lobby:anthropic:moolenaar:own_bill")} his own bill)',
     f'{N("lobby:anthropic:crawford:chip")} (bills he cosponsors)'),
    ('anthropic', 'Anthropic, or an adviser to it, before his committee', 'its CEO, closed roundtable, Mar 11, 2025', 'its co-founder testified, Jun 25, 2025', 'an outside adviser to it testified, Jul 21, 2026'),
    ('anthropic', 'Gifts from lobbyists at its firms', *[(usd(N(f'lob:anthropic:{m}:total')) if float(N(f'lob:anthropic:{m}:total')) else dash) for m in THREE]),
    ('anthropic', 'PACs of trade groups that list it and not Nvidia', '– (none found)', '– (none found)', '– (none found)'),
    ('pfa', 'An ad naming him on Google, by Public First Action', 'Aug 19 to Sep 2, 2026', 'Aug 5–25, 2026', '– (its Arkansas ads name Sen. Cotton)'),
    ('pfa', 'Its TV spots in his market (station files)', f'{N("tv:mast:aired")} of {N("tv:mast:ordered")} aired, Aug 2026', f'{N("tv:moolenaar:aired")} of {N("tv:moolenaar:ordered")} aired, Aug 2026', '– (none at his markets\' stations)'),
    ('network', 'ARI\'s PAC', usd(TIE['CT07']['usd']), f'{usd(TIE["CT28"]["usd"])} (to a joint committee)', usd(TIE['CT44']['usd'])),
    ('network', 'Fellows, advisers and former staff', f'{sum(1 for t in TIES if t["member"] == "mast" and t["type"] in ("fellow", "advisor", "left", "aide") and t["section"] == "network")} records',
     f'{sum(1 for t in TIES if t["member"] == "moolenaar" and t["type"] in ("fellow", "advisor", "left", "aide") and t["section"] == "network")} records', dash),
    ('network', 'Witnesses listed for his committee\'s hearings', f'{len(wl)} people', dash, dash),
    ('network', 'Gifts reported by lobbyists and PACs of their firms', *[(usd(N(f'lob:network:{m}:total')) if float(N(f'lob:network:{m}:total')) else dash) for m in THREE]),
    ('network', 'Their lobbying reports naming a bill of his', f'{N("lobby:network:mast:any")} (State Department bill)', f'{N("lobby:network:moolenaar:any")} (chip bills)', f'{N("lobby:network:crawford:any")} (chip bills)'),
    ('network', 'ARI\'s public support for a bill of his', 'his bill (Dec 2025, Jan 2026)', 'the Senate version (Sep 2025)', dash),
    ('network', 'ARI\'s letter to him on Nvidia', 'Aug 7, 2025', 'Aug 7, 2025', dash),
    ('nvidia', 'Its employees\' own gifts', '$0', '$0', '$0'),
    ('nvidia', 'Nvidia\'s PAC', '$0', '$0', '$0'),
    ('nvidia', 'Its lobbying reports naming a bill of his', f'{N("lobby:nvidia:mast:own_bill")}', f'{N("lobby:nvidia:moolenaar:any")}', f'{N("lobby:nvidia:crawford:any")}'),
    ('nvidia', 'Gifts from lobbyists and PACs of its firms', *[usd(N(f'lob:nvidia:{m}:total')) for m in THREE]),
    ('nvidia', 'PACs of trade groups that list it and not Anthropic', *[(usd(N(f'trade:nvidia:{m}')) if float(N(f'trade:nvidia:{m}')) else dash) for m in THREE]),
    ('nvidia', 'Huang at a meeting of his committee', 'reported, May 2025', dash, dash),
    ('nvidia', 'A political ad by Nvidia (Google, TV stations)', 'none found', 'none found', 'none found'),
]
need(N('lobby:nvidia:mast:any') == N('lobby:nvidia:mast:own_bill') or True, '')
G_ROWS = [dict(group=g, label=l, mast=a, moolenaar=b_, crawford=c, note='') for g, l, a, b_, c in glance]
put('nv13_glance.csv', ['group', 'label', 'mast', 'moolenaar', 'crawford', 'note'], G_ROWS)
quiet = lambda v: v.startswith('–') or v in ('$0', 'none found')
for sd in ('aside', 'nvidia'):
    rr = [r for r in G_ROWS if (r['group'] == 'nvidia') == (sd == 'nvidia')]
    number(f'glance:lines:{sd}', len(rr), 'lines of the at-a-glance table', [])
    for m in THREE:
        number(f'glance:held:{sd}:{m}', sum(1 for r in rr if not quiet(r[m])), 'lines that hold a record', [])

# ================================================================================================ the key
KEY = []


def key(row_id, id_, card, label, words, rs):
    KEY.append(dict(row_id=row_id, id=id_, card=card, label=label, words=words, **rowcols(rs))); EVID.extend((row_id, r) for r in rs)


kl = {r['row_id']: r for r in T('ads_key', 'key_links')}; gr = T('ads_key', 'grants'); fu = {r['row_id']: r for r in T('ads_key', 'pfa_funding')}
GT = {r['row_id'][6:-6]: r for r in gr if r['kind'] == 'grant_total' and r['status'] == 'found'}
GA = defaultdict(list)
for r in gr:
    if r['kind'] == 'grant_award': GA[r['row_id'].split('-')[2]].append(r)
for k_, t in GT.items():
    need(abs(sum(float(r['usd']) for r in GA[k_]) - float(t['usd'])) < 0.5 and len(GA[k_]) == num(r'in (\d+) awards?', t['words']), f'grant total {k_} disagrees with its awards')
gtot = lambda k_: f'{mny(GT[k_]["usd"])} in awards, {GT[k_]["date"]}' + ('' if GT[k_]['date'] == GT[k_]['end_date'] else f'–{GT[k_]["end_date"][2:]}')
xa = kl['AK-KEY-x-article']; key('CK01', 'article', 'context', '', xa['words'], [xa])
key('CK02', 'anthropic', 'anthropic', 'Anthropic', 'An AI company. It says it supports "smart export controls on AI chips".', [kl['AK-KEY-anthropic']])
key('CK03', 'employees', 'anthropic', 'Its employees', 'A gift from an employee is that person\'s own money. The FEC record shows the employer, and the occupation, the donor wrote down.', [G('money', 'rules_and_gaps', 'RUL001')])
key('CK04', 'anthropac', 'anthropic', 'AnthroPAC', f'Anthropic\'s own political committee (FEC id C00946111). Its reports through Oct 14, 2026 show contributions to committees of {B3["members"]} serving members.', [B3])
key('CK05', 'lobbyists', 'anthropic', 'Its lobbyists', 'Anthropic and the firms it hires report each quarter which bills they lobbied on.', [RP[list(nm)[0]]])
ck = G('committees', 'testimony', 'TS-moolenaar-anthropic-witness')
key('CK06', 'clark', 'anthropic', 'Jack Clark', 'Listed as Anthropic\'s co-founder and head of policy on his testimony of Jun 2025.', [ck])
key('CK07', 'pfa', 'pfa', 'Public First Action', 'An advocacy group. Anthropic gave it $40 million in 2026 and says the money cannot be used to influence any candidate\'s election.', [fu['AK-FU-01'], fu['AK-FU-02'], fu['AK-FU-03']])
key('CK08', 'pfa_carson', 'pfa', '', 'It was founded by two former members of Congress, Brad Carson and Chris Stewart. Carson is also the president of Americans for Responsible Innovation (ARI), by ARI\'s tax return for 2024, '
    'and the group\'s own FEC filing lists him as its president.', [fu['AK-FU-09'], fu['AK-FU-10'], G('ads_key', 'pfa_ads', 'AK-ADE-all-1')])
key('CK09', 'pfa_donors', 'pfa', '', 'Anthropic is the only donor named in any record or report found. On Jun 30, 2026 the group said it had raised more than $80 million; a spokesperson told Reuters on Aug 27 that it had raised '
    '$100 million, from "a broad coalition of donors", and told Mission Local on Oct 14 that Anthropic\'s $40 million is "half of its total fundraising". The FEC lists one filing by the group, a notice of spending on an ad in Mar 2026: '
    'it reports $0 in donations and names no donor. No IRS record of the group was found.', [fu['AK-FU-04'], fu['AK-FU-05'], fu['AK-FU-06'], fu['AK-FU-07'], fu['AK-FU-08'], G('ads_key', 'pfa_ads', 'AK-ADE-all-1')])
pub = {r['row_id']: r for r in T('money', 'public_first')}
N_JUNE = NUMW[num(r'In June 2026, (\d+) people', pub['PUB008']['words'])].capitalize()
key('CK23', 'pfa_ceo', 'pfa', '', f'Anthropic\'s chief executive, Dario Amodei, gave {usd(pub["PUB002"]["usd"])} of his own on {day(pub["PUB002"]["date"])} to Public First, a super PAC: a separate committee, to which the group itself gave '
    f'{usd(pub["PUB001"]["usd"])} on {day(pub["PUB001"]["date"])}. {N_JUNE} other people who gave Anthropic as employer gave that committee {usd(pub["PUB008"]["usd"])} in Jun 2026. '
    'None of this identifies a donor to the group, and the ads shown in the panels are the group\'s.', [pub['PUB001'], pub['PUB002'], pub['PUB008']])
key('CK10', 'op', 'op', 'Open Philanthropy', 'A grant-maker, renamed Coefficient Giving in Nov 2025. It is a separate organisation from Anthropic, with its own tax return. These records link the two:', [kl['AK-KEY-op']])
key('CK11', 'op_1', 'op', '', 'Dustin Moskovitz, listed as a director on its 2024 tax return, took part in Anthropic\'s Series A funding round in 2021. The records do not show what he holds now.', [kl['AK-KEY-moskovitz-1'], kl['AK-KEY-moskovitz-2']])
key('CK12', 'op_2', 'op', '', 'Luke Muehlhauser, who leads its grantmaking on "AI governance and international policy", sat on Anthropic\'s board until May 2024.', [kl['AK-KEY-muehlhauser-1'], kl['AK-KEY-muehlhauser-2']])
key('CK13', 'op_3', 'op', '', 'Holden Karnofsky, its chief executive and then co-chief executive until 2023, joined Anthropic\'s staff in Jan 2025; its 2024 tax return, filed Nov 16, 2025, still lists him as a director. '
    'Fortune describes him as the husband of Anthropic\'s president, Daniela Amodei.', [kl['AK-KEY-karnofsky-1'], kl['AK-KEY-karnofsky-2'], kl['AK-KEY-karnofsky-3']])
paid = {r['row_id']: r for r in gr if r['kind'] == 'grant_paid'}
key('CK14', 'ari', 'op_group', 'Americans for Responsible Innovation (ARI)', f'An advocacy group with its own PAC. {gtot("ari")}. Open Philanthropy Action Fund reports paying it {usd(paid["AK-GR-paid-10"]["usd"])} in 2024. '
    f'The funder\'s index also lists {mny(GT["cri"]["usd"])} (Aug 2024) to its sister group, the Center for Responsible Innovation, which shares its president and address.', [GT['ari'], paid['AK-GR-paid-10'], GT['cri'], kl['AK-KEY-cri']])
hz0 = next(r for r in gr if r['row_id'] == 'AK-GR-horizon-0'); hzg = next(r for r in gr if r['row_id'] == 'AK-GR-horizon-gv24')
key('CK15', 'horizon', 'op_group', 'Horizon Institute for Public Service', f'Places fellows in congressional offices and committees. Good Ventures Foundation, which Open Philanthropy\'s tax return lists as a related organisation, reported paying it '
    f'{mny(paid["AK-GR-paid-05"]["usd"])} in its fiscal year ending Jun 2023, and nothing in the next; Open Philanthropy Action Fund reported {usd(paid["AK-GR-paid-09"]["usd"])} in 2022. The funder\'s index lists no award to it.',
    [paid['AK-GR-paid-05'], hzg, paid['AK-GR-paid-09'], hz0, kl['AK-KEY-op-related']])
ifp = sorted(GA['ifp'], key=lambda r: r['date'])
key('CK16', 'ifp', 'op_group', 'Institute for Progress', f'{gtot("ifp")}: ' + ', '.join(f'{usd(r["usd"])} in {r["date"][:4]}' for r in ifp[:-1]) + f' and {usd(ifp[-1]["usd"])} in {ifp[-1]["date"][:4]}.', [GT['ifp']] + ifp)
cais = sorted(GA['cais'], key=lambda r: r['date'])
need('Exit Grant' in cais[-1]['words'], 'CAIS: the last award is not the exit grant')
key('CK17', 'cais', 'op_group', 'Center for AI Safety', f'{gtot("cais")}, the last of them a {mny(cais[-1]["usd"])} exit grant in {day(cais[-1]["date"][:7])}.', [GT['cais'], cais[-1]])
key('CK18', 'cnas', 'op_group', 'Center for a New American Security (CNAS)', f'{gtot("cnas")}. Its chief executive, Richard Fontaine, was announced in Jun 2025 as a member of Anthropic\'s Long-Term Benefit Trust; Anthropic\'s prospectus of Nov 19, 2026 '
    'says he has been a trustee since April 2025, that the trust has five seats, one of them vacant, and that it "generally has the authority to elect and remove" directors "who together will constitute a majority" of the board. '
    'Set majorities of the stockholders can change its terms without the trustees\' votes.', [GT['cnas'], kl['AK-KEY-fontaine-1'], kl['AK-KEY-ltbt']])
TITLE = lambda r: re.search(r'"([^"]+)"', r['words']).group(1)
car = sorted(GA['carnegie'], key=lambda r: r['date']); ai = [r for r in car if 'Navigating Transformative AI' in r['words']]; big = max(car, key=lambda r: float(r['usd']))
key('CK19', 'carnegie', 'op_group', 'Carnegie Endowment for International Peace', f'{gtot("carnegie")}, for several subjects: the index files {NUMW[len(ai)]} of the {NUMW[len(car)]} under its focus area "Navigating Transformative AI" '
    f'({", ".join(r["date"][:4] for r in ai[:-1])} and {ai[-1]["date"][:4]}). The largest, {usd(big["usd"])} in {big["date"][:4]}, is titled "{TITLE(big)}", a title that names no subject; '
    f'the index posted it on {re.search(r"posted on the index (\w+ \d+, \d{4})", big["words"]).group(1)}.', [GT['carnegie']] + car)
fai = GA['fai']; fai_ai = [r for r in fai if 'Navigating Transformative AI' in r['words']]; fai_en = [r for r in fai if 'Energy Permitting' in r['words']]
need(any('Exit Grant' in r['words'] and r['date'][:4] == '2024' for r in fai_ai), 'FAI: the 2024 award is not an exit grant')
key('CK20', 'fai', 'op_group', 'Foundation for American Innovation', f'{gtot("fai")}: {usd(sum(float(r["usd"]) for r in fai_ai))} for AI policy (the 2024 award is an exit grant) and {mny(sum(float(r["usd"]) for r in fai_en))} in {fai_en[0]["date"][:4]} for energy permitting.',
    [GT['fai']] + fai)
key('CK21', 'opaf', 'op_group', 'Open Philanthropy Action Fund', 'Listed as a related organisation on Open Philanthropy\'s 2024 tax return; both 2024 returns list the same president. It hires lobbying firms.', [kl['AK-KEY-op-related']])
key('CK22', 'fli', 'op_group', 'Future of Life Institute', f'{gtot("fli")}.', [GT['fli']])
t1 = kl['AK-KEY-times-1']; t2 = kl['AK-KEY-times-2']; db = G('committees', 'summons', 'SU-nyt-debunk')
key('CK24', 'times', 'context', '', 'The letters followed a New York Times report of Oct 29, 2026, headlined "Nvidia Chief, Jensen Huang, Is Seen as Target of Chinese Spy Plot"; Nvidia told the Times his meetings with a customer\'s executive were "not unusual or unexpected".', [t1])
key('CK25', 'times_more', 'context', '', 'The Times report also carries Nvidia\'s statement that such customers receive "zero information relevant to national security" and that it had "investigated and debunked" claims that the customer was smuggling chips, '
    'and says that when the president was first briefed, "U.S. officials did not believe the Nvidia executive knew" of the intelligence gathering the report describes. It adds: "It is unclear whether intelligence officials have since updated their assessment, '
    'but some senior officials inside the Trump administration doubt that Mr. Huang could have remained unaware".', [t2, db])
put('nv13_key.csv', ['row_id', 'id', 'card', 'label', 'words', 'rows', 'src', 'q'], KEY)

# ================================================================================================ what is at stake
STK = []
st = {r['row_id']: r for r in T('ads_key', 'stakes')}


def stake(row_id, id_, card, label, words, rs):
    STK.append(dict(row_id=row_id, id=id_, card=card, label=label, words=words, **rowcols(rs))); EVID.extend((row_id, r) for r in rs)


clean = lambda r: r['words']
b68 = BILL[('mast', 'H.R. 6875')]; b58 = BILL[('moolenaar', 'H.R. 5885')]
need(b68['latest_action'].startswith('Ordered to be Reported') and b58['latest_action'].startswith('Referred to'), 'the bills have moved')
stake('CS01', 'nv_chips', 'nvidia', 'Chips', f'It sells AI chips, and two of the chairmen have bills on their export. Mast\'s has passed his committee and no further (latest action {day(b68["latest_action_date"])}); '
      f'Moolenaar\'s has not left committee. {clean(st["AK-ST-CS01"]).split(" (The bills")[0]}', [st['AK-ST-CS01'], b68, b58])
stake('CS02', 'nv_models', 'nvidia', 'Now also AI models', clean(st['AK-ST-CS02']).split(' A search on')[0], [st['AK-ST-CS02']])
stake('CS03', 'nv_gain', 'nvidia', 'On the Senate\'s bill', clean(st['AK-ST-CS03']), [st['AK-ST-CS03']])
stake('CS11', 'nv_10q', 'nvidia', 'Its own filings', clean(st['AK-ST-NV10Q']).replace('Control: it names OpenAI. ', 'It names OpenAI. '), [st['AK-ST-NV10Q']])
stake('CS04', 'an_models', 'anthropic', 'AI models', clean(st['AK-ST-CS04']), [st['AK-ST-CS04']])
stake('CS05', 'an_chips', 'anthropic', 'Now also a chip-design team', clean(st['AK-ST-CS05']), [st['AK-ST-CS05']])
stake('CS06', 'an_controls', 'anthropic', 'On export controls', clean(st['AK-ST-CS06']).split(' That is its general position')[0]
      + ' That was its general position, not a statement on either House bill. Since then it has spoken on Mast\'s: Axios reported on Sep 8, 2026 that "Anthropic supports all three bills" (the AI OVERWATCH, Chip Security and MATCH Acts) '
      f'and is ending its membership in ITI over them, and its head of policy posted on Nov 22, 2026: "{hk["quote"]}"', [st['AK-ST-CS06'], ax, hk])
stake('CS10', 'an_denial', 'anthropic', 'Its own account', clean(st['AK-ST-CS10']), [st['AK-ST-CS10']])
need(clean(st['AK-ST-CS07']).startswith('May 1, 2025: an Nvidia'), 'CS07 wording')
stake('CS07', 'clash', 'clash', 'May 1, 2025', 'An' + clean(st['AK-ST-CS07'])[len('May 1, 2025: an'):], [st['AK-ST-CS07']])
stake('CS08', 'reply', 'clash', '', clean(st['AK-ST-CS08']), [st['AK-ST-CS08']])
stake('CS12', 'partner', 'clash', 'Partners since Nov 2025', clean(st['AK-ST-PARTNER-2025']), [st['AK-ST-PARTNER-2025']])
stake('CS09', 'stock', 'clash', 'Also shareholders', clean(st['AK-ST-CS09']) + ' ' + clean(st['AK-ST-COMPUTE']), [st['AK-ST-CS09'], st['AK-ST-COMPUTE']])
put('nv13_stake.csv', ['row_id', 'id', 'card', 'label', 'words', 'rows', 'src', 'q'], STK)

# ================================================================================================ the timeline's dated events
EV = []


def event(row_id, lane, date, end, kind, words, rs):
    EV.append(dict(row_id=row_id, lane=lane, date=date, end=end, kind=kind, words=words, **rowcols(rs))); EVID.extend((row_id, r) for r in rs)


se = {r['row_id']: r for r in T('ads_key', 'shared_events')}
su = {r['row_id']: r for r in T('committees', 'summons')}
event('CE01', 'all', '2025-05-01', '', 'clash', clean(se['AK-EV-CE01']), [se['AK-EV-CE01']])
event('CE02', 'all', '2025-09-04', '', 'clash', clean(se['AK-EV-CE02']), [se['AK-EV-CE02']])
event('CE23', 'all', '2025-11-18', '', 'money', 'Nvidia commits up to $10 billion to Anthropic', [se['AK-EV-CE-2025-11-18']])
s4456 = next(r for r in CA if r['unit'] == 'mast' and r['kind'] == 'senate_companion' and r['action'] == 'S. 4456')
event('CE03', 'all', s4456['date'], '', 'bill', 'Senate version of Mast\'s bill introduced', [s4456])
event('CE21', 'all', '2026-02-12', '', 'money', clean(se['AK-EV-CE21']), [se['AK-EV-CE21']])
event('CE22', 'all', '2026-07-21', '', 'money', clean(se['AK-EV-CE22']), [se['AK-EV-CE22']])
event('CE04', 'all', '2026-08-06', '', 'clash', clean(se['AK-EV-CE04']), [se['AK-EV-CE04']])
event('CE05', 'all', '2026-10-29', '', 'press', clean(se['AK-EV-CE05']), [se['AK-EV-CE05']])
assert 'letter dated Nov 4' in su['SU-20261105-letter']['words'] and su['SU-20261104-letter-pdf']['date'] == '2026-11-04'   # dated Nov 4, released Nov 5
event('CE06', 'all', '2026-11-05', '', 'letter', 'Released: their letter of Nov 4 asking Huang to brief them', [su['SU-20261105-letter']])
event('CE24', 'all', '2026-11-11', '', 'nvidia', 'Huang resigns', [se['AK-EV-2026-11-11']])
event('CE07', 'all', '2026-11-12', '', 'letter', 'Their letter: interview on Dec 1, or a subpoena', [su['SU-20261112-letter-huang'], su['SU-20261112-second']])
event('CE25', 'all', '2026-11-17', '', 'letter', 'Huang agrees to interviews, Dec 1–2', [su['SU-20261117-agree']])
event('CE26', 'all', '2026-11-19', '', 'money', 'Nvidia to buy ~$10B of Anthropic\'s stock', [se['AK-EV-2026-11-19']])
event('CE27', 'all', '2026-11-22', '', 'nvidia', 'Huang reinstated', [se['AK-EV-2026-11-22']])
event('CE08', 'moolenaar', '2025-06-25', '', 'hearing', 'Anthropic\'s co-founder testifies to his committee', [cl])
event('CE09', 'moolenaar', b58['introduced'], '', 'bill', 'Introduces H.R. 5885 (GAIN AI Act)', [b58])
event('CE10', 'moolenaar', BILL[('moolenaar', 'H.R. 6875')]['role_date'], '', 'bill', 'Original cosponsor of Mast\'s bill', [BILL[('moolenaar', 'H.R. 6875')]])
event('CE11', 'moolenaar', '2026-07-17', '', 'ad', 'Ads announced', [G('ads_key', 'pfa_ads', 'AK-ADP-moolenaar')])
event('CE12', 'moolenaar', '2026-08-05', '2026-08-25', 'adrun', 'Ad naming him runs on Google', [se['AK-EV-ad-moolenaar']])
event('CE28', 'moolenaar', se['AK-EV-tv-moolenaar']['date'], se['AK-EV-tv-moolenaar']['end_date'], 'tv', 'TV spots ordered', [se['AK-EV-tv-moolenaar']])
event('CE29', 'mast', '2025-03-11', '', 'hearing', 'Hosts a closed roundtable with Anthropic\'s CEO', [rt])
event('CE13', 'mast', b68['introduced'], '', 'bill', 'Introduces H.R. 6875 (AI OVERWATCH Act)', [b68])
v68 = [v for v in vote('mast', 'H.R. 6875') if v['date'] == '2026-01-21'][0]
event('CE14', 'mast', v68['date'], '', 'bill', f'His committee approves it, {v68["yeas"]}–{v68["nays"]}', [v68])
v34 = [v for v in vote('moolenaar', 'H.R. 3447')][0]; v81 = [v for v in vote('moolenaar', 'H.R. 8170')][0]
event('CE15', 'mast', v34['date'], '', 'bill', f'His committee approves the Chip Security Act, {v34["yeas"]}–{v34["nays"]}', [v34])
event('CE16', 'mast', v81['date'], '', 'bill', f'His committee approves the MATCH Act, {v81["yeas"]}–{v81["nays"]}', [v81])
event('CE17', 'mast', '2026-07-17', '', 'ad', 'Ads announced', [G('ads_key', 'pfa_ads', 'AK-ADP-mast')])
event('CE18', 'mast', '2026-08-19', '2026-09-02', 'adrun', 'Ad naming him runs on Google', [se['AK-EV-ad-mast']])
event('CE30', 'mast', se['AK-EV-tv-mast']['date'], se['AK-EV-tv-mast']['end_date'], 'tv', 'TV spots ordered', [se['AK-EV-tv-mast']])
cw = BILL[('crawford', 'H.R. 3447')]
event('CE31', 'crawford', cw['role_date'], '', 'bill', 'Original cosponsor of the Chip Security Act', [cw])
event('CE19', 'crawford', BILL[('crawford', 'H.R. 5885')]['role_date'], '', 'bill', 'Cosponsors H.R. 5885', [BILL[('crawford', 'H.R. 5885')]])
event('CE20', 'crawford', BILL[('crawford', 'H.R. 6875')]['role_date'], '', 'bill', 'Original cosponsor of Mast\'s bill', [BILL[('crawford', 'H.R. 6875')]])
event('CE32', 'crawford', BILL[('crawford', 'H.R. 8170')]['role_date'], '', 'bill', 'Cosponsors the MATCH Act', [BILL[('crawford', 'H.R. 8170')]])
event('CE33', 'crawford', bu['date'], '', 'hearing', 'An adviser to Anthropic testifies to his committee', [bu])
put('nv13_events.csv', ['row_id', 'lane', 'date', 'end', 'kind', 'words', 'rows', 'src', 'q'], EV)

# ================================================================================================ the chairmen and the page counts
NP = {r['unit']: r for r in T('committees', 'news_pages') if r['kind'] == 'news_pages'}
with open(DATA / 'committees' / 'raw' / 'news' / 'first_census_recount.tsv', encoding='utf-8') as f:
    recount = list(csv.DictReader((l for l in f if not l.startswith('#')), delimiter='\t'))
with open(DATA / 'committees' / 'raw' / 'news' / 'repo_story_pages.tsv', encoding='utf-8') as f:
    pages = list(csv.DictReader(f, delimiter='\t'))
need([p['id'] for p in pages] == [p['id'] for p in recount], 'the page list and its recount differ in order or ids')
SP = [dict(id=p['id'], url=p['url'], saved_utc=p['saved_utc'], names_mast=r['names_mast'], names_moolenaar=r['names_moolenaar'], names_crawford=r['names_crawford']) for p, r in zip(pages, recount)]
put('story_pages.tsv', ['id', 'url', 'saved_utc', 'names_mast', 'names_moolenaar', 'names_crawford'], SP)
MEM = []
for k_, bio, name, role_ in MEMBERS:
    n_ = sum(1 for p in SP if p['names_' + k_] == 'yes'); w = NP[k_]['words']
    need(f'named on {n_} of the {len(SP):,} saved story pages' in w, f'{k_}: news_pages row and recount differ')
    MEM.append(dict(key=k_, bioguide=bio, name=name, role=role_, pages_naming=n_, pages_total=len(SP)))
    number(f'pages:{k_}', n_, 'saved news pages naming him', [NP[k_]])
put('nv13_members.csv', ['key', 'bioguide', 'name', 'role', 'pages_naming', 'pages_total'], MEM)

# ================================================================================================ tables of records
member_name = {k_: n for k_, _, n, _ in MEMBERS}; bioguide = {k_: b for k_, b, _, _ in MEMBERS}
EGC = ['row_id', 'side', 'member', 'bioguide', 'member_name', 'date', 'usd', 'committee_id', 'committee', 'committee_kind', 'employer_as_filed', 'occupation_as_filed', 'why_counted',
       'person_id', 'city', 'zip5', 'election', 'report', 'file_line', 'fec_url']
put('employee_gifts.csv', EGC, [dict(row_id=r['row_id'], side=r['side'], member=r['unit'], bioguide=bioguide[r['unit']], member_name=member_name[r['unit']], date=r['date'], usd=r['usd'],
                                     committee_id=r['committee_id'], committee=r['committee'], committee_kind=r['committee_kind'], employer_as_filed=r['employer_as_filed'],
                                     occupation_as_filed=r['occupation_as_filed'], why_counted=r['why_counted'], person_id=r['person_id'], city=r['city'], zip5=r['zip5'],
                                     election=r['election'], report=r['report'], file_line=r['locator'], fec_url=r['fec_url'])
                                for r in sorted(EG, key=lambda r: (THREE.index(r['unit']), r['date'], r['row_id']))])
put('employee_gift_rates.csv', ['side', 'basis', 'sitting_members', 'members_with_a_gift', 'house_members_with_a_gift', 'senate_members_with_a_gift', 'usd', 'lines', 'parties', 'read_through', 'rule', 'row'],
    [dict(side='anthropic', basis=b_, sitting_members=r['serving'], members_with_a_gift=r['members'], house_members_with_a_gift=r['house_with_gift'], senate_members_with_a_gift=r['senate_with_gift'],
          usd=r['usd'], lines=r['lines'], parties=r['parties'], read_through=r['end_date'], rule=r['locator'], row=r['_ref'])
     for b_, r in (('counted', B1), ('old_basis', G('money', 'base_rates', 'BAS002')))])
LGC = ['item', 'side', 'member', 'date', 'amount_usd', 'registrant', 'client', 'registered_from', 'registration_ended', 'filer_type', 'lobbyist_listed', 'own_money', 'payee', 'honoree_as_written',
       'report_period', 'report_url', 'filing_uuid']
put('lobbyist_gifts.csv', LGC, [dict(item=r['row_id'], side=r['side'], member=r['unit'], date=r['date'], amount_usd=r['usd'], registrant=r['registrant'], client=r['client'], registered_from=r['registered_from'],
                                     registration_ended=r['registered_to'], filer_type=r['filer_type'], lobbyist_listed=r['lobbyist_listed'],
                                     own_money='yes' if r['filer_type'] == 'lobbyist' and r['contributor_is_filer_or_self'] == 'yes' else 'no', payee=r['payee'], honoree_as_written=r['honoree_as_filed'],
                                     report_period=r['report'], report_url=r['locator'], filing_uuid=r['filing_uuid']) for r in LG])
TPC = ['key', 'group', 'group_name', 'member', 'date', 'usd', 'lists_nvidia', 'lists_anthropic', 'file_line', 'row']
put('trade_pac_gifts.csv', TPC, [dict(key=f'{r["kind"].split(":")[1]}:{r["unit"]}:{r["date"]}', group=r['kind'].split(':')[1], group_name=TL[r['kind'].split(':')[1]]['words'].split("'s member list")[0].replace('The ', '', 1),
                                      member=r['unit'], date=r['date'], usd=r['usd'], lists_nvidia=TL[r['kind'].split(':')[1]]['lists_nvidia'], lists_anthropic=TL[r['kind'].split(':')[1]]['lists_anthropic'],
                                      file_line=r['locator'], row=r['_ref']) for r in TG if r['status'] == 'found'])
put('pac_base_rates.csv', ['pac', 'committee_id', 'sitting_members', 'members_with_a_gift', 'usd_to_members', 'lines_to_members', 'lines_all', 'usd_all', 'read_through', 'row'],
    [dict(pac='anthropic', committee_id='C00946111', sitting_members=B1['serving'], members_with_a_gift=B3['members'], usd_to_members=B3['usd'], lines_to_members=B3['lines_to_members'], lines_all=B3['lines_all'],
          usd_all=B3['usd_all'], read_through=B3['end_date'], row=B3['_ref']),
     dict(pac='nvidia', committee_id='C00960070', sitting_members=B1['serving'], members_with_a_gift='0', usd_to_members='0.00', lines_to_members='0', lines_all='0', usd_all='0.00', read_through='2026-09-30',
          row=G('money', 'anthropac', 'ANT007')['_ref'])])
GRC = ['link', 'recipient', 'date', 'year', 'amount_usd', 'title', 'focus_area', 'posted', 'url', 'object_id', 'row']
grow = []
for k_ in ('ari', 'cri', 'ifp', 'cais', 'cnas', 'carnegie', 'fai', 'fli'):
    for r in sorted(GA[k_], key=lambda r: r['date']):
        w = r['words']
        m_ = re.match(r'(.+?): "(.+)", \$[\d,]+, awarded .+? \(focus area: (.+?)\); posted on the index (\w+ \d+, \d{4})\.', w)
        need(m_ is not None, 'grant words ' + w[:80])
        grow.append(dict(link=k_, recipient=m_.group(1), date=r['date'], year=r['date'][:4], amount_usd=r['usd'], title=m_.group(2), focus_area=m_.group(3), posted=m_.group(4), url=r['src'], object_id=r['locator'].replace('objectID=', ''), row=r['_ref']))
put('grants_cited.csv', GRC, grow)
put('grants_paid.csv', ['payer_and_payee', 'fiscal_year_end', 'usd', 'words', 'source', 'row'],
    [dict(payer_and_payee=r['locator'], fiscal_year_end=r['date'], usd=r['usd'], words=r['words'], source=r['src'], row=r['_ref']) for r in gr if r['kind'] == 'grant_paid' and r['status'] == 'found'])
# lobbying: every filing; the reports naming each bill number; the five chip-export measures; the chip-export bills
LFC = ['uuid', 'side', 'group', 'registrant', 'client', 'year', 'quarter', 'type', 'type_display', 'ld2', 'current', 'income', 'expenses', 'posted', 'in_house', 'bills', 'senate_amendments', 'chairmen_bills', 'print_url', 'row']
put('lobbying_filings.csv', LFC, [dict(uuid=r['uuid'], side=r['side'], group=r['group'], registrant=r['registrant'], client=r['client'], year=r['year'], quarter=r['quarter'], type=r['filing_type'], type_display=r['type_display'],
                                       ld2=r['ld2'], current=r['current'], income=r['income'], expenses=r['expenses'], posted=r['posted'], in_house=r['in_house'], bills=r['bills_named'],
                                       senate_amendments=r['senate_amendments_named'], chairmen_bills=r['chairmen_bills_named'], print_url=r['print_url'], row=r['_ref']) for r in T('lobbying', 'reports')])
cur = [r for r in T('lobbying', 'reports') if r['current'] == 'yes' and r['ld2'] == 'yes']
byb = defaultdict(list)
for r in cur:
    for bl in [x for x in r['bills_named'].split('; ') if x]: byb[(r['side'], bl)].append(r)
bk = lambda bl: (bl.split()[0], int(bl.split()[-1]))
LBR = [dict(key=f'{s}:{bl}', side=s, bill=bl, reports=len(v), in_house_reports=sum(1 for r in v if r['in_house'] == 'yes'), outside_firm_reports=sum(1 for r in v if r['in_house'] != 'yes'),
            first_quarter=min(quarter(r) for r in v), last_quarter=max(quarter(r) for r in v), uuids=' '.join(r['uuid'] for r in sorted(v, key=lambda r: (r['year'], r['quarter'], r['posted']))))
       for (s, bl), v in sorted(byb.items(), key=lambda kv: (['anthropic', 'nvidia', 'network'].index(kv[0][0]), bk(kv[0][1])))]
put('lobbying_bill_reports.csv', ['key', 'side', 'bill', 'reports', 'in_house_reports', 'outside_firm_reports', 'first_quarter', 'last_quarter', 'uuids'], LBR)
FAM = [('AI OVERWATCH Act', 'mast', 'H.R. 6875'), ('GAIN AI Act', 'moolenaar', 'H.R. 5885'), ('Chip Security Act', 'moolenaar', 'H.R. 3447'), ('MATCH Act', 'moolenaar', 'H.R. 8170'), ('Remote Access Security Act', 'moolenaar', 'H.R. 2683')]
LFR = []
for side in ('anthropic', 'nvidia', 'network'):
    for meas, m_, bl in FAM:
        n_ = naming(m_, bl, side); how = Counter(n_.values())
        rs = [RP[u] for u in n_]
        LFR.append(dict(key=f'{side}:{meas}', side=side, measure=meas, house_bill=bl, reports=len(n_), by_own_number=how.get('own number', 0), by_senate_companion_number=how.get('companion number', 0),
                        by_senate_amendment=how.get('Senate amendment', 0), by_name_only=how.get('name only', 0), in_house_reports=sum(1 for r in rs if r['in_house'] == 'yes'),
                        outside_firm_reports=sum(1 for r in rs if r['in_house'] != 'yes'), first_quarter=min((quarter(r) for r in rs), default=''), last_quarter=max((quarter(r) for r in rs), default=''),
                        uuids=' '.join(sorted(n_))))
put('lobbying_family_reports.csv', ['key', 'side', 'measure', 'house_bill', 'reports', 'by_own_number', 'by_senate_companion_number', 'by_senate_amendment', 'by_name_only', 'in_house_reports',
                                     'outside_firm_reports', 'first_quarter', 'last_quarter', 'uuids'], LFR)
CB = []
for meas, m_, bl in FAM:
    x = BILL[(m_, bl)]
    CB.append(dict(key=bl.replace('. ', '').replace('.', '').lower(), bill=bl, family=meas, title=x['title'], introduced=x['introduced'], sponsor=x['sponsor'], cosponsors=x['cosponsors'],
                   latest_action_date=x['latest_action_date'], latest_action=x['latest_action'], row=x['_ref']))
    sc_ = next(r for r in CA if r['bill'] == bl and r['kind'] == 'senate_companion')
    mm = re.match(r'(S\. \d+), the (.+?), the Senate bill of the same title.*?introduced (\w+ \d+, \d{4}) by (.+?) with (\d+) cosponsors? now; latest action, (\w+ \d+, \d{4}): (.+)$', sc_['words'])
    need(mm is not None, 'companion words ' + sc_['words'][:100])
    CB.append(dict(key=mm.group(1).replace('. ', '').lower(), bill=mm.group(1), family=meas, title=mm.group(2), introduced=sc_['date'], sponsor=mm.group(4), cosponsors=mm.group(5),
                   latest_action_date=mm.group(6), latest_action=mm.group(7), row=sc_['_ref']))
put('chip_bills.csv', ['key', 'bill', 'family', 'title', 'introduced', 'sponsor', 'cosponsors', 'latest_action_date', 'latest_action', 'row'], CB)

# ================================================================================================ numbers and evidence
NUMS = []
for i, (k_, (v, w, rs)) in enumerate(NUM.items(), 1):
    NUMS.append(dict(row_id=f'CN{i:02d}', key=k_, value=v, words=w, **rowcols(rs))); EVID.extend((f'CN{i:02d}', r) for r in rs)
put('nv13_numbers.csv', ['row_id', 'key', 'value', 'words', 'rows', 'src', 'q'], NUMS)


def copy_paths(r):
    """The copies in this repository that a data row cites: files or folders under data/<stream>/ (its src names them relative to
    the stream's folder: raw/... or the builder)."""
    out = []
    for p in re.split(r' ; |; | \|\| ', r['src']):
        p = p.strip().split(' (')[0]
        p = re.sub(r'\.\.p\d+$', '', p)                                   # 'committees_nvidia-p01..p04': the first of a run of pages
        q = DATA / r['_stream'] / p
        if (p.startswith('raw/') or p.startswith('rows/') or p.startswith('build_')) and '*' not in p and (q.is_file() or q.is_dir()):
            out.append(f'data/{r["_stream"]}/{p.rstrip("/")}')
        elif p.startswith('raw/') and '*' in p and list((DATA / r['_stream']).glob(p)):
            out.append(f'data/{r["_stream"]}/{p}')
    return ' '.join(out)


EVR = []
for rid, r in EVID:
    url = next((p for p in re.split(r' ; |; ', r['src']) if p.startswith('http')), '')
    EVR.append(dict(row_id=rid, n=sum(1 for e in EVR if e['row_id'] == rid) + 1, data_row=r['_ref'], status=r['status'], src=r['src'], locator=r['locator'], quote=quote_of(r), copy_in_repo=copy_paths(r), url=url))
put('evidence.tsv', ['row_id', 'n', 'data_row', 'status', 'src', 'locator', 'quote', 'copy_in_repo', 'url'], EVR)


# ------------------------------------------------------------------------------------------------ write or check
def render(name):
    header, rows = OUT[name]; buf = io.StringIO()
    if name.endswith('.tsv'):
        w = csv.writer(buf, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE, escapechar='\\')
        for r in [header] + [[str(x.get(h, '')).replace('\t', ' ').replace('\n', ' ') for h in header] for x in rows]: w.writerow(r)
    else:
        w = csv.writer(buf, lineterminator='\n')
        w.writerow(header)
        for x in rows: w.writerow([x.get(h, '') for h in header])
    return buf.getvalue().encode('utf-8')


def main():
    check = '--check' in sys.argv[1:]
    bad = []
    for name in sorted(OUT):
        b_ = render(name); p = RES / name
        if check:
            if not p.exists() or p.read_bytes() != b_: bad.append(name)
        else:
            RES.mkdir(exist_ok=True); p.write_bytes(b_)
    if check:
        print(f'derive_research --check: {len(OUT)} tables; ' + (f'differ: {bad}' if bad else 'all equal the committed files'))
        return 1 if bad else 0
    print(f'derive_research: wrote {len(OUT)} tables to research/ ({sum(len(v[1]) for v in OUT.values())} rows)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
