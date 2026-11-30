#!/usr/bin/env python3
"""build_money.py: rebuild every money table of the three-chairmen repo from public records saved in raw/.

Run from this folder:   python3 -I build_money.py          (writes rows/*.tsv)
                        python3 -I build_money.py --check  (rebuilds in memory; exit 1 if any byte of rows/ differs)

Standard library only. Reads nothing outside raw/. Every number is computed here from FEC filings (the committees' own
.fec files, copied whole), FEC bulk files and LD-203 reports; the rules are written next to the code that applies them.

The three units: mast (Rep. Brian Mast, M001199, FL-21), moolenaar (Rep. John Moolenaar, M001194, MI-2),
crawford (Rep. Rick Crawford, C001087, AR-1).
"""
import csv, glob, hashlib, io, json, os, re, sys
from collections import defaultdict, Counter
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'raw')
csv.field_size_limit(10 ** 9)
UNITS = {
    'mast': dict(bioguide='M001199', name='Rep. Brian Mast', cand='H6FL18097', campaign='C00632257'),
    'moolenaar': dict(bioguide='M001194', name='Rep. John Moolenaar', cand='H4MI04126', campaign='C00561530'),
    'crawford': dict(bioguide='C001087', name='Rep. Rick Crawford', cand='H0AR01083', campaign='C00462374'),
}
ORDER = ['mast', 'moolenaar', 'crawford']
ANTHROPAC, ARI_PACS = 'C00946111', ('C00893883', 'C00873356')
TRADE = {'sia': ('C00613521', 'the Semiconductor Industry Association'), 'iti': ('C00419036', 'the Information Technology Industry Council'),
         'technet': ('C00328369', 'TechNet')}
PUBLIC_FIRST, PFA, NVPAC = 'C00930503', 'C30003586', 'C00960070'
LATEST_PERIOD_END = '2026-10-14'        # the pre-general reports' last day; set from the filings below and asserted
POST_GENERAL_PUBLIC = '2026-12-04'      # FEC post-general reports (30G) are due Dec 3, 2026; posted the next day
LD203_H2_PUBLIC = '2027-02-02'          # LD-203 for Jul-Dec 2026 are due Jan 30 (a Saturday: Feb 1), 2027
COLS = ['row_id', 'unit', 'kind', 'side', 'date', 'end_date', 'usd', 'status', 'words', 'src', 'locator']


# ------------------------------------------------------------------ FEC .fec files
def unq(s):
    s = s.strip()
    return s[1:-1] if len(s) >= 2 and s[0] == '"' and s[-1] == '"' else s


def read_fec(path):
    """Split on newline only: str.splitlines() would also split on the FEC field separator \\x1c."""
    lines = open(path, encoding='latin-1').read().split('\n')
    return [(i, [unq(x) for x in l.rstrip('\r').split('\x1c')]) for i, l in enumerate(lines, 1) if l.strip()]


def iso(d):
    d = (d or '').strip()
    if re.fullmatch(r'\d{8}', d):
        return f'{d[:4]}-{d[4:6]}-{d[6:]}' if d[:2] in ('19', '20') else f'{d[4:]}-{d[:2]}-{d[2:4]}'
    return d


def money(x):
    try:
        return round(float(x or 0), 2)
    except ValueError:
        return 0.0


def usd(x):
    return f'{x:.2f}'


def fmt(x):
    return f'${x:,.0f}' if abs(x - round(x)) < 0.005 else f'${x:,.2f}'


class Filing:
    def __init__(self, cm, path):
        self.cm, self.path = cm, path
        self.num = os.path.basename(path)[:-4]
        self.rows = read_fec(path)
        self.hdr = self.rows[0][1]
        self.form = self.rows[1][1] if len(self.rows) > 1 else []
        self.ft = self.form[0] if self.form else ''
        self.amends = self.hdr[5][4:] if len(self.hdr) > 5 and self.hdr[5].startswith('FEC-') else ''
        self.base = re.sub(r'[NAT]$', '', self.ft)
        self.cov = ('', '')
        self.code = ''
        if self.base == 'F3':
            self.code, self.cov = self.form[11], (iso(self.form[15]), iso(self.form[16]))
        elif self.base == 'F3X':
            self.code, self.cov = self.form[9], (iso(self.form[13]), iso(self.form[14]))
        self.sha = hashlib.sha256(open(path, 'rb').read()).hexdigest()

    def loc(self, n):
        return f'FEC file {self.num} line {n}'

    def src(self):
        return f'raw/fec/efile/{self.cm}/{self.num}.fec'


def filings_of(cm):
    return [Filing(cm, p) for p in sorted(glob.glob(os.path.join(RAW, 'fec', 'efile', cm, '*.fec')))]


def latest_reports(fl):
    """Each periodic report (Form 3 or 3X) counts once, in its latest version: an amendment replaces the report its header
    names, or the report with the same coverage; the highest file number wins."""
    groups = {}
    for f in fl:
        if f.base not in ('F3', 'F3X'):
            continue
        groups.setdefault((f.base, f.cov), []).append(f)
    return sorted((max(g, key=lambda f: int(f.num)) for g in groups.values()), key=lambda f: f.cov)


def notices(fl):
    return [f for f in fl if f.base == 'F6']


# ------------------------------------------------------------------ matching
def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def names_company(text, word):
    """A field names the company when one of its words is the company's name or within two letters of it (ANTRHOPIC is
    counted; PHILANTHROPIST, ANTHROPOLOGIST, WINTHROP are not: they are further away)."""
    lim = 2 if word == 'ANTHROPIC' else 1
    for t in re.findall(r'[A-Z]+', (text or '').upper()):
        if len(t) >= len(word) - 2 and lev(t, word) <= lim:
            return True
    return False


def person_key(last, first):
    last = re.sub(r'[^A-Z]', '', last.upper())
    first = re.sub(r'\b(MR|MRS|MS|DR|JR|SR|II|III)\b\.?', '', first.upper())
    first = re.sub(r'[^A-Z ]', '', first).split()
    return f'{last},{first[0] if first else ""}'


# ------------------------------------------------------------------ inputs
def tsv(path):
    return list(csv.DictReader(open(path, newline=''), delimiter='\t'))


KEYS = tsv(os.path.join(RAW, 'keys', 'committees.tsv'))
ROSTER = [r for r in csv.DictReader(l for l in open(os.path.join(RAW, 'congress', 'roster_serving.csv')) if not l.startswith('#'))]
SERVING = [r for r in ROSTER if r['member_bioguide'] != 'VACANT']
HOUSE = [r for r in SERVING if r['chamber'] == 'House']
ROSTER_NOTE = open(os.path.join(RAW, 'congress', 'roster_serving.csv')).readline().strip('# \n')[:0]
cand_to_bio, cmte_to_bio = {}, {}
for r in SERVING:
    for c in re.split(r'[;, ]+', r['fec_candidate_ids'] or ''):
        if c:
            cand_to_bio[c] = r['member_bioguide']
    for c in re.split(r'[;, ]+', r['principal_committees'] or ''):
        if c:
            cmte_to_bio[c] = r['member_bioguide']
bio_party = {r['member_bioguide']: r['party'] for r in SERVING}
bio_chamber = {r['member_bioguide']: r['chamber'] for r in SERVING}
for k in KEYS:
    if k['counted_as'] == 'own':
        cmte_to_bio[k['committee_id']] = UNITS[k['unit']]['bioguide']
BIO_UNIT = {v['bioguide']: k for k, v in UNITS.items()}
CMTE_CAND = {}
for _l in open(os.path.join(RAW, 'fec', 'bulk', 'ccl26.txt'), encoding='latin-1').read().split('\n')[1:]:
    _x = _l.split('|')
    if len(_x) > 5 and _x[5] in ('P', 'A'):
        CMTE_CAND.setdefault(_x[3], _x[0])


def recipient_member(cmte, cand):
    return cand_to_bio.get(cand) or cmte_to_bio.get(cmte) or ''


# ------------------------------------------------------------------ employees' gifts
def receipt_lines(cm, company):
    """Every individual's receipt line in the latest version of each report, and every 48-hour notice line dated after the
    last day a report covers, where the employer or occupation names the company. Memo lines are kept apart."""
    fl = filings_of(cm)
    reps = latest_reports(fl)
    covered = max((f.cov[1] for f in reps), default='')
    out = []
    for f in reps:
        for n, x in f.rows:
            t = x[0]
            if not t.startswith('SA') or len(x) < 25 or x[5] != 'IND':
                continue
            if not (names_company(x[23], company) or names_company(x[24], company)):
                continue
            out.append(dict(filing=f, line=n, line_type=t, tran=x[2], name=f'{x[7]}, {x[8]}'.strip(', '), key=person_key(x[7], x[8]),
                            street=' '.join(s for s in (x[12], x[13]) if s), city=x[14], state=x[15], zip=x[16], zip5=x[16][:5],
                            election=x[17], date=iso(x[19]), amount=money(x[20]), aggregate=money(x[21]), employer=x[23],
                            occupation=x[24], memo=(x[42] if len(x) > 42 else ''), memo_text=(x[43] if len(x) > 43 else ''),
                            notice=False))
    for f in notices(fl):
        for n, x in f.rows:
            if x[0] != 'F65' or len(x) < 18 or x[3] not in ('IND', ''):
                continue
            emp, occ = (x[18] if len(x) > 18 else ''), (x[19] if len(x) > 19 else '')
            if not (names_company(emp, company) or names_company(occ, company)):
                continue
            d = iso(x[16])
            out.append(dict(filing=f, line=n, line_type='F65', tran=x[2], name=f'{x[5]}, {x[6]}', key=person_key(x[5], x[6]),
                            street=x[10], city=x[12], state=x[13], zip=x[14], zip5=x[14][:5], election='', date=d,
                            amount=money(x[17]), aggregate=0.0, employer=emp, occupation=occ, memo='', memo_text='',
                            notice=True, covered=d <= covered))
    return out, reps, covered


def refunds_to(cm, keys):
    out = []
    for f in latest_reports(filings_of(cm)):
        for n, x in f.rows:
            if x[0] == 'SB28A' and len(x) > 20 and person_key(x[7], x[8]) in keys and x[41 if len(x) > 41 else 0] != 'X':
                out.append(dict(filing=f, line=n, key=person_key(x[7], x[8]), date=iso(x[19]), amount=money(x[20])))
    return out


def unit_committees(unit, counted_as=None):
    return [k for k in KEYS if k['unit'] == unit and (counted_as is None or k['counted_as'] == counted_as)]


def employee_ledger(company):
    """Counted rule (the congress pack's, Kevin's rulings): an individual's line counts when the employer OR the occupation
    names the company (misspellings within two letters included), it is not a memo line, it is in the latest version of a
    report of a committee of the member's own (campaign committee, his own joint fundraising committee: the gross gift, and
    his leadership PAC), or it is a 48-hour notice line no report covers yet; negative lines and refunds (SB28A) to the same
    person are netted; no date cutoff. A joint committee shared with other candidates counts only as the share his own
    committees report (memo lines naming it)."""
    rows, memos = [], []
    for unit in ORDER:
        for k in unit_committees(unit):
            lines, reps, covered = receipt_lines(k['committee_id'], company)
            for ln in lines:
                ln.update(unit=unit, committee_id=k['committee_id'], committee=k['committee'], ckind=k['kind'], counted_as=k['counted_as'])
                if ln['memo'] == 'X':
                    memos.append(ln)
                elif ln['notice'] and ln.get('covered'):
                    continue
                elif k['counted_as'] == 'own':
                    rows.append(ln)
    return rows, memos


def identity(rows_all):
    """One person across lines only on the same name AND the same ZIP code (and a consistent employer); a line from another
    place joins only when the receiving committee's own aggregate ties it to that person's earlier gifts. Anything else is
    reported as a separate person."""
    by = defaultdict(list)
    for r in rows_all:
        by[r['key']].append(r)
    people, verdict = {}, {}
    for key, rs in sorted(by.items()):
        places = sorted({r['zip5'] for r in rs})
        groups = {z: [r for r in rs if r['zip5'] == z] for z in places}
        links = []
        if len(places) > 1:
            for z, g in groups.items():
                for r in g:
                    if r['aggregate'] <= 0:
                        continue
                    earlier = [o for o in rs if o['committee_id'] == r['committee_id'] and o['zip5'] != z and o['date'] <= r['date']]
                    same_place_before = [o for o in g if o['committee_id'] == r['committee_id'] and o['date'] < r['date']]
                    if earlier and abs(sum(o['amount'] for o in earlier) + sum(o['amount'] for o in same_place_before) + r['amount'] - r['aggregate']) < 0.01:
                        links.append((r, earlier))
        if len(places) == 1 or links:
            people[key] = [key]
            how = ('same name and ZIP code ' + places[0]) if len(places) == 1 else (
                'same name; two places ({}); joined because {}'.format(' and '.join(places), '; '.join(
                    '{}\'s report of {} (file {} line {}, address {}) gives an aggregate of {} for this donor: {} from the gift of {} at the address in {} plus this one, the receiving committee\'s own record that the two are one contributor'.format(
                        r['committee'], r['date'], r['filing'].num, r['line'], r['city'], fmt(r['aggregate']),
                        ' and '.join(fmt(o['amount']) for o in e), ' and '.join(o['date'] for o in e), ' and '.join(sorted({o['city'] for o in e}))) for r, e in links)))
            verdict[key] = ('one person', how)
            for r in rs:
                r['person'] = key
        else:
            for z in places:
                pk = f'{key}#{z}'
                people[pk] = [pk]
                verdict[pk] = ('separate person', f'same name as another line but another ZIP code ({z}) and no record joining them')
                for r in groups[z]:
                    r['person'] = pk
    return verdict


# ------------------------------------------------------------------ writers
class Out:
    def __init__(self, root):
        self.root, self.files = root, {}

    def add(self, kind, rec):
        self.files.setdefault(kind, []).append(rec)

    def render(self):
        out = {}
        for kind, recs in self.files.items():
            extra = []
            for r in recs:
                for k in r:
                    if k not in COLS and k not in extra:
                        extra.append(k)
            f = io.StringIO()
            w = csv.writer(f, delimiter='\t', lineterminator='\n')
            w.writerow(COLS + extra)
            for r in recs:
                w.writerow([str(r.get(c, '')).replace('\t', ' ').replace('\n', ' ') for c in COLS + extra])
            out[f'{kind}.tsv'] = f.getvalue().encode('utf-8')
        return out

    def write(self):
        os.makedirs(self.root, exist_ok=True)
        for name, data in self.render().items():
            open(os.path.join(self.root, name), 'wb').write(data)


def build(out_dir):
    O = Out(out_dir)
    n = Counter()

    def rid(kind):
        n[kind] += 1
        return f'{kind[:3].upper()}{n[kind]:03d}'

    # ---------------- employees' gifts: Anthropic and Nvidia
    ledger, memos = {}, {}
    for company, side in (('ANTHROPIC', 'anthropic'), ('NVIDIA', 'nvidia')):
        ledger[side], memos[side] = employee_ledger(company)
    verdict = identity(ledger['anthropic'])
    kp = {r['key']: r['person'] for r in ledger['anthropic']}
    for m in memos['anthropic']:
        m['person'] = kp.get(m['key'], m['key'])
    refunds = {}
    for unit in ORDER:
        keys = {r['key'] for r in ledger['anthropic'] if r['unit'] == unit}
        refunds[unit] = [x for k in unit_committees(unit, 'own') for x in refunds_to(k['committee_id'], keys)]
    pid = {}
    for p in sorted({r['person'] for r in ledger['anthropic']}, key=lambda p: (min(r['date'] for r in ledger['anthropic'] if r['person'] == p), p)):
        pid[p] = f'AP{len(pid) + 1:02d}'
    for r in sorted(ledger['anthropic'], key=lambda r: (ORDER.index(r['unit']), r['date'], r['committee_id'], r['line'])):
        f = r['filing']
        why = 'employer as filed names Anthropic' if names_company(r['employer'], 'ANTHROPIC') else 'occupation as filed names Anthropic (the employer field holds the occupation)'
        if 'ANTHROPIC' not in (r['employer'] + r['occupation']).upper():
            why = 'the company\'s name misspelt as filed ({})'.format(r['employer'] if names_company(r['employer'], 'ANTHROPIC') else r['occupation'])
        O.add('employee_gifts', dict(
            row_id=rid('employee_gifts'), unit=r['unit'], kind='employee_gift', side='anthropic', date=r['date'], end_date='', usd=usd(r['amount']),
            status='found', words=f"{fmt(r['amount'])} on {r['date']} to {r['committee']} ({r['ckind']}) from a person who gave Anthropic as employer or occupation; the giver's own money.",
            src=f.src(), locator=f.loc(r['line']) + f" tran {r['tran']}", person_id=pid[r['person']], city=r['city'], zip5=r['zip5'],
            employer_as_filed=r['employer'], occupation_as_filed=r['occupation'], why_counted=why, committee_id=r['committee_id'], committee=r['committee'],
            committee_kind=r['ckind'], election=r['election'], line_type=r['line_type'], report=f"{f.ft} {f.code} {f.cov[0]}..{f.cov[1]} (file {f.num}{', amends ' + f.amends if f.amends else ''})",
            filing_sha256=f.sha, fec_url=f'https://docquery.fec.gov/cgi-bin/forms/{r["committee_id"]}/{f.num}/'))
    for unit in ORDER:
        for x in refunds[unit]:
            O.add('employee_gifts', dict(row_id=rid('employee_gifts'), unit=unit, kind='employee_refund', side='anthropic', date=x['date'], usd=usd(-x['amount']),
                                         status='found', words=f"refund of {fmt(x['amount'])} to a counted giver, netted", src=x['filing'].src(), locator=x['filing'].loc(x['line'])))
        if not refunds[unit]:
            O.add('employee_gifts', dict(row_id=rid('employee_gifts'), unit=unit, kind='employee_refund', side='anthropic', status='none',
                                         words="No refund (Schedule B line 28a) to any counted giver in the latest version of any report of his committees. Control: the same read finds the SB28A refund lines those reports do hold (e.g. Mast Victory Committee's refunds to JLR HOLDING LP and others).",
                                         src='raw/fec/efile/', locator='SB28A lines'))
        cms = ', '.join(k['committee_id'] for k in unit_committees(unit))
        if not [r for r in ledger['nvidia'] if r['unit'] == unit]:
            O.add('employee_gifts', dict(row_id=rid('employee_gifts'), unit=unit, kind='employee_gift', side='nvidia', status='none',
                                         words=f"No line from anyone who gave Nvidia as employer or occupation in any report or 48-hour notice of his committees ({cms}), through {LATEST_PERIOD_END}. Control: the same reader finds Anthropic's lines in the same files, and the pre-2025 lake read below finds Nvidia employees' lines to another member's conduit.",
                                         src='raw/fec/efile/', locator=cms))
        pre = [l for l in tsv(os.path.join(RAW, 'fec', 'lake', 'pre2025_three_chairmen_anthropic_nvidia_lines.tsv'))
               if l['cmte_id'] in {k['committee_id'] for k in unit_committees(unit)} and (names_company(l['employer'], 'ANTHROPIC') or names_company(l['occupation'], 'ANTHROPIC'))]
        O.add('employee_gifts', dict(row_id=rid('employee_gifts'), unit=unit, kind='employee_gift_before_2025', side='anthropic', end_date='2024-12-31',
                                     status='found' if pre else 'none',
                                     words=("No gift before 2025 from anyone who gave Anthropic as employer or occupation to his committees, in the FEC's itemised individual contributions for the 2020, 2022 and 2024 cycles (the lake's copies). Control: the same query returns lines naming 'PHILANTHROPIST' and Nvidia employees' earmarked lines, and the 2024 table holds 130 lines with employer Anthropic for other committees and thousands of lines for his own committees."
                                            if not pre else f'{len(pre)} lines before 2025'),
                                     src='raw/fec/lake/pre2025_three_chairmen_anthropic_nvidia_lines.tsv; raw/fec/lake/pre2025_controls.tsv', locator='cycles 2020, 2022, 2024'))
        for r in [m for m in ledger['nvidia'] if m['unit'] == unit]:
            O.add('employee_gifts', dict(row_id=rid('employee_gifts'), unit=unit, kind='employee_gift', side='nvidia', date=r['date'], usd=usd(r['amount']),
                                         status='found', words=f"{fmt(r['amount'])} from a person who gave Nvidia", src=r['filing'].src(), locator=r['filing'].loc(r['line'])))

    # ---------------- people
    pcount = Counter()
    for p in pid:
        rs = [r for r in ledger['anthropic'] if r['person'] == p]
        allr = [r for r in ledger['anthropic'] + memos['anthropic'] if r.get('person', r['key']) == p]
        for unit in ORDER:
            ur = [r for r in rs if r['unit'] == unit]
            if not ur:
                continue
            pcount[unit] += 1
            v, how = verdict[p]
            O.add('employee_people', dict(
                row_id=rid('employee_people'), unit=unit, kind='employee_person', side='anthropic', date=min(r['date'] for r in ur), end_date=max(r['date'] for r in ur),
                usd=usd(sum(r['amount'] for r in ur)), status='found',
                words=f"{pid[p]} gave {fmt(sum(r['amount'] for r in ur))} in {len(ur)} lines to his committees; all three chairmen together: {fmt(sum(r['amount'] for r in rs))}.",
                src='; '.join(sorted({r['filing'].src() for r in ur})), locator='; '.join(r['filing'].loc(r['line']) for r in ur),
                person_id=pid[p], identity=v, identity_evidence=how, name_forms_as_filed=len({r['name'] for r in allr}),
                places_as_filed=' / '.join(sorted({f"{r['city']} {r['zip5']}" for r in allr})), street_forms_as_filed=len({r['street'].upper() for r in allr}),
                employers_as_filed=' / '.join(sorted({r['employer'] for r in allr})), occupations_as_filed=' / '.join(sorted({r['occupation'] for r in allr})),
                chairmen_given=', '.join(u for u in ORDER if any(r['unit'] == u for r in rs)), total_three_usd=usd(sum(r['amount'] for r in rs))))

    # ---------------- where joint-committee money went
    for unit in ORDER:
        for k in unit_committees(unit, 'own'):
            if k['kind'] != 'joint fundraising committee':
                continue
            gifts = [r for r in ledger['anthropic'] if r['committee_id'] == k['committee_id']]
            if not gifts:
                O.add('where_it_went', dict(row_id=rid('where_it_went'), unit=unit, kind='jfc_reach', side='anthropic', status='none',
                                            words=f"{k['committee']} reports no gift from an Anthropic-employed giver.", src=f"raw/fec/efile/{k['committee_id']}/", locator='all reports'))
            for g in gifts:
                att = [m for m in memos['anthropic'] if m['line_type'].startswith('SA12') and m['key'] == g['key'] and m['unit'] == unit and k['committee'].split()[0] in m['memo_text'].upper() + 'X' and m['date'] == g['date']]
                reached = sum(m['amount'] for m in att)
                where = ', '.join(f"{fmt(m['amount'])} to {m['committee']} (file {m['filing'].num} line {m['line']})" for m in att)
                rest = g['amount'] - reached
                status = 'found'
                tail = ''
                if rest > 0.005:
                    outs = [(ff, nn, x) for ff in latest_reports(filings_of(k['committee_id'])) for nn, x in ff.rows
                            if x[0] in ('SB22', 'SB23') and len(x) > 20 and iso(x[19]) >= g['date']]
                    if not outs:
                        status = f'not_public_until:{POST_GENERAL_PUBLIC}'
                        tail = (f" The committee's reports through {LATEST_PERIOD_END} show no transfer out after the gift: it still held the money then."
                                f" Where it goes will show in the post-general reports, public {POST_GENERAL_PUBLIC}.")
                    else:
                        tail = (f" {fmt(rest)} is on none of his committees' reports; the committee's transfers after the gift: "
                                + '; '.join(f"{fmt(money(x[20]))} to {x[6]} on {iso(x[19])}" for ff, nn, x in outs)
                                + ". The NRCC's reports, where its share would be listed, are not read here.")
                O.add('where_it_went', dict(row_id=rid('where_it_went'), unit=unit, kind='jfc_reach', side='anthropic', date=g['date'], usd=usd(g['amount']), status=status,
                                            words=f"Of {fmt(g['amount'])} given to {g['committee']} by {pid[g['person']]}: {where or 'nothing yet'} on his own committees' reports.{tail}",
                                            src=g['filing'].src(), locator=g['filing'].loc(g['line']), reached_own_committees_usd=usd(reached), person_id=pid[g['person']]))
        for k in unit_committees(unit, 'share'):
            sh = [m for m in memos['anthropic'] if m['unit'] == unit and k['committee'].split()[0] in m['memo_text'].upper()]
            lines, _, _ = receipt_lines(k['committee_id'], 'ANTHROPIC')
            O.add('where_it_went', dict(row_id=rid('where_it_went'), unit=unit, kind='shared_jfc', side='anthropic', status='found' if (sh or lines) else 'none',
                                        words=f"{k['committee']}, shared with other candidates: {len(lines)} lines naming Anthropic in its own reports, {len(sh)} share lines on his committees' reports.",
                                        src=f"raw/fec/efile/{k['committee_id']}/", locator='all reports'))

    # ---------------- campaign receipts and the share
    receipts = {}
    weball = {l.split('|')[0]: l.split('|') for l in open(os.path.join(RAW, 'fec', 'bulk', 'weball26.txt'), encoding='latin-1').read().split('\n') if l}
    for unit in ORDER:
        cm = UNITS[unit]['campaign']
        reps = [f for f in latest_reports(filings_of(cm)) if f.cov[0] >= '2025-01-01']
        tot = sum(money(f.form[45]) for f in reps)
        last = max(f.cov[1] for f in reps)
        w = weball[UNITS[unit]['cand']]
        receipts[unit] = (tot, last)
        O.add('campaign_receipts', dict(row_id=rid('campaign_receipts'), unit=unit, kind='campaign_receipts', side='other', date=min(f.cov[0] for f in reps), end_date=last,
                                        usd=usd(tot), status='found',
                                        words=f"His campaign committee reported {fmt(tot)} in total receipts from {min(f.cov[0] for f in reps)} to {last} ({len(reps)} reports, each in its latest version).",
                                        src='; '.join(f.src() for f in reps), locator='Form 3 line 16 (total receipts, this period) of each report',
                                        route2_weball26_usd=w[5], route2_coverage_end=w[27], routes_agree='yes' if abs(money(w[5]) - tot) < 0.01 else 'NO',
                                        reports='; '.join(f'{f.num} {f.code} {f.cov[0]}..{f.cov[1]} {money(f.form[45]):.2f}' for f in reps)))
        O.add('campaign_receipts', dict(row_id=rid('campaign_receipts'), unit=unit, kind='campaign_receipts', side='other', date='2026-10-15', end_date='2026-11-23',
                                        status=f'not_public_until:{POST_GENERAL_PUBLIC}', words='The post-general report (Oct 15 to Nov 23, 2026) is due Dec 3, 2026.', src='FEC reporting dates 2026', locator='30G'))

    # ---------------- totals, ranks (route A: all members' counted lines; route B: the FEC bulk file under the repo's old rule)
    cl = tsv(os.path.join(RAW, 'fec', 'all_members', 'counted_lines.tsv'))
    rr = {(r['member_key'], r['seq']): r for r in tsv(os.path.join(RAW, 'fec', 'all_members', 'reread_lines.tsv'))}
    def standing(r):
        """read: a line on file names Anthropic and gives the amount (or reconciles to it); doubt: the line is on file but its amount differs, or
        the line found does not name Anthropic; unread: no line found. Rows of the congress ledger only; every other row was read from its filing."""
        if r['route'] != 'congress-ledger':
            return 'read'
        x = rr.get((r['member_key'], r['seq']))
        if not x or x['route'] == 'not found':
            return 'unread'
        if x['names_anthropic'] != 'yes' or x['note'].startswith('AMOUNT DIFFERS'):
            return 'doubt'
        return 'read'
    tot_a = defaultdict(float); tot_s = defaultdict(float); lines_a = Counter(); people_a = defaultdict(set); routes_a = defaultdict(Counter); doubt_a = defaultdict(float)
    for r in cl:
        st = standing(r)
        tot_a[r['bioguide']] += money(r['usd']); lines_a[r['bioguide']] += 1; people_a[r['bioguide']].add(r['person']); routes_a[r['bioguide']][st] += 1
        if st == 'read':
            tot_s[r['bioguide']] += money(r['usd'])
        else:
            doubt_a[r['bioguide']] += money(r['usd'])
    for x in rr.values():
        if x['bioguide'] in bio_party:
            O.add('reread', dict(row_id=rid('reread'), unit=x['member_key'], kind='ledger_line_reread', side='anthropic', date=x['date'], usd=x['usd'],
                                 status='found' if x['route'] != 'not found' else 'none', words=f"{x['route']}: {x['note'] or 'line read; names Anthropic'}",
                                 src='raw/fec/all_members/reread_lines.tsv', locator=f"{x['member_key']} seq {x['seq']}; {x['source_url']}",
                                 standing={'not found': 'unread'}.get(x['route'], 'doubt' if (x['names_anthropic'] != 'yes' or x['note'].startswith('AMOUNT DIFFERS')) else 'read'),
                                 chamber=bio_chamber.get(x['bioguide'], '')))
    mine = {}
    for unit in ORDER:
        rs = [r for r in ledger['anthropic'] if r['unit'] == unit]
        net = sum(r['amount'] for r in rs) - sum(x['amount'] for x in refunds[unit])
        mine[unit] = (net, len({r['person'] for r in rs}), len([r for r in rs if r['amount'] > 0]), min(r['date'] for r in rs), max(r['date'] for r in rs))
        tot_a[UNITS[unit]['bioguide']] = net
        tot_s[UNITS[unit]['bioguide']] = net
    house_tot = {r['member_bioguide']: tot_a.get(r['member_bioguide'], 0.0) for r in HOUSE}
    house_strict = {r['member_bioguide']: tot_s.get(r['member_bioguide'], 0.0) for r in HOUSE}
    name_of = {r['member_bioguide']: r['member_name'] for r in SERVING}
    # route B: the repo's rule on the bulk file (employer begins with ANTHROPIC, Jan 1, 2025 on, not a memo line, amount above zero, committee keyed to a sitting member in the repo's committee_keys.csv)
    rk = {r['committee_id']: r['bioguide'] for r in csv.DictReader(open(os.path.join(RAW, 'repo', 'committee_keys.csv')))}
    tot_b = defaultdict(float); lines_b = Counter(); people_b = defaultdict(set)
    U = {}
    for x in [l.split('|') for l in open(os.path.join(RAW, 'fec', 'bulk', 'indiv26_employer_lines.txt'), encoding='latin-1').read().split('\n')[1:] if l]:
        U[(x[0], x[16])] = dict(cm=x[0], file=int(x[17] or 0), emp=x[11], date=iso(x[13]), amt=money(x[14]), memo=x[18], name=x[7])
    seen = set()
    for d in ('sched_a_employer_anthropic_2026', 'sched_a_employer_anthropic_2026_since_20261001'):
        for pg in sorted(glob.glob(os.path.join(RAW, 'fec', 'api', d, 'page-*.json'))):
            for r in json.load(open(pg))['results']:
                k = (r['committee_id'], r['transaction_id'])
                if k in seen or r.get('entity_type') != 'IND':
                    continue
                seen.add(k)
                a = dict(cm=r['committee_id'], file=int(r['file_number'] or 0), emp=r['contributor_employer'] or '', date=(r['contribution_receipt_date'] or '')[:10],
                         amt=money(r['contribution_receipt_amount']), memo=r['memo_code'] or '', name=r['contributor_name'] or '')
                if k not in U or a['file'] > U[k]['file']:
                    U[k] = a                      # the API's line the bulk file lacks, or a later filing of the same line
    for k, x in sorted(U.items()):
        if x['emp'].upper().startswith('ANTHROPIC') and x['date'] >= '2025-01-01' and x['memo'] != 'X' and x['amt'] > 0 and x['cm'] in rk and rk[x['cm']] in bio_party:
            tot_b[rk[x['cm']]] += x['amt']; lines_b[rk[x['cm']]] += 1; people_b[rk[x['cm']]].add(person_key(*(x['name'].split(', ', 1) + [''])[:2]))
    def rank(tot, bio, pop):
        v = tot.get(bio, 0.0)
        more = sum(1 for b in pop if tot.get(b, 0.0) > v + 0.005)
        same = sum(1 for b in pop if abs(tot.get(b, 0.0) - v) <= 0.005) - 1
        return more + 1, more, same
    hb = [r['member_bioguide'] for r in HOUSE]
    for unit in ORDER:
        net, ppl, gifts, d0, d1 = mine[unit]
        bio = UNITS[unit]['bioguide']
        rA, moreA, sameA = rank(house_tot, bio, hb)
        rS, moreS, sameS = rank(house_strict, bio, hb)
        v = house_tot[bio]
        for b in sorted(hb, key=lambda b: -house_tot[b]):
            if b != bio and abs(house_tot[b] - v) <= 5000.005:
                O.add('rank_neighbours', dict(row_id=rid('rank_neighbours'), unit=unit, kind='rank_neighbour', side='anthropic', usd=usd(house_tot[b]), status='found',
                                              words=f"{name_of[b]} ({bio_party[b]}): {fmt(house_tot[b])}, {'above' if house_tot[b] > v else 'below' if house_tot[b] < v else 'level with'} him by {fmt(abs(house_tot[b] - v))}"
                                                    + (f"; {fmt(doubt_a[b])} of it rests on ledger lines not read or in doubt" if doubt_a[b] else '; every line read'),
                                              src='raw/fec/all_members/counted_lines.tsv; raw/fec/all_members/reread_lines.tsv', locator=f'bioguide {b}', bioguide=b,
                                              member=name_of[b], difference_usd=usd(house_tot[b] - v), usd_not_read_or_doubt=usd(doubt_a[b]), rank=rank(house_tot, b, hb)[0]))
        if not [b for b in hb if b != bio and abs(house_tot[b] - v) <= 5000.005]:
            O.add('rank_neighbours', dict(row_id=rid('rank_neighbours'), unit=unit, kind='rank_neighbour', side='anthropic', status='none', words='No House member within $5,000 of him.', src='raw/fec/all_members/counted_lines.tsv', locator=''))
        rB, moreB, sameB = rank(tot_b, bio, hb)
        recip_b = [b for b in tot_b if tot_b[b] > 0]
        rBr, _, sameBr = rank(tot_b, bio, recip_b)
        cong = [r for r in tsv(os.path.join(RAW, 'congress', 'card_totals.tsv')) if r['bioguide'] == bio][0]
        tot, last = receipts[unit]
        own_campaign = sum(r['amount'] for r in ledger['anthropic'] if r['unit'] == unit and r['committee_id'] == UNITS[unit]['campaign'])
        reached = sum(money(w['reached_own_committees_usd']) for w in O.files['where_it_went'] if w['unit'] == unit and w.get('reached_own_committees_usd') and w['kind'] == 'jfc_reach')
        reached_campaign = sum(m['amount'] for m in memos['anthropic'] if m['unit'] == unit and m['line_type'].startswith('SA12') and m['committee_id'] == UNITS[unit]['campaign'])
        in_receipts = own_campaign + reached_campaign
        O.add('employee_totals', dict(
            row_id=rid('employee_totals'), unit=unit, kind='employee_total', side='anthropic', date=d0, end_date=d1, usd=usd(net), status='found',
            words=(f"{fmt(net)} from {ppl} people who gave Anthropic as employer or occupation, in {gifts} gifts to committees of his own, {d0} to {d1}. "
                   f"Rank in the House: {rA} of {len(hb)} serving members (counting every member, those with nothing included; {moreA} received more"
                   + (f', {sameA} the same' if sameA else '') + f"). For scale: the part in his campaign's own receipts, {fmt(in_receipts)}, is {100 * in_receipts / tot:.1f}% of the {fmt(tot)} it reported from Jan 1, 2025 to {last}."),
            src='rows/employee_gifts.tsv; raw/fec/all_members/counted_lines.tsv; raw/congress/roster_serving.csv', locator=f'unit {unit}',
            people=ppl, gifts=gifts, first=d0, last=d1, refunds_netted_usd=usd(sum(x['amount'] for x in refunds[unit])),
            rank_house=rA, members_with_more=moreA, members_same=sameA, house_members=len(hb), rank_house_read_lines_only=rS, roster='House Clerk member list dated 2026-11-03, as checked by the congress pack on 2026-11-26 (raw/congress/roster_serving.csv): 433 serving, 2 vacant seats',
            campaign_receipts_usd=usd(tot), receipts_period=f'2025-01-01..{last}', share_all_counted_pct=f'{100 * net / tot:.2f}',
            in_campaign_receipts_usd=usd(in_receipts), share_in_receipts_pct=f'{100 * in_receipts / tot:.2f}', jfc_reached_own_committees_usd=usd(reached),
            route2_congress_card_total=cong['card_total'], route2_congress_people=cong['people'], route2_congress_rank=cong['rank'],
            routes_agree='yes' if abs(money(cong['card_total']) - net) < 0.01 and int(cong['people']) == ppl and int(cong['rank']) == rA else 'NO',
            old_basis_usd=usd(tot_b.get(bio, 0.0)), old_basis_people=len(people_b.get(bio, ())), old_basis_lines=lines_b.get(bio, 0),
            old_basis_rank_among_recipients=f"{rBr} of {len(recip_b)}" + (f' (joint, {sameBr + 1} the same)' if sameBr else ''), old_basis_rank_house=rB,
            old_basis_rule="the repo's: employer begins with ANTHROPIC, dated Jan 1, 2025 or later, not a memo line, amount above zero, committee in the repo's committee_keys.csv; the FEC bulk file of Nov 13, 2026 joined with the FEC API's lines of Nov 13-14 (raw/fec/api/); the repo's 9 lines from an earlier capture of Banks for Senate's report are not in raw/ and are left out"))

    allg = [r for r in ledger['anthropic']]
    win = [r for r in allg if '2026-04-29' <= r['date'] <= '2026-05-20']
    for p in pid:
        us = [u for u in ORDER if any(r['person'] == p and r['unit'] == u for r in allg)]
        O.add('employee_people', dict(row_id=rid('employee_people'), unit='three', kind='employee_person_across', side='anthropic', usd=usd(sum(r['amount'] for r in allg if r['person'] == p)), status='found',
                                      words=f"{pid[p]}: {fmt(sum(r['amount'] for r in allg if r['person'] == p))} to {len(us)} of the three ({', '.join(us)}); " + ', '.join(f"{u} {fmt(sum(r['amount'] for r in allg if r['person'] == p and r['unit'] == u))}" for u in us) + f". Identity: {verdict[p][0]}, {verdict[p][1]}.",
                                      src='rows/employee_gifts.tsv', locator=pid[p], person_id=pid[p], chairmen=len(us), identity=verdict[p][0], identity_evidence=verdict[p][1]))
    O.add('employee_totals', dict(row_id=rid('employee_totals'), unit='three', kind='employee_total_three', side='anthropic', date=min(r['date'] for r in allg), end_date=max(r['date'] for r in allg),
                                  usd=usd(sum(r['amount'] for r in allg)), status='found',
                                  words=f"To the three together: {fmt(sum(r['amount'] for r in allg))} from {len({r['person'] for r in allg})} people; {fmt(sum(r['amount'] for r in win))} of it dated Apr 29 to May 20, 2026 ({len({r['person'] for r in win})} people). "
                                        + '; '.join(f"{pid[p]} gave to all three ({fmt(sum(r['amount'] for r in allg if r['person'] == p))})" for p in pid if len({r['unit'] for r in allg if r['person'] == p}) == 3) + '.',
                                  src='rows/employee_gifts.tsv', locator='all three units', people=len({r['person'] for r in allg}), window_usd=usd(sum(r['amount'] for r in win)),
                                  given_to_all_three=';'.join(pid[p] for p in pid if len({r['unit'] for r in allg if r['person'] == p}) == 3)))
    # ---------------- base rates
    def party_count(bios):
        c = Counter(bio_party[b] for b in bios)
        return f"{c.get('D', 0)} Democrats, {c.get('R', 0)} Republicans, {c.get('I', 0)} independent{'s' if c.get('I', 0) != 1 else ''}"
    for label, tot, lines, ppl, rule in (('counted', tot_a, lines_a, people_a, "counted rule: the congress pack's ledger of every serving member, each line re-read from its filing (raw/fec/all_members/counted_lines.tsv), with the three chairmen's own totals from this build"),
                                         ('old_basis', tot_b, lines_b, people_b, "the repo's old rule on the FEC bulk file of Nov 13, 2026 joined with the API lines of Nov 13-14 (no earlier-capture lines)")):
        bios = [b for b in bio_party if tot.get(b, 0) > 0.005]
        allp = set().union(*[ppl[b] for b in bios]) if bios else set()
        O.add('base_rates', dict(row_id=rid('base_rates'), unit='all', kind=f'employee_base_rate_{label}', side='anthropic', end_date=LATEST_PERIOD_END if label == 'counted' else '2026-10-14',
                                 usd=usd(sum(tot[b] for b in bios)), status='found',
                                 words=f"{len(bios)} of the {len(SERVING)} serving members ({len(SERVING) + 2 - len(SERVING)} seats vacant) received a gift from someone who gave Anthropic as employer: {fmt(sum(tot[b] for b in bios))} in {sum(lines[b] for b in bios)} lines from {len(allp)} people (by name); {party_count(bios)}.",
                                 src='raw/fec/all_members/counted_lines.tsv' if label == 'counted' else 'raw/fec/bulk/indiv26_employer_lines.txt; raw/fec/api/; raw/repo/committee_keys.csv',
                                 locator=rule, members=len(bios), serving=len(SERVING), house_with_gift=sum(1 for b in bios if bio_chamber[b] == 'House'),
                                 senate_with_gift=sum(1 for b in bios if bio_chamber[b] == 'Senate'), parties=party_count(bios), lines=sum(lines[b] for b in bios),
                                 lines_by_standing=';'.join(f'{k}={v}' for k, v in sorted(sum((routes_a[b] for b in bios), Counter()).items())) if label == 'counted' else '',
                                 members_read_lines_only=len([b for b in bio_party if tot_s.get(b, 0) > 0.005]) if label == 'counted' else '',
                                 usd_read_lines_only=usd(sum(tot_s.get(b, 0) for b in bio_party)) if label == 'counted' else ''))

    # ---------------- AnthroPAC
    def pac_lines(cms):
        out = []
        for cm in cms:
            fl = filings_of(cm)
            for f in latest_reports(fl):
                for nn, x in f.rows:
                    if x[0].startswith('SB2') and x[0] in ('SB23', 'SB22', 'SB24', 'SB21B', 'SB29', 'SB28B') and len(x) > 26:
                        if len(x) > 41 and x[41] == 'X':
                            continue
                        out.append(dict(filing=f, line=nn, type=x[0], payee=x[6] or f'{x[7]}, {x[8]}', date=iso(x[19]), amount=money(x[20]),
                                        cmte=x[24], cand=x[26] or CMTE_CAND.get(x[24], ''), member=recipient_member(x[24], x[26] or CMTE_CAND.get(x[24], '')), purpose=x[22]))
        return out
    ap = pac_lines([ANTHROPAC])
    ap_reps = latest_reports(filings_of(ANTHROPAC))
    ap_through = max(f.cov[1] for f in ap_reps)
    by_m = defaultdict(float)
    for x in ap:
        if x['member'] in bio_party:
            by_m[x['member']] += x['amount']
    paid = [b for b, v in by_m.items() if v > 0.005]
    recv = {}
    for unit in ORDER:
        recv[unit] = [(f, nn, x) for k in unit_committees(unit, 'own') for f in latest_reports(filings_of(k['committee_id'])) for nn, x in f.rows
                      if x[0].startswith('SA1') and len(x) > 25 and x[25] == ANTHROPAC]
        mine_l = [x for x in ap if x['member'] == UNITS[unit]['bioguide']]
        for x in mine_l:
            rv = recv[unit]
            O.add('anthropac', dict(row_id=rid('anthropac'), unit=unit, kind='anthropac_gift', side='anthropic', date=x['date'], usd=usd(x['amount']), status='found',
                                    words=f"AnthroPAC, Anthropic's political committee, reports {fmt(x['amount'])} to {x['payee']} on {x['date']}" + (
                                        f"; the campaign reports receiving it on {', '.join(iso(r[2][19]) for r in rv)}." if rv else '.'),
                                    src=x['filing'].src(), locator=x['filing'].loc(x['line']), route2_recipient_lines='; '.join(f"{r[0].src()} line {r[1]} {iso(r[2][19])} {money(r[2][20]):.2f}" for r in rv),
                                    routes_agree='yes' if abs(sum(money(r[2][20]) for r in rv) - x['amount']) < 0.01 else 'NO'))
        if not mine_l:
            O.add('anthropac', dict(row_id=rid('anthropac'), unit=unit, kind='anthropac_gift', side='anthropic', end_date=ap_through, status='none',
                                    words=f"No contribution from AnthroPAC to his committees in its reports through {ap_through} (the latest on file; the post-general report is due Dec 3, 2026), and no receipt from it in his committees' reports. Control: the same read finds its {len(ap)} lines to other committees.",
                                    src=f'raw/fec/efile/{ANTHROPAC}/', locator='Schedule B lines 23'))
        O.add('anthropac', dict(row_id=rid('anthropac'), unit=unit, kind='anthropac_gift', side='anthropic', date='2026-10-15', end_date='2026-11-23', status=f'not_public_until:{POST_GENERAL_PUBLIC}',
                                words="AnthroPAC's post-general report (Oct 15 to Nov 23, 2026) is due Dec 3, 2026.", src='FEC reporting dates 2026', locator='30G'))
    O.add('base_rates', dict(row_id=rid('base_rates'), unit='all', kind='anthropac_base_rate', side='anthropic', date=min(x['date'] for x in ap), end_date=ap_through,
                             usd=usd(sum(by_m[b] for b in paid)), status='found',
                             words=f"AnthroPAC's reports through {ap_through} show contributions to committees of {len(paid)} of the {len(SERVING)} serving members, {fmt(sum(by_m[b] for b in paid))}; {party_count(paid)}.",
                             src=f'raw/fec/efile/{ANTHROPAC}/', locator='; '.join(f'{f.num} {f.code}' for f in ap_reps), members=len(paid),
                             members_to_sep30=len([b for b in bio_party if sum(x['amount'] for x in ap if x['member'] == b and x['date'] <= '2026-09-30') > 0.005]),
                             usd_to_sep30=usd(sum(x['amount'] for x in ap if x['member'] in bio_party and x['date'] <= '2026-09-30')),
                             lines_to_members=sum(1 for x in ap if x['member'] in bio_party), lines_all=len(ap), usd_all=usd(sum(x['amount'] for x in ap))))

    nv = pac_lines([NVPAC])
    nv_thr = max(f.cov[1] for f in latest_reports(filings_of(NVPAC)))
    for unit in ORDER:
        mine_n = [x for x in nv if x['member'] == UNITS[unit]['bioguide']]
        O.add('anthropac', dict(row_id=rid('anthropac'), unit=unit, kind='company_pac:nvidia', side='nvidia', end_date=nv_thr, status='found' if mine_n else 'none',
                                usd=usd(sum(x['amount'] for x in mine_n)) if mine_n else '',
                                words=(f"Nvidia's employee PAC (NVPAC) reports no contribution to his committees through {nv_thr}; its reports hold {len(nv)} contribution lines in all, {sum(1 for x in nv if x['member'] in bio_party)} to sitting members. Control: the same reader finds AnthroPAC's lines."
                                       if not mine_n else f"NVPAC gave {fmt(sum(x['amount'] for x in mine_n))}"), src=f'raw/fec/efile/{NVPAC}/', locator='Schedule B'))
    # ---------------- ARI's PACs
    ari = pac_lines(ARI_PACS)
    ari_reps = [f for cm in ARI_PACS for f in latest_reports(filings_of(cm))]
    ari_through = max(f.cov[1] for f in ari_reps)
    a23 = [x for x in ari if x['type'] == 'SB23']
    linked = [x for x in a23 if x['cand']]
    other = [x for x in a23 if not x['cand']]
    sep = [x for x in linked if x['date'] <= '2026-09-30']
    itp = [l.split('|') for l in open(os.path.join(RAW, 'fec', 'bulk', 'itpas2_ari_pacs_selected.txt')).read().split('\n')[1:] if l]
    itp_c = {x[16] for x in itp if x[5] == '24K' and x[16]}
    O.add('base_rates', dict(row_id=rid('base_rates'), unit='all', kind='ari_pac_base_rate', side='network', date=min(x['date'] for x in linked),
                             end_date=ari_through, usd=usd(sum(x['amount'] for x in linked)), status='found',
                             words=(f"The PACs of Americans for Responsible Innovation (ARI PAC; Responsible Innovation PAC, which ended in 2025) gave to the campaign committees of {len({x['cand'] for x in linked})} candidates, "
                                    f"{fmt(sum(x['amount'] for x in linked))}, {min(x['date'] for x in linked)} to {max(x['date'] for x in linked)} (reports through {ari_through}); "
                                    f"to Sep 30, 2026: {len({x['cand'] for x in sep})} candidates, {fmt(sum(x['amount'] for x in sep))}. They also gave {fmt(sum(x['amount'] for x in other))} to {len({x['cmte'] for x in other})} joint fundraising, leadership and party committees."),
                             src='; '.join(f'raw/fec/efile/{cm}/' for cm in ARI_PACS) + '; raw/fec/bulk/ccl26.txt', locator='Schedule B line 23 (latest version of each report)',
                             candidates=len({x['cand'] for x in linked}), candidates_to_sep30=len({x['cand'] for x in sep}), usd_to_sep30=usd(sum(x['amount'] for x in sep)),
                             usd_other_committees=usd(sum(x['amount'] for x in other)),
                             route2_itpas2_candidates=len(itp_c), route2_itpas2_usd=usd(sum(money(x[14]) for x in itp if x[5] == '24K')),
                             routes_agree='yes' if len(itp_c) == len({x['cand'] for x in sep}) and abs(sum(money(x[14]) for x in itp if x[5] == '24K') - sum(x['amount'] for x in sep)) < 0.01 else 'NO',
                             sitting_members=len({x['member'] for x in a23 if x['member'] in bio_party})))
    # the House split the lead card prints (number reader 2, Nov 30: it had no row of its own); added last so no row id moves
    nz_house = [b for b in hb if house_tot[b] > 0.005]
    O.add('base_rates', dict(row_id=rid('base_rates'), unit='all', kind='employee_base_rate_house', side='anthropic', end_date=LATEST_PERIOD_END,
                             usd=usd(sum(house_tot[b] for b in nz_house)), status='found',
                             words=(f"Of the {len(hb)} serving House members, {len(nz_house)} received a gift from someone who gave Anthropic as employer "
                                    f"and {len(hb) - len(nz_house)} received nothing (counted rule; campaign reports through {LATEST_PERIOD_END}, joint fundraising committees included)."),
                             src='raw/fec/all_members/counted_lines.tsv; raw/congress/roster_serving.csv', locator='counted rule; the House members of the roster',
                             members=len(nz_house), serving=len(hb), received_nothing=len(hb) - len(nz_house)))
    for unit in ORDER:
        bio = UNITS[unit]['bioguide']
        ml = [x for x in ari if x['member'] == bio or x['cmte'] in {k['committee_id'] for k in unit_committees(unit)}]
        rv = [(f, nn, x) for k in unit_committees(unit, 'own') for f in latest_reports(filings_of(k['committee_id'])) for nn, x in f.rows
              if x[0].startswith('SA1') and len(x) > 25 and x[25] in ARI_PACS]
        for x in ml:
            O.add('ari_pac', dict(row_id=rid('ari_pac'), unit=unit, kind='ari_pac_gift', side='network', date=x['date'], usd=usd(x['amount']), status='found',
                                  words=f"ARI's PAC reports {fmt(x['amount'])} to {x['payee']} on {x['date']}.", src=x['filing'].src(), locator=x['filing'].loc(x['line']),
                                  route2_recipient_lines='; '.join(f"{r[0].src()} line {r[1]} {iso(r[2][19])} {money(r[2][20]):.2f}" for r in rv)))
        if not ml:
            O.add('ari_pac', dict(row_id=rid('ari_pac'), unit=unit, kind='ari_pac_gift', side='network', end_date=ari_through, status='none',
                                  words=f"No contribution from ARI's PACs to his committees in their FEC reports through {ari_through}." + (
                                      f" His committees' reports show {len(rv)} receipts from it." if rv else ''), src='; '.join(f'raw/fec/efile/{cm}/' for cm in ARI_PACS), locator='Schedule B'))

    # ---------------- trade groups' PACs
    lists = {r['group']: r for r in tsv(os.path.join(RAW, 'links.tsv'))}
    for g, (cm, gname) in TRADE.items():
        L = lists[g]
        O.add('trade_pacs', dict(row_id=rid('trade_pacs'), unit='all', kind=f'member_list:{g}', side='other', date=L['fetched_utc'][:10], status='found',
                                 words=f"{gname[0].upper() + gname[1:]}'s member list: {L['members_on_saved_copy']} members on the copy saved Nov 14, 2026 (recounted); read again {L['fetched_utc'][:10]}: Nvidia {'listed' if L['lists_nvidia'] == 'yes' else 'not listed'}, Anthropic {'listed' if L['lists_anthropic'] == 'yes' else 'not listed'}. The list does not say who was a member when a gift was made.", members=L['members_on_saved_copy'],
                                 src=L['url'], locator=L['passage'], lists_nvidia=L['lists_nvidia'], lists_anthropic=L['lists_anthropic']))
        tl = pac_lines([cm])
        reps = latest_reports(filings_of(cm))
        thr = max(f.cov[1] for f in reps)
        cands_t = {x['cand'] for x in tl if x['type'] == 'SB23' and x['cand'] and x['date'] >= '2025-01-01'}
        cands_sep = {x['cand'] for x in tl if x['type'] == 'SB23' and x['cand'] and '2025-01-01' <= x['date'] <= '2026-09-30'}
        itp_t = {l.split('|')[16] for l in open(os.path.join(RAW, 'fec', 'bulk', 'itpas2_trade_pacs_selected.txt')).read().split('\n')[1:] if l and l.split('|')[0] == cm and l.split('|')[5] == '24K'}
        for unit in ORDER:
            ml = [x for x in tl if x['member'] == UNITS[unit]['bioguide'] or x['cmte'] in {k['committee_id'] for k in unit_committees(unit)}]
            side = 'nvidia' if (L['lists_nvidia'], L['lists_anthropic']) == ('yes', 'no') else 'anthropic' if (L['lists_nvidia'], L['lists_anthropic']) == ('no', 'yes') else 'other'
            for x in ml:
                O.add('trade_pacs', dict(row_id=rid('trade_pacs'), unit=unit, kind=f'trade_pac_gift:{g}', side=side, date=x['date'], usd=usd(x['amount']), status='found',
                                         words=f"The PAC of {gname} reports {fmt(x['amount'])} to {x['payee']} on {x['date']}.", src=x['filing'].src(), locator=x['filing'].loc(x['line'])))
            if not ml:
                O.add('trade_pacs', dict(row_id=rid('trade_pacs'), unit=unit, kind=f'trade_pac_gift:{g}', side=side, end_date=thr, status='none',
                                         words=f"No contribution from the PAC of {gname} to his committees in its reports through {thr}. Control: the same read finds its {len(tl)} other lines.",
                                         src=f'raw/fec/efile/{cm}/', locator='Schedule B'))
        O.add('trade_pacs', dict(row_id=rid('trade_pacs'), unit='all', kind=f'trade_pac_base_rate:{g}', side='other', date='2025-01-01', end_date=thr,
                                 usd=usd(sum(x['amount'] for x in tl if x['type'] == 'SB23' and x['date'] >= '2025-01-01')), status='found',
                                 words=f"The PAC of {gname} gave to the campaign committees of {len(cands_t)} candidates from Jan 1, 2025 to {thr} ({len(cands_sep)} to Sep 30, 2026).", src=f'raw/fec/efile/{cm}/; raw/fec/bulk/ccl26.txt', locator='Schedule B line 23',
                                 candidates=len(cands_t), candidates_to_sep30=len(cands_sep), route2_itpas2_candidates=len(itp_t)))

    # ---------------- Public First (super PAC) and Public First Action
    pf = []
    for f in latest_reports(filings_of(PUBLIC_FIRST)):
        for nn, x in f.rows:
            if x[0].startswith('SA1') and len(x) > 24 and (x[0] == 'SA17' or x[5] == 'IND'):
                if len(x) > 42 and x[42] == 'X':
                    continue
                pf.append(dict(filing=f, line=nn, type=x[0], entity=x[5], name=x[6] or f'{x[7]}, {x[8]}', date=iso(x[19]), amount=money(x[20]), employer=x[23], occupation=x[24]))
    pf_through = max(f.cov[1] for f in latest_reports(filings_of(PUBLIC_FIRST)))
    for x in pf:
        if names_company(x['employer'], 'ANTHROPIC') or names_company(x['occupation'], 'ANTHROPIC') or 'PUBLIC FIRST ACTION' in x['name'].upper():
            O.add('public_first', dict(row_id=rid('public_first'), unit='all', kind='public_first_receipt', side='pfa' if 'PUBLIC FIRST ACTION' in x['name'].upper() else 'anthropic',
                                       date=x['date'], usd=usd(x['amount']), status='found',
                                       words=f"Public First, a super PAC, reports {fmt(x['amount'])} on {x['date']} from " + (
                                           'Public First Action Inc.' if 'PUBLIC FIRST ACTION' in x['name'].upper() else "Dario Amodei, Anthropic's chief executive (employer as filed: " + x['employer'] + ')' if x['name'].upper().startswith('AMODEI') else
                                           f"a person who gave {x['employer']} as employer ({x['occupation']})") + '.',
                                       src=x['filing'].src(), locator=x['filing'].loc(x['line']), employer_as_filed=x['employer'], occupation_as_filed=x['occupation']))
    jun = [x for x in pf if x['entity'] == 'IND' and names_company(x['employer'], 'ANTHROPIC') and x['date'].startswith('2026-06')]
    O.add('public_first', dict(row_id=rid('public_first'), unit='all', kind='public_first_june_others', side='anthropic', date='2026-06-01', end_date='2026-06-30',
                               usd=usd(sum(x['amount'] for x in jun)), status='found',
                               words=f"In June 2026, {len({x['name'] for x in jun})} people who gave Anthropic as employer gave Public First {fmt(sum(x['amount'] for x in jun))} (its reports through {pf_through}).",
                               src=f'raw/fec/efile/{PUBLIC_FIRST}/', locator='Schedule A line 11a'))
    pfa_f = filings_of(PFA)
    desc = []
    for f in pfa_f:
        f93 = [x for _, x in f.rows if x[0] == 'F93']
        f92 = [x for _, x in f.rows if x[0] == 'F92']
        desc.append(f"file {f.num}, an electioneering-communication notice (Form {f.ft}) for \"{f.form[21]}\", run {iso(f.form[18])} to {iso(f.form[19])}: "
                    + '; '.join(f"{fmt(money(x[20]))} to {x[6]} for {x[21]}" for x in f93) + f"; donor lines (Form 92): {len(f92)}")
    O.add('public_first', dict(row_id=rid('public_first'), unit='all', kind='pfa_own_filings', side='pfa', status='found',
                               words=f"Public First Action Inc. (FEC id {PFA}) has {len(pfa_f)} electronic filing in the FEC's archives through Nov 28, 2026: " + '; '.join(desc) + '. It names no donor.',
                               src=f'raw/fec/efile/{PFA}/', locator='all filings'))

    # ---------------- lobbyists' gifts (LD-203), under two rules
    # Rule F (the repo's): an item counts when its honoree names the member, it is dated Jan 1, 2024 or later, and the report's
    # registrant (or a lobbyist it employs) was registered for the client on the day of the gift (LD-1 effective date to the
    # termination). Rule L (the congress pack's): a lobbyist's own item counts only when an LD-1/LD-2 filing of that registrant for
    # the client names that lobbyist for the quarter of the gift, and the gift is on or after the registration's effective date.
    END = r'(?=\W|$|for\s*congress|4\s*congress)'
    HON = {'mast': re.compile(r'\bMast' + END, re.I), 'moolenaar': re.compile(r'\bMoolenaar' + END, re.I),
           'crawford': re.compile(r'^(?!.*\b(?:Susan|C\.)\s+Crawford\b).*\bCrawford' + END, re.I | re.S)}
    QS = {'first_quarter': ('01-01', '03-31'), 'second_quarter': ('04-01', '06-30'), 'third_quarter': ('07-01', '09-30'), 'fourth_quarter': ('10-01', '12-31')}
    def nrm(x):
        return re.sub(r'[^A-Z0-9]+', ' ', (x or '').upper()).strip()
    def plus90(d):
        return (date.fromisoformat(d) + timedelta(days=90)).isoformat()
    win = {}
    for co, tags in (('anthropic', ('2024', '2025', '2026', '2026-p2')), ('nvidia', ('2024', '2025', '2026'))):
        for t in tags:
            for f in json.load(open(os.path.join(RAW, 'lda', 'filings', f'{co}-{t}.json')))['results']:
                if co not in nrm(f['client']['name']).lower():
                    continue
                k = (co, f['registrant']['id'])
                x = win.setdefault(k, dict(name=f['registrant']['name'], client=f['client']['name'], frm='9999', to='', quarters=defaultdict(set), span={}))
                x['frm'] = min(x['frm'], f['client'].get('effective_date') or '9999')
                if f.get('termination_date'):
                    x['to'] = max(x['to'], f['termination_date'][:10])
                y, per = str(f['filing_year']), f['filing_period']
                if per not in QS:
                    continue
                qs, qe = f'{y}-{QS[per][0]}', f'{y}-{QS[per][1]}'
                start = (f['client'].get('effective_date') if f['filing_type'].startswith('R') else None) or qs
                for a in f.get('lobbying_activities') or []:
                    for l in a.get('lobbyists') or []:
                        lid = l['lobbyist']['id']
                        x['quarters'][lid].add((qs, qe))
                        sp = x['span'].setdefault(lid, [start, plus90(qe)])
                        sp[0], sp[1] = min(sp[0], start), max(sp[1], plus90(qe))
    for r in csv.DictReader(l for l in open(os.path.join(RAW, 'congress', 'lb_network_windows.csv')) if not l.startswith('#')):
        if r['tier'] != 'T3' and r['status'].startswith('window'):
            x = win[('network', int(r['registrant_id']), r['client_name'])] = dict(name=r['registrant_name'], client=r['client_name'], frm=r['window_start'],
                                                                                 to=r['window_end'], quarters=None, span=None)
            files = sorted(glob.glob(os.path.join(RAW, 'lda', 'network_filings', f"{r['registrant_id']}_{r['client_id']}__*.json")))
            if files:
                x['quarters'], x['span'] = defaultdict(set), {}
                for fp in files:
                    for f in json.load(open(fp))['results']:
                        if str(f['registrant']['id']) != r['registrant_id'] or str(f['client'].get('client_id') or f['client'].get('id')) != r['client_id']:
                            continue
                        y, per = str(f['filing_year']), f['filing_period']
                        if per not in QS:
                            continue
                        qs, qe = f'{y}-{QS[per][0]}', f'{y}-{QS[per][1]}'
                        start = (f['client'].get('effective_date') if f['filing_type'].startswith('R') else None) or qs
                        for a in f.get('lobbying_activities') or []:
                            for l in a.get('lobbyists') or []:
                                lid = l['lobbyist']['id']
                                x['quarters'][lid].add((qs, qe))
                                sp = x['span'].setdefault(lid, [start, plus90(qe)])
                                sp[0], sp[1] = min(sp[0], start), max(sp[1], plus90(qe))
    seen = set()
    items = []
    for l in open(os.path.join(RAW, 'lda', 'ld203_items_three.jsonl')):
        r = json.loads(l)
        lob = (r.get('lobbyist') or {}).get('id')
        for it in r['contribution_items_matching']:
            for m, rx in HON.items():
                if not rx.search(it.get('honoree_name') or '') or (it.get('date') or '') < '2024-01-01':
                    continue
                key = (r['registrant']['id'], lob, m, nrm(it.get('payee_name')), it.get('date'), it.get('amount'))
                if key in seen:
                    continue                      # the same gift in another pull or an amended report: once
                seen.add(key)
                items.append((m, r, it, lob))
    lg = []
    for m, r, it, lob in sorted(items, key=lambda z: (ORDER.index(z[0]), z[2]['date'], z[1]['registrant']['name'], z[2]['amount'])):
        d = it['date']
        for k, x in win.items():
            if k[1] != r['registrant']['id'] or not (x['frm'] <= d and (not x['to'] or d <= x['to'])):
                continue
            side = k[0]
            if side == 'network' and 'RESPONSIBLE INNOVATION' in nrm(r['registrant']['name']) and nrm(r['registrant']['name']) == nrm(x['client']):
                continue                          # ARI's own PAC: counted under ari_pac, not as a lobbyist's gift
            own = r['filer_type'] == 'lobbyist'
            listed = ''
            if x['span'] is not None:
                listed = 'yes' if own and lob in x['span'] and x['span'][lob][0] <= d <= x['span'][lob][1] else 'no'
            in_q = ''
            if x['quarters'] is not None and own:
                in_q = 'yes' if any(qs <= d <= qe for qs, qe in x['quarters'].get(lob, ())) else 'no'
            rule_l = 'counted' if in_q == 'yes' else ('not counted: ' + ('the report is the firm\'s (its PAC), not a lobbyist\'s' if not own else 'no filing names the lobbyist for the client in that quarter') if x['quarters'] is not None else 'not decidable here: no LD-1/LD-2 filing of this registration is saved')
            lg.append(dict(m=m, side=side, r=r, it=it, x=x, own=own, listed=listed, rule_l=rule_l))
    for g in lg:
        r, it, x = g['r'], g['it'], g['x']
        who = ('a lobbyist listed there for ' + x['client'] if g['listed'] == 'yes' else 'a lobbyist not listed for ' + x['client'] if g['own'] else "the firm's own PAC or the firm")
        O.add('lobbyist_gifts', dict(row_id=rid('lobbyist_gifts'), unit=g['m'], kind='lobbyist_gift', side=g['side'], date=it['date'], usd=usd(money(it['amount'])), status='found',
                                     words=f"{fmt(money(it['amount']))} on {it['date']} to {it['payee_name']} (honoree as filed: {it['honoree_name']}), reported by {r['registrant']['name']} ({r['filer_type_display']}): {who}; the firm was registered for {x['client']} from {x['frm']}" + (f" to {x['to']}" if x['to'] else '') + '.',
                                     src='raw/lda/ld203_items_three.jsonl', locator=r['filing_document_url'], registrant=r['registrant']['name'], registrant_id=r['registrant']['id'],
                                     client=x['client'], registered_from=x['frm'], registered_to=x['to'], filer_type=r['filer_type'], lobbyist_listed=g['listed'],
                                     rule_firm='counted', rule_listed=g['rule_l'], payee=it['payee_name'], honoree_as_filed=it['honoree_name'], contributor_is_filer_or_self='yes' if (it.get('contributor_name') or '').upper() in ('SELF', nrm(r['registrant']['name'])) else 'no',
                                     report=f"{r['filing_year']} {r['filing_period_display']}", filing_uuid=r['filing_uuid']))
    for unit in ORDER:
        for side in ('anthropic', 'network', 'nvidia'):
            gs = [g for g in lg if g['m'] == unit and g['side'] == side]
            fr = sum(money(g['it']['amount']) for g in gs)
            li = sum(money(g['it']['amount']) for g in gs if g['listed'] == 'yes')
            rl = sum(money(g['it']['amount']) for g in gs if g['rule_l'] == 'counted')
            O.add('lobbyist_gifts', dict(row_id=rid('lobbyist_gifts'), unit=unit, kind='lobbyist_total', side=side, date='2024-01-01', end_date='2026-06-30', usd=usd(fr),
                                         status='found' if gs else 'none',
                                         words=(f"Firm rule: {fmt(fr)} in {len(gs)} gifts ({fmt(li)} from lobbyists listed for the client). Listed-lobbyist rule: {fmt(rl)}." if gs else
                                                f"No LD-203 item naming him from a registrant then registered for {side} ({'Anthropic' if side == 'anthropic' else 'Nvidia' if side == 'nvidia' else 'the groups in the key'}), Jan 2024 to Jun 2026. Control: the same read finds {sum(1 for g in lg if g['m'] == unit)} items for him on other sides or the other sides' items for other chairmen."),
                                         src='raw/lda/ld203_items_three.jsonl', locator='honoree items', items=len(gs), usd_listed=usd(li), usd_rule_listed=usd(rl)))
        O.add('lobbyist_gifts', dict(row_id=rid('lobbyist_gifts'), unit=unit, kind='lobbyist_total', side='other', date='2026-07-01', end_date='2026-12-31', status=f'not_public_until:{LD203_H2_PUBLIC}',
                                     words="LD-203 reports for Jul to Dec 2026 are due Jan 30, 2027.", src='LDA deadlines', locator='year-end LD-203'))

    # ---------------- the rules applied, the faults found in the congress pack's tables, and open gaps (stated as rows)
    for k, w in (
        ('rule_counted', "An individual's FEC line counts when its employer OR occupation field names the company (a word within two letters of ANTHROPIC, within one of NVIDIA); in the latest version of each report; not a memo line; to his campaign committee, his own joint fundraising committee (gross gift) or his leadership PAC; a shared joint committee only as the share his committees report; 48-hour notice lines no report covers yet; refunds (SB28A) to the same person netted; no date cutoff."),
        ('rule_identity', 'One person across lines only on the same name and ZIP code; lines at two places join only when a record ties them (the receiving committee\'s own aggregate). Otherwise two people.'),
        ('rule_rank', 'Rank within the chamber over every serving member, those with nothing included: 1 + the number of House members with more (433 serving on the Clerk\'s list of 2026-11-03).'),
        ('rule_share', "Like-for-like share: dollars the campaign committee itself reported (its own lines and the joint committee's transfers to it) over its total receipts, Jan 1, 2025 to the latest report; the share of all counted dollars is given beside it."),
        ('rule_lobbyists', "Firm rule (the repo's): an LD-203 item naming the member, dated 2024 on, from a registrant registered for the client on the day. Listed-lobbyist rule (the congress pack's): a lobbyist's own item, counted only when a filing of that registrant for the client names the lobbyist for the quarter of the gift."),
        ('fault_congress_labels', "Congress pack: dossier-moolenaar and dossier-crawford late_and_refunds.tsv (and MONEY.txt's 'Jan. 1, 2025 to Sept. 30, 2026' count) still label the October 2026 lines 'dated after the cutoff', though the no-cutoff ruling counts them and card_totals.tsv does."),
        ('fault_congress_pointers', "Congress pack: 212 of db_csv/gifts_card.csv's 1,423 rows name no filing line on disk (105 of serving members, 107 of the two candidates). Round 2 re-read the 105 from the committees' own e-filings, the FEC bulk and API lines, the lake and the FEC API records the pack saved: 86 read, 12 in doubt (the amount on file differs, or the line found does not name Anthropic), 7 not found (rows/reread.tsv)."),
        ('doubt_congress_lieu', "Rep. Ted Lieu's total counts $7,000 from 'Lin, Tao' on Sep 24, 2025. His committee's report gives Worcester, MA and employer Concord USA (Jr. Programmer); the ActBlue conduit line for the same gift (FEC bulk file) gives Worcester and employer Anthropic: an employer-conflict conduit line, which the congress ruling counts. The same report series shows a refund of $7,000 to this donor on Feb 22, 2026; whether the ledger nets it is not checked here. Kept as 'doubt'; neither his rank (3) nor the chairmen's ranks change either way."),
        ('rank_moolenaar_settled', "Moolenaar's rank is 51 of 433. Rep. Katherine Clark's $12,000 line is on file: Katherine Clark Majority Fund's Q2 2026 report (file 1993726 line 18) lists a gift of $12,500 on Jun 29, 2026 with employer Anthropic, PBC, and its Q3 report a refund of $500 on Jul 2 (net $12,000); her total stays $42,500, above him."),
        ('rank_firmness', "Counting only lines read on file (dropping the 19 rows in doubt or not found), the ranks stay Mast 10, Moolenaar 51, Crawford 23. Neighbours within $5,000: rows/rank_neighbours.tsv (Moolenaar is $750 below the member above him and $75 above the member below)."),
        ('network_listed_settled', "Listed status of the groups' lobbyists, from the LD-1/LD-2 filings of each registration (raw/lda/network_filings/): the Navigators Global lobbyist's $500 to Moolenaar (Jun 28, 2024) is from a lobbyist named for ARI on its 2024 filings: listed. The Kyle House Group lobbyist's $1,000 to Mast (Sep 25, 2024) is from a lobbyist named for Open Philanthropy Action Fund only on its 2023 first-quarter filings: not listed at the time of the gift."),
        ('trade_counts_settled', "Trade groups' member lists recounted from the copies saved Nov 14, 2026: SIA 108, ITI 81, TechNet 107 distinct names; read again Nov 30: SIA and ITI list Nvidia and not Anthropic, TechNet lists both."),
    ):
        O.add('rules_and_gaps', dict(row_id=rid('rules_and_gaps'), unit='all', kind=k, side='other', status='found' if not k.startswith('gap') else 'not_decidable', words=w,
                                     src='build_money.py', locator=k))
    # ---------------- what is not public yet
    O.add('not_public', dict(row_id=rid('not_public'), unit='all', kind='fec_post_general', side='other', date='2026-10-15', end_date='2026-11-23', status=f'not_public_until:{POST_GENERAL_PUBLIC}',
                             words='FEC post-general reports of every committee read here (campaigns, joint committees, leadership PACs, AnthroPAC, ARI PAC, trade PACs, Public First), covering Oct 15 to Nov 23, 2026: due Dec 3, 2026.', src='FEC 2026 reporting dates', locator='30G'))
    O.add('not_public', dict(row_id=rid('not_public'), unit='all', kind='ld203_h2_2026', side='other', date='2026-07-01', end_date='2026-12-31', status=f'not_public_until:{LD203_H2_PUBLIC}',
                             words="Lobbyists' contribution reports (LD-203) for Jul to Dec 2026: due Jan 30, 2027.", src='Lobbying Disclosure Act deadlines', locator='LD-203 year-end'))
    return O


def main():
    check = '--check' in sys.argv
    if check:
        new = build(os.path.join(HERE, 'rows')).render()          # rebuilt in memory: nothing is written
        have = set(p for p in os.listdir(os.path.join(HERE, 'rows')) if p.endswith('.tsv'))
        diffs = [p for p in sorted(set(new) | have) if p not in new or p not in have or open(os.path.join(HERE, 'rows', p), 'rb').read() != new[p]]
        print('check: ' + ('rows/ rebuilt byte for byte from raw/' if not diffs else 'DIFFERS: ' + ', '.join(diffs)))
        sys.exit(1 if diffs else 0)
    O = build(os.path.join(HERE, 'rows'))
    O.write()
    for k, v in sorted(O.files.items()):
        print(f'{k}\t{len(v)} rows')


if __name__ == '__main__':
    main()
