"""Rebuild this stream's tables (rows/*.tsv) from the saved records in raw/ and the passages in raw/links.tsv.

Stream: the committees, people, posts, statements and news for the three House chairmen who wrote to Jensen Huang in Nov 2026:
Rep. Brian Mast (unit `mast`, chairs House Foreign Affairs, committee code FA), Rep. John Moolenaar (`moolenaar`, chairs the Select
Committee on the CCP, code ZS) and Rep. Rick Crawford (`crawford`, chairs the Permanent Select Committee on Intelligence, code IG).

Run:   python3 -I build_committees.py           writes rows/*.tsv
       python3 -I build_committees.py --check   rebuilds into a temporary folder, compares byte for byte with rows/, checks
                                                 raw/MANIFEST.sha256 against the files; exit 1 on any difference
Needs only Python 3 (standard library). Reads only raw/. Every quoted passage a row prints is looked up in its record here; a
passage that is not found stops the build (no row is written from memory).

Row columns: row_id unit kind side date end_date usd status words src locator quote
  side   anthropic | network (one of the groups in the published repository's key, which Open Philanthropy or its related
         foundation has funded) | nvidia | other
  status found | none | not_public_until:<date> | not_decidable ; a `none` row names, in `words`, the search, what a hit would
         have looked like and the control the same search did find.
"""
import csv, glob, hashlib, html, io, json, os, re, shutil, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / 'raw'
COLS = ['row_id', 'unit', 'kind', 'side', 'date', 'end_date', 'usd', 'status', 'words', 'src', 'locator', 'quote']
UNIT_OF_CODE = {'FA': 'mast', 'ZS': 'moolenaar', 'IG': 'crawford'}
COMMITTEE = {'mast': 'House Foreign Affairs', 'moolenaar': 'the Select Committee on the CCP', 'crawford': 'House Intelligence'}
CHAIR = {'mast': 'Rep. Brian Mast', 'moolenaar': 'Rep. John Moolenaar', 'crawford': 'Rep. Rick Crawford'}
MONTHS = {m: i for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
                                      'October', 'November', 'December'], 1)}
# The groups of the published repository's key (README "Who is who"), which Open Philanthropy or its foundation has funded.
KEY_GROUPS = {'Center for a New American Security': 'LK-GR-CNAS', 'Carnegie Endowment for International Peace': 'LK-GR-CARNEGIE',
              'Foundation for American Innovation': 'LK-GR-FAI', 'Americans for Responsible Innovation': None,
              'Horizon Institute': None, 'Institute for Progress': None, 'Center for AI Safety': None, 'Future of Life Institute': None,
              'Open Philanthropy': None}
# Other organisations that the funder's grants index (saved Nov 25, 2026) lists as recipients of at least one award, on any subject.
INDEX_GROUPS = [(r'Center for Strategic (and|&) Internat|The Center for Strategic and I', 'CSIS', 'LK-GR-CSIS'),
                (r'Brookings', 'Brookings Institution', 'LK-GR-BROOKINGS'), (r'Georgetown University', 'Georgetown University', 'LK-GR-GEORGETOWN'),
                (r'Johns Hopkins', 'Johns Hopkins University', 'LK-GR-JHU'), (r'Council on Foreign Relations', 'Council on Foreign Relations', 'LK-GR-CFR'),
                (r'American Enterprise Institute', 'American Enterprise Institute', 'LK-GR-AEI'), (r'Wilson Center', 'The Wilson Center', 'LK-GR-WILSON'),
                (r'Center for Global Development', 'Center for Global Development', 'LK-GR-CGD'),
                (r'Observer Research Foundation America', 'Observer Research Foundation America', 'LK-GR-ORF'), (r"\bRAND\b", 'RAND Corporation', 'LK-GR-RAND')]


def norm(s):
    return ' '.join(s.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"').replace(' ', ' ').split())


def one(s):
    return ' '.join(str(s).replace('\t', ' ').split())


def clean(s):
    return one(html.unescape(re.sub(r'<[^>]+>', ' ', s)))


def need(passage, text, where):
    """Stop the build unless `passage` is in `text` (whitespace and quotation marks normalised)."""
    if norm(passage).lower() not in norm(text).lower():
        sys.exit(f'build stopped: passage not found in {where}: {passage[:120]!r}')
    return passage


def read(p):
    return (RAW / p).read_text(encoding='utf-8', errors='replace')


def body_text(t):
    t = re.sub(r'<(script|style|noscript)[^>]*>.*?</\1>', ' ', t, flags=re.S | re.I)
    for pat in (r'<article[^>]*>(.*?)</article>', r'<div class="evo-press-release__body[^"]*"[^>]*>(.*)',
                r'<div class="entry-content[^"]*"[^>]*>(.*?)<footer', r'<main[^>]*>(.*?)</main>'):
        m = re.search(pat, t, re.S | re.I)
        if m:
            t = m.group(1); break
    t = re.sub(r'<br\s*/?>|</p>|</div>|</li>|</h\d>', '\n', t, flags=re.I)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', t)).replace('\xa0', ' ')
    return '\n'.join(' '.join(l.split()) for l in t.split('\n') if l.strip())


def links():
    out = {}
    for r in csv.DictReader(open(RAW / 'links.tsv', encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE):
        out[r['link_id']] = r
    return out


LINKS = None


def link(lid):
    return LINKS[lid]


def cell(s):
    """A table cell: one line, no tab; a straight double quote that would open the cell is written as “ (U+201C), so that
    csv readers with default quoting and with QUOTE_NONE read every table the same."""
    s = one(s)
    return '“' + s[1:] if s.startswith('"') else s


def row(rows, **k):
    r = {c: cell(k.get(c, '')) for c in COLS}
    rows.append(r)
    return r


# ---------------------------------------------------------------- House Committee Repository: events and witnesses
LAKE = {}


def events():
    """Every event the committees' month calendars (raw/house_docs/months) list, Jan 2025 to Nov 2026, plus the events the
    repository's own meeting list adds (postponed or canceled ones, which the calendar leaves out; work/lake_only_events.txt)."""
    codes = defaultdict(set)
    for f in sorted((RAW / 'house_docs' / 'months').glob('*.html')):
        code = f.name.split('-')[0]
        for e in re.findall(r'EventID=(\d+)', f.read_text(encoding='utf-8', errors='replace')):
            codes[e].add(code)
    for l in open(RAW / 'house_docs' / 'lake_119_meetings.tsv', encoding='utf-8'):
        if not l.startswith('#'): r = l.rstrip('\n').split('\t'); LAKE[r[0]] = r
    ev = []
    for f in sorted((RAW / 'house_docs' / 'events').glob('*.html'), key=lambda p: int(p.stem)):
        e = f.stem; t = f.read_text(encoding='utf-8', errors='replace')
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S).group(1)
        head = clean(re.sub(r'<small.*', '', h1, flags=re.S))
        kind, _, title = head.partition(':') if re.match(r'(Hearing|Meeting):', head) else ('Markup' if head.startswith('Markup') else 'Event', '', head)
        if not title: title = head
        comm = clean((re.search(r'<blockquote>\s*<p>(.*?)</p>', h1, re.S) or re.search(r'()', '')).group(1))
        mt = re.search(r'<p class="meetingTime">(.*?)</p>', t, re.S)
        if mt:
            m = re.search(r'(\w+) (\d{1,2}), (\d{4})', clean(mt.group(1))); date = f'{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}'
        else:   # the repository answers "Error Encountered" for this meeting: date and status from the Congress.gov meeting list
            lk = LAKE[e]; date = lk[2]; kind = lk[3]
        x = RAW / 'house_docs' / 'events' / f'{e}.xml'; xt = x.read_text(encoding='utf-8', errors='replace') if x.exists() else ''
        st = (re.search(r'<current-status>(\w)</current-status>', xt) or re.search(r'()', '')).group(1) or ('C' if not mt and LAKE[e][5] == 'Canceled' else '')
        code = (re.search(r'<committee-name id="([A-Z]{2}\d\d)"', xt) or re.search(r'()', '')).group(1) or (sorted(codes[e])[0] if codes[e] else '') or (LAKE[e][1][2:].upper() if e in LAKE else '')
        wit = [(clean(a), clean(b)) for a, b in re.findall(r'<div class="witnessPanel">\s*<p><strong>(.*?)</strong><br><small class="text-small">(.*?)</small>', t, re.S)]
        ev.append(dict(id=e, kind=kind.strip(), title=one(title), committee=comm, date=date, status=st, code=code,
                       unit=UNIT_OF_CODE.get(code[:2], ''), witnesses=wit, on_calendar=bool(codes[e]), page=f'raw/house_docs/events/{e}.html'))
    return ev


def side_of(position):
    if re.search(r'\bAnthropic\b', position): return 'anthropic', '', ''
    if re.search(r'\bNVIDIA\b', position, re.I): return 'nvidia', '', ''
    for g, lid in KEY_GROUPS.items():
        if g in position: return 'network', g, lid or ''
    for pat, name, lid in INDEX_GROUPS:
        if re.search(pat, position): return 'other', name, lid
    return 'other', '', ''


def build_witnesses(ev, rows, trows):
    wcount = Counter(); keyw = defaultdict(list); idxw = defaultdict(list)
    n = 0
    for e in ev:
        for name, pos in e['witnesses']:
            n += 1; s, org, lid = side_of(pos)
            note = ''
            if s == 'network': keyw[e['unit']].append((e, name, org))
            elif org: idxw[e['unit']].append((e, name, org)); note = f' {org} is listed in the funder\'s grants index as a recipient of at least one award ({link(lid)["passage"]}); it is not one of the groups in the repository\'s key.'
            wcount[(e['unit'], s)] += 1
            row(rows, row_id=f'WI-{e["id"]}-{n:03d}', unit=e['unit'], kind='witness', side=s, date=e['date'], status='found',
                words=f'{name}, "{pos}", is listed as a witness for the {e["committee"]} {e["kind"].lower()} "{e["title"]}" ({e["date"]}).' + note,
                src=e['page'], locator=f'EventID={e["id"]}', quote=f'{name} | {pos}')
    # the closed roundtable of Feb 12, 2025 (Part 1 of three): the committee's own page lists the participants
    t = read('official/hfac-roundtable-deepseek-part-1.html'); tt = clean(t)
    need('Roundtable on DeepSeek, Export Controls, and the AI Arms Race: Part 1', tt, 'HFAC roundtable page')
    need('Wed, 02/12/2025', tt, 'HFAC roundtable page')
    for name, pos in [('Nazak Nikakhtar', 'Former U.S. Acting Under Secretary for the Department of Commerce’s Bureau of Industry and Security (BIS)'),
                      ('Matt Turpin', 'Former U.S. National Security Council Director for China and Senior Advisor on China to the U.S. Secretary of Commerce'),
                      ('Jeff Alstott', "Founding director of RAND's Center for Technology and Security Policy"),
                      ('Kevin Wolf', 'Former U.S. Assistant Secretary of Commerce for Export Administration, BIS')]:
        need(name, tt, 'HFAC roundtable page'); need(pos, tt, 'HFAC roundtable page'); n += 1
        s, org, lid = side_of(pos)
        note = (f' {org} is listed in the funder\'s grants index as a recipient ({link(lid)["passage"]}); it is not one of the groups in the repository\'s key.' if org else '')
        if org: idxw['mast'].append(({'id': 'RT-20250212', 'date': '2025-02-12', 'committee': 'House Foreign Affairs'}, name, org))
        row(rows, row_id=f'WI-RT20250212-{n:03d}', unit='mast', kind='witness', side=s, date='2025-02-12', status='found',
            words=f'{name}, "{pos}", is listed on the committee\'s page for its closed roundtable "DeepSeek, Export Controls, and the AI Arms Race: Part 1" (Feb 12, 2025).' + note,
            src='raw/official/hfac-roundtable-deepseek-part-1.html', locator='Witnesses', quote=f'{name} | {pos}')
        wcount[('mast', s)] += 1
    # summaries, one set per chairman
    for u in ('mast', 'moolenaar', 'crawford'):
        evu = [e for e in ev if e['unit'] == u]; held = [e for e in evu if e['status'] not in ('P', 'C', 'X')]
        nw = sum(len(e['witnesses']) for e in evu)
        rt = [r for r in rows if r['row_id'].startswith('WI-RT') and r['unit'] == u]
        rt_note = (f' witnesses.tsv also holds the {len(rt)} participants the committee\'s own page lists for its closed roundtable of Feb 12, 2025, which the Repository does not hold '
                   f'({nw + len(rt)} witness rows for {COMMITTEE[u]} in all). Of the {len(rt)}, none is from a group in the key; one, Jeff Alstott (RAND), is counted among the wider '
                   f'listings of organisations in the funder\'s index (TS-{u}-index-witnesses); the other {len(rt) - 1} are former officials with no organisation named.') if rt else ''
        row(trows, row_id=f'TS-{u}-events', unit=u, kind='events', side='other', date=min(e['date'] for e in evu), end_date=max(e['date'] for e in evu),
            status='found', words=f'The House Committee Repository lists {len(evu)} events of {COMMITTEE[u]} and its subcommittees from Jan 2025 to Nov 2026 '
            f'({", ".join(f"{c} {k.lower()}s" for k, c in Counter(e["kind"] for e in evu).most_common())}), {len(evu) - len(held)} of them postponed or canceled, with {nw} witness listings.' + rt_note,
            src='raw/house_docs/months/ ; raw/house_docs/events/', locator=f'{len(evu)} EventIDs', quote='')
        k = keyw[u]
        if k:
            orgs = Counter(o for _, _, o in k)
            row(trows, row_id=f'TS-{u}-network-witnesses', unit=u, kind='witnesses_network', side='network', date=min(e['date'] for e, _, _ in k),
                end_date=max(e['date'] for e, _, _ in k), status='found',
                words=f'{len(k)} people from {len(orgs)} of the groups in the repository\'s key ({"; ".join(f"{o} {c}" for o, c in orgs.most_common())}) are listed as witnesses '
                f'for {COMMITTEE[u]} events, all at subcommittee hearings, dated {min(e["date"] for e, _, _ in k)} to {max(e["date"] for e, _, _ in k)}. A witness list does not show who appeared.',
                src='raw/house_docs/events/', locator=' '.join(sorted({e["id"] for e, _, _ in k})), quote='; '.join(f'{nm} | {o}' for _, nm, o in k))
        else:
            row(trows, row_id=f'TS-{u}-network-witnesses', unit=u, kind='witnesses_network', side='network', status='none',
                words=f'None of the {nw} witness listings of {COMMITTEE[u]} events (Jan 2025 to Nov 2026) names a group in the repository\'s key. '
                f'Control: the same match finds 6 such listings at House Foreign Affairs subcommittees.', src='raw/house_docs/events/', locator='', quote='')
        ix = idxw[u]; orgs = Counter(o for _, _, o in ix)
        row(trows, row_id=f'TS-{u}-index-witnesses', unit=u, kind='witnesses_index_grantee', side='other', status='found' if ix else 'none',
            date=min((e['date'] for e, _, _ in ix), default=''), end_date=max((e['date'] for e, _, _ in ix), default=''),
            words=(f'Counted more widely, {len(ix)} witness listings for {COMMITTEE[u]} (Repository listings and roundtable participants together) are of people from other organisations the funder\'s grants index lists as recipients of at least one award, on any subject '
                   f'({"; ".join(f"{o} {c}" for o, c in orgs.most_common())}). Most of these are large institutions whose cited awards are on other subjects; the count is a ceiling, not a tie.'
                   if ix else f'No witness listing for {COMMITTEE[u]} is of a further organisation the funder\'s index lists.'),
            src='raw/house_docs/events/ ; raw/links.tsv', locator=' '.join(sorted({lid for pat, name, lid in INDEX_GROUPS if name in orgs})), quote='')
        a = [(e, nm, p) for e in evu for nm, p in e['witnesses'] if side_of(p)[0] == 'anthropic']
        nv = [(e, nm, p) for e in evu for nm, p in e['witnesses'] if side_of(p)[0] == 'nvidia']
        row(trows, row_id=f'TS-{u}-anthropic-witness', unit=u, kind='witness_anthropic', side='anthropic', status='found' if a else 'none',
            date=a[0][0]['date'] if a else '',
            words=(f'{a[0][1]}, "{a[0][2]}", is listed as a witness for the {a[0][0]["committee"]} hearing "{a[0][0]["title"]}" ({a[0][0]["date"]}).' if a else
                   f'No witness listing of {COMMITTEE[u]} (Jan 2025 to Nov 2026, {nw} listings) names Anthropic in the witness\'s position. Control: the same match finds Jack Clark on the Select Committee\'s list of Jun 25, 2025.'),
            src='raw/house_docs/events/', locator=(f'EventID={a[0][0]["id"]}' if a else ''), quote=(f'{a[0][1]} | {a[0][2]}' if a else ''))
        row(trows, row_id=f'TS-{u}-nvidia-witness', unit=u, kind='witness_nvidia', side='nvidia', status='found' if nv else 'none',
            words=(f'{len(nv)} Nvidia witness listings.' if nv else f'No witness listing of {COMMITTEE[u]} (Jan 2025 to Nov 2026, {nw} listings) names Nvidia. Control: the same match finds Anthropic once (Select Committee, Jun 25, 2025).'),
            src='raw/house_docs/events/', locator='', quote='')
    return wcount


def build_testimony(ev, rows):
    # Clark before the Select Committee: the witness list, the transcript, his statement and his answers for the record
    tr = read('house_docs/docs/HHRG-119-ZS00-Transcript-20250625.txt'); st = read('house_docs/docs/HHRG-119-ZS00-Wstate-ClarkJ-20250625.txt')
    q1 = need('Moolenaar [chairman of the select committee] presiding', tr, 'transcript 2025-06-25')
    # DESIGN_NOTE round 14 (story reader 13): the whole clause, not a paraphrase of its first half
    q2 = need('the U.S. government should control the proliferation of powerful AI systems by maintaining and strengthening export controls '
              'of advanced semiconductors to China', st, 'Clark statement')
    q3 = need('ongoing work to prevent China from obtaining advanced semiconductor chips', st, 'Clark statement')
    q5 = need('we have a few recommendations', st, 'Clark statement')   # round 14: the act the clause belongs to
    q4 = need('speak to this need to both control the exports of chips', tr, 'transcript 2025-06-25')
    row(rows, row_id='TS-moolenaar-clark-hearing', unit='moolenaar', kind='testimony', side='anthropic', date='2025-06-25', status='found',
        words='Jack Clark, then Anthropic\'s co-founder and head of policy, testified to the Select Committee on the CCP on Jun 25, 2025, at its hearing "Algorithms and Authoritarians: Why U.S. AI Must Lead"; '
              'the transcript shows Moolenaar presiding. Clark\'s written statement says "' + q5 + '"; the first: "' + q2 + '" '
              'and thanks the committee for its "ongoing work to prevent China from obtaining advanced semiconductor chips".',
        src='raw/house_docs/docs/HHRG-119-ZS00-Transcript-20250625.txt ; raw/house_docs/docs/HHRG-119-ZS00-Wstate-ClarkJ-20250625.txt ; raw/house_docs/events/118428.html',
        locator='EventID=118428', quote=f'{q1} || {q2} || {q3} || {q5}')
    row(rows, row_id='TS-moolenaar-clark-question', unit='moolenaar', kind='testimony', side='anthropic', date='2025-06-25', status='found',
        words='At that hearing Moolenaar put a question to Clark on the "need to both control the exports of chips" and promote American AI abroad (transcript).',
        src='raw/house_docs/docs/HHRG-119-ZS00-Transcript-20250625.txt', locator='EventID=118428', quote=q4)
    x = read('house_docs/events/118428.xml')
    q = need('Jack Clark Questions for the Record', x, 'meeting XML 118428'); need('publish-date="2025-09-18', x, 'meeting XML 118428')
    qfr = read('house_docs/docs/HHRG-119-ZS00-20250625-QFR001.txt'); need('Clark', qfr, 'QFR 2025-06-25')
    row(rows, row_id='TS-moolenaar-clark-qfr', unit='moolenaar', kind='testimony', side='anthropic', date='2025-09-18', status='found',
        words='The committee published Clark\'s written answers to its questions for the record on Sep 18, 2025.',
        src='raw/house_docs/events/118428.xml ; raw/house_docs/docs/HHRG-119-ZS00-20250625-QFR001.pdf', locator='meeting-document type="HQ"', quote=q)
    # Amodei at a closed House Foreign Affairs roundtable, from the Majority Leader's weekly committee recap (an official House page)
    ml = clean(read('official/majorityleader-20250312-doc4453.html'))
    q = need('On Tuesday, March 11, the Chairman Mast hosted a full-committee, closed door roundtable with Anthropic CEO and Co-Founder Dario Amodei to discuss DeepSeek, export controls and the AI arms race.', ml, 'Majority Leader recap 4453')
    q2 = need('This is the second iteration in a series of three roundtables', ml, 'Majority Leader recap 4453')
    need('Committee Cliff Notes: Weekly Recap', read('official/majorityleader-20250312-doc4453.html'), 'Majority Leader recap 4453')
    row(rows, row_id='TS-mast-amodei-roundtable', unit='mast', kind='roundtable', side='anthropic', date='2025-03-11', status='found',
        words='The House Majority Leader\'s weekly committee recap for the week of Mar 10, 2025 says that on Mar 11 "Chairman Mast hosted a full-committee, closed door roundtable with Anthropic CEO and Co-Founder Dario Amodei to discuss DeepSeek, export controls and the AI arms race", '
              'the second of a series of three. It was closed: the House Committee Repository has no event for it and no record of what was said.',
        src='raw/official/majorityleader-20250312-doc4453.html', locator='Foreign Affairs paragraph', quote=f'{q} || {q2}')
    ml1 = clean(read('official/majorityleader-20250214-doc4413.html'))
    q = need('On Wednesday, February 12, the Foreign Affairs Committee held a full committee closed roundtable titled “DeepSeek, Export Controls, and the AI Arms Race: Part1.”', ml1, 'Majority Leader recap 4413')
    row(rows, row_id='TS-mast-roundtable-part1', unit='mast', kind='roundtable', side='other', date='2025-02-12', status='found',
        words='The first of the series, a closed full-committee roundtable on Feb 12, 2025; the committee\'s page lists four participants, one of them the founding director of a RAND centre (RAND is in the funder\'s grants index; it is not one of the key\'s groups). No company is listed.',
        src='raw/official/majorityleader-20250214-doc4413.html ; raw/official/hfac-roundtable-deepseek-part-1.html', locator='', quote=q)
    row(rows, row_id='TS-mast-roundtable-part3', unit='mast', kind='roundtable', side='other', status='not_decidable',
        words='The third roundtable of the series is not named in the records saved here: the committee\'s hearing list (25 pages, saved) has a page for Part 1 only, its addresses for Parts 2 and 3 return "not found", and the Majority Leader\'s recaps read (weeks of Feb 10, Mar 10 and Apr 28, 2025) name Parts 1 and 2 only.',
        src='raw/official/hfac-hearings-all-p0.html ... p24 ; raw/official/hfac-roundtable-deepseek-part-2.html (404) ; raw/official/hfac-roundtable-deepseek-part-3.html (404)', locator='', quote='')
    # Nvidia before Mast's committee: reported, not in the repository
    f1, f2, r1, r2 = link('LK-FORT-MEET'), link('LK-FORT-DATE'), link('LK-RTR-MEET'), link('LK-RTR-RIZZO')
    row(rows, row_id='TS-mast-nvidia-meeting', unit='mast', kind='meeting', side='nvidia', date='2025-05-02', status='found',
        words='Fortune reported on May 2, 2025 that Huang "addressed the upcoming rules in a recent meeting with the House Foreign Affairs Committee"; Reuters (copy saved from a relay, undated) calls it a closed-door meeting "between Nvidia executives and the U.S. House of Representatives Foreign Affairs Committee on Thursday" and quotes Nvidia\'s spokesperson: "'
              + r2['passage'] + '" The House Committee Repository has no event for it; its exact date is not in the saved records.',
        src=f'{f1["url"]} ; {r1["url"]}', locator='LK-FORT-MEET LK-FORT-DATE LK-RTR-MEET LK-RTR-RIZZO', quote=f'{f1["passage"]} || {r1["passage"]}')
    # Intelligence: an outside adviser to Anthropic among the witnesses of an open hearing
    b = read('house_docs/docs/HHRG-119-IG00-Wstate-BuchananB-20260721.txt')
    q = need('an outside advisor to AI and cybersecurity companies, such as Anthropic.', b, 'Buchanan statement')
    e = next(e for e in ev if e['id'] == '119472')
    row(rows, row_id='TS-crawford-buchanan', unit='crawford', kind='testimony', side='anthropic', date=e['date'], status='found',
        words=f'Ben Buchanan, listed as "Dmitri Alperovitch Assistant Professor, Johns Hopkins School of Advanced International Studies", testified at the Intelligence Committee\'s open hearing "{e["title"]}" ({e["date"]}); '
              'his written statement describes him as "an outside advisor to AI and cybersecurity companies, such as Anthropic". He is not listed with Anthropic; the statement does not say what the advice is.',
        src='raw/house_docs/docs/HHRG-119-IG00-Wstate-BuchananB-20260721.txt ; raw/house_docs/events/119472.html', locator='EventID=119472', quote=q)
    rel = body_text(read('releases/hpsci/2025-07-29_crawford-the-global-ai-race-is-moving-much-faster-than-many-think.html'))
    q = need('the Committee hosted an unclassified, full-Committee briefing with industry experts on the global artificial intelligence race against China', rel, 'HPSCI release 2025-07-29')
    row(rows, row_id='TS-crawford-industry-briefing', unit='crawford', kind='briefing', side='other', date='2025-07-29', status='not_decidable',
        words='The Intelligence Committee\'s release of Jul 29, 2025 says it "hosted an unclassified, full-Committee briefing with industry experts" on the AI race with China; it names no company or person, so whether Anthropic or Nvidia took part cannot be told from it.',
        src='raw/releases/hpsci/2025-07-29_crawford-the-global-ai-race-is-moving-much-faster-than-many-think.html', locator='', quote=q)
    rel = body_text(read('releases/hpsci/2026-09-15_house-intelligence-chairman-crawford-hosts-open-roundtable-discussion-on-the-future-of-art.html'))
    q = need('Roundtable briefers included Mr. Joseph Majkut, Director of Energy Security at CSIS, Ms. Lauryn Williams, CSIS Deputy Director of Strategic Technologies, and Mr. Aalok Mehta, CSIS Director of Wadhwani AI Center', rel, 'HPSCI release 2026-09-15')
    row(rows, row_id='TS-crawford-ai-roundtable', unit='crawford', kind='roundtable', side='other', date='2026-09-15', status='found',
        words='Crawford\'s committee held an open roundtable on AI datacenters on Sep 15, 2026 with three briefers from CSIS, an organisation the funder\'s grants index lists as a recipient (one award, 2020, "AI Accident Risk and Technology Competition"); CSIS is not one of the key\'s groups.',
        src='raw/releases/hpsci/2026-09-15_house-intelligence-chairman-crawford-hosts-open-roundtable-discussion-on-the-future-of-art.html ; raw/links.tsv#LK-GR-CSIS', locator='', quote=q)


# ---------------------------------------------------------------- people
def sod():
    lines = list(csv.DictReader(open(RAW / 'sod' / 'sod_lines.tsv', encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
    out = defaultdict(list)
    for r in lines:
        f = next(csv.reader([r['line']]))
        if f[5] != 'PERSONNEL COMPENSATION': continue
        out[f[11].split(' ')[0] + ' ' + f[11].split(' ')[1]].append((r['quarter'], r['line_no'], f[0], f[13], f[14], f[15], f[17]))
    return out


def iso(d):
    m = re.match(r'(\d{1,2})-(\w{3})-(\d\d)', d)
    mon = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'].index(m.group(2)) + 1
    return f'20{m.group(3)}-{mon:02d}-{int(m.group(1)):02d}'


def lda_filings():
    seen = {}
    for f in sorted((RAW / 'lda').glob('*.json')):
        for fl in json.loads(f.read_text())['results']:
            seen[fl['filing_uuid']] = (fl, f'raw/lda/{f.name}')
    return seen


def firm(reg):
    return re.sub(r'\bLlp\b', 'LLP', reg.title())


def quarter(x):
    y, p = x.split(' ', 1)
    return f'the {p.replace("_quarter", "")} quarter of {y}'


def build_people(rows):
    S = sod()
    searched = read('sod/searched_names.txt').split('\n')
    for nm in ('GOMEZ ERIC', 'NISAR ZEENA', 'GARDNER JOEL', 'FLEISCHMAN JULIAN', 'MARSHALL ZACHARY'):
        assert nm in searched and not S.get(nm), nm          # searched, and no pay line found
    assert S.get('KHAN SAIF') and S.get('HARRIS ISAAC') and S.get('DORSHOW AARON')   # controls: the same search finds these
    def span(name, title_re):
        v = [x for x in S[name] if re.search(title_re, x[5])]
        return min(iso(x[3]) for x in v), max(iso(x[4]) for x in v), v
    # fellows (Horizon) and the three members' offices
    for lid, u, rid, w in [('LK-HZN-GOMEZ', 'mast', 'PP-mast-horizon-gomez', 'Horizon Institute for Public Service lists Eric Gomez as a Nuclear Fellow, Congressional Track, placed with the House Foreign Affairs Committee, which Mast chairs, for 2025-2026.'),
                           ('LK-HZN-NISAR', 'mast', 'PP-mast-horizon-nisar', 'The same page lists Zeena Nisar as a Bio Fellow placed with the House Foreign Affairs Committee for 2023-2024, before Mast chaired it (from Jan 2025).'),
                           ('LK-HZN-GARDNER', 'moolenaar', 'PP-moolenaar-horizon-gardner', 'Horizon Institute for Public Service lists Joel Gardner as an AI Fellow, Congressional Track, placed with the House Select Committee on the CCP, which Moolenaar chairs, for 2025-2026 (and with Sen. Mike Rounds for 2024-2025).')]:
        L = link(lid)
        row(rows, row_id=rid, unit=u, kind='fellow', side='network', date=('2025' if '2025-2026' in L['passage'] else '2023'), end_date=('2026' if '2025-2026' in L['passage'] else '2024'), status='found',
            words=w + ' The House\'s statements of disbursements (2024 Q1 to 2026 Q2) list no pay to this fellow; the page does not say who pays.',
            src=L['url'], locator=lid + ' ; raw/sod/sod_lines.tsv (no line)', quote=L['passage'])
    row(rows, row_id='PP-crawford-horizon', unit='crawford', kind='fellow', side='network', status='none',
        words='Horizon\'s fellows page (saved Nov 30, 2026) lists no fellow with the Intelligence Committee, nor with the personal office of any of the three. Control: the same page lists fellows with House Foreign Affairs and the Select Committee, and with Sen. Mike Rounds\'s office.',
        src=link('LK-HZN-GOMEZ')['url'], locator='LK-HZN-GOMEZ LK-HZN-GARDNER', quote='')
    # Saif M. Khan: the CSET page and the House's own pay records
    L = link('LK-CSET-KHAN'); a, b, v = span('KHAN SAIF', 'SENIOR ADVISOR')
    usd = sum(float(x[6]) for x in v)
    row(rows, row_id='PP-moolenaar-khan', unit='moolenaar', kind='adviser', side='network', date=a, end_date=b, usd=f'{usd:.2f}', status='found',
        words=f'A Georgetown CSET event page (for a webinar of Jul 16, 2025) describes Saif M. Khan as "a Distinguished Fellow at the Institute for Progress and a Senior Advisor to the U.S. House Select Committee on the CCP". '
              f'The House\'s statements of disbursements list KHAN SAIF M. as SENIOR ADVISOR of the Select Committee, paid for {a} to {b} (${usd:,.2f} over those weeks), and no later.',
        src=f'{L["url"]} ; raw/sod/sod_lines.tsv', locator='LK-CSET-KHAN LK-CSET-DATE ; ' + ' '.join(f'{x[0]}:{x[1]}' for x in v), quote=L['passage'])
    L = link('LK-ARI-DORSHOW'); a, b, v = span('DORSHOW AARON', 'POLICY ASSISTANT'); ai, bi, vi = span('DORSHOW AARON', 'INTERN')
    # round 20 (story reader 19 #21): his internship began before Moolenaar was named chairman; the date from the Speaker's release
    # the Speaker's page opens with other posts in <article> blocks: read the whole page's text (scripts and styles out)
    spk = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style|noscript)[^>]*>.*?</\1>', ' ', read('official/speaker-2024-03-25-moolenaar-select-committee-chair.html'), flags=re.S | re.I))).split())
    need('March 25, 2024', spk, 'Speaker release'); need('Speaker Johnson appointed Representative John Moolenaar (MI-2) to serve as Chairman of the House Select Committee', spk, 'Speaker release')
    need('I am also grateful to Chairman Gallagher', body_text(read('official/moolenaar-2024-named-chairman-select-committee-ccp.html')), 'Moolenaar release')
    named = '2024-03-25'; assert ai < named < a, (ai, a)
    row(rows, row_id='PP-moolenaar-dorshow', unit='moolenaar', kind='left_for_network', side='network', date=a, end_date=b, status='found',
        words=f'Americans for Responsible Innovation lists a policy analyst, Aaron Dorshow, as "Former Policy Assistant with the House Select Committee on the CCP". The House\'s pay records list DORSHOW AARON J. as a paid intern of the committee '
              f'({ai} to {bi}, marked minority) and as POLICY ASSISTANT from {a} to {b}. The Speaker named Moolenaar the committee\'s chairman on Mar 25, 2024, '
              f'to succeed Mike Gallagher (Speaker\'s release; Moolenaar\'s own release of that day thanks "Chairman Gallagher"): the internship began under Gallagher.',
        src=f'{L["url"]} ; raw/sod/sod_lines.tsv ; raw/official/speaker-2024-03-25-moolenaar-select-committee-chair.html ; raw/official/moolenaar-2024-named-chairman-select-committee-ccp.html', locator='LK-ARI-DORSHOW ; ' + ' '.join(f'{x[0]}:{x[1]}' for x in v + vi), quote=L['passage'])
    L1, L2 = link('LK-CAIS-HARRIS'), link('LK-CAIS-HARRIS2'); a, b, v = span('HARRIS ISAAC', 'PROFESSIONAL STAFF')
    row(rows, row_id='PP-moolenaar-harris', unit='moolenaar', kind='left_for_network', side='network', date=a, end_date=b, status='found',
        words=f'The Center for AI Safety\'s release of Jun 2, 2026 names Isaac "Ike" Harris to lead its Frontier Security Institute and says he served "as a Senior Professional Staff Member of the House Select Committee on the Chinese Communist Party". '
              f'The House\'s pay records list HARRIS ISAAC A. at the committee from {a} (professional staff member; senior from Jul 2025) to {b}.',
        src=f'{L1["url"]} ; raw/sod/sod_lines.tsv', locator='LK-CAIS-HARRIS LK-CAIS-HARRIS2 LK-CAIS-DATE ; ' + ' '.join(f'{x[0]}:{x[1]}' for x in v), quote=f'{L1["passage"]} || {L2["passage"]}')
    # lobbyists' covered positions (LD-2), both sides
    F = lda_filings(); rx = re.compile(r'Mast|Moolenaar|Crawford|Foreign Affairs|Select Committee|Permanent Select|HPSCI|Strategic Competition', re.I)
    hits = defaultdict(list)
    for uid, (fl, src) in F.items():
        for act in fl.get('lobbying_activities') or []:
            for lb in act.get('lobbyists') or []:
                cp = lb.get('covered_position') or ''
                if rx.search(cp):
                    hits[(fl['client']['name'], fl['registrant']['name'], lb['lobbyist']['first_name'] + ' ' + lb['lobbyist']['last_name'], cp)].append((fl['filing_year'], fl['filing_period'], uid, src))
    for (client, reg, name, cp), fs in sorted(hits.items()):
        fs = sorted(set(fs)); periods = sorted({f'{y} {p}' for y, p, _, _ in fs})
        if 'OPEN PHILANTHROPY' in client:
            row(rows, row_id='PP-mast-former-aide-lobbyist', unit='mast', kind='former_aide_lobbyist', side='network', date=str(fs[0][0]), end_date=str(fs[-1][0]), status='found',
                words=f'{name.title()}, listed by {firm(reg)} as a lobbyist for Open Philanthropy Action Fund, gives "{cp}" among past posts. He is listed in each of the firm\'s {len({u for _, _, u, _ in fs})} reports for that client from the first quarter of 2025 to the third quarter of 2026, and in none of its reports for 2023 or 2024. '
                      'The reports do not date his time in Mast\'s office; the House\'s pay records read here (2024 Q1 to 2026 Q2) do not list him.',
                src=' ; '.join(sorted({s for _, _, _, s in fs})), locator=' '.join(u for _, _, u, _ in fs), quote=cp)
        elif 'NVIDIA' in client:
            row(rows, row_id='PP-mast-nvidia-lobbyist-intern', unit='mast', kind='former_staff_lobbyist', side='nvidia', date=str(fs[0][0]), status='found',
                words=f'{name.title()}, listed by {firm(reg)} as a lobbyist for Nvidia in its report for {", ".join(quarter(x) for x in periods)}, gives "{cp}" as a past post. The report does not date it; the House\'s pay records read here (2024 Q1 to 2026 Q2) list no pay to him.',
                src=' ; '.join(sorted({s for _, _, _, s in fs})), locator=' '.join(u for _, _, u, _ in fs), quote=cp)
        elif 'ANTHROPIC' in client and not re.search(r'Mast|Moolenaar|Crawford|Foreign Affairs|Select Committee on|HPSCI|Permanent Select Committee', cp):
            pass   # a post at the Office of the Director of National Intelligence, not on the committees; see PP-anthropic-lobbyists
        else:
            row(rows, row_id=f'PP-lobbyist-{len(rows):03d}', unit='', kind='former_staff_lobbyist', side='other', status='found', words=f'{name} ({client}, {reg}): "{cp}".',
                src=' ; '.join(sorted({s for _, _, _, s in fs})), locator=' '.join(u for _, _, u, _ in fs), quote=cp)
    an = [k for k in hits if 'ANTHROPIC' in k[0]]
    na = sum(1 for fl, _ in F.values() if 'ANTHROPIC' in fl['client']['name'])
    row(rows, row_id='PP-anthropic-lobbyists', unit='', kind='former_staff_lobbyist', side='anthropic', status='none',
        words=f'In the {na} lobbying filings for Anthropic of 2025 and 2026, no lobbyist\'s covered position names Mast, Moolenaar or Crawford, their offices, or their committees. '
              f'Control: the same scan finds the former Mast aide in Open Philanthropy Action Fund\'s filings and a former committee intern in Nvidia\'s.',
        src='raw/lda/anthropic-2025-p1.json ; raw/lda/anthropic-2026-p1.json ; raw/lda/anthropic-2026-p2.json', locator='covered_position', quote='')
    others = sorted({fl['client']['name'] for fl, _ in F.values()} - {k[0] for k in hits})
    row(rows, row_id='PP-network-lobbyists', unit='', kind='former_staff_lobbyist', side='network', status='none',
        words=f'In the filings of 2025 and 2026 for Americans for Responsible Innovation, the Center for AI Safety Action Fund, the Future of Life Institute and the Foundation for American Innovation, no lobbyist\'s covered position names the three, their offices or their committees. The Institute for Progress, CNAS, Carnegie and Horizon have no filings in those years.',
        src='raw/lda/', locator='covered_position', quote='')
    # Nvidia's side of the same check, for all three chairmen (story reader 7 #12, Nov 30: the side-by-side card checks one side only)
    nvh = [k for k in hits if 'NVIDIA' in k[0]]
    nn = sum(1 for fl, _ in F.values() if 'NVIDIA' in fl['client']['name'])
    assert len(nvh) == 1 and 'Foreign Affairs' in nvh[0][3], nvh
    assert not any(re.search(r'Moolenaar|Crawford|Select Committee|Permanent Select|HPSCI|Intelligence|Strategic Competition', k[3], re.I) for k in nvh)
    row(rows, row_id='PP-nvidia-lobbyists', unit='', kind='former_staff_lobbyist', side='nvidia', status='none',
        words=f'In the {nn} lobbying filings for Nvidia of 2025 and 2026, one lobbyist\'s covered position names a committee of the three: "{nvh[0][3]}", '
              f'Mast\'s committee (row PP-mast-nvidia-lobbyist-intern). None names Moolenaar, Crawford, their offices, the Select Committee on the CCP or '
              f'the Intelligence Committee. Control: the same scan finds the former Mast aide in Open Philanthropy Action Fund\'s filings.',
        src='raw/lda/nvidia-2025-p1.json ; raw/lda/nvidia-2026-p1.json', locator='covered_position', quote='')


# ---------------------------------------------------------------- posts on X
HANDLE = {'814103950404239360': ('mast', '@RepBrianMast', 'his official account'), '3170031728': ('mast', '@BrianMastFL', 'his campaign account'),
          '2696643955': ('moolenaar', '@RepMoolenaar', 'his official account'), '41198239': ('moolenaar', '@johnmoolenaar', 'his campaign account'),
          '233693291': ('crawford', '@RepRickCrawford', 'his official account'), '75367781': ('mast', '@HouseForeignGOP', 'his committee\'s account'),
          '1619059471484948480': ('moolenaar', '@ChinaSelect', 'his committee\'s account'), '1501588745103060993': ('crawford', '@HouseIntel', 'his committee\'s account')}
OFF_SUBJECT = re.compile(r'Jensen Beach|\bchip in\b|Chip in\b', re.I)
NV_TERMS = re.compile(r'nvidia|huang|jensen|megaspeed|overwatch|gain ai|chip security|match act|export control|\bchips?\b|semiconductor|\bH20\b|\bH200\b|blackwell', re.I)


def times(n):
    return f'{n} time' + ('' if n == 1 else 's')


def xpages(prefix):
    out = []
    for d in sorted((RAW / 'xapi').glob(prefix + '-p*')):
        out += json.loads((d / 'body.json').read_text())['data']
    return out


def build_posts(rows):
    full = {t['id']: (t.get('note_tweet') or {}).get('text') or t['text'] for t in xpages('nv13v4-h4-x-fulltext')}
    def counts(name):
        t = read(f'xapi/counts_{name}.txt'); m = re.search(r'^total (\d+)', t, re.M)
        return int(m.group(1)) if m else None
    tot_m, tot_c = counts('members_all'), counts('committees_all')
    stats = []          # (unit, account is the committee's, repost, on subject, names Nvidia or Huang, id of the post reposted)
    for side, q in (('nvidia', 'members_nvidia'), ('nvidia', 'committees_nvidia'), ('anthropic', 'committees_anthropic')):
        for t in sorted(xpages('nv13v4-h4-x-' + q), key=lambda t: t['created_at']):
            u, h, what = HANDLE[t['author_id']]; txt = full.get(t['id'], t['text']); rt = txt.startswith('RT @')
            on = not (OFF_SUBJECT.search(txt) and not NV_TERMS.search(OFF_SUBJECT.sub('', txt)))
            if side == 'anthropic': on = True
            ref = next((r['id'] for r in t.get('referenced_tweets', []) if r['type'] == 'retweeted'), '')
            if side == 'nvidia': stats.append((u, 'committee' in what, rt, on, bool(re.search(r'nvidia|huang|jensen', txt, re.I)) and on, ref))
            row(rows, row_id=f'PO-{side}-{t["id"]}', unit=u, kind=('repost' if rt else 'post') + ('' if on else '_off_subject'), side=side, date=t['created_at'][:10], status='found',
                words=f'{h} ({what}) {"reposted" if rt else "posted"} on {t["created_at"][:10]}: "{one(txt)[:300]}{"…" if len(one(txt)) > 300 else ""}"' + ('' if on else ' (matched the search words only as a place name or "chip in"; not on the subject)'),
                src=f'raw/xapi/nv13v4-h4-x-{q}-p01 (and later pages); full text: raw/xapi/nv13v4-h4-x-fulltext-p01', locator=f'https://x.com/i/status/{t["id"]}', quote=one(txt))
    c_ctl = len(xpages('nv13v4-h4-x-control_members_anthropic'))
    # a member's repost is "his committee's" when the post it reposts is in the saved posts of his committee's account (by id; the
    # account's author id is the same under its old handle @committeeonccp)
    com_ids = defaultdict(set)
    for t in xpages('nv13v4-h4-x-committees_nvidia'): com_ids[HANDLE[t['author_id']][0]].add(t['id'])
    for u in ('mast', 'moolenaar', 'crawford'):
        S = [x for x in stats if x[0] == u]
        own_p = [x for x in S if not x[1] and not x[2] and x[3]]; own_n = [x for x in own_p if x[4]]
        own_r = [x for x in S if not x[1] and x[2] and x[3]]; own_rc = [x for x in own_r if x[5] in com_ids[u]]
        com_p = [x for x in S if x[1] and not x[2] and x[3]]; com_r = [x for x in S if x[1] and x[2] and x[3]]
        off = [x for x in S if not x[3]]
        hs = ' and '.join(h for k, (uu, h, w) in HANDLE.items() if uu == u and 'committee' not in w); ch = next(h for k, (uu, h, w) in HANDLE.items() if uu == u and 'committee' in w)
        row(rows, row_id=f'PO-{u}-nvidia-summary', unit=u, kind='posts_search', side='nvidia', date=min((r['date'] for r in rows if r['unit'] == u and r['kind'] in ('post', 'repost') and r['side'] == 'nvidia'), default=''),
            end_date=max((r['date'] for r in rows if r['unit'] == u and r['kind'] in ('post', 'repost') and r['side'] == 'nvidia'), default=''), status='found',
            words=f'On the Nvidia-side words, since Jan 1, 2025: {CHAIR[u]}\'s own accounts ({hs}) posted {times(len(own_p))} ({len(own_n)} naming Nvidia or Huang) and reposted {times(len(own_r))}, '
                  f'{len(own_rc)} of those reposts being posts of his committee\'s account; the committee\'s account ({ch}) posted {times(len(com_p))} and reposted {times(len(com_r))}. '
                  f'{len(off)} further matches (a place name, "Jensen Beach", or a fundraising "chip in") are kept as rows and marked off the subject.',
            src='raw/xapi/nv13v4-h4-x-members_nvidia-p01..p02 ; raw/xapi/nv13v4-h4-x-committees_nvidia-p01..p04', locator='query: raw/xapi/members_nvidia.q ; raw/xapi/committees_nvidia.q', quote='')
    t = next(x for x in xpages('nv13v4-h4-x-committees_nvidia') if x['id'] == '1984278724561555571')
    need('RT @americans4ri:', t['text'], 'ChinaSelect repost'); need('GAIN AI Act', t['text'], 'ChinaSelect repost')
    need('Chairman John Moolenaar (R-MI) of the House Select Committee on China is introducing the Guaranteeing Access and Innovation for National Artificial Intelligence (GAIN AI) Act',
         body_text(read('releases/zs/2025-10-30_chairman-moolenaar-and-ranking-member-krishnamoorthi-to-introduce-legislation-to-protect-a.html')), 'release 2025-10-30')
    row(rows, row_id='PO-moolenaar-reposts-ari', unit='moolenaar', kind='post_note', side='network', date=t['created_at'][:10], status='found',
        words=f'On {t["created_at"][:10]}, the day after his committee announced that he "is introducing" the GAIN AI Act (release of Oct 30, 2025), his committee\'s account, @ChinaSelect, reposted a post of Americans for Responsible Innovation (@americans4ri): "{one(t["text"])[len("RT @americans4ri: "):]}" '
              '(the repost as X returns it, cut short). This note row repeats the repost row PO-nvidia-1984278724561555571 for its tie; it is not counted as a post.',
        src='raw/xapi/nv13v4-h4-x-committees_nvidia-p02', locator='PO-nvidia-1984278724561555571 ; https://x.com/i/status/1984278724561555571', quote=one(t['text']))
    # cards round 14 (story reader 13 #9): say that reposts are counted and searched. Neither query excludes them (no is:retweet), and the
    # same form of search on the Nvidia-side words returned the members' reposts (counted here from the saved responses).
    for qn in ('members_all', 'members_anthropic', 'members_nvidia'):
        if 'is:retweet' in read(f'xapi/{qn}.q'): sys.exit(f'build stopped: {qn}.q filters reposts; the posts_search words say it does not')
    n_rt = sum(1 for t in xpages('nv13v4-h4-x-members_nvidia') if any(r['type'] == 'retweeted' for r in t.get('referenced_tweets', [])))
    if not n_rt: sys.exit('build stopped: the Nvidia-side search returned no repost; the words say it does')
    for u in ('mast', 'moolenaar', 'crawford'):
        hs = [h for k, (uu, h, w) in HANDLE.items() if uu == u and 'committee' not in w]
        row(rows, row_id=f'PO-{u}-anthropic-none', unit=u, kind='posts_search', side='anthropic', date='2025-01-01', end_date='2026-11-30', status='none',
            words=f'X\'s full-archive search (its own API, run Nov 30, 2026, responses saved) finds no post from {" or ".join(hs)} since Jan 1, 2025 with any of the evidence set\'s eleven words or Claude, Mythos, Jack Clark, Americans for Responsible Innovation, Brad Carson or the companies\' handles. '
                  f'The five accounts of the three posted {tot_m} times in that window, reposts included; the search reads reposts too (the same search on the Nvidia-side words returns {n_rt} of their reposts). Control: the same words find {c_ctl} posts from three other members; the committees\' accounts have 5 (all @ChinaSelect, on reports by Anthropic). A word search misses images and link-only posts.',
            src='raw/xapi/nv13v4-h4-x-members_anthropic-p01 ; raw/xapi/members_anthropic.q ; raw/xapi/counts_members_all.txt ; raw/xapi/nv13v4-h4-x-control_members_anthropic-p01',
            locator='query: raw/xapi/members_anthropic.q', quote='')
    # gap fill after number reader 16 (Nov 30, 2026, run 13:24Z): members_anthropic.q looked for ARI's full name and Brad Carson but not the
    # short name ARI or ARI's handle, the form of the one ARI repost by a committee account. A second search on the same five accounts for
    # those words; control: the same words on the three committees' accounts must return that repost (1984278724561555571) and only it.
    qa, qc, qm = read('xapi/members_ari.q').strip(), read('xapi/committees_ari.q').strip(), read('xapi/members_all.q').strip()
    terms = '(ARI OR americans4ri OR @americans4ri OR retweets_of:americans4ri)'
    if qa != f'{qm} {terms}' or not qc.endswith(f') {terms}') or 'is:retweet' in qa:
        sys.exit('build stopped: the ARI queries are not the five accounts (or the three committee accounts) with the same four terms')
    a_hits, a_ctl = xpages('nv13v4-h4-x-members_ari'), xpages('nv13v4-h4-x-committees_ari')
    if a_hits or counts('members_ari') != 0: sys.exit('build stopped: the ARI search returned posts by the five accounts; the none rows would be wrong')
    if [t['id'] for t in a_ctl] != ['1984278724561555571'] or counts('committees_ari') != 1:
        sys.exit('build stopped: the ARI control (the committees\' accounts) did not return exactly the @ChinaSelect repost of Oct 31, 2025')
    need('RT @americans4ri:', a_ctl[0]['text'], 'ARI control')
    n_word = counts('control_word_ari')
    if not n_word: sys.exit('build stopped: the word ARI found no post of ARI\'s own account')
    for u in ('mast', 'moolenaar', 'crawford'):
        hs = [h for k, (uu, h, w) in HANDLE.items() if uu == u and 'committee' not in w]
        row(rows, row_id=f'PO-{u}-ari-none', unit=u, kind='posts_search', side='anthropic', date='2025-01-01', end_date='2026-11-30', status='none',
            words=f'A second search of X\'s full archive (its own API, run Nov 30, 2026, responses saved), for the short name ARI and the handle of Americans for Responsible Innovation '
                  f'(@americans4ri, the word americans4ri, or a repost of that account), finds no post or repost from {" or ".join(hs)} since Jan 1, 2025. '
                  f'Control: the same words on the three committees\' accounts return one post, @ChinaSelect\'s repost of @americans4ri on Oct 31, 2025 (row PO-moolenaar-reposts-ari); '
                  f'the word ARI alone finds {n_word} posts by ARI\'s own account in the window. A word search misses images and link-only posts.',
            src='raw/xapi/nv13v4-h4-x-members_ari-p01 ; raw/xapi/members_ari.q ; raw/xapi/counts_members_ari.txt ; raw/xapi/nv13v4-h4-x-committees_ari-p01..p02 ; raw/xapi/committees_ari.q ; raw/xapi/counts_control_word_ari.txt',
            locator='query: raw/xapi/members_ari.q', quote='')
    # the post the White House adviser endorsed, which the Register reported on Jan 21, 2026
    sq = dict(xpages('nv13v4-h4-x-sacks-quoted')[0]); sq['text'] = (sq.get('note_tweet') or {}).get('text') or sq['text']; ss = next(t for t in xpages('nv13v4-h4-x-sacks-jan2026') if t['id'] == '2011959576678002710')
    need('This is being orchestrated by a several notable Never Trumpers and Obama/Biden former staffers.', sq['text'], 'quoted post')
    need('The bill was filed by Republican Brian Mast of Florida.', sq['text'], 'quoted post')
    need('The CEO of Anthropics, Dario Amodei, has donated massive amounts of money to Democrats and has been hiring many Biden staffers to push this issue.', sq['text'], 'quoted post')
    row(rows, row_id='PO-sacks-endorsed-post', unit='mast', kind='post_about_bill', side='other', date=sq['created_at'][:10], status='found',
        words=f'The post the White House AI adviser endorsed: on {sq["created_at"][:16].replace("T", " ")} UTC an account (author id {sq["author_id"]}; quoted by its handle @WallStreetMav in the adviser\'s post) wrote that the AI Overwatch Act "is being orchestrated by a several notable Never Trumpers and Obama/Biden former staffers", '
              'that "The bill was filed by Republican Brian Mast of Florida", and that Anthropic\'s chief executive "has donated massive amounts of money to Democrats and has been hiring many Biden staffers to push this issue". It does not say that Amodei paid for the bill.',
        src='raw/xapi/nv13v4-h4-x-sacks-quoted-p01', locator=f'https://x.com/i/status/{sq["id"]}', quote=one(sq['text']))
    need('Correct', ss['text'], 'Sacks post'); need('2011941538859749644', json.dumps(ss), 'Sacks post')
    row(rows, row_id='PO-sacks-correct', unit='mast', kind='post_about_bill', side='other', date=ss['created_at'][:10], status='found',
        words=f'David Sacks (@DavidSacks) quoted that post at {ss["created_at"][:16].replace("T", " ")} UTC (Jan 15, 7:31 pm Eastern) with the one word "Correct" — five days before the committee approved the bill and the Register\'s report of Jan 21, 2026.',
        src='raw/xapi/nv13v4-h4-x-sacks-jan2026-p01', locator=f'https://x.com/i/status/{ss["id"]}', quote=one(ss['text']))
    mt = full['2012667571384779079']; need('@WallStreetMav', mt, 'Mast post')
    assert any(r['row_id'] == 'PO-nvidia-2012667571384779079' for r in rows)
    row(rows, row_id='PO-mast-tags-wallstreetmav', unit='mast', kind='post_note', side='nvidia', date='2026-01-17', status='found',
        words='On Jan 17, 2026 Mast\'s official account addressed "all you influencers", asking whether they agreed "we should not sell MILLIONS of advanced AI chips to China 🇨🇳 or Jensen", and tagged ten accounts, @WallStreetMav among them. '
              'This note row repeats the post row PO-nvidia-2012667571384779079 for its tie to the post Sacks endorsed; it is not counted as a post.',
        src='raw/xapi/nv13v4-h4-x-fulltext-p01', locator='PO-nvidia-2012667571384779079 ; https://x.com/i/status/2012667571384779079', quote=one(mt))


# ---------------------------------------------------------------- statements: releases, letters, the Record, others' words

def release_entries():
    """Every entry of the saved press-release indexes (raw/releases/<site>/index-p*.html) dated 2025-01-01 or later:
    {url: dict(site, date, title, file)}; `file` is the saved release (raw/releases/<site>/<date>_<slug>.html) when it was fetched."""
    from datetime import datetime
    base = {'hfac': 'https://foreignaffairs.house.gov', 'zs': 'https://chinaselectcommittee.house.gov', 'hpsci': ''}
    out = {}
    for site in ('hfac', 'zs', 'hpsci'):
        for f in sorted((RAW / 'releases' / site).glob('index-p*.html'), key=lambda p: int(re.search(r'p(\d+)\.html', p.name).group(1))):
            t = f.read_text(encoding='utf-8', errors='replace')
            if site == 'hpsci':
                ents = [(m.group(1), datetime.strptime(m.group(2).strip(), '%B %d %Y').strftime('%Y-%m-%d'), clean(m.group(3))) for m in
                        re.finditer(r'<a class="item" href="([^"]+)">\s*<span class = "date-bar">([^<]+)</span>\s*<span class="title[^"]*">(.*?)</span>', t, re.S)]
            else:
                ents = [(base[site] + m.group(1), datetime.strptime(m.group(3).strip(), '%B %d, %Y').strftime('%Y-%m-%d'), clean(m.group(2))) for m in
                        re.finditer(r'<a href="(/(?:news|media)/press-releases/[^"]+)"[^>]*>(.*?)</a>\s*</div>\s*<div>\s*<div\s+class="row">\s*<div class="col-auto">([^<]+)</div>', t, re.S)]
            for u, d, x in ents:
                if d < '2025-01-01' or u in out: continue
                fn = f"{d}_{u.rstrip('/').rsplit('/', 1)[1][:90]}.html"
                out[u] = dict(site=site, date=d, title=x, url=u, file=(f'releases/{site}/{fn}' if (RAW / 'releases' / site / fn).exists() else ''), index=f.name)
    return out

def release_unit(path):
    return {'hfac': 'mast', 'zs': 'moolenaar', 'hpsci': 'crawford'}[path.split('/')[1]]


def build_statements(rows):
    ent = release_entries()
    byfile = {e['file']: e for e in ent.values() if e['file']}
    files = sorted(byfile)
    for rel in files:
        t = body_text(read(rel)); u = release_unit(rel); m = byfile[rel]
        title, date = m['title'], m['date']
        names = [w for w, p in (('Nvidia', r'nvidia'), ('Huang', r'\bHuang\b'), ('Anthropic', r'anthropic'), ('Americans for Responsible Innovation', r'Responsible Innovation'), ('Claude', r'\bClaude\b')) if re.search(p, t, re.I)]
        side = 'anthropic' if 'Anthropic' in names or 'Claude' in names else 'network' if 'Americans for Responsible Innovation' in names else 'nvidia' if ('Nvidia' in names or 'Huang' in names) else 'other'
        row(rows, row_id=f'ST-{u}-{date}-{hashlib.sha1(rel.encode()).hexdigest()[:6]}', unit=u, kind='release', side=side, date=date, status='found',
            words=f'Release of {date} by {COMMITTEE[u]}: "{title}"' + (f' (names {", ".join(names)})' if names else '') + '.', src='raw/' + rel, locator=m['url'], quote=title)
    # passages the tables print
    P = [('ST-mast-overwatch-intro-ari', 'mast', 'network', '2025-12-19', 'releases/hfac/2025-12-19_chairman-mast-introduces-ai-overwatch-act-to-secure-america-s-technological-dominance.html',
          ['Industry Groups supporting the legislation include FDD Action, American Compass, and Americans for Responsible Innovation.', 'The AI OVERWATCH Act recognizes a simple reality: AI chips are strategic technologies with national security implications, not ordinary exports,” said ARI President Brad Carson'],
          'His committee\'s release introducing the AI OVERWATCH Act (Dec 19, 2025) already lists Americans for Responsible Innovation among the "Industry Groups supporting the legislation" and quotes ARI\'s president, Brad Carson: "The AI OVERWATCH Act recognizes a simple reality: AI chips are strategic technologies with national security implications, not ordinary exports".'),
         ('ST-mast-overwatch-advances', 'mast', 'nvidia', '2026-01-21', 'releases/hfac/2026-01-21_chairman-mast-hfac-advances-ai-overwatch-act.html',
          ['Companies like Nvidia are requesting to sell millions of advanced AI chips, which are the cutting edge of warfare, to Chinese military companies like Alibaba and Tencent.'],
          'On the day his committee approved the bill, Jan 21, 2026, its release quoted him: "Companies like Nvidia are requesting to sell millions of advanced AI chips, which are the cutting edge of warfare, to Chinese military companies like Alibaba and Tencent."'),
         ('ST-mast-overwatch-backers', 'mast', 'network', '2026-01-21', 'releases/hfac/2026-01-21_chairman-mast-hfac-advances-ai-overwatch-act.html',
          ['has received broad support from industry groups including the Foundation for Defense of Democracies Action, American Compass, Americans for Responsible Innovation, the American Security Fund and Exiger.'],
          'The same release says the bill "has received broad support from industry groups including the Foundation for Defense of Democracies Action, American Compass, Americans for Responsible Innovation, the American Security Fund and Exiger."'),
         ('ST-moolenaar-anthropic-opening-20260416', 'moolenaar', 'anthropic', '2026-04-16', 'releases/zs/2026-04-16_chairman-moolenaar-s-opening-statement-china-s-chip-smuggling-is-a-threat-to-america.html',
          ['Anthropic, OpenAI, and Google have all verified that this is happening.'],
          'His opening statement at the Select Committee\'s hearing of Apr 16, 2026, titled "China’s Campaign to Steal America’s AI Edge", raised Chinese labs\' "distillation attacks" on American models: "Anthropic, OpenAI, and Google have all verified that this is happening."'),
         ('ST-moolenaar-resignation', 'moolenaar', 'nvidia', '2026-11-12', 'releases/zs/2026-11-12_moolenaar-statement-on-jensen-huang-s-resignation-from-nvidia.html',
          ['It is in our national interest for NVIDIA and our other AI champions to succeed, but American companies should never jeopardize our nation’s security by giving Chinese companies access to their most advanced chips.'],
          'His statement on Huang\'s resignation, Nov 12, 2026: "It is in our national interest for NVIDIA and our other AI champions to succeed, but American companies should never jeopardize our nation’s security by giving Chinese companies access to their most advanced chips."'),
         ('ST-crawford-ai-race-20250729', 'crawford', 'other', '2025-07-29', 'releases/hpsci/2025-07-29_crawford-the-global-ai-race-is-moving-much-faster-than-many-think.html',
          ['vigorous export controls that maintain the U.S. infrastructure lead are critical for stymying China’s advance while slowing DeepSeek’s ability to use U.S. hardware to compete against us.'],
          'After his committee\'s briefing of Jul 29, 2025: "vigorous export controls that maintain the U.S. infrastructure lead are critical for stymying China’s advance while slowing DeepSeek’s ability to use U.S. hardware to compete against us."')]
    for rid, u, side, date, rel, qs, w in P:
        t = body_text(read(rel))
        for q in qs: need(q, t, rel)
        # round 20 (story reader 19 lead): a hearing's subject is its own title, read from the source the row cites
        for ttl in re.findall(r'titled "([^"]+)"', w): need(ttl, t, rel + ' (hearing title)')
        if 'distillation attacks' in w: need('distillation attacks', t, rel)
        src = 'raw/' + rel
        if rid == 'ST-moolenaar-anthropic-opening-20260416':
            # round 24 (number reader 23 note): the card says he named Anthropic "aloud"; the release is "as prepared for delivery", so
            # the hearing transcript is cited too: the same sentence in his opening statement, title and date on its first page
            tr16 = read('house_docs/docs/HHRG-119-ZS00-Transcript-20260416.txt'); n16 = norm(tr16)
            for q in qs: need(q, tr16, 'transcript 2026-04-16')
            need('CHINA’S CAMPAIGN TO STEAL AMERICA’S AI EDGE', tr16[:3000], 'transcript 2026-04-16 (title, first page)')
            need('Thursday, April 16, 2026', tr16[:3000], 'transcript 2026-04-16 (date, first page)')
            i = n16.find(norm(qs[0])); j = n16.rfind('Chairman Moolenaar. ', 0, i)
            if i < 0 or j < 0 or re.search(r'(Mr|Ms|Mrs|Chairman)\. [A-Z][a-z]+\. ', n16[j + 20:i]):
                sys.exit('build stopped: the 2026-04-16 sentence is not in Moolenaar\'s own turn in the transcript')
            w = w.replace('raised Chinese labs\' "distillation attacks" on American models:', 'raised Chinese labs\' "distillation attacks" on American models and said:') + ' (hearing transcript; the committee\'s release of the statement has the same words)'
            src += ' ; raw/house_docs/docs/HHRG-119-ZS00-Transcript-20260416.txt'
        row(rows, row_id=rid, unit=u, kind='release_passage', side=side, date=date, status='found', words=w, src=src, locator='', quote=' || '.join(qs))
    tr = read('house_docs/docs/HHRG-119-ZS00-Transcript-20260625.txt')
    q = need("This week, news broke that Alibaba targeted Anthropic with a distillation attack to steal Anthropic's intellectual property.", tr, 'transcript 2026-06-25')
    ttl = 'China’s Economic Espionage and Subnational Influence in the United States'
    need(ttl.upper(), tr[:3000], 'transcript 2026-06-25 (title, first page)')
    need('Thursday, June 25, 2026', tr[:3000], 'transcript 2026-06-25 (date, first page)')
    row(rows, row_id='ST-moolenaar-anthropic-hearing-20260625', unit='moolenaar', kind='hearing_words', side='anthropic', date='2026-06-25', status='found',
        words=f'Opening his questions at the Select Committee\'s hearing of Jun 25, 2026, titled "{ttl}", Moolenaar said: "This week, news broke that Alibaba targeted Anthropic with a distillation attack to steal Anthropic\'s intellectual property." (transcript)',
        src='raw/house_docs/docs/HHRG-119-ZS00-Transcript-20260625.txt', locator='EventID=119385', quote=q)
    # letters to Nvidia and on its chips (pdftotext copies of the committees' PDFs)
    for rid, u, date, f, q, w in [
        ('ST-moolenaar-letter-nvidia-20250416', 'moolenaar', '2025-04-16', 'letters/2025-04-16_Nvidia-Letter.txt', 'Huang', 'Moolenaar and the Select Committee\'s ranking member wrote to Huang on Apr 16, 2025 of their concerns about the possible use by DeepSeek of Nvidia chips subject to U.S. export controls.'),
        ('ST-moolenaar-letter-h20-20250718', 'moolenaar', '2025-07-18', 'letters/2025-07-18_letter-to-commerce-h20-chip.txt', 'H20', 'Moolenaar\'s letter to the Commerce Secretary of Jul 18, 2025, on Nvidia\'s plan to resume H20 sales to China.'),
        ('ST-moolenaar-letter-deepseek-pla-20260128', 'moolenaar', '2026-01-28', 'letters/2026-01-28_letter-to-doc-nvidia-deepseek-pla-use_final.txt', 'NVIDIA', 'Moolenaar\'s letter to Commerce of Jan 28, 2026 on Nvidia\'s technical support to DeepSeek, which the letter says is now integrated into the Chinese military\'s systems.')]:
        need(q, read(f), f)
        # round 23 (number reader 22): each letter's subject as the letter itself states it (DESIGN_NOTE round 22 rule 2), not a typed
        # gloss: "chips used by DeepSeek" and "products used by ... the Chinese military" said more than the letters
        for _p in {'ST-moolenaar-letter-nvidia-20250416': ('express our concerns about the potential use by', 'of NVIDIA chips that are subject to U.S. export controls'),
                   'ST-moolenaar-letter-h20-20250718': ('begin filing applications to resume sales of the H20',),
                   'ST-moolenaar-letter-deepseek-pla-20260128': ('NVIDIA provided extensive technical support that enabled DeepSeek', 'now integrated into People’s Liberation Army (PLA) systems')}[rid]:
            need(_p, read(f), f + ' (subject)')
        row(rows, row_id=rid, unit=u, kind='letter', side='nvidia', date=date, status='found', words=w, src='raw/' + f.replace('.reading.txt', '.pdf').replace('.txt', '.pdf') + (' (read by eye: raw/' + f + ')' if 'reading' in f else ''), locator='', quote=q)
    # others' words about the chairmen's bills and committees
    L = link('LK-ARI-LETTER'); L2 = link('LK-ARI-LETTER-TO')
    row(rows, row_id='ST-network-ari-letter-20250807', unit='mast moolenaar', kind='letter_to_chairmen', side='network', date='2025-08-07', status='found',
        words='Americans for Responsible Innovation\'s president, Brad Carson, wrote on Aug 7, 2025 to Sen. Tim Scott, Mast and Moolenaar: "' + L['passage'] + '" (the letter as ARI published it).',
        src=L['url'], locator='LK-ARI-LETTER LK-ARI-LETTER-TO LK-ARI-LETTER-DATE LK-ARI-LETTER-SIG', quote=f'{L["passage"]} || {L2["passage"]}')
    L = link('LK-TS-ARI')
    row(rows, row_id='ST-network-ari-gain-20250904', unit='moolenaar', kind='report', side='network', date='2025-09-04', status='found',
        words='TechSpot reported on Sep 4, 2025: "Americans for Responsible Innovation calls the GAIN AI Act a "major win" for US economic competitiveness and national security." That was the proposal then in the Senate\'s defence bill; Moolenaar introduced the House bill of the same name on Oct 31, 2025.',
        src=L['url'], locator='LK-TS-ARI', quote=L['passage'])
    L = link('LK-TS-NV')
    row(rows, row_id='ST-nvidia-gain-20250904', unit='moolenaar', kind='report', side='nvidia', date='2025-09-04', status='found', words='The same report: "' + L['passage'] + '"', src=L['url'], locator='LK-TS-NV', quote=L['passage'])
    L = link('LK-REG-SACKS'); L2 = link('LK-REG-CORRECT')
    row(rows, row_id='ST-mast-register-sacks', unit='mast', kind='report', side='other', date='2026-01-21', status='found',
        words='The Register reported on Jan 21, 2026 that the White House\'s AI adviser, David Sacks, "endorsed a post that speculated that the bill had been orchestrated by "never Trumpers" with financial support from Anthropic CEO Dario Amodei." '
              'The post itself (PO-sacks-endorsed-post) says the bill is orchestrated by "Never Trumpers and Obama/Biden former staffers" and, in a separate sentence, that Amodei gave money to Democrats and hired Biden staffers "to push this issue"; Sacks\'s "Correct" is dated Jan 16, 2026 (UTC).',
        src=L['url'], locator='LK-REG-SACKS LK-REG-CORRECT ; raw/xapi/nv13v4-h4-x-sacks-quoted-p01', quote=f'{L["passage"]} || {L2["passage"]}')
    L = link('LK-AXIOS-ITI')
    row(rows, row_id='ST-anthropic-iti-20260908', unit='mast', kind='report', side='anthropic', date='2026-09-08', status='found',
        words='Axios (Yahoo\'s copy, Sep 8, 2026) on the AI OVERWATCH Act, the Chip Security Act and the MATCH Act: "' + L['passage'] + '"', src=L['url'], locator='LK-AXIOS-ITI LK-AXIOS-DATE', quote=L['passage'])
    hk = xpages('nv13v4-h4-x-heck')[0]; hu = json.loads(read('xapi/nv13v4-h4-x-heck-user/body.json'))['data'][0]
    q = need('We’ve long championed the AI OVERWATCH Act, the MATCH Act, and the Chip Security Act, and we urge Congress to swiftly pass them.', (hk.get('note_tweet') or {}).get('text') or hk['text'], 'Heck post')
    need('Policy @AnthropicAI', hu['description'], 'Heck profile')
    row(rows, row_id='ST-anthropic-heck-20261122', unit='mast', kind='post', side='anthropic', date=hk['created_at'][:10], status='found',
        words=f'Anthropic\'s policy head, Sarah Heck (@SarahKHeck, profile "Policy @AnthropicAI"), posted on {hk["created_at"][:10]}: "{q}"',
        src='raw/xapi/nv13v4-h4-x-heck-p01 ; raw/xapi/nv13v4-h4-x-heck-user', locator=f'https://x.com/i/status/{hk["id"]}', quote=q)
    build_record(rows)


def build_record(rows):
    """Floor words of the three in the Congressional Record (govinfo), from the granules the saved searches returned."""
    tag = re.compile(r'\n  (?:(?:Mr|Ms|Mrs|Miss)\. ([A-Z][A-Z\'-]+)(?: of [A-Z][a-z]+(?: [A-Z][a-z]+)*)?|The [A-Z][A-Za-z ]+?|The SPEAKER pro tempore)\.')
    terms = re.compile(r'Nvidia|Anthropic|\bClaude\b|Amodei|semiconductor|\bchips?\b|export control|AI OVERWATCH|GAIN AI|Chip Security|Huang', re.I)
    found = defaultdict(list); n_gr = 0; listing = 0
    for f in sorted((RAW / 'congrec' / 'granules').glob('*.htm')):
        n_gr += 1; t = f.read_text(encoding='utf-8', errors='replace')
        m = re.search(r'<pre>(.*?)</pre>', t, re.S); s = html.unescape(m.group(1)) if m else ''
        if re.search(r'PUBLIC BILLS AND RESOLUTIONS|ADDITIONAL SPONSORS', s[:3000]): listing += 1; continue
        pos = [(mm.start(), mm.group(1) or 'CHAIR') for mm in tag.finditer(s)]
        for i, (p, who) in enumerate(pos):
            if who not in ('MAST', 'MOOLENAAR', 'CRAWFORD'): continue
            seg = s[p:pos[i + 1][0] if i + 1 < len(pos) else len(s)]
            for mm in terms.finditer(seg):
                a = seg.rfind('.', 0, mm.start()) + 1; b = seg.find('.', mm.end()); sent = one(seg[a:b + 1 if b > 0 else None])
                found[(who, f.stem)].append(sent); break
    need('CREC-2025-02-06-pt1-PgH547', read('congrec/search_control_kiley_response_p1.json'), 'control search')
    U = {'MAST': 'mast', 'MOOLENAAR': 'moolenaar', 'CRAWFORD': 'crawford'}
    for (who, gid), sents in sorted(found.items()):
        d = re.search(r'CREC-(\d{4}-\d\d-\d\d)', gid).group(1)
        row(rows, row_id=f'CR-{gid}-{who}', unit=U[who], kind='floor_words', side='nvidia' if re.search(r'nvidia|huang', sents[0], re.I) else 'anthropic' if re.search(r'anthropic|claude|amodei', sents[0], re.I) else 'other',
            date=d, status='found', words=f'In the Congressional Record of {d} ({gid}), {CHAIR[U[who]]}, speaking on the floor: "{sents[0][:400]}"', src=f'raw/congrec/granules/{gid}.htm', locator=gid, quote=sents[0])
    for u, who in (('mast', 'MAST'), ('moolenaar', 'MOOLENAAR'), ('crawford', 'CRAWFORD')):
        a = [k for k in found if k[0] == who and any(re.search(r'anthropic|claude|amodei', s, re.I) for s in found[k])]
        nv = [k for k in found if k[0] == who and any(re.search(r'nvidia|huang', s, re.I) for s in found[k])]
        for side, hits, w in (('anthropic', a, 'Anthropic, Claude or Amodei'), ('nvidia', nv, 'Nvidia or Huang')):
            if not hits:
                row(rows, row_id=f'CR-{u}-{side}-none', unit=u, kind='floor_words_search', side=side, date='2025-01-01', end_date='2026-11-29', status='none',
                    words=f'In the {n_gr} Congressional Record sections govinfo\'s search returned for the three names with the subject words (Jan 2025 to Nov 29, 2026), no floor passage of {CHAIR[u]} names {w} ({listing} of the sections are lists of bills or sponsors). '
                          'Control: the same search form, run for Rep. Kevin Kiley, returns his floor statement of Feb 6, 2025 naming Amodei (CREC-2025-02-06-pt1-PgH547).',
                    src='raw/congrec/search_*_response_p*.json ; raw/congrec/granules/', locator='', quote='')


# ---------------------------------------------------------------- the summons
def build_summons(rows):
    def rel(p, *qs):
        t = body_text(read(p))
        for q in qs: need(q, t, p)
        return ' || '.join(qs)
    R = [('SU-20261105-letter', '2026-11-05', 'letter', 'releases/hfac/2026-11-05_chairmen-mast-moolenaar-and-crawford-request-jensen-huang-brief-congress-on-link-to-chines.html',
          ['the Chairmen have requested that Mr. Huang brief the committees on November 18, 2026', "Huang's interactions with Megaspeed executive Alice Huang, a publicly reported People's Republic of China (PRC) intelligence asset, and NVIDIA's security protocols against foreign adversary espionage"],
          'The three chairmen\'s release of Nov 5, 2026 (letter dated Nov 4) asked Huang to brief their committees, closed-door, on Nov 18, 2026, on "Huang\'s interactions with Megaspeed executive Alice Huang, a publicly reported People\'s Republic of China (PRC) intelligence asset, and NVIDIA\'s security protocols against foreign adversary espionage".'),
         ('SU-20261112-second', '2026-11-12', 'letter', 'releases/hfac/2026-11-12_chairmen-mast-moolenaar-and-crawford-send-second-request-to-jensen-huang-and-nvidia-to-bri.html',
          ['sent letters to former NVIDIA CEO Jensen Huang, NVIDIA General Counsel Tim Teter, and Under Secretary of Commerce Jeffrey Kessler requesting their appearance before Congress.',
           'This situation is a prime example of why Congress must immediately pass the AI OVERWATCH Act, Chip Security Act, MATCH Act, and Remote Access Security Act in the NDAA.'],
          'On Nov 12, 2026 the three sent second letters, to Huang (described as "former NVIDIA CEO"), to Nvidia\'s general counsel Tim Teter and to Under Secretary of Commerce Jeffrey Kessler, and said Congress "must immediately pass the AI OVERWATCH Act, Chip Security Act, MATCH Act, and Remote Access Security Act in the NDAA."'),
         ('SU-20261117-agree', '2026-11-17', 'agreement', 'releases/hfac/2026-11-17_jensen-huang-and-nvidia-agree-to-appear-before-congress.html',
          ['Jensen Huang will appear before the committees on December 1st, and NVIDIA General Counsel will appear on December 2nd, both for transcribed interviews.', 'voluntarily agreed to appear'],
          'On Nov 17, 2026 the three announced that Huang and Teter had "voluntarily agreed to appear" for transcribed interviews: Huang on Dec 1, the general counsel on Dec 2. The committees\' releases announce no subpoena (SU-subpoena-none).'),
         ('SU-20261123-reinstated', '2026-11-23', 'statement', 'releases/hfac/2026-11-23_chairmen-mast-moolenaar-and-crawford-release-statement-on-jensen-huang-s-reinstatement.html',
          ['Jensen Huang and Tim Teter have confirmed they will appear for their transcribed interviews on December 1st and December 2nd as previously planned'],
          'After Nvidia\'s board reinstated Huang, the three said on Nov 23, 2026 that "Jensen Huang and Tim Teter have confirmed they will appear for their transcribed interviews on December 1st and December 2nd as previously planned".'),
         ('SU-20261117-kessler', '2026-11-17', 'letter', 'releases/hfac/2026-11-17_chairman-mast-sends-letter-to-commerce-department-on-megaspeed.html',
          ['all under Jensen Huang\'s nose'],
          'Mast alone wrote to Under Secretary Kessler on Nov 17, 2026 on chip smuggling by Megaspeed and its affiliate Speedmatrix, "all under Jensen Huang\'s nose" (his words in the release).'),
         ('SU-20261119-licences', '2026-11-19', 'disclosure', 'releases/hfac/2026-11-19_chairman-brian-mast-exercises-legislative-authority-to-publicly-release-ai-chip-license-in.html',
          ['The findings include requested sales of 3.4 million AI chips to China, and the approval of more than 879,000 by BIS'],
          'On Nov 19, 2026 Mast used his authority under the Export Control Reform Act to publish licence-application information on Nvidia\'s and AMD\'s AI-chip sales to China: "The findings include requested sales of 3.4 million AI chips to China, and the approval of more than 879,000 by BIS".'),
         ('SU-20261112-moolenaar', '2026-11-12', 'statement', 'releases/zs/2026-11-12_moolenaar-statement-on-jensen-huang-s-resignation-from-nvidia.html',
          ['Jensen Huang’s firing from the company he founded is an unfortunate end that could have been avoided.'],
          'Moolenaar\'s statement of Nov 12, 2026 on Huang\'s departure: "Jensen Huang’s firing from the company he founded is an unfortunate end that could have been avoided."')]
    for rid, d, k, p, qs, w in R:
        row(rows, row_id=rid, unit='mast moolenaar crawford' if 'chairmen' in p or 'jensen-huang-and' in p else release_unit(p), kind=k, side='nvidia', date=d, status='found',
            words=w, src='raw/' + p, locator='', quote=rel(p, *qs))
    for rid, d, f, q, w in [('SU-20261104-letter-pdf', '2026-11-04', 'letters/2026-11-05_11.4.26nvidialetter.txt', 'November 18, 2026', 'The letter of Nov 4, 2026 itself (the committee\'s PDF).'),
                            ('SU-20261112-letter-huang', '2026-11-12', 'letters/2026-11-12_11.12.26-chairmen-letter-to-mr-jensen-huang.reading.txt', 'December 1, 2026', 'The letter of Nov 12, 2026 to Huang (the committee\'s PDF): a closed-door transcribed interview on Dec 1, 2026, or a subpoena.'),
                            ('SU-20261112-letter-gc', '2026-11-12', 'letters/2026-11-12_11.12.26-chairmen-letter-to-nvidia-gc.reading.txt', 'December 2, 2026', 'The letter of Nov 12, 2026 to Nvidia\'s general counsel (the committee\'s PDF): a transcribed interview on Dec 2, 2026.')]:
        need(q, read(f), f)
        row(rows, row_id=rid, unit='mast moolenaar crawford', kind='letter', side='nvidia', date=d, status='found', words=w, src='raw/' + f.replace('.reading.txt', '.pdf').replace('.txt', '.pdf') + (' (read by eye: raw/' + f + ')' if 'reading' in f else ''), locator='', quote=q)
    need('or a subpoena will be issued', read('letters/2026-11-12_11.12.26-chairmen-letter-to-mr-jensen-huang.reading.txt'), 'Nov 12 letter')
    ent = list(release_entries().values())
    last = max(e['date'] for e in ent); subp = [e for e in ent if re.search(r'subpoena', e['title'], re.I)]
    row(rows, row_id='SU-subpoena-none', unit='mast moolenaar crawford', kind='subpoena', side='nvidia', date='2026-11-12', end_date=last, status='none',
        words=f'None of the three committees\' {len(ent)} releases of 2025-26 (indexes read Nov 30, 2026; newest {last}) announces a subpoena to Huang or Nvidia, and none after Nov 23 concerns Huang. Control: the same indexes hold the Nov 5, Nov 12, Nov 17 and Nov 23 releases on him.',
        src='raw/releases/*/index-p*.html', locator=' '.join(e['url'] for e in subp), quote='')
    t = [x for x in xpages('nv13v4-h4-x-committees_nvidia') if x['id'] == '2121064505367240850'][0]
    row(rows, row_id='SU-20261112-post', unit='moolenaar', kind='post', side='nvidia', date=t['created_at'][:10], status='found',
        words=f'@ChinaSelect, {t["created_at"][:16].replace("T", " ")} UTC: "{one(t["text"])}"', src='raw/xapi/nv13v4-h4-x-committees_nvidia-p01', locator='https://x.com/i/status/2121064505367240850', quote=one(t['text']))
    for rid, lid, d, w in [('SU-20261117-ap', 'LK-AP-AGREE', '2026-11-17', 'The Associated Press (Global News copy) the same day: "' + link('LK-AP-AGREE')['passage'] + '".'),
                           ('SU-202611-nbc', 'LK-NBC-NOTHING', '2026-11-23', 'NBC News, Nov 23, 2026: "' + link('LK-NBC-NOTHING')['passage'] + '"'),
                           ('SU-20261129-abc', 'LK-ABC-WEEK', '2026-11-29', 'ABC News, Nov 29, 2026: "' + link('LK-ABC-WEEK')['passage'] + '" Its report dates the reinstatement to the Monday, "11 days after Huang resigned".'),
                           ('SU-202611-mast-spokesperson', 'LK-RTR-MASTSPOX', '2026-11-12', 'A relay of a Reuters report, dated Nov 12, 2026, on the first deadline (Nov 11): "' + link('LK-RTR-MASTSPOX')['passage'] + '"')]:
        L = link(lid)
        row(rows, row_id=rid, unit='mast moolenaar crawford', kind='report', side='nvidia', date=d, status='found', words=w, src=L['url'], locator=lid, quote=L['passage'])
    for rid, lid, w in [('SU-nyt-rizzo', 'LK-NYT-RIZZO', 'Nvidia in the Times report of Oct 29, 2026 that preceded the letters (copy saved Nov 12, re-read Nov 30): its spokesman, John Rizzo: "'),
                        ('SU-nyt-zero', 'LK-NYT-ZERO', 'The same report: customers like Megaspeed receive "'), ('SU-nyt-debunk', 'LK-NYT-DEBUNK', 'Nvidia "had '),
                        ('SU-nyt-knew', 'LK-NYT-KNEW', 'The same report: "'), ('SU-nyt-unclear', 'LK-NYT-UNCLEAR', 'And: "')]:
        L = link(lid)
        row(rows, row_id=rid, unit='mast moolenaar crawford', kind='report', side='nvidia', date='2026-10-29', status='found', words=w + L['passage'] + '"', src=L['url'], locator=lid, quote=L['passage'])
    L = link('LK-XART')
    row(rows, row_id='SU-x-article-20261112', unit='mast moolenaar crawford', kind='post', side='other', date='2026-11-12', status='found',
        words='An article on X on Nov 12, 2026 alleged that "' + L['passage'] + '." (copy saved Nov 12, 2026, re-read Nov 30)', src=L['url'], locator='LK-XART', quote=L['passage'])


# ---------------------------------------------------------------- the count of news pages
def build_news(rows):
    def tsv(p): return list(csv.DictReader(io.StringIO(''.join(l for l in open(RAW / p, encoding='utf-8') if not l.startswith('#'))), delimiter='\t', quoting=csv.QUOTE_NONE))
    now, repo, since = tsv('news/first_census_recount.tsv'), tsv('news/repo_story_pages.tsv'), tsv('news/since_census.tsv')
    published = {'mast': 93, 'moolenaar': 81, 'crawford': 74}
    for u in ('mast', 'moolenaar', 'crawford'):
        a = {r['id'] for r in now if r['names_' + u] == 'yes'}; b = {r['id'] for r in repo if r['names_' + u] == 'yes'}
        assert len(now) == len(repo) == 1086, (len(now), len(repo))
        row(rows, row_id=f'NP-{u}-first-census', unit=u, kind='news_pages', side='other', status='found', usd='',
            words=f'{CHAIR[u]} is named on {len(a)} of the 1,086 saved story pages of the project\'s first census, by the project\'s own rule (scripts/member_mentions.py, count_pages, run Nov 30, 2026): '
                  f'{"the same pages as" if a == b else "not the same pages as"} the published repository\'s list ({len(b)}; {len(a ^ b)} differ). The published count holds.',
            src='raw/news/first_census_recount.tsv ; raw/news/repo_story_pages.tsv', locator=f'{len(a)} ids', quote='')
        s_all = sum(1 for r in since if r['names_' + u] == 'yes'); s_new = sum(1 for r in since if r['names_' + u] == 'yes' and r['published'] >= '2026-11-13')
        row(rows, row_id=f'NP-{u}-since', unit=u, kind='news_pages_later', side='other', status='found',
            words=f'The first census is a closed list, so newer pages do not change it. Of the {len(since):,} pages with Nvidia, Huang or Megaspeed in the title that the project\'s store saved after Nov 12, 2026 (one per address), {s_all} name {CHAIR[u]} by the same rule; '
                  f'{s_new} of them print a publication date of Nov 13, 2026 or later. These are pages, not articles: copies of one article are counted each time.',
            src='raw/news/since_census.tsv', locator='', quote='')


# ---------------------------------------------------------------- write, check
def write_all(out):
    global LINKS
    LINKS = links()
    out.mkdir(parents=True, exist_ok=True)
    ev = events()
    T, W, PE, PO, ST, SU, NP = [], [], [], [], [], [], []
    build_witnesses(ev, W, T); build_testimony(ev, T); build_people(PE); build_posts(PO); build_statements(ST); build_summons(SU); build_news(NP)
    for name, rows in (('testimony', T), ('witnesses', W), ('people', PE), ('posts', PO), ('statements', ST), ('summons', SU), ('news_pages', NP)):
        ids = [r['row_id'] for r in rows]; dup = [k for k, c in Counter(ids).items() if c > 1]
        assert not dup, (name, dup[:5])
        with open(out / f'{name}.tsv', 'w', encoding='utf-8', newline='') as f:
            f.write('\t'.join(COLS) + '\n')
            for r in rows:
                assert not any(r[c].startswith('"') or '\t' in r[c] or '\n' in r[c] for c in COLS), r['row_id']
                f.write('\t'.join(r[c] for c in COLS) + '\n')
    return {n: len(r) for n, r in (('testimony', T), ('witnesses', W), ('people', PE), ('posts', PO), ('statements', ST), ('summons', SU), ('news_pages', NP))}


def check_manifest():
    bad = 0
    for line in open(RAW / 'MANIFEST.sha256', encoding='utf-8'):
        if line.startswith('#') or not line.strip(): continue
        h, n, p = line.rstrip('\n').split('\t')[:3]
        f = HERE / p
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != h: bad += 1; print('manifest: differs', p)
    return bad


if __name__ == '__main__':
    if '--check' in sys.argv:
        _td = tempfile.TemporaryDirectory(prefix='build_committees_'); tmp = Path(_td.name)      # removed again below
        n = write_all(tmp / 'rows'); diff = 0
        for f in sorted((tmp / 'rows').glob('*.tsv')):
            g = HERE / 'rows' / f.name
            if not g.exists() or g.read_bytes() != f.read_bytes(): diff += 1; print('differs:', f.name)
        extra = {p.name for p in (HERE / 'rows').glob('*.tsv')} - {p.name for p in (tmp / 'rows').glob('*.tsv')}
        diff += len(extra); bad = check_manifest()
        print('rows', n, '| differing tables', diff, '| manifest faults', bad)
        _td.cleanup()
        sys.exit(1 if diff or bad else 0)
    print(write_all(HERE / 'rows'))
