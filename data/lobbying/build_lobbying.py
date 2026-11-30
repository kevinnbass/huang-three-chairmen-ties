#!/usr/bin/env python3
"""Lobbying reports and bills of the three chairmen (Rep. Brian Mast, Rep. John Moolenaar, Rep. Rick Crawford), rebuilt from primary records.

Run from this folder:   python3 -I build_lobbying.py           (writes rows/)
                        python3 -I build_lobbying.py --check   (rebuilds into a temporary folder; exit 1 if any byte of rows/ differs)
Needs only Python 3.9+ (standard library). Reads only raw/ (see raw/MANIFEST.sha256: every file's sha256, size, source address and
fetch time; the build refuses to run if a file's hash differs).

WHAT IT READS
  raw/lda/*.json                  the Senate's lobbying-disclosure API (lda.gov/api/v1/filings/), one answer per query: client_name=
                                  anthropic / nvidia / each group in the repository's key, filing years 2024, 2025, 2026 (fetched Nov 30, 2026).
  raw/billstatus/bulk/*.zip       govinfo's BILLSTATUS bulk files of the 119th Congress: every House bill and resolution (hr, hres, hjres,
                                  hconres: every measure a House member can sponsor or cosponsor) and every Senate bill (s).
  raw/billstatus/118/*.xml        BILLSTATUS records of the 118th-Congress House bills that the 2024 reports name by number.
  raw/crec/*.htm                  the Congressional Record pages that print the texts of the Senate amendments the reports name.
  raw/house/                      the House Foreign Affairs Committee's markup pages (docs.house.gov) and the vote records of its votes
                                  to report the chairmen's bills; raw/hand/committee_vote_images.tsv holds the tallies the builder read
                                  from those records (page images with no text layer), which this build checks against BILLSTATUS.
  raw/hand/plain_words.tsv        a few plain words for each bill a report names, written by the builder from the official title.

THE RULES
  Population. A bill is "his" when the BILLSTATUS record lists him as sponsor or cosponsor (a withdrawn cosponsorship is kept and marked).
  Reports. Every LD-2 quarterly report (registrations, RR and RA, are not reports of activity) filed for Anthropic, Nvidia or one of the
    groups. A report and a later filing for the same quarter (an amendment, or a second report of the same type) share registrant, client, year
    and quarter; the one posted last is current and the only one counted.
    In-house means the client filed for itself (the API's client_self_select).
  Congress. A report of 2024 names bills of the 118th Congress; of 2025 or 2026, of the 119th.
  How a report names one of his bills (one basis per report and bill, the first that holds, in this order):
    own number          the text gives the bill's number;
    companion number    the text gives the number of its Senate companion and not its own (companion: a Senate bill with the same
                        short title; when both bills carry a long form of the title, the long forms must agree; a title held only in
                        short form must be held by no third bill);
    Senate amendment    the text gives the number of a Senate amendment whose text in the Congressional Record says it may be cited by
                        the bill's title (with or without the act's name in the report);
    name only           the text gives the bill's title (a title no bill outside the bill and its companion carries) without a number
                        of the bill or a companion, and the title is not the title of the bill whose number it follows;
    portion             (status not_decidable) the text gives only the number of a larger bill whose record lists his bill's title as
                        a title "for portions of this bill"; the report does not say it lobbied on that part.
  A report names a bill; it does not say which office was contacted or what was asked. The API lists the houses and agencies contacted for
  each issue area (column entities); it does not list offices.
  Spending. In-house reports give expenses, which by the LDA's rules include what the client paid its outside firms; firms give income.
    The two are never added.
WHAT IT WRITES (rows/, tab-separated, every table with the columns row_id unit kind side date end_date usd status words src locator first)
  reports.tsv                one row per filing read (current or not), with spend and every bill number it names.
  reports_naming_bills.tsv   one row per current report x bill x chairman: how it is named, the passage, the issue codes.
  bills.tsv                  one row per chairman x bill he sponsored or cosponsored (119th Congress; and the 118th bill named in 2024).
  committee_actions.tsv      committee and floor actions and votes of the bills reports name, the chip-export bills and the bills he
                             sponsored; the Foreign Affairs vote records; Senate amendments; bills that carry his bill as a portion.
  lobbying_by_quarter.tsv    per chairman, side and quarter, 2024 Q1 to 2026 Q4: reports filed and reports naming his bills.
  lobbying_spend.tsv         per side and quarter: Anthropic's and Nvidia's own expenses and their firms' income.
  none.tsv                   what was searched and not found, each with the control that shows the search could find it.
"""
import argparse, csv, filecmp, hashlib, html, io, json, re, sys, tempfile, zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict, Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / 'raw'
UNITS = {'M001199': 'mast', 'M001194': 'moolenaar', 'C001087': 'crawford'}
SURNAME = {'mast': 'Mast', 'moolenaar': 'Moolenaar', 'crawford': 'Crawford'}
FULL = {'mast': 'Rep. Brian Mast', 'moolenaar': 'Rep. John Moolenaar', 'crawford': 'Rep. Rick Crawford'}
REQ = ['row_id', 'unit', 'kind', 'side', 'date', 'end_date', 'usd', 'status', 'words', 'src', 'locator']
QUARTERS = [(y, q) for y in (2024, 2025, 2026) for q in (1, 2, 3, 4)]
LAST_FILED = (2026, 3)            # the latest quarter whose reports were due (Oct 20, 2026) before the fetch of Nov 30, 2026
Q4_DUE = '2027-01-20'             # LD-2 reports for Oct-Dec 2026 are due Jan 20, 2027
PERIOD = {'first_quarter': 1, 'second_quarter': 2, 'third_quarter': 3, 'fourth_quarter': 4}
QSPAN = {1: ('01-01', '03-31', 'Jan-Mar'), 2: ('04-01', '06-30', 'Apr-Jun'), 3: ('07-01', '09-30', 'Jul-Sep'), 4: ('10-01', '12-31', 'Oct-Dec')}
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
# the groups in the repository's key that file lobbying reports; the client names each query may return as that group
GROUPS = {'ari': ('Americans for Responsible Innovation', r'^AMERICANS FOR RESPONSIBLE INNOVATION'),
          'opaf': ('Open Philanthropy Action Fund', r'^OPEN PHILANTHROPY ACTION FUND$'),
          'fli': ('Future of Life Institute', r'^FUTURE OF LIFE INSTITUTE$'),
          'cais': ('Center for AI Safety Action Fund', r'^(CENTER FOR AI SAFETY ACTION FUND|CAIS AF \(CENTER FOR AI SAFETY ACTION FUND\))'),
          'ifp': ('IFP Action (Institute for Progress)', r'IFP ACTION$'),
          'fai': ('Foundation for American Innovation', r'^THE FOUNDATION FOR AMERICAN INNOVATION$')}
# queries that found no filing of a group in the key (searched to show the absence; each is a none row)
EMPTY_QUERIES = {'coefficient': 'Coefficient Giving (Open Philanthropy\'s new name)', 'ifp2': 'the Institute for Progress under that name',
                 'horizon': 'the Horizon Institute for Public Service', 'cnas': 'the Center for a New American Security',
                 'carnegie': 'the Carnegie Endowment for International Peace', 'pfa': 'Public First Action'}
# a client a query returned that is not the group searched for (the search matches the words in any order)
NOT_OURS = {'FIRST PUBLIC HYDROGEN AUTHORITY': 'pfa'}

NUM = re.compile(r'(?<![A-Za-z]\.)(?<![A-Za-z])(H\.\s?R\.|H\.\s?Res\.|H\.\s?J\.\s?Res\.|H\.\s?Con\.\s?Res\.|S\.\s?Res\.|S\.\s?J\.\s?Res\.|S\.\s?Con\.\s?Res\.|S\.)\s?(\d{1,5})\b')
TYPE_OF = {'H.R.': 'HR', 'H.Res.': 'HRES', 'H.J.Res.': 'HJRES', 'H.Con.Res.': 'HCONRES', 'S.Res.': 'SRES', 'S.J.Res.': 'SJRES', 'S.Con.Res.': 'SCONRES', 'S.': 'S'}
LABEL = {v: k for k, v in TYPE_OF.items()}
SAMDT = re.compile(r'\b(?:S\.?\s?Amdt\.?|S\.\s?A\.|S\.\s?Amendment|Senate\s+Amendment)\s*(?:No\.?\s*)?(\d{2,4})\b', re.I)
HAMDT = re.compile(r'\b(?:H\.?\s?Amdt\.?|H\.\s?A\.|H\.\s?Amendment|House\s+Amendment)\s*(?:No\.?\s*)?(\d{1,4})\b', re.I)
ANY_AMDT = re.compile(r'\bAmdt\b|\bS\.\s?A\.\s?\d|\bH\.\s?A\.\s?\d|amendment\s+(?:no\.?\s*|#\s*)?\d', re.I)
# a mention of an intelligence authorization by a paraphrase, not by its title or number: listed so that the build fails if a new one appears
PARAPHRASES = {('cais', 'Intelligence Reauthorization Act for Fiscal Year 2027'): ('crawford', 'H.R. 9624'),
               ('cais', 'Fiscal Year 2027 Intelligence Reauthorization Act (draft)'): ('crawford', 'H.R. 9624')}


# ---------------------------------------------------------------------------------------------------------------- small helpers
def bill_key(typ, num):
    return f'{LABEL[typ]} {int(num)}'


def norm(t):
    t = html.unescape(t).replace('’', "'").replace('‘', "'").replace('`', "'").lower()
    t = re.sub(r'\(([^()]{1,25})\)', ' ', t)          # short parentheticals: (GAIN AI), (MATCH), (AI)
    t = re.sub(r'\bof (19|20)\d\d\b', ' ', t)        # "... Act of 2025"
    t = re.sub(r'[^a-z0-9]+', ' ', t)
    return ' '.join(t.split())


def norm_keep(t):
    """As norm, but the words inside parentheses are kept: "S. Amendment 3714 (GAIN AI Act)" gives the act's name in brackets."""
    t = html.unescape(t).replace('\u2019', "'").replace('\u2018', "'").replace('`', "'").lower()
    t = re.sub(r'\bof (19|20)\d\d\b', ' ', t)
    t = re.sub(r'[^a-z0-9]+', ' ', t)
    return ' '.join(t.split())


def is_long(t):
    return len(t.split()) >= 4


def day(s):
    y, m, d = (int(x) for x in s[:10].split('-')); return f'{MONTHS[m - 1]} {d}, {y}'


def usd(x):
    return f'${x:,.0f}'


def qlabel(y, q):
    return f'{y} Q{q}'


def qperiod(y, q):
    return f'{QSPAN[q][2]} {y}'


def qend(y, q):
    return f'{y}-{QSPAN[q][1]}'


def qstart(y, q):
    return f'{y}-{QSPAN[q][0]}'


def clean(s):
    return ' '.join(str(s).replace('\t', ' ').split())


def write_tsv(path, cols, rows):
    buf = io.StringIO()
    w = csv.writer(buf, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_MINIMAL)
    w.writerow(cols)
    for r in rows:
        w.writerow([clean(r.get(c, '')) for c in cols])
    path.write_text(buf.getvalue(), encoding='utf-8')


def read_hand(name):
    lines = [l for l in (RAW / 'hand' / name).read_text(encoding='utf-8').splitlines() if l and not l.startswith('#')]
    return list(csv.DictReader(lines, delimiter='\t'))


# ---------------------------------------------------------------------------------------------------------------- manifest
def check_manifest():
    seen = set()
    for line in (RAW / 'MANIFEST.sha256').read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):
            continue
        sha, n, path = line.split('\t')[:3]
        data = (RAW / path).read_bytes()
        assert len(data) == int(n) and hashlib.sha256(data).hexdigest() == sha, ('raw file differs from MANIFEST.sha256', path)
        seen.add(path)
    have = {str(p.relative_to(RAW)) for p in RAW.rglob('*') if p.is_file() and p.name != 'MANIFEST.sha256'}
    assert have == seen, ('files in raw/ and MANIFEST.sha256 differ', sorted(have ^ seen))
    return {l.split('\t')[2]: l.split('\t')[3] for l in (RAW / 'MANIFEST.sha256').read_text().splitlines() if l and not l.startswith('#')}


# ---------------------------------------------------------------------------------------------------------------- bill records
TITLE_RX = re.compile(rb'<titleType>([^<]*)</titleType>\s*(?:<titleTypeCode>[^<]*</titleTypeCode>\s*)?<title>([^<]*)</title>')


class Bills:
    """Every 119th-Congress bill record in the bulk files: titles for all, full records parsed on demand."""

    def __init__(self):
        self.z = {t: zipfile.ZipFile(RAW / 'billstatus' / 'bulk' / f'BILLSTATUS-119-{t}.zip') for t in ('hr', 'hres', 'hjres', 'hconres', 's')}
        self.file = {}            # bill key -> (zip type, member name)
        self.whole = {}           # bill key -> set of normalized whole-bill short titles (and display title)
        self.portion = {}         # bill key -> set of normalized titles "for portions of this bill"
        self.raw_titles = {}      # bill key -> [(titleType, title)]
        for t, z in self.z.items():
            for n in z.namelist():
                m = re.match(r'BILLSTATUS-119([a-z]+)(\d+)\.xml$', n)
                assert m and m.group(1) == t, n
                k = bill_key(t.upper(), m.group(2)); b = z.read(n)
                self.file[k] = (t, n)
                tt = [(html.unescape(a.decode()), html.unescape(c.decode())) for a, c in TITLE_RX.findall(b)]
                self.raw_titles[k] = tt
                self.whole[k] = {norm(c) for a, c in tt if ('Short Title' in a or a == 'Display Title') and 'portion' not in a and len(norm(c)) >= 6}
                self.portion[k] = {norm(c) for a, c in tt if 'portion' in a}
        self.holders = defaultdict(set)
        for k, ts in self.whole.items():
            for x in ts:
                self.holders[x].add(k)
        self._rec = {}

    def rec(self, k):
        if k not in self._rec:
            t, n = self.file[k]
            self._rec[k] = ET.fromstring(self.z[t].read(n)).find('bill')
        return self._rec[k]

    def src(self, k):
        t, n = self.file[k]
        return f'raw/billstatus/bulk/BILLSTATUS-119-{t}.zip', n

    def long(self, k):
        return {x for x in self.whole[k] if is_long(x)}

    def companions(self, k):
        """Senate bills that are this House bill's companion (rule in the module text), with the basis."""
        if not hasattr(self, '_comp'):
            self._comp = {}
        if k not in self._comp:
            self._comp[k] = self._companions(k)
        return self._comp[k]

    def _companions(self, k):
        out = {}
        if not k.startswith('H.R.'):
            return out
        cand = set()
        for x in self.whole[k]:
            cand |= {s for s in self.holders[x] if s.startswith('S. ')}
        rel = {bill_key(i.findtext('type'), i.findtext('number')) for i in self.rec(k).findall('relatedBills/item') if i.findtext('congress') == '119'}
        for s in sorted(cand):
            shared = self.whole[k] & self.whole[s]
            lk, ls = self.long(k), self.long(s)
            if lk and ls and not (lk & ls):
                continue
            if not any(is_long(x) for x in shared) and not any(self.holders[x] == {k, s} for x in shared):
                continue
            orig = lambda x: next((ti for tt, ti in self.raw_titles[k] if norm(ti) == x), x)
            basis = 'same title: ' + '; '.join(sorted({orig(x) for x in shared}))
            if s in rel:
                basis += '; its record lists it as a related bill'
            out[s] = basis
        return out

    def official(self, k):
        r = self.rec(k)
        o = [i.findtext('title') for i in r.findall('titles/item') if i.findtext('titleType') == 'Official Title as Introduced']
        return o[0] if o else r.findtext('title')

    def display(self, k):
        r = self.rec(k)
        d = [i.findtext('title') for i in r.findall('titles/item') if i.findtext('titleType') == 'Display Title']
        return d[0] if d else r.findtext('title')


# ---------------------------------------------------------------------------------------------------------------- population
def population(B):
    roles = []
    hamdts = []
    for t in ('hr', 'hres', 'hjres', 'hconres'):
        z = B.z[t]
        for n in sorted(z.namelist()):
            b = z.read(n)
            if not any(u.encode() in b for u in UNITS):
                continue
            r = ET.fromstring(b).find('bill'); k = bill_key(r.findtext('type'), r.findtext('number'))
            found = False
            for s in r.findall('sponsors/item'):
                if s.findtext('bioguideId') in UNITS:
                    roles.append(dict(unit=UNITS[s.findtext('bioguideId')], bill=k, role='sponsor', role_date=r.findtext('introducedDate'), original='', withdrawn='')); found = True
            for c in r.findall('cosponsors/item'):
                if c.findtext('bioguideId') in UNITS:
                    orig = c.findtext('isOriginalCosponsor') == 'True'
                    roles.append(dict(unit=UNITS[c.findtext('bioguideId')], bill=k, role='original cosponsor' if orig else 'cosponsor', role_date=c.findtext('sponsorshipDate'),
                                      original='yes' if orig else 'no', withdrawn=c.findtext('sponsorshipWithdrawnDate') or '')); found = True
            for a in r.findall('amendments/amendment'):
                for s in a.findall('sponsors/item'):
                    if s.findtext('bioguideId') in UNITS:
                        hamdts.append(dict(unit=UNITS[s.findtext('bioguideId')], number=a.findtext('number'), type=a.findtext('type'), amends=k,
                                           date=(a.findtext('submittedDate') or a.findtext('proposedDate') or '')[:10], src=B.src(k), found=True))
            # a bioguide id elsewhere in the record (an amendment he offered) is read above; anything else would be a role this build misses
            assert found or any(h['amends'] == k for h in hamdts), ('his id is in a record but not as sponsor, cosponsor or amendment sponsor', n)
    return roles, hamdts


def bills_118():
    out = {}
    for p in sorted((RAW / 'billstatus' / '118').glob('*.xml')):
        r = ET.fromstring(p.read_bytes()).find('bill'); k = bill_key(r.findtext('type'), r.findtext('number'))
        out[k] = (r, f'raw/billstatus/118/{p.name}')
    return out


# ---------------------------------------------------------------------------------------------------------------- Senate amendments named
def crec_amendments():
    """amendment number -> (bill amended, [cited short titles], file, the passage). From the Congressional Record pages in raw/crec/."""
    out = {}
    for p in sorted((RAW / 'crec').glob('*.htm')):
        t = html.unescape(re.sub(r'<[^>]+>', ' ', p.read_text(encoding='utf-8', errors='replace')))
        t = ' '.join(t.split())
        for m in re.finditer(r'\bSA (\d{3,4})\. (.*?)(?=\bSA \d{3,4}\. |$)', t):
            num, body = m.group(1), m.group(2)
            bill = re.search(r'to the bill (S\. ?\d+|H\.R\. ?\d+)', body)
            cites = re.findall(r"may be cited as the (?:``|'')(.*?)''(?: or the (?:``|'')(.*?)'')?", body)
            titles = [x for c in cites for x in c if x]
            head = re.search(r'(SA ' + num + r'\. .{0,160})', 'SA ' + num + '. ' + body).group(1)
            out[num] = dict(amends=bill.group(1).replace('S.', 'S. ').replace('  ', ' ') if bill else '', titles=titles, file=f'raw/crec/{p.name}', head=head,
                            cite=next((f"may be cited as the ``{c[0]}''" + (f" or the ``{c[1]}''" if c[1] else '') for c in cites), ''))
    return out


# ---------------------------------------------------------------------------------------------------------------- reports
def load_reports(manifest):
    reps, others, queries = {}, [], {}
    for p in sorted((RAW / 'lda').glob('*.json')):
        j = json.loads(p.read_bytes()); stem = p.stem
        url = manifest[f'lda/{p.name}']; q = re.search(r'client_name=([^&]+)', url).group(1).replace('+', ' ')
        y = re.search(r'filing_year=(\d{4})', url).group(1)
        m = re.match(r'(anthropic|nvidia|group-([a-z0-9]+))-(\d{4})(-p\d)?$', stem); assert m, stem
        g = m.group(2) or ''; who = 'anthropic' if stem.startswith('anthropic') else 'nvidia' if stem.startswith('nvidia') else 'network'
        queries.setdefault((who, g, y), dict(term=q, count=j['count'], got=0, files=[]))
        queries[(who, g, y)]['got'] += len(j['results']); queries[(who, g, y)]['files'].append(f'raw/lda/{p.name}')
        for r in j['results']:
            cli = r['client']['name'].upper().strip(); reg = r['registrant']['name']
            assert str(r['filing_year']) == y, (stem, r['filing_uuid'])
            if who == 'network':
                if not re.search(GROUPS[g][1], cli) if g in GROUPS else True:
                    assert NOT_OURS.get(cli) == g, ('a client this query returned is neither the group nor listed as not ours', stem, cli)
                    others.append(dict(query=g, client=r['client']['name'], registrant=reg, uuid=r['filing_uuid'], year=y, file=f'raw/lda/{p.name}')); continue
            else:
                assert who.upper() in cli, (stem, cli)
            u = r['filing_uuid']; assert u not in reps, ('one filing in two answers', u)
            acts = []
            for i, a in enumerate(r.get('lobbying_activities') or []):
                acts.append(dict(i=i, code=a.get('general_issue_code') or '', text=' '.join((a.get('description') or '').split()),
                                 entities=sorted({(e.get('name') or '').strip() for e in (a.get('government_entities') or []) if e.get('name')})))
            self_sel = bool(r['client'].get('client_self_select'))
            reps[u] = dict(uuid=u, side=who, group=g, registrant=reg, registrant_id=r['registrant']['id'], client=r['client']['name'], client_id=r['client']['id'],
                           in_house='yes' if self_sel else 'no', year=int(r['filing_year']), q=PERIOD.get(r['filing_period'], 0), period_raw=r['filing_period'],
                           type=r['filing_type'], type_display=r.get('filing_type_display') or '', income=r.get('income') or '', expenses=r.get('expenses') or '',
                           posted=(r.get('dt_posted') or '')[:19], url=r.get('filing_document_url') or '', file=f'raw/lda/{p.name}', acts=acts)
            # in-house by the API's flag agrees with the names (a firm never carries the client's name; the client files under its own)
            assert self_sel == (who.upper() in reg.upper() or (who == 'network' and re.search(GROUPS[g][1], reg.upper()) is not None)), ('in-house flag and names disagree', u, reg, cli)
    for k, v in queries.items():
        assert v['count'] == v['got'], ('a query answer is not complete (pages missing)', k, v)
    ld2 = [r for r in reps.values() if not r['type'].startswith('R')]
    slot = defaultdict(list)
    for r in ld2:
        assert r['q'] in (1, 2, 3, 4), r['uuid']
        slot[(r['side'], r['group'], r['registrant_id'], r['client_id'], r['year'], r['q'])].append(r)
    for v in slot.values():
        last = max(v, key=lambda r: r['posted'])
        for r in v:
            r['current'] = 'yes' if r is last else 'no'
            # cards round 12 (number reader 11): a later filing for the same quarter is an amendment only when its own type is one
            # (1A-4A); otherwise it is a second report for that quarter (e.g. LB-RP222 and LB-RP223, both type Q2)
            r['replaced_by_type'] = '' if r is last else last['type']
    for r in reps.values():
        r.setdefault('current', '')
        r['congress'] = 118 if r['year'] <= 2024 else 119
    return reps, others, queries


def side_name(r):
    return {'anthropic': 'Anthropic', 'nvidia': 'Nvidia'}.get(r['side']) or GROUPS[r['group']][0]


def who_filed(r):
    if r['in_house'] == 'yes':
        return f"{side_name(r)}'s own lobbying report"
    return f"the lobbying report of {r['registrant'].title().replace(' Llc', ' LLC').replace(', Llp', ', LLP').replace('Bgr', 'BGR').replace('Dc ', 'DC ')} for {side_name(r)}"


# ---------------------------------------------------------------------------------------------------------------- reading a report
def tokens(text):
    out = []
    for m in NUM.finditer(text):
        lab = re.sub(r'\s', '', m.group(1)); out.append((m.start(), m.end(), lab, int(m.group(2))))
    return out


def passage(text, start, toks, width=230, after=0, short=False):
    """From a mention to the start of the next bill number (at most width characters). A number joined to the previous one by a slash
    ("H.R.3447/S.1705") or standing before `after` does not end it. short: also end it at the first semicolon, or at a full stop that
    ends a word and is followed by a capitalised word, after the bill's own words; a bare number takes the words before it back to the
    last full stop or semicolon (at most 90 characters)."""
    prev_end, end = None, start + width
    for s_, e_, l_, n_ in toks:
        if s_ < start:
            continue
        if prev_end is None:
            prev_end = e_
            continue
        if s_ < after or re.fullmatch(r'\s*/\s*', text[prev_end:s_]):
            prev_end = e_
            continue
        end = min(end, s_)
        break
    p = text[start:end]
    if short:
        floor = max(after - start, (prev_end or start) - start)
        m = re.compile(r';|(?<=[a-z0-9)])\.(?=\s*[A-Z][a-z])').search(p, floor)
        if m:
            p = p[:m.start() + (1 if m.group(0) == '.' else 0)]
        p = re.sub(r'(,?\s+(and|or))+$', '', p.rstrip(' ;,'))
        if not after and not re.search(r'[A-Za-z]{3}', p[floor:]):
            before = text[max(0, start - 90):start]
            cut = max(before.rfind('. '), before.rfind('; '))
            p = (before[cut + 2:] if cut >= 0 else before).lstrip() + p
    return p.strip(' ;,')


def read_report(r, B, pop_keys, b118, amd):
    """-> list of hits: dict(bill, congress, basis, detail, passage, codes, entities)."""
    hits = []
    cong = r['congress']
    for a in r['acts']:
        t = a['text']; toks = tokens(t)
        nums = {(TYPE_OF[l], n) for s, e, l, n in toks if l in TYPE_OF}
        named = {bill_key(ty, n) for ty, n in nums}
        # amendments
        am_s = [(m.start(), m.group(1)) for m in SAMDT.finditer(t)]
        am_end = [m.end() + (lambda x: x.end() if x else 0)(re.match(r'\s*\([^()]{1,40}\)', t[m.end():])) for m in SAMDT.finditer(t)]
        am_h = [(m.start(), m.group(1)) for m in HAMDT.finditer(t)]
        assert len(ANY_AMDT.findall(t)) == len(am_s) + len(am_h), ('an amendment written in a form the readers do not take', r['uuid'], t[:200])
        for _, n in am_s:
            assert n in amd, ('a Senate amendment whose text is not in raw/crec', r['uuid'], n)
        def add(bill, basis, detail, pos, after=0):
            if basis == 'Senate amendment':      # "H.R. 3838/S.2296, the ... Act for FY 2026 including S.A. 3505": start at the bill it is said to be part of
                prev = [(s, e) for s, e, l, n in toks if pos - 160 <= s < pos and re.search(r'\bincluding\b', t[s:pos]) and '. ' not in t[s:pos]]
                if prev:
                    i = [x[0] for x in toks].index(prev[-1][0])
                    while i > 0 and re.fullmatch(r'\s*/\s*', t[toks[i - 1][1]:toks[i][0]]):      # back over "H.R. 3838/S.2296"
                        i -= 1
                    pos = toks[i][0]
            hits.append(dict(bill=bill, congress=cong, basis=basis, detail=detail, passage=passage(t, pos, toks, after=after, short=True),
                             context=passage(t, pos, toks, after=after), code=a['code'], entities=a['entities'], act=a['i']))
        amended_tok = {}      # amendment position -> end of the "to S.xxxx" that follows it
        for (s_, n_), ae in zip(am_s, am_end):
            nx = [e for s, e, l, n in toks if 0 <= s - ae <= 6 and re.match(r'\s*to\s*$', t[ae:s])]
            amended_tok[s_] = nx[0] if nx else ae
        if cong == 118:
            for s, e, l, n in toks:
                k = bill_key(TYPE_OF[l], n)
                if k in b118:
                    add(k, 'own number', '', s)
            continue
        nt = norm(t); ntext = ' ' + nt + ' ' + ' | ' + norm_keep(t) + ' '
        for k in pop_keys:
            pos_own = [s for s, e, l, n in toks if bill_key(TYPE_OF[l], n) == k]
            if pos_own:
                add(k, 'own number', '', pos_own[0])
            comps = B.companions(k)
            pos_c = [(s, bill_key(TYPE_OF[l], n)) for s, e, l, n in toks if bill_key(TYPE_OF[l], n) in comps]
            if pos_c:
                add(k, 'companion number', pos_c[0][1], pos_c[0][0])
            # Senate amendments whose cited title is one of the bill's titles
            fam = {k} | set(comps)
            for s, n in am_s:
                cited = {norm(x) for x in amd[n]['titles']}
                if any(c in B.whole[k] and (is_long(c) or B.holders[c] <= fam) for c in cited):
                    with_name = any(f' {c} ' in ntext for c in B.whole[k] if is_long(c) or B.holders[c] <= fam)
                    add(k, 'Senate amendment', f"{n}|{'with the name' if with_name else 'without the name'}", s, after=amended_tok[s])
            # the name: a title only this bill and its companions carry, found in the text and not attached to another bill's number
            for title in sorted(B.whole[k]):
                if not (B.holders[title] <= fam) or f' {title} ' not in ntext:
                    continue
                for m in re.finditer(r'(?<![a-z0-9])' + re.escape(title) + r'(?![a-z0-9])', ntext):
                    # find the raw position: map by searching the words in the raw text near the same share of length
                    raw_pos = locate(t, title)
                    prev = [x for x in toks if x[0] <= raw_pos]
                    owner = bill_key(TYPE_OF[prev[-1][2]], prev[-1][3]) if prev else None
                    if owner and owner not in fam and title in B.whole.get(owner, set()):
                        continue      # the title of the bill whose number it follows
                    add(k, 'name', title, raw_pos)
                    break
            # portions: a larger bill named by number whose record lists this bill's title for a portion of it (not the bill a named
            # Senate amendment amends: "S.Amdt. 3505 to S.2296" names the amendment, read above)
            for s, e, l, n in toks:
                big = bill_key(TYPE_OF[l], n)
                if any(0 <= s - ae <= 6 and re.match(r'\s*to\s*$', t[ae:s]) for ae in am_end):
                    continue
                if big in fam or big not in B.portion:
                    continue
                shared = {x for x in B.portion[big] & B.whole[k] if is_long(x) or B.holders[x] <= fam}
                if shared:
                    add(k, 'portion', f'{big}|{sorted(shared)[0]}', s)
    return hits


def locate(text, ntitle):
    """Character position in the raw text of the first word sequence that normalizes to ntitle."""
    words = ntitle.split()
    rx = r'[^A-Za-z0-9]+(?:\([^()]{1,25}\)[^A-Za-z0-9]+)?'.join(re.escape(w) for w in words)
    m = re.search(r'(?i)(?<![A-Za-z0-9])' + rx, text)
    return m.start() if m else 0


BASIS_ORDER = ['own number', 'companion number', 'Senate amendment', 'name', 'portion']


# ---------------------------------------------------------------------------------------------------------------- build
def build(out):
    manifest = check_manifest()
    B = Bills()
    roles, hamdts = population(B)
    b118 = bills_118()
    amd = crec_amendments()
    reps, others, queries = load_reports(manifest)
    pop_keys = sorted({r['bill'] for r in roles}, key=lambda k: (k.split()[0], int(k.split()[-1])))
    roles118 = []
    for k, (r, src) in b118.items():
        for s in r.findall('sponsors/item'):
            if s.findtext('bioguideId') in UNITS:
                roles118.append(dict(unit=UNITS[s.findtext('bioguideId')], bill=k, role='sponsor', role_date=r.findtext('introducedDate'), original='', withdrawn=''))
        for c in r.findall('cosponsors/item'):
            if c.findtext('bioguideId') in UNITS:
                orig = c.findtext('isOriginalCosponsor') == 'True'
                roles118.append(dict(unit=UNITS[c.findtext('bioguideId')], bill=k, role='original cosponsor' if orig else 'cosponsor', role_date=c.findtext('sponsorshipDate'),
                                     original='yes' if orig else 'no', withdrawn=c.findtext('sponsorshipWithdrawnDate') or ''))
    b118_theirs = {r['bill'] for r in roles118}
    plain = {(r['congress'], r['bill']): r for r in read_hand('plain_words.tsv')}

    # ---- read every current LD-2
    hits = defaultdict(list)          # (uuid, congress, bill) -> [hit]
    for u, r in reps.items():
        if r['current'] != 'yes':
            continue
        for h in read_report(r, B, pop_keys, {k: v for k, v in b118.items() if k in b118_theirs}, amd):
            hits[(u, h['congress'], h['bill'])].append(h)
    # paraphrases: every mention of an intelligence authorization outside a title must be one listed
    para_found = []
    for u, r in reps.items():
        if r['current'] != 'yes':
            continue
        for a in r['acts']:
            for m in re.finditer(r'(?i)intelligence (re)?authorization', a['text']):
                ctx = a['text'][max(0, m.start() - 20): m.end() + 30]
                if re.search(r'(?i)intelligence authorization act for fiscal year', a['text'][m.start(): m.end() + 30]):
                    continue
                key = next(((g, ph) for (g, ph) in PARAPHRASES if ph.lower() in a['text'][max(0, m.start() - 25): m.end() + 40].lower() and r['group'] == g), None)
                assert key, ('an intelligence authorization named by a paraphrase this build does not list', u, ctx)
                para_found.append((key, r, a))

    # ---- reports_naming_bills
    rn = []
    roles_by_bill = defaultdict(list)
    for x in roles:
        roles_by_bill[(119, x['bill'])].append(x)
    for x in roles118:
        roles_by_bill[(118, x['bill'])].append(x)
    for (u, cong, k), hs in hits.items():
        r = reps[u]
        bases = sorted({h['basis'] for h in hs}, key=BASIS_ORDER.index)
        main = bases[0]; h0 = next(h for h in hs if h['basis'] == main)
        status = 'not_decidable' if main == 'portion' else 'found'
        if cong == 119:
            title = B.display(k)
        else:
            title = b118[k][0].findtext('title')
        if main == 'own number':
            how = 'by its number'
        elif main == 'companion number':
            how = f"by the number of its Senate companion, {h0['detail']}, and not its own"
        elif main == 'Senate amendment':
            n, w = h0['detail'].split('|'); a = amd[n]
            how = f"as Senate amendment {n} to {a['amends']}, whose text says it may be cited as the {title}, {w.replace('with the name', 'with the act' + chr(39) + 's name').replace('without the name', 'without the act' + chr(39) + 's name')}"
        elif main == 'name':
            how = 'by name only, with no bill number'
        else:
            big, t_ = h0['detail'].split('|')
            how = f"only as {big}, the {B.display(big).rstrip('.')}, whose record lists the {title} as a title for a portion of it; the report does not say it lobbied on that part"
        others_b = [b for b in bases if b != main]
        for x in roles_by_bill[(cong, k)]:
            unit = x['unit']; ps, pe = qstart(r['year'], r['q']), qend(r['year'], r['q'])
            rd = x['role_date'] or ''
            intro = (B.rec(k).findtext('introducedDate') if cong == 119 else b118[k][0].findtext('introducedDate'))
            when = ''
            if intro > pe:
                when = f" The House bill was introduced on {day(intro)}, after the quarter the report covers."
            elif x['role'] != 'sponsor' and rd > pe:
                when = f" {SURNAME[unit]} joined it as a cosponsor on {day(rd)}, after the quarter the report covers."
            role_ph = {'sponsor': 'sponsors', 'original cosponsor': 'is an original cosponsor of', 'cosponsor': f"cosponsored on {day(rd)}" if rd else 'cosponsors'}[x['role']]
            if x['role'] == 'cosponsor':
                role_ph = f'cosponsored on {day(rd)}'
            words = (f"{who_filed(r)[0].upper() + who_filed(r)[1:]} for {qperiod(r['year'], r['q'])} (posted {day(r['posted'])}) names {k}, the {title}, which {SURNAME[unit]} "
                     f"{role_ph}, {how}: \"{h0['passage']}\"" + ('' if h0['passage'].endswith('.') else '.') + when)
            rn.append(dict(unit=unit, kind='report_names_bill', side=r['side'], date=r['posted'][:10], end_date='', usd='', status=status, words=words,
                           src=r['file'], locator=f"filing_uuid {u}; lobbying activity {h0['act'] + 1}",
                           uuid=u, group=r['group'], registrant=r['registrant'], client=r['client'], in_house=r['in_house'], year=r['year'], quarter=f"Q{r['q']}",
                           period=f'{ps} to {pe}', filing_type=r['type'], posted=r['posted'], congress=cong, bill=k, bill_title=title, role=x['role'], role_date=rd,
                           how_named=main + (f" ({h0['detail'].replace('|', ', ')})" if h0['detail'] and main != 'name' else ''), also_named_by='; '.join(others_b),
                           passage=h0['passage'], context=h0['context'], issue_codes=' '.join(sorted({h['code'] for h in hs})),
                           entities='; '.join(sorted({e for h in hs for e in h['entities']})), print_url=r['url']))
    rn.sort(key=lambda x: (list(SURNAME).index(x['unit']), x['congress'], x['bill'].split()[0], int(x['bill'].split()[-1]), ['anthropic', 'nvidia', 'network'].index(x['side']),
                           x['year'], x['quarter'], x['in_house'] != 'yes', x['registrant']))
    for i, x in enumerate(rn, 1):
        x['row_id'] = f'LB-RN{i:03d}'

    # ---- reports.tsv
    rp = []
    for u, r in sorted(reps.items(), key=lambda kv: (['anthropic', 'nvidia', 'network'].index(kv[1]['side']), kv[1]['group'], kv[1]['year'], kv[1]['q'], kv[1]['in_house'] != 'yes', kv[1]['registrant'], kv[1]['posted'])):
        alltext = ' '.join(a['text'] for a in r['acts'])
        nums = sorted({bill_key(TYPE_OF[l], n) for s, e, l, n in tokens(alltext)}, key=lambda k: (k.split()[0], int(k.split()[-1])))
        amts = sorted({m.group(1) for m in SAMDT.finditer(alltext)})
        mine = sorted({f"{x['bill']}" for x in rn if x['uuid'] == u})
        # number reader 5 (Nov 30): "of them the chairmen's" listed every bill the report reaches by any route; it now lists only the chairmen's
        # bills among the numbers named, and says the rest by their route (how_named of reports_naming_bills)
        route = {}
        for x in rn:
            if x['uuid'] == u:
                route.setdefault(x['bill'], x['how_named'])
        own_b = [b_ for b_ in mine if route[b_] == 'own number']
        assert set(own_b) <= set(nums), (u, own_b, nums)
        how = defaultdict(list)
        for b_ in mine:
            h = route[b_]
            if h == 'own number':
                continue
            if h.startswith('companion number ('):
                how['by its Senate number, %s' % h[len('companion number ('):-1]].append(b_)
            elif h.startswith('Senate amendment ('):
                how['as Senate amendment %s' % h[len('Senate amendment ('):-1].split(',')[0]].append(b_)
            elif h == 'name':
                how['by name'].append(b_)
            elif h.startswith('portion ('):
                how['only as a portion of %s (not decidable)' % h[len('portion ('):-1].split(',')[0]].append(b_)
            else:
                raise ValueError('a route the sentence does not word: %r' % h)
        and_ = lambda bs: bs[0] if len(bs) == 1 else ', '.join(bs[:-1]) + ' and ' + bs[-1]
        rest = '; '.join(f"{and_(bs)} {ph}" for ph, bs in how.items())
        is_ld2 = not r['type'].startswith('R')
        amt = r['expenses'] if r['in_house'] == 'yes' else r['income']
        if not is_ld2:
            what = 'registration'
        elif r['current'] == 'yes':
            what = 'report (current)'
        elif re.fullmatch(r'[1-4]A', r['replaced_by_type']):
            what = 'report (replaced by a later amendment)'
        else:
            assert re.fullmatch(r'Q[1-4]Y?|[1-4]TY?', r['replaced_by_type']), (u, r['replaced_by_type'])
            what = 'report (replaced by a later report for the same quarter)'
        filer = who_filed(r) if is_ld2 else (f"{side_name(r)}'s own registration" if r['in_house'] == 'yes' else f"the registration of {r['registrant']} for {side_name(r)}")
        words = (f"{filer[0].upper() + filer[1:]}" + (f" for {qperiod(r['year'], r['q'])}" if r['q'] else f" ({r['type_display']}, {r['year']})") +
                 f", {r['type_display']}, posted {day(r['posted'])}" + (f": {'expenses' if r['in_house'] == 'yes' else 'income'} {usd(float(amt))}" if amt else '') +
                 (f"; names {len(nums)} bill number(s)" if nums else '; names no bill number') +
                 (f", of them the chairmen's {', '.join(own_b)}" if own_b else (", none of them the chairmen's" if nums and rest else '')) +
                 (f"; it reaches the chairmen's {rest}" if rest else '') + '.')
        rp.append(dict(unit='', kind='lobbying_filing', side=r['side'], date=r['posted'][:10], end_date='', usd=amt, status='found', words=words, src=r['file'],
                       locator=f'filing_uuid {u}', uuid=u, group=r['group'], registrant=r['registrant'], registrant_id=r['registrant_id'], client=r['client'], client_id=r['client_id'],
                       in_house=r['in_house'], year=r['year'], quarter=f"Q{r['q']}" if r['q'] else '', filing_type=r['type'], type_display=r['type_display'],
                       ld2='yes' if is_ld2 else 'no', current=r['current'], income=r['income'], expenses=r['expenses'], posted=r['posted'],
                       bills_named='; '.join(nums), senate_amendments_named='; '.join(amts), chairmen_bills_named='; '.join(mine), print_url=r['url'], what=what))
    for i, x in enumerate(rp, 1):
        x['row_id'] = f'LB-RP{i:03d}'

    # ---- bills.tsv
    named = defaultdict(lambda: defaultdict(set))       # (congress, bill) -> side -> uuids (found rows only)
    for x in rn:
        if x['status'] == 'found':
            named[(x['congress'], x['bill'])][x['side']].add(x['uuid'])
    bl = []
    for x in roles + roles118:
        cong = 119 if x in roles else 118
        k = x['bill']
        if cong == 119:
            rec = B.rec(k); src, loc = B.src(k)
            comps = B.companions(k)
            title, off = B.display(k), B.official(k)
        else:
            rec, src = b118[k]; loc = Path(src).name; comps = {}
            title = rec.findtext('title'); off = [i.findtext('title') for i in rec.findall('titles/item') if i.findtext('titleType') == 'Official Title as Introduced'][0]
        pw = plain.get((str(cong), k))
        if pw:
            assert pw['official_title_as_introduced'] == off, ('plain_words.tsv quotes another official title', k)
        la_d, la_t = rec.findtext('latestAction/actionDate') or '', ' '.join((rec.findtext('latestAction/text') or '').split())
        cos = [c for c in rec.findall('cosponsors/item') if not c.findtext('sponsorshipWithdrawnDate')]
        n = {s: len(named[(cong, k)][s]) for s in ('anthropic', 'nvidia', 'network')}
        early = {s: len({y['uuid'] for y in rn if y['bill'] == k and y['congress'] == cong and y['side'] == s and y['status'] == 'found' and y['unit'] == x['unit']
                         and 'after the quarter the report covers' in y['words']}) for s in n}
        ndec = len({y['uuid'] for y in rn if y['bill'] == k and y['congress'] == cong and y['status'] == 'not_decidable'})
        role_ph = {'sponsor': 'sponsors', 'original cosponsor': 'is an original cosponsor of', 'cosponsor': 'cosponsors'}[x['role']]
        words = (f"{SURNAME[x['unit']]} {role_ph} {k}" + (f" (since {day(x['role_date'])})" if x['role'] == 'cosponsor' else '') + f", the {title}, introduced {day(rec.findtext('introducedDate'))}: "
                 + (pw['plain_words'] if pw else 'official title: ' + off.rstrip('.')) + f". Latest action, {day(la_d)}: {la_t.rstrip('.')}." +
                 (f" Reports naming it: Anthropic {n['anthropic']}, Nvidia {n['nvidia']}, the groups {n['network']}" + (
                     ' (of them ' + ', '.join(f"{v} of {('Anthropic' if s_ == 'anthropic' else 'Nvidia' if s_ == 'nvidia' else 'the groups')}" for s_, v in early.items() if v) +
                     f" cover a quarter that ended before the House bill was introduced or before {SURNAME[x['unit']]} backed it)"
                     if any(early.values()) else '') + '.' if any(n.values()) else ' No lobbying report read here names it.') +
                 (f" {ndec} more name only a larger bill that carries it as a portion (not decidable)." if ndec else ''))
        bl.append(dict(unit=x['unit'], kind='bill_role', side='', date=x['role_date'], end_date='', usd='', status='found', words=words, src=src, locator=loc,
                       congress=cong, bill=k, role=x['role'], role_date=x['role_date'], withdrawn=x['withdrawn'], introduced=rec.findtext('introducedDate'), title=title,
                       official_title=off, plain_words=pw['plain_words'] if pw else '', plain_from=pw['from'] if pw else '',
                       policy_area=rec.findtext('policyArea/name') or '', committees='; '.join(sorted({c.findtext('name') for c in rec.findall('committees/item') if c.findtext('name')})),
                       latest_action_date=la_d, latest_action=la_t, cosponsors=len(cos), sponsor=rec.findtext('sponsors/item/fullName'),
                       senate_companions='; '.join(f'{s} ({b})' for s, b in comps.items()),
                       reports_anthropic=n['anthropic'], reports_nvidia=n['nvidia'], reports_network=n['network'],
                       named_how='; '.join(sorted({f"{y['side']}: {y['how_named'].split(' (')[0]}" for y in rn if y['bill'] == k and y['congress'] == cong and y['status'] == 'found'}))))
    bl.sort(key=lambda x: (list(SURNAME).index(x['unit']), -x['congress'], ['sponsor', 'original cosponsor', 'cosponsor'].index(x['role']), x['bill'].split()[0], int(x['bill'].split()[-1])))
    for i, x in enumerate(bl, 1):
        x['row_id'] = f'LB-BL{i:03d}'
    missing = sorted({(x['congress'], x['bill']) for x in rn} - {(int(r['congress']), r['bill']) for r in read_hand('plain_words.tsv')})
    assert not missing, ('bills a report names with no plain words', [(c, k, B.official(k) if c == 119 else '') for c, k in missing])

    # ---- committee_actions.tsv
    ca = []
    cur_all = [r for r in reps.values() if r['current'] == 'yes']
    chip = {'H.R. 6875', 'H.R. 5885', 'H.R. 3447', 'H.R. 8170', 'H.R. 2683'}
    want = {x['bill'] for x in rn if x['congress'] == 119} | chip | {x['bill'] for x in roles if x['role'] == 'sponsor'}
    comp_named = set()
    for x in rn:
        if x['how_named'].startswith('companion number'):
            comp_named.add(re.search(r'\((S\. \d+)\)', x['how_named']).group(1))
    for k in chip:
        comp_named |= set(B.companions(k))
    units_of = defaultdict(set)
    for x in roles:
        units_of[x['bill']].add(x['unit'])
    def acts_of(k, unit, via=''):
        rec = B.rec(k); src, loc = B.src(k); seen = set()
        for a in rec.findall('actions/item'):
            ty = a.findtext('type') or ''; tx = ' '.join((a.findtext('text') or '').split()); d = a.findtext('actionDate')
            if ty in ('IntroReferral',) or not tx or (d, tx) in seen:
                continue
            if ty == 'Committee' and tx.startswith('Referred to the Subcommittee'):
                continue
            seen.add((d, tx))
            v = re.search(r'(?:Yeas and Nays|Yea-Nay Vote|recorded vote)[^0-9]*?(\d+)\s*-\s*(\d+)', tx)
            vv = re.search(r'by (Voice Vote|voice vote|Unanimous Consent|unanimous consent)', tx)
            ca.append(dict(unit=unit, kind='bill_action', side='', date=d, end_date='', usd='', status='found',
                           words=f"{k}{via}: {day(d)}, {tx.rstrip('.')}.", src=src, locator=f"{loc}; actions/item actionDate {d}",
                           bill=k, committee=a.findtext('committees/item/name') or '', action_type=ty, action=tx,
                           yeas=v.group(1) if v else '', nays=v.group(2) if v else '', vote_kind='recorded' if v else ('voice or consent' if vv else '')))
    for k in sorted(want, key=lambda k: (k.split()[0], int(k.split()[-1]))):
        for unit in sorted(units_of[k], key=list(SURNAME).index):
            acts_of(k, unit)
    for s in sorted(comp_named, key=lambda k: int(k.split()[-1])):
        house = sorted(k for k in want if s in B.companions(k))
        rec = B.rec(s); cos = [c for c in rec.findall('cosponsors/item') if not c.findtext('sponsorshipWithdrawnDate')]
        for unit in sorted({u for k in house for u in units_of[k]}, key=list(SURNAME).index):
            ca.append(dict(unit=unit, kind='senate_companion', side='', date=rec.findtext('introducedDate'), end_date='', usd='', status='found',
                           words=f"{s}, the {B.display(s)}, the Senate bill of the same title as {', '.join(house)} ({B.companions(house[0])[s].replace('same title: ', 'title: ')}), introduced "
                                 f"{day(rec.findtext('introducedDate'))} by {rec.findtext('sponsors/item/fullName')} with {len(cos)} cosponsors now; latest action, "
                                 f"{day(rec.findtext('latestAction/actionDate'))}: {' '.join(rec.findtext('latestAction/text').split()).rstrip('.')}.",
                           src=B.src(s)[0], locator=B.src(s)[1], bill=', '.join(house), committee='', action_type='SenateCompanion', action=s, yeas='', nays='', vote_kind=''))
        for unit in sorted({u for k in house for u in units_of[k]}, key=list(SURNAME).index):
            acts_of(s, unit, via=f" (Senate companion of {', '.join(sorted(house))})")
    # the Foreign Affairs vote records read from their images, checked against the bill's own record and the markup page's label
    for v in read_hand('committee_vote_images.tsv'):
        data = (RAW / v['file']).read_bytes(); assert hashlib.sha256(data).hexdigest() == v['sha256'], v['file']
        page = next(p for p in (RAW / 'house').glob('ByEvent-*.html') if Path(v['file']).name in p.read_text(errors='replace'))
        lab = re.search(r'<li>([^<\[]+)\[<a[^>]+' + re.escape(Path(v['file']).name), html.unescape(page.read_text(errors='replace'))).group(1).strip()
        final = lab.lower().startswith('to report')
        if final:
            rec = B.rec(v['bill'])
            tally = [a.findtext('text') for a in rec.findall('actions/item') if re.search(r'Ordered to be Reported.*?(\d+) - (\d+)', a.findtext('text') or '')]
            assert len(tally) == 1, v['bill']
            y_, n_ = re.search(r'(\d+) - (\d+)', tally[0]).groups()
            assert (y_, n_) == (v['yes'], v['no']), ('a vote record read from its image differs from BILLSTATUS', v)
        third = f", {v['third_box']} {v['third_count']}" if v['third_box'] else ''
        for unit in sorted(units_of[v['bill']], key=list(SURNAME).index):
            ca.append(dict(unit=unit, kind='committee_vote_record', side='', date=v['date'], end_date='', usd='', status='found',
                           words=f"House Foreign Affairs Committee, {day(v['date'])}, vote \"{lab}\": yes {v['yes']}, no {v['no']}{third}; Chairman Mast voted {v['chairman_mast']}.",
                           src='raw/' + v['file'], locator=f"{v['read_from']}; markup page raw/house/{page.name}", bill=v['bill'], committee='Foreign Affairs Committee',
                           action_type='CommitteeVoteRecord', action=lab, yeas=v['yes'], nays=v['no'], vote_kind=f"recorded{third}"))
    # Senate amendments that carry one of his bills' titles, and larger bills that carry one as a portion
    named_samdt = sorted({m.group(1) for r in cur_all for a_ in r['acts'] for m in SAMDT.finditer(a_['text'])}, key=int)
    for n in named_samdt:
        a = amd[n]
        mine = [k for k in pop_keys if any(norm(t) in B.whole[k] and (is_long(norm(t)) or B.holders[norm(t)] <= {k} | set(B.companions(k))) for t in a['titles'])]
        if not mine:
            continue
        target = a['amends']; rec = B.rec(target)
        am = [x for x in rec.findall('amendments/amendment') if x.findtext('number') == n]
        assert len(am) == 1, ('the amended bill\'s record does not list the amendment', n)
        sp = am[0].findtext('sponsors/item/fullName'); sub = (am[0].findtext('submittedDate') or '')[:10]
        cos = '; '.join(f"{c.findtext('fullName')} ({c.findtext('sponsorshipDate')})" for c in am[0].findall('cosponsors/item'))
        last = [x for x in am[0].findall('actions/actions/item') if x.findtext('text')]
        last_t = f"; the record's last action on it: {day(last[-1].findtext('actionDate'))}, {last[-1].findtext('text')}" if last else ''
        for k in mine:
            ct = [t for t in a['titles'] if norm(t) in B.whole[k]]
            for unit in sorted(units_of[k], key=list(SURNAME).index):
                ca.append(dict(unit=unit, kind='senate_amendment', side='', date=sub, end_date='', usd='', status='found',
                               words=f"Senate amendment {n} to {target}, the {B.display(target)}, submitted by {sp} on {day(sub)}" + (f" (cosponsors: {cos})" if cos else '') +
                                     f"; its text in the Congressional Record says its title may be cited as the " + ' or the '.join(f'"{t}"' for t in ct) + f", the title of {k}{last_t}.",
                               src=a['file'], locator=f"'{a['head'][:90]}'; amendment list in {B.src(target)[1]}", bill=k, committee='', action_type='SenateAmendment',
                               action=f'S.Amdt. {n} to {target}', yeas='', nays='', vote_kind=''))
    for big in sorted(B.portion, key=lambda k: (k.split()[0], int(k.split()[-1]))):
        for k in pop_keys:
            shared = {x for x in B.portion[big] & B.whole[k] if is_long(x)}
            if not shared or big == k:
                continue
            rec = B.rec(big); la = ' '.join((rec.findtext('latestAction/text') or '').split()); lad = rec.findtext('latestAction/actionDate')
            moved = [x for x in rec.findall('actions/item') if re.match(r'(Passed/agreed to in (House|Senate)|Became Public Law)', x.findtext('text') or '')]
            if not moved:
                continue
            mv = '; '.join(f"{day(x.findtext('actionDate'))}: {' '.join(x.findtext('text').split()).rstrip('.')}" for x in sorted(moved, key=lambda x: x.findtext('actionDate')))
            tts = sorted({tt for tt, ti in B.raw_titles[big] if 'portion' in tt and norm(ti) in shared})
            for unit in sorted(units_of[k], key=list(SURNAME).index):
                ca.append(dict(unit=unit, kind='carried_as_portion', side='', date=lad, end_date='', usd='', status='found',
                               words=f"{big}, the {B.display(big).rstrip('.')}, lists the {B.display(k)} ({k}) among its titles \"{tts[0]}\". {big}: {mv}. Latest action, {day(lad)}: {la.rstrip('.')}.",
                               src=B.src(big)[0], locator=f"{B.src(big)[1]}; titles: {'; '.join(tts)}", bill=k, committee='', action_type='Portion', action=f'{big}: {tts[0]}',
                               yeas='', nays='', vote_kind=''))
    ca.sort(key=lambda x: (list(SURNAME).index(x['unit']), x['bill'].split()[0], int(x['bill'].split()[-1]), x['date'], x['kind'], x['action']))
    for i, x in enumerate(ca, 1):
        x['row_id'] = f'LB-CA{i:04d}'

    # ---- lobbying_by_quarter.tsv
    lq = []
    cur = [r for r in reps.values() if r['current'] == 'yes']
    for unit in SURNAME:
        for side in ('anthropic', 'nvidia', 'network'):
            for (y, q) in QUARTERS:
                filed = [r for r in cur if r['side'] == side and (r['year'], r['q']) == (y, q)]
                if (y, q) > LAST_FILED:
                    lq.append(dict(unit=unit, kind='quarter', side=side, date=qstart(y, q), end_date=qend(y, q), usd='', status=f'not_public_until:{Q4_DUE}',
                                   words=f"Reports for {qperiod(y, q)} are due on {day(Q4_DUE)}; none was read.", src='', locator='', quarter=qlabel(y, q)))
                    continue
                rows_q = [x for x in rn if x['unit'] == unit and x['side'] == side and (x['year'], x['quarter']) == (y, f'Q{q}')]
                fnd = [x for x in rows_q if x['status'] == 'found']
                by = {b: {x['uuid'] for x in fnd if x['how_named'].startswith(b)} for b in BASIS_ORDER[:4]}
                anyu = {x['uuid'] for x in fnd}
                nd = {x['uuid'] for x in rows_q if x['status'] == 'not_decidable'} - anyu
                ih = sum(reps[u]['in_house'] == 'yes' for u in anyu)
                bills_ = sorted({x['bill'] for x in fnd}, key=lambda k: int(k.split()[-1]))
                who = {'anthropic': 'Anthropic', 'nvidia': 'Nvidia', 'network': 'the groups in the key'}[side]
                if not filed:
                    words = f"{qperiod(y, q)}: no lobbying report was filed for {who}."
                    st = 'none'
                elif anyu:
                    early = sorted({x['bill'] for x in fnd if 'after the quarter the report covers' in x['words']}, key=lambda k: int(k.split()[-1]))
                    words = (f"{qperiod(y, q)}: {len(anyu)} of the {len(filed)} reports filed for {who} ({ih} in-house, {len(anyu) - ih} by firms) name "
                             f"{'a bill' if len(bills_) == 1 else 'bills'} {SURNAME[unit]} sponsored or cosponsored{' in the 118th Congress' if y == 2024 else ''}: {', '.join(bills_)}"
                             f" (a report counted once for each way it names one: by the bill's own number {len(by['own number'])}, only by a Senate companion's number {len(by['companion number'])}, "
                             f"only as a Senate amendment {len(by['Senate amendment'])}, by name only {len(by['name'])})"
                             + (f"; {', '.join(early)} {'was' if len(early) == 1 else 'were'} introduced, or backed by him, only after this quarter" if early else '') + '.')
                    st = 'found'
                else:
                    words = f"{qperiod(y, q)}: none of the {len(filed)} reports filed for {who} names a bill {SURNAME[unit]} sponsored or cosponsored" + (
                        ' (the reports of 2024 belong to the 118th Congress)' if y == 2024 else '') + (f"; {len(nd)} name a larger bill that carries one of his as a portion" if nd else '') + '.'
                    st = 'none'
                lq.append(dict(unit=unit, kind='quarter', side=side, date=qstart(y, q), end_date=qend(y, q), usd='', status=st, words=words,
                               src='; '.join(sorted({r['file'] for r in filed})), locator='; '.join(sorted(anyu)), quarter=qlabel(y, q),
                               reports_filed=len(filed), filed_in_house=sum(r['in_house'] == 'yes' for r in filed), filed_by_firms=sum(r['in_house'] != 'yes' for r in filed),
                               reports_naming=len(anyu), naming_in_house=ih, naming_by_firms=len(anyu) - ih, by_own_number=len(by['own number']),
                               by_companion_only=len(by['companion number']), by_senate_amendment=len(by['Senate amendment']), by_name_only=len(by['name']),
                               portion_only_not_decidable=len(nd), bills_named='; '.join(bills_),
                               named_before_his_role='; '.join(sorted({x['bill'] for x in fnd if 'after the quarter the report covers' in x['words']}))))
    for i, x in enumerate(lq, 1):
        x['row_id'] = f'LB-LQ{i:03d}'

    # ---- lobbying_spend.tsv
    ls = []
    for side in ('anthropic', 'nvidia'):
        for (y, q) in QUARTERS:
            if (y, q) > LAST_FILED:
                ls.append(dict(unit='', kind='spend', side=side, date=qstart(y, q), end_date=qend(y, q), usd='', status=f'not_public_until:{Q4_DUE}',
                               words=f"Reports for {qperiod(y, q)} are due on {day(Q4_DUE)}.", src='', locator='', quarter=qlabel(y, q)))
                continue
            filed = [r for r in cur if r['side'] == side and (r['year'], r['q']) == (y, q)]
            ih = [r for r in filed if r['in_house'] == 'yes']
            fi = [r for r in filed if r['in_house'] != 'yes']
            who = 'Anthropic' if side == 'anthropic' else 'Nvidia'
            assert len(ih) <= 1, (side, y, q)
            if ih:
                e = float(ih[0]['expenses'] or 0)
                ls.append(dict(unit='', kind='spend_in_house', side=side, date=qstart(y, q), end_date=qend(y, q), usd=f'{e:.2f}', status='found',
                               words=f"{who}'s own report for {qperiod(y, q)} gives lobbying expenses of {usd(e)} (by the LDA's rules this includes what it paid outside firms).",
                               src=ih[0]['file'], locator=f"filing_uuid {ih[0]['uuid']}", quarter=qlabel(y, q), reports=1))
            else:
                ls.append(dict(unit='', kind='spend_in_house', side=side, date=qstart(y, q), end_date=qend(y, q), usd='', status='none',
                               words=f"{who} filed no lobbying report of its own for {qperiod(y, q)}" + (f" (its firms filed {len(fi)})" if fi else '') + '.',
                               src='; '.join(sorted(queries[(side, '', str(y))]['files'])), locator='', quarter=qlabel(y, q), reports=0))
            tot = sum(float(r['income'] or 0) for r in fi)
            parts = '; '.join(f"{r['registrant']} {usd(float(r['income'] or 0))}" for r in sorted(fi, key=lambda r: r['registrant']))
            ls.append(dict(unit='', kind='spend_firms', side=side, date=qstart(y, q), end_date=qend(y, q), usd=f'{tot:.2f}' if fi else '', status='found' if fi else 'none',
                           words=(f"{len(fi)} outside firms report income of {usd(tot)} from {who} for {qperiod(y, q)}: {parts}. Not to be added to {who}'s own figure, which includes it."
                                  if fi else f"No outside firm filed a report for {who} for {qperiod(y, q)}."),
                           src='; '.join(sorted({r['file'] for r in fi})) if fi else '; '.join(sorted(queries[(side, '', str(y))]['files'])),
                           locator='; '.join(r['uuid'] for r in sorted(fi, key=lambda r: r['registrant'])), quarter=qlabel(y, q), reports=len(fi)))
    for i, x in enumerate(ls, 1):
        x['row_id'] = f'LB-SP{i:03d}'

    # ---- none.tsv
    nn = []
    def none(unit, side, words, src, locator, status='none', kind='none'):
        nn.append(dict(unit=unit, kind=kind, side=side, date='', end_date='', usd='', status=status, words=words, src=src, locator=locator))
    cur119 = [r for r in cur if r['congress'] == 119]
    span = 'Jan 2025 to Sep 2026'
    for unit in SURNAME:
        mine = [x for x in roles if x['unit'] == unit]
        allb = {x['bill'] for x in mine}
        for side in ('anthropic', 'nvidia', 'network'):
            hit = sorted({x['bill'] for x in rn if x['unit'] == unit and x['side'] == side and x['status'] == 'found' and x['congress'] == 119}, key=lambda k: int(k.split()[-1]))
            nrep = len([r for r in cur119 if r['side'] == side])
            ctrl = next((x for x in rn if x['side'] == side and x['status'] == 'found' and x['congress'] == 119), None) or next(x for x in rn if x['status'] == 'found')
            who = {'anthropic': 'Anthropic', 'nvidia': 'Nvidia', 'network': 'the groups in the key'}[side]
            none(unit, side, f"Of the {len(allb)} bills and resolutions {SURNAME[unit]} sponsored or cosponsored in the 119th Congress, the {nrep} current reports filed for {who} "
                             f"({span}) name {len(hit)}" + (f" ({', '.join(hit)})" if hit else '') + f"; the other {len(allb) - len(hit)} are named by none of them, by number, by a Senate "
                             f"companion's number, as a Senate amendment or by name. Control: the same reading found {ctrl['bill']} in report {ctrl['uuid']} ({ctrl['how_named']}).",
                 'raw/lda/; raw/billstatus/bulk/', f"control row {ctrl['row_id']}")
    # House amendments the three offered: none named
    named_h = Counter()
    for r in cur:
        for a in r['acts']:
            for m in HAMDT.finditer(a['text']):
                named_h[m.group(1)] += 1
    for h in hamdts:
        assert h['number'] not in named_h, ('a report names a House amendment of the chairmen: add rows for it', h)
        sam = sorted({m.group(1) for r in cur for a in r['acts'] for m in SAMDT.finditer(a['text'])}, key=int)
        none(h['unit'], '', f"No report read here names House amendment {h['number']}, which {SURNAME[h['unit']]} offered to {h['amends']} ({day(h['date']) if h['date'] else 'date not given'}). "
                            f"Control: the same reading of amendments finds Senate amendments {', '.join(sam)} in the reports that name them.",
             h['src'][0], f"{h['src'][1]}; amendments/amendment number {h['number']}")
    # the groups: queries with no filing, and groups whose filings name none of the bills
    for (side, g, y), v in sorted(queries.items()):
        if side == 'network' and v['count'] == 0:
            ctl = next(((k, w) for k, w in queries.items() if k[1] == g and w['count'] > 0), None)
            label = EMPTY_QUERIES.get(g) or GROUPS[g][0]
            none('', 'network', f"The lobbying-disclosure search for the client name \"{v['term']}\" in filing year {y} returns no filing: no lobbying report for {label} that year. "
                                + (f"Control: the same search for {ctl[0][2]} returns {ctl[1]['count']} filings." if ctl else
                                   "Control: the same kind of search, for \"ifp action\" in 2024, returns 4 filings."), v['files'][0], f"count 0; query {v['term']!r} {y}")
    for o in others:
        none('', 'network', f"The search for \"{queries[('network', o['query'], o['year'])]['term']}\" in {o['year']} returns a filing of {o['registrant']} for {o['client']}, an unrelated client; "
                            f"it is not Public First Action and is not read as one of the groups' reports. It shows that the search returns filings that carry the words.", o['file'], f"filing_uuid {o['uuid']}")
    for g, (label, _) in GROUPS.items():
        rs_ = [r for r in cur if r['group'] == g]
        hit = sorted({x['bill'] for x in rn if x['group'] == g and x['status'] == 'found'})
        if rs_ and not hit:
            ctrl = next(x for x in rn if x['side'] == 'network' and x['status'] == 'found')
            none('', 'network', f"None of the {len(rs_)} current reports filed for {label} (2024-2026) names a bill the three chairmen sponsored or cosponsored, by number, companion, amendment or name. "
                                f"Control: the same reading found {ctrl['bill']} in {ctrl['registrant']}'s report {ctrl['uuid']}.", '; '.join(sorted({r['file'] for r in rs_})), f"{len(rs_)} reports")
    # paraphrases of an intelligence authorization (not a title, not a number)
    seen_p = set()
    for (key, r, a) in para_found:
        if (key, r['uuid']) in seen_p:
            continue
        seen_p.add((key, r['uuid']))
        unit, bill = PARAPHRASES[key]
        intro = B.rec(bill).findtext('introducedDate')
        none(unit, r['side'], f"{who_filed(r)[0].upper() + who_filed(r)[1:]} for {qperiod(r['year'], r['q'])} lists \"{key[1]}\", with no bill number or title: it may mean the yearly "
                              f"intelligence authorization, of which {SURNAME[unit]}'s {bill} is the House bill (introduced {day(intro)}, after that quarter) and S. 4615 the Senate's. Not counted.",
             r['file'], f"filing_uuid {r['uuid']}", status='not_decidable')
    # name matches refused: a title shared by two different bills
    for k in pop_keys:
        fam = {k} | set(B.companions(k))
        for title in sorted(B.whole[k]):
            others_ = sorted(B.holders[title] - fam)
            if not others_:
                continue
            for r in cur119:
                acts = [a for a in r['acts'] if re.search(r'(?<![a-z0-9])' + re.escape(title) + r'(?![a-z0-9])', norm(a['text']) + ' | ' + norm_keep(a['text']))]
                if not acts or any(x['uuid'] == r['uuid'] and x['bill'] == k for x in rn):
                    continue
                given = sorted({bill_key(TYPE_OF[l], n) for a in acts for s_, e_, l, n in tokens(a['text'])} & set(others_))
                ex = given[0] if given else others_[0]
                orig = next((ti for tt, ti in B.raw_titles[k] if norm(ti) == title), title)
                for unit in sorted(units_of[k], key=list(SURNAME).index):
                    none(unit, r['side'], f"{who_filed(r)[0].upper() + who_filed(r)[1:]} for {qperiod(r['year'], r['q'])} gives the title \"{orig}\", which {k} ({SURNAME[unit]}'s) "
                                          f"shares with {len(others_)} other bill(s); the report " + (f"gives the number {ex}; " if given else 'gives none of their numbers; ') +
                                          f"{ex} is a different bill: {B.official(ex).rstrip('.')}. {k} is: {B.official(k).rstrip('.')}. Not counted for {k}.",
                         r['file'], f"filing_uuid {r['uuid']}; lobbying activity {', '.join(str(a['i'] + 1) for a in acts)}", kind='name_refused')
    # registrations are not reports of activity: list any that name one of the bills
    for u, r in reps.items():
        if r['type'].startswith('R'):
            t = ' '.join(a['text'] for a in r['acts'])
            got = sorted({bill_key(TYPE_OF[l], n) for s, e, l, n in tokens(t)} & set(pop_keys))
            if got and r['congress'] == 119:
                none('', r['side'], f"The registration {r['uuid']} names {', '.join(got)}; registrations are not counted as reports.", r['file'], f"filing_uuid {u}", status='found', kind='registration_names')
    r24 = [r for r in cur if r['year'] == 2024]
    n24 = sorted({bill_key(TYPE_OF[l], n) for r in r24 for a in r['acts'] for s_, e_, l, n in tokens(a['text'])}, key=lambda k: (k.split()[0], int(k.split()[-1])))
    h24 = sorted(k for k in n24 if k.startswith('H.'))
    assert set(h24) == set(b118), ('a House bill named in a 2024 report has no 118th-Congress record in raw/billstatus/118', sorted(set(h24) ^ set(b118)))
    for unit in SURNAME:
        got = sorted({x['bill'] for x in rn if x['unit'] == unit and x['congress'] == 118})
        none(unit, '', f"The {len(r24)} current reports of 2024 (Anthropic, Nvidia and the groups; 118th Congress) name {len(n24)} bills by number, {len(h24)} of them House bills "
                       f"({', '.join(h24)}); {SURNAME[unit]} " + (f"sponsored or cosponsored {', '.join(got)}" if got else 'sponsored or cosponsored none of them') +
                       ". The 2024 reports were read by number only: names were not matched against his 118th-Congress bills." +
                       ('' if got else f" Control: the same reading found H.R. 8315 for Mast and Moolenaar."), 'raw/lda/; raw/billstatus/118/', '2024 reports', status='found' if got else 'none',
             kind='congress_118')
    # the defense bill for fiscal 2026 as enacted: which of his bills that a chamber's version carried as a portion it no longer lists
    law = 'S. 1071'
    assert any((x.findtext('text') or '').startswith('Became Public Law No: 119-60') for x in B.rec(law).findall('actions/item')), law
    law_t = B.portion[law]
    for ver in ('S. 2296', 'H.R. 3838'):
        for k in pop_keys:
            shared = {x for x in B.portion[ver] & B.whole[k] if is_long(x)}
            if not shared:
                continue
            kept = shared & law_t
            orig = next(ti for tt, ti in B.raw_titles[ver] if 'portion' in tt and norm(ti) in shared)
            theirs = sorted(x for x in law_t if any(x in B.whole[kk] for kk in pop_keys))
            ctrl = (theirs or sorted(law_t))[0]
            ctrl_o = next((ti for tt, ti in B.raw_titles[law] if 'portion' in tt and norm(ti) == ctrl), ctrl)
            for unit in sorted(units_of[k], key=list(SURNAME).index):
                none(unit, '', f"{ver}, the {B.display(ver)}, lists the {orig} ({k}) among its titles for portions as passed by its chamber; the defense bill as enacted, {law} "
                               f"(Public Law 119-60, Dec 18, 2025), " + ('lists it too.' if kept else f"does not list it among its titles. Control: {law} does list \"{ctrl_o}\" as a title for a portion of it."),
                     f"{B.src(ver)[0]}; {B.src(law)[0]}", f"{B.src(ver)[1]}; {B.src(law)[1]}: titles", status='found' if kept else 'none', kind='enacted_defense_bill')
    # the last quarter not yet public
    for side in ('anthropic', 'nvidia', 'network'):
        none('', side, f"Lobbying reports for Oct-Dec 2026 are due on {day(Q4_DUE)}; they were not public when the reports were fetched (Nov 30, 2026).", '', '', status=f'not_public_until:{Q4_DUE}', kind='not_yet_public')
    nn.sort(key=lambda x: (x['kind'], x['unit'], x['side'], x['words']))
    for i, x in enumerate(nn, 1):
        x['row_id'] = f'LB-NO{i:03d}'

    # ---- write
    out.mkdir(parents=True, exist_ok=True)
    write_tsv(out / 'reports.tsv', REQ + ['uuid', 'group', 'registrant', 'registrant_id', 'client', 'client_id', 'in_house', 'year', 'quarter', 'filing_type', 'type_display', 'ld2', 'current',
                                          'income', 'expenses', 'posted', 'bills_named', 'senate_amendments_named', 'chairmen_bills_named', 'print_url', 'what'], rp)
    write_tsv(out / 'reports_naming_bills.tsv', REQ + ['uuid', 'group', 'registrant', 'client', 'in_house', 'year', 'quarter', 'period', 'filing_type', 'posted', 'congress', 'bill', 'bill_title',
                                                       'role', 'role_date', 'how_named', 'also_named_by', 'passage', 'context', 'issue_codes', 'entities', 'print_url'], rn)
    write_tsv(out / 'bills.tsv', REQ + ['congress', 'bill', 'role', 'role_date', 'withdrawn', 'introduced', 'title', 'official_title', 'plain_words', 'plain_from', 'policy_area', 'committees',
                                        'latest_action_date', 'latest_action', 'cosponsors', 'sponsor', 'senate_companions', 'reports_anthropic', 'reports_nvidia', 'reports_network', 'named_how'], bl)
    write_tsv(out / 'committee_actions.tsv', REQ + ['bill', 'committee', 'action_type', 'action', 'yeas', 'nays', 'vote_kind'], ca)
    write_tsv(out / 'lobbying_by_quarter.tsv', REQ + ['quarter', 'reports_filed', 'filed_in_house', 'filed_by_firms', 'reports_naming', 'naming_in_house', 'naming_by_firms', 'by_own_number',
                                                      'by_companion_only', 'by_senate_amendment', 'by_name_only', 'portion_only_not_decidable', 'bills_named', 'named_before_his_role'], lq)
    write_tsv(out / 'lobbying_spend.tsv', REQ + ['quarter', 'reports'], ls)
    write_tsv(out / 'none.tsv', REQ, nn)
    return dict(reports=len(rp), naming=len(rn), bills=len(bl), actions=len(ca), quarters=len(lq), spend=len(ls), none=len(nn))


def main():
    ap = argparse.ArgumentParser(description='Rebuild rows/ from raw/.')
    ap.add_argument('--check', action='store_true', help='rebuild into a temporary folder and compare with rows/ byte for byte')
    a = ap.parse_args()
    if a.check:
        with tempfile.TemporaryDirectory() as td:
            n = build(Path(td))
            names = sorted(p.name for p in Path(td).glob('*.tsv'))
            have = sorted(p.name for p in (HERE / 'rows').glob('*.tsv'))
            bad = [x for x in names if not (HERE / 'rows' / x).exists() or not filecmp.cmp(Path(td) / x, HERE / 'rows' / x, shallow=False)]
            extra = sorted(set(have) - set(names))
            print('check:', n, '| differ:', bad, '| not built:', extra)
            sys.exit(1 if bad or extra else 0)
    n = build(HERE / 'rows')
    print('wrote rows/:', n)


if __name__ == '__main__':
    main()
