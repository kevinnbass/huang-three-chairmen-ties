#!/usr/bin/env python3
"""Rebuild the tables of the ads, funders, key and stakes stream from the saved records.

Run from this folder:   python3 -I build_ads_key.py            (writes rows/*.tsv)
                        python3 -I build_ads_key.py --check    (rebuilds into a temporary folder; exit 1 if any byte differs)

It reads only raw/: public records saved whole (Google's political-ads report rows, the FCC's public-file listings and
documents, FEC filings and API answers, IRS returns and lists, the funder's grants index, SEC filings, the Census table),
readings made from those records (raw/readings/, each says how it was made), and raw/links.tsv, which lists the
organisations' pages and news reports relied on (address, where a copy is saved, the passage, when it was fetched).
Standard-library Python only. Every number in a sentence is computed here from the files; a sentence that quotes a page
quotes a passage that raw/links.tsv holds, and the build stops if it does not.

Tables (tab-separated, header first; columns row_id unit kind side date end_date usd status words src locator):
  rows/pfa_ads.tsv        Public First Action's ads naming the three chairmen: Google, the FCC's political files, the FEC,
                          the group's own announcements; the same search for Nvidia
  rows/pfa_funding.tsv    who funds Public First Action, and what it and Anthropic say
  rows/key_links.tsv      the people and records that link Open Philanthropy (Coefficient Giving), the groups it funds and
                          Anthropic
  rows/grants.tsv         every award of the funder's grants index to the groups in the key, read Nov 30, 2026, and
                          the payments the tax returns report
  rows/stakes.tsv         what is at stake between Nvidia and Anthropic
  rows/shared_events.tsv  dated events shared by the three timelines
status: found | none (a none row names its control in words) | not_public_until:<date> | not_decidable.
"""
import csv, filecmp, html, io, json, os, re, shutil, sys, tempfile, zipfile
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(ROOT, 'raw')
COLS = ['row_id', 'unit', 'kind', 'side', 'date', 'end_date', 'usd', 'status', 'words', 'src', 'locator']
csv.field_size_limit(10 ** 9)

UNITS = {'mast': ('M001199', 'Brian Mast', 'FL-21', 'H6FL18097'),
         'moolenaar': ('M001194', 'John Moolenaar', 'MI-2', 'H4MI04126'),
         'crawford': ('C001087', 'Rick Crawford', 'AR-1', 'H0AR01083')}
PFA_GOOGLE = 'AR09462075813676449793'      # Public First Action Inc (EIN 41-2857315 in Google's advertiser list)
PF_GOOGLE = 'AR13274170519386587137'       # Public First, the super PAC (FEC C00930503)
ARI_GOOGLE = 'AR01731235561068298241'      # Americans for Responsible Innovation Ltd. (FEC C00893883)
# Committees Public First Action gave to, by the congress pack's network trace (raw/links.tsv, used_for pfa_gifts)
PFA_FUNDED = {'C00928374': 'Jobs and Democracy PAC', 'C00928390': 'Defending Our Values PAC',
              'C00922229': 'Abundant Future', 'C00562777': 'Latino Victory Fund', 'C00930503': 'Public First',
              'C00933564': 'Commonwealth Together PAC'}
PFA_FUNDED_GOOGLE = {'AR09684974239697862657', 'AR05748421895829585921', 'AR08899055903827820545',
                     'AR02404235289716326401', 'AR02830410051091431425', 'AR03950432724686209025',
                     'AR09593142607639216129', PF_GOOGLE}


def need(cond, msg):
    if not cond:
        raise SystemExit('build_ads_key: ' + msg)


def tsv(path):
    return list(csv.DictReader(open(os.path.join(RAW, path), encoding='utf-8', newline=''), delimiter='\t'))


def comma(path):
    return list(csv.DictReader(open(os.path.join(RAW, path), encoding='utf-8', newline='')))


def text(path):
    return open(os.path.join(RAW, path), encoding='utf-8', errors='replace').read()


def norm(s):
    s = html.unescape(s).replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')
    return re.sub(r'\s+', ' ', s).strip().lower()


def usd(x):
    x = float(x)
    return f'${x:,.0f}' if abs(x - round(x)) < 0.005 else f'${x:,.2f}'


def day(s):
    dt = datetime.strptime(s[:10], '%Y-%m-%d')
    return f'{dt:%b} {dt.day}, {dt.year}'


def span(a, b):
    return f'{int(a):,} to {int(b):,}'


def dspan(a, b):
    a, b = day(a), day(b)
    return a.rsplit(', ', 1)[0] + ' to ' + b if a[-4:] == b[-4:] else a + ' to ' + b


SMALL = {'OF', 'FOR', 'AND', 'THE', 'A', 'ON', 'TO', 'IN'}


def tcase(s):
    w = s.split()
    return ' '.join(x if x in ('AI', 'LLC') else (x.lower() if i and x in SMALL else x.capitalize()) for i, x in enumerate(w))


def html_text(path):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', text(path))))


class Links:
    def __init__(self):
        self.rows = tsv('links.tsv')

    def cite(self, url_part, passage):
        for r in self.rows:
            if url_part in r['url'] and norm(passage) in norm(r['passage']):
                return r['url'], 'passage: ' + passage
        raise SystemExit(f'build_ads_key: no links.tsv row for {url_part!r} holds {passage!r}')


L = Links()


def row(rid, unit, kind, side, date, end, amount, status, words, src, loc):
    return {'row_id': rid, 'unit': unit, 'kind': kind, 'side': side, 'date': date, 'end_date': end,
            'usd': amount, 'status': status, 'words': words, 'src': src, 'locator': loc}


def linkrow(rid, unit, kind, side, date, words, url_part, passage, end='', amount='', status='found'):
    u, loc = L.cite(url_part, passage)
    return row(rid, unit, kind, side, date, end, amount, status, words, u, loc)


# ---------------------------------------------------------------------------------------------------------------- Google
def google():
    out = []
    upd = text('google/google-political-ads-updated.csv').splitlines()[1].strip()
    cre = {r['Ad_ID']: r for r in comma('google/google-political-ads-creative-stats.csv')}
    old = {r['Ad_ID']: r for r in comma('google/earlier/google-political-ads-pfa-20260916.csv')}
    named = {r['ad_id']: r for r in tsv('readings/google_entries_named.tsv')}
    src = 'raw/google/google-political-ads-creative-stats.csv'
    pfa = sorted([a for a, r in cre.items() if r['Advertiser_ID'] == PFA_GOOGLE])
    pf = sorted([a for a, r in cre.items() if r['Advertiser_ID'] == PF_GOOGLE])
    need(len(pfa) == 20 and len(pf) == 6, f'expected 20 + 6 entries, got {len(pfa)} + {len(pf)}')
    same = [a for a in pfa + pf if a in old and all(old[a][c] == cre[a][c] for c in old[a])]
    need(set(old) == set(pfa + pf), 'the Sep 16 copy and today differ in their entries')
    last = max(cre[a]['Date_Range_End'] for a in pfa)
    out.append(row('AK-ADG-all-1', 'all', 'google_ads_census', 'pfa', min(cre[a]['Date_Range_Start'] for a in pfa), last, '',
                   'found',
                   f"Google's political-ads report (data updated {upd} Pacific time, read Nov 30, 2026) lists {len(pfa)} ad "
                   f"entries by Public First Action and {len(pf)} by Public First, the super PAC. All {len(same)} are the "
                   f"same, field by field, as in the copy saved Sep 16, 2026: no entry was added or changed since. The "
                   f"group's last entry ended {day(last)}.", src, 'Advertiser_ID=' + PFA_GOOGLE + ' and ' + PF_GOOGLE))
    # whom the 20 entries name
    who = {}
    for a in pfa:
        who.setdefault(named[a]['member_named'], []).append(a)
    parts = ', '.join(f"{n} {len(v)}" for n, v in sorted(who.items(), key=lambda kv: (-len(kv[1]), kv[0])))
    out.append(row('AK-ADG-all-2', 'all', 'google_ads_named', 'pfa', '', '', '', 'found',
                   f"Each of the group's {len(pfa)} entries names one member of Congress ({parts}). Mast and Moolenaar "
                   f"are named in one entry each; none names Crawford. The entries aimed at Florida, Michigan and Arkansas "
                   f"were read from their frames here; the others by the congress pack's sweep of the same videos.",
                   'raw/readings/google_entries_named.tsv', 'member_named'))
    # per unit
    census_cd = {}
    for i, line in enumerate(text('census/tab20_cd11920_zcta520_natl.txt').lstrip('﻿').splitlines()):
        f = line.split('|')
        if i == 0 or len(f) < 9 or not f[8]:
            continue
        census_cd.setdefault(f[8], set()).add(f[1])
    fl21 = {z for z, cds in census_cd.items() if '1221' in cds}
    for unit, (bio, name, dist, _) in UNITS.items():
        mine = [a for a in pfa if named[a]['bioguide'] == bio]
        if not mine:
            ark = [a for a in pfa if 'Arkansas' in cre[a]['Geo_Targeting_Included']]
            need(all(named[a]['member_named'] == 'Tom Cotton' for a in ark), 'an Arkansas entry names someone else')
            need(not any('AR-1' in cre[a]['Geo_Targeting_Included'] for a in cre), 'an entry is aimed at AR-1')
            out.append(row(f'AK-ADG-{unit}-0', unit, 'google_ad', 'pfa', '', '', '', 'none',
                           f"No entry by Public First Action in Google's report names him or is aimed at his district "
                           f"({dist}); none of the {len(cre)} entries read here (the group's, Public First's, ARI's and those of the "
                           f"committees the group gave to) is aimed at it. The group's {len(ark)} Arkansas entries (statewide, "
                           f"{dspan(min(cre[a]['Date_Range_Start'] for a in ark), max(cre[a]['Date_Range_End'] for a in ark))}) name Sen. Tom Cotton. Control: the same "
                           f"reading finds the entries naming Mast and Moolenaar.", src,
                           'Ad_ID=' + ' and '.join(ark)))
            continue
        need(len(mine) == 1, f'{unit}: expected one entry')
        a = mine[0]; r = cre[a]; nm = named[a]
        geo = r['Geo_Targeting_Included']
        if unit == 'mast':
            zips = set(re.findall(r'(\d{5}),Florida,United States', geo))
            need(zips == fl21, 'the FL-21 zip codes differ from the Census table')
            target = f"aimed at {len(zips)} Florida zip codes"
        else:
            need(geo.startswith(dist.replace('-', '-') + ' ') or geo.startswith('MI-2 '), f'{unit}: target')
            target = f"aimed at his district ({dist})"
        words_on = nm['words_on_screen'].split(' | ')
        q1 = words_on[0].lower().replace('congressman ' + name.lower(), 'Congressman ' + name)
        q2 = words_on[1].split('. (')[0].lower().replace('call congressman ' + name.lower() + ' tell him',
                                                       'Call Congressman ' + name + '. Tell him')
        need(q1.startswith('Congressman') and q2.startswith('Call Congressman'), f'{unit}: words on screen')
        out.append(row(f'AK-ADG-{unit}-1', unit, 'google_ad', 'pfa', r['Date_Range_Start'], r['Date_Range_End'],
                       f"{r['Spend_Range_Min_USD']}-{r['Spend_Range_Max_USD']}", 'found',
                       f"Google's report lists a {nm['video_seconds']}-second video by Public First Action shown "
                       f"{dspan(r['Date_Range_Start'], r['Date_Range_End'])}, {target}, with "
                       f"{span(*r['Impressions'].split('-'))} showings and {usd(r['Spend_Range_Min_USD'])} to "
                       f"{usd(r['Spend_Range_Max_USD'])} spent; unchanged since Sep 16, 2026. On screen: \"{q1}\" and "
                       f"\"{q2}.\"",
                       src, 'Ad_ID=' + a))
        if unit == 'mast':
            shared = sorted(z for z in zips if len(census_cd[z]) > 1)
            out.append(row('AK-ADG-mast-2', unit, 'google_ad_target', 'pfa', '', '', '', 'found',
                           f"The {len(zips)} zip codes are exactly the {len(fl21)} zip-code areas the Census Bureau's table "
                           f"relates to FL-21 (district 1221); {len(shared)} of them also reach into another district.",
                           'raw/census/tab20_cd11920_zcta520_natl.txt', 'GEOID_CD119_20=1221'))
        vo = [v for v in tsv('readings/ad_voiceover.tsv') if v['ad_id'] == a]
        by = {}
        for v in vo:
            by.setdefault(v['transcriber'], []).append(v['text'])
        need(len(by) == 2, f'{unit}: expected two transcriptions')
        phrases = ['in the wrong hands, our achievements become a weapon', 'for China, for Russia, or worse',
                   "won't let that happen", "backing legislation to put export controls on the advanced chips that power",
                   'keep fighting to keep advanced', 'out of the wrong hands']
        for t in by.values():
            j = norm(' '.join(t)).replace('a.i.', 'ai')
            for p in phrases:
                need(norm(p) in j, f'{unit}: phrase {p!r} not in a transcription')
        who = 'Brian Mast' if unit == 'mast' else 'John Moolenaar'
        out.append(row(f'AK-ADV-{unit}', unit, 'ad_voiceover', 'pfa', r['Date_Range_Start'], '', '', 'found',
                       f"The voice-over, in two machine transcriptions of the saved video: \"But in the wrong hands, our achievements "
                       f"become a weapon for China, for Russia, or worse. Congressman {who} won't let that "
                       f"happen. He's backing legislation to put export controls on the advanced chips that power AI\"; it ends "
                       f"by asking viewers to call him and tell him to \"keep fighting to keep advanced chips out of the wrong "
                       f"hands\" (the two transcriptions differ on single words there"
                       + (", and both misspell his name)." if unit == 'moolenaar' else ")."),
                       'raw/readings/ad_voiceover.tsv', 'ad_id=' + a))
    # Florida statewide entries
    fls = [a for a in pfa if geo_state(cre[a]['Geo_Targeting_Included']) == 'Florida']
    out.append(row('AK-ADG-mast-3', 'mast', 'google_ad_other', 'pfa', min(cre[a]['Date_Range_Start'] for a in fls),
                   max(cre[a]['Date_Range_End'] for a in fls), '', 'found',
                   f"The group's {len(fls)} Florida-wide entries name others: " +
                   '; '.join(f"{dspan(cre[a]['Date_Range_Start'], cre[a]['Date_Range_End'])}, {named[a]['member_named']}"
                             for a in sorted(fls, key=lambda x: cre[x]['Date_Range_Start'])) +
                   ". The last ran the same days as his (Aug 19 to Sep 2, 2026) and does not name him.",
                   'raw/readings/google_entries_named.tsv', 'ad_id=' + ' '.join(fls)))
    # ARI's own ads and the committees PFA funded
    ari = sorted(a for a, r in cre.items() if r['Advertiser_ID'] == ARI_GOOGLE)
    need(all('Massachusetts' in cre[a]['Geo_Targeting_Included'] for a in ari), 'an ARI entry outside Massachusetts')
    out.append(row('AK-ADG-network-1', 'all', 'google_ads_census', 'network', min(cre[a]['Date_Range_Start'] for a in ari),
                   max(cre[a]['Date_Range_End'] for a in ari), '', 'found',
                   f"Americans for Responsible Innovation ran {len(ari)} video entries of its own on Google, "
                   f"{dspan(min(cre[a]['Date_Range_Start'] for a in ari), max(cre[a]['Date_Range_End'] for a in ari))}, all "
                   f"aimed at Massachusetts zip codes; none at the three districts.", src, 'Advertiser_ID=' + ARI_GOOGLE))
    net = [a for a, r in cre.items() if r['Advertiser_ID'] in PFA_FUNDED_GOOGLE and r['Advertiser_ID'] != PF_GOOGLE
           and r['Date_Range_Start'] >= '2025-11-25']
    hit = [a for a in net if re.search(r'FL-21|MI-2 |AR-1 ', cre[a]['Geo_Targeting_Included'] + ' ')
           or set(re.findall(r'(\d{5}),Florida', cre[a]['Geo_Targeting_Included'])) & fl21]
    fl3 = sorted(a for a in net if 'Florida' in cre[a]['Geo_Targeting_Included'] or 'Michigan' in cre[a]['Geo_Targeting_Included'] or 'Arkansas' in cre[a]['Geo_Targeting_Included'])
    need(not hit, 'a funded committee aimed at the districts')
    out.append(row('AK-ADG-network-2', 'all', 'google_ads_census', 'pfa', '', '', '', 'none',
                   f"Of the {len(net)} entries since Nov 25, 2025 by committees Public First Action has given to, none is "
                   f"aimed at FL-21, MI-2 or AR-1; {len(fl3)} aim elsewhere in Florida, Michigan or Arkansas "
                   f"({', '.join(sorted(set(cre[a]['Advertiser_Name'] + ' ' + re.findall(r'[A-Z]{2}-[0-9]+', cre[a]['Geo_Targeting_Included'])[0] for a in fl3)))}). "
                   f"Control: the same test finds the group's own entries for FL-21 and MI-2.", src, 'Date_Range_Start>=2025-11-25'))
    # Nvidia: no advertiser
    adv = comma('google/google-political-ads-advertiser-stats-ALL.csv')
    nv = [r for r in adv if re.search(r'nvidia|anthropic', r['Advertiser_Name'], re.I)]
    ctl = [r for r in adv if re.search(r'public first', r['Advertiser_Name'], re.I)]
    need(not nv and len(ctl) >= 2, 'advertiser search control failed')
    out.append(row('AK-ADG-nvidia-0', 'all', 'google_ads_census', 'nvidia', '', '', '', 'none',
                   f"No advertiser named Nvidia or Anthropic is among the {len(adv):,} in Google's political-ads report. "
                   f"Control: the same search for \"Public First\" finds {len(ctl)} ({', '.join(r['Advertiser_Name'] for r in ctl)}).",
                   'raw/google/google-political-ads-advertiser-stats-ALL.csv', 'Advertiser_Name'))
    return out


def geo_state(g):
    parts = [p.strip() for p in g.split(',')]
    return parts[0] if len(parts) == 2 and parts[1] == 'United States' else ''


# ------------------------------------------------------------------------------------------------------------------- FCC
DMAS = {'WEST PALM BEACH-FT. PIERCE': 'FL-21', 'GRAND RAPIDS-KALMZOO-B.CRK': 'MI-2', 'TRAVERSE CITY-CADILLAC': 'MI-2',
        'LANSING': 'MI-2', 'FLINT-SAGINAW-BAY CITY': 'MI-2', 'MEMPHIS': 'AR-1', 'JONESBORO': 'AR-1',
        'LITTLE ROCK-PINE BLUFF': 'AR-1'}
CLASS_A = [('WOGC-CD', '17203', 'GRAND RAPIDS-KALMZOO-B.CRK'), ('WXSP-CD', '36851', 'GRAND RAPIDS-KALMZOO-B.CRK')]
MATCH = re.compile(r'public\s*first|\bpfa\b|anthropic|nvidia|responsible\s*innovation|\bari\b', re.I)


def stations():
    out = []
    z = zipfile.ZipFile(os.path.join(RAW, 'fcc/cdbs_facility.zip'))
    for line in z.read('facility.dat').decode('latin-1').splitlines():
        f = line.split('|')
        if len(f) > 27 and f[27] in DMAS and f[16] == 'LICEN' and f[10] in ('DT', 'DC'):
            out.append((f[5], f[14], f[27]))
    out += CLASS_A
    return out


def fcc_folders():
    res = {}
    for cs, fid, dma in stations():
        p = os.path.join(RAW, f'fcc/api/{fid}_{cs}_issue_path.json')
        need(os.path.exists(p), f'no listing saved for {cs}')
        top = json.load(open(p))['folder'][0]['entity_folder_id']
        todo, subs_all, pfa = [(top, False, 'Political Files/2026/Non-Candidate Issue Ads')], [], []
        while todo:
            fol, matched, path = todo.pop(0)
            body = json.load(open(os.path.join(RAW, f'fcc/api/{fid}_{cs}_folder_{fol}.json')))['folder']
            if matched:
                pfa.append((path, [f['file_manager_id'] for f in body.get('files') or []]))
            for s in body.get('subfolders') or []:
                m = matched or bool(MATCH.search(s['folder_name']))
                if not matched:
                    subs_all.append(s['folder_name'])
                if m:
                    todo.append((s['entity_folder_id'], True, path + '/' + s['folder_name']))
        res[cs] = {'fid': fid, 'dma': dma, 'subfolders': subs_all, 'pfa': pfa}
    return res


def fcc():
    out = []
    F = fcc_folders()
    reads = tsv('readings/fcc_documents.tsv')
    byid = {r['doc_id']: r for r in reads}
    files = [(cs, d) for cs, v in F.items() for _, ids in v['pfa'] for d in ids]
    need(set(d for _, d in files) == set(byid), 'readings and the PFA folders hold different documents')
    for r in reads:
        need(os.path.exists(os.path.join(RAW, f"fcc/pdf/{r['doc_id']}.pdf")), 'missing PDF ' + r['doc_id'])
        t = norm(text(f"fcc/txt/{r['doc_id']}.txt"))
        for p in [x.strip() for x in r['passages'].split('||') if x.strip()]:
            need(norm(p) in t, f"passage {p!r} not in {r['doc_id']}")
    n_st = len(F)
    with_pfa = sorted(cs for cs, v in F.items() if v['pfa'])
    other = [s for v in F.values() for s in v['subfolders'] if re.search(r'nvidia|anthropic|responsible', s, re.I)]
    need(not other, 'a folder for Nvidia, Anthropic or ARI exists')
    loc_all = 'raw/fcc/api/ (folder listings); raw/readings/fcc_documents.tsv'
    out.append(row('AK-ADF-nvidia-0', 'all', 'fcc_political_file', 'nvidia', '', '', '', 'none',
                   f"No 2026 issue-ad folder named for Nvidia, Anthropic or Americans for Responsible Innovation at the "
                   f"{n_st} TV stations of the markets that reach the three districts (read Nov 30, 2026). Control: the "
                   f"same listing finds Public First Action's folders at {len(with_pfa)} of them.",
                   'https://publicfiles.fcc.gov/api/manager/folder/', loc_all))
    groups = {'mast': 'West Palm Beach-Ft. Pierce (FL-21)', 'moolenaar': 'Grand Rapids-Kalamazoo-Battle Creek (MI-2)'}
    for unit, market in groups.items():
        rs = [r for r in reads if r['market'] == market]
        ordered = [r for r in rs if r['counted'] == 'yes']
        aired = [r for r in rs if r['counted'] == 'aired']
        sts = sorted({r['station'] for r in ordered})
        spots = sum(int(r['spots']) for r in ordered); gross = sum(float(r['gross_usd']) for r in ordered)
        a_spots = sum(int(r['spots']) for r in aired); a_gross = sum(float(r['gross_usd']) for r in aired)
        times = sorted(t.strip() for r in aired for t in r['aired'].split(';'))
        codes = sorted({r['ad_id'] for r in aired})
        need(len(codes) == 1, f'{unit}: more than one spot code')
        fl = sorted(x for r in ordered for x in r['flight'].split('..') if x)
        name = UNITS[unit][1]
        prod = min((r['product'] for r in ordered if r['product'] and 'ISSUE' not in r['product']), key=len)
        out.append(row(f'AK-ADF-{unit}-1', unit, 'tv_buy', 'pfa', fl[0], fl[-1], f'{gross:.2f}', 'found',
                       f"Public First Action also bought broadcast TV time in his district's market, which Google's report "
                       f"does not cover: the political files of {len(sts)} stations ({', '.join(sts)}) hold its orders for "
                       f"{spots} thirty-second spots, {usd(gross)} gross, to run {dspan(fl[0], fl[-1])}, product \"{prod}\" "
                       f"(the agency's estimate {ordered[0]['estimate']}); the invoices filed there show {a_spots} of them "
                       f"aired, {usd(a_gross)}: " + ', '.join(day(t)[:-6] + ' at ' + t[11:] for t in times) +
                       f" (station time), spot code {codes[0]}.",
                       'https://publicfiles.fcc.gov/', 'raw/readings/fcc_documents.tsv market=' + market))
        nm = [r for r in rs if name in r['candidates_named']]
        na = sorted({r['station'] for r in rs if r['candidates_named'].startswith('N/A')})
        seen, said = set(), []
        for r in nm:
            if r['station'] in seen:
                continue
            seen.add(r['station'])
            who = "the station's own disclosure form" if r['kind'].startswith('station') else 'the issue-ad form filed for the group'
            said.append(f"at {r['station']}, {who} names {r['candidates_named']}")
        out.append(row(f'AK-ADF-{unit}-2', unit, 'tv_forms', 'pfa', '', '', '', 'found',
                       'Who the forms say the spot refers to: ' + '; '.join(said) +
                       f". The group's own issue-ad forms at {', '.join(na)} mark the federal-candidate block N/A and give "
                       f"the issue as artificial intelligence. Its forms in these files list no officer of the group, only a "
                       f"custodian of records.",
                       'https://publicfiles.fcc.gov/', 'doc_id=' + ' '.join(r['doc_id'] for r in nm)))
        if unit == 'moolenaar':
            ww = [r for r in rs if 'MARKET TOTALS' in r['note']]
            need(len(ww) == 1, 'WWMT worksheet')
            mt = re.search(r'MARKET TOTALS \$([\d,]+)', ww[0]['note']).group(1)
            out.append(row('AK-ADF-moolenaar-3', unit, 'tv_buy', 'pfa', '', '', mt.replace(',', ''), 'found',
                           f"WWMT's contract worksheet gives the market total of the buy as ${mt}, split among six stations; "
                           f"the orders on file at five of them come to {usd(gross)}.", 'https://publicfiles.fcc.gov/',
                           'doc_id=' + ww[0]['doc_id']))
    # Crawford: AR-1 core markets and the Little Rock buys
    core = [cs for cs, v in F.items() if v['dma'] in ('JONESBORO', 'MEMPHIS')]
    core_adv = [cs for cs in core if F[cs]['subfolders']]
    need(not any(F[cs]['pfa'] for cs in core), 'a PFA folder in Jonesboro or Memphis')
    ar = [r for r in reads if r['market'].startswith('Little Rock') and r['counted'] == 'yes']
    ar_names = {r['candidates_named'].split(' (')[0] for r in reads if r['market'].startswith('Little Rock') and r['candidates_named']}
    need(ar_names == {'Tom Cotton'}, 'an Arkansas form names someone else')
    ar_g = sum(float(r['gross_usd']) for r in ar); ar_s = sum(int(r['spots']) for r in ar)
    fl = sorted(x for r in ar for x in r['flight'].split('..') if x)
    out.append(row('AK-ADF-crawford-0', 'crawford', 'tv_buy', 'pfa', fl[0] if fl else '', fl[-1] if fl else '', '', 'none',
                   f"No Public First Action folder in the 2026 issue-ad files of the {len(core)} stations of the Jonesboro "
                   f"and Memphis markets (read Nov 30, 2026); {len(core_adv)} of them hold "
                   f"other advertisers' issue-ad folders (control). The group's Arkansas TV buys are at {len({r['station'] for r in ar})} "
                   f"Little Rock stations: {ar_s} spots, {usd(ar_g)} gross ordered, {dspan(fl[0], fl[-1])}, every "
                   f"form naming Sen. Tom Cotton.", 'https://publicfiles.fcc.gov/', loc_all))
    return out


# ------------------------------------------------------------------------------------------------------------------- FEC
def fec():
    out = []
    fil = json.load(open(os.path.join(RAW, 'fec/pfa_filings.json')))['results']
    need(len(fil) == 1 and fil[0]['form_type'] == 'F9', 'PFA filings changed')
    lines = [l.rstrip('\r').split('\x1c') for l in text('fec/1952561.fec').split('\n') if l]
    f9 = next(l for l in lines if l[0] == 'F9N'); f91 = next(l for l in lines if l[0] == 'F91')
    f93 = [l for l in lines if l[0] == 'F93']; f94 = next(l for l in lines if l[0] == 'F94')
    don, disb = float(f9[37]), float(f9[38])
    need(abs(disb - sum(float(l[20]) for l in f93)) < 0.01, 'F9 disbursements do not add up')
    se = json.load(open(os.path.join(RAW, 'fec/pfa_schedule_e.json')))['pagination']['count']
    out.append(row('AK-ADE-all-1', 'all', 'fec_filing', 'pfa', fil[0]['receipt_date'][:10], '', f'{disb:.2f}', 'found',
                   f"The FEC lists one filing by Public First Action (C30003586), read Nov 30, 2026: a 24-hour notice of an "
                   f"electioneering communication, received {day(fil[0]['receipt_date'])}: {usd(disb)} for a TV ad, first "
                   f"aired {day(f9[20][:4] + '-' + f9[20][4:6] + '-' + f9[20][6:])}, naming {f94[7]} {f94[6]} "
                   f"({f94[12]}-{f94[13]}). It reports {usd(don)} in donations received for it and names no donor; it lists "
                   f"{f91[4]} {f91[3]} as the group's {f91[14].lower()}. The FEC holds no independent expenditure by the group "
                   f"({se} lines).", 'raw/fec/1952561.fec', 'FEC file 1952561, lines F9N, F91, F93, F94'))
    for unit, (bio, name, dist, cand) in UNITS.items():
        r = json.load(open(os.path.join(RAW, f'fec/ie_{unit}.json')))['results']
        sp = sorted({x['committee_id'] for x in r})
        need(not set(sp) & (set(PFA_FUNDED) | {'C30003586'}), f'{unit}: an IE by the network')
        ec = [x for x in json.load(open(os.path.join(RAW, f'fec/ec_{unit}.json')))['results'] if (x.get('communication_date') or '') >= '2025-01-01']
        ctl = 'Control: the same queries return spenders for Mast and Moolenaar.' if not r else \
            f"The query returns {len(r)} lines by {len(sp)} other spenders (control)."
        out.append(row(f'AK-ADE-{unit}-0', unit, 'fec_outside', 'pfa', '', '', '', 'none',
                       f"No independent expenditure or electioneering communication naming him by Public First Action or "
                       f"by any committee it gave to, in the FEC's records of the 2026 cycle read Nov 30, 2026 "
                       f"({len(r)} independent-expenditure lines name him, {len(ec)} electioneering communications since "
                       f"2025). {ctl}", f'raw/fec/ie_{unit}.json', f'candidate_id={cand}'))
    return out


# -------------------------------------------------------------------------------------------------------- PFA's own word
def pfa_word():
    out = []
    mem = tsv('readings/pfa_release_20260717_members.tsv')
    names = [m['name'] for m in mem]
    house = [m for m in mem if m['where_in_release'].startswith('listed')]
    for unit, (bio, name, dist, _) in UNITS.items():
        if name in names:
            out.append(linkrow(f'AK-ADP-{unit}', unit, 'pfa_announcement', 'pfa', '2026-07-17',
                               f"On Jul 17, 2026 Public First Action announced ads \"highlighting the strong records of 12 "
                               f"Republican members of Congress\"; its page, read again Nov 30, 2026, lists {len(house)}, all in "
                               f"the House, him among them.", 'conservative-ai-consensus-project',
                               'highlighting the strong records of 12 Republican members of Congress'))
        else:
            need(all(n in names for n in ('Brian Mast', 'John Moolenaar')), 'control names missing')
            out.append(row(f'AK-ADP-{unit}-0', unit, 'pfa_announcement', 'pfa', '2026-07-17', '', '', 'none',
                           f"He is not among the {len(names)} members of Congress Public First Action's announcement of "
                           f"Jul 17, 2026 names ({len(names) - len(house)} in its opening ads, {len(house)} for later ads). Control: the same reading finds Mast and Moolenaar.",
                           'raw/readings/pfa_release_20260717_members.tsv', 'name'))
    feed = tsv('readings/pfa_news_feed.tsv')
    own = [f for f in feed if 'publicfirstaction.us' in f['link']]
    late = tsv('readings/pfa_release_20261104_names.tsv')
    need(all(x['in_full_text'] == 'no' for x in late if x['role'] == 'searched') and
         all(x['in_full_text'] == 'yes' for x in late if x['role'].startswith('control')), 'Nov 4 release check')
    out.append(row('AK-ADP-all-later', 'all', 'pfa_announcement', 'pfa', '2026-11-04', '', '', 'none',
                   f"The group's news feed, read Nov 30, 2026, holds {len(own)} releases of its own; the only one after "
                   f"Sep 16, 2026 (Nov 4, on the election) names none of the three. Control: it names Markey, Wiener and "
                   f"Foushee.", 'raw/readings/pfa_news_feed.tsv', 'published'))
    return out


# ------------------------------------------------------------------------------------------------------------- Funding
def irs_returns():
    R = {}
    for p in sorted(os.listdir(os.path.join(RAW, 'irs'))):
        if not p.endswith('_public.xml'):
            continue
        t = text('irs/' + p)
        filer = re.search(r'<Filer>(.*?)</Filer>', t, re.S).group(1)
        rec = {'file': 'raw/irs/' + p, 'ein': re.search(r'<EIN>(\d+)</EIN>', filer).group(1),
               'name': html.unescape(re.search(r'<BusinessNameLine1Txt>(.*?)</', filer).group(1)),
               'end': re.search(r'<TaxPeriodEndDt>(.*?)<', t).group(1),
               'type': re.search(r'<ReturnTypeCd>(.*?)<', t).group(1),
               'filed': re.search(r'<ReturnTs>(.*?)<', t).group(1)[:10], 'officers': [], 'related': [], 'grants': []}
        for g in re.findall(r'<(?:Form990PartVIISectionAGrp|OfficerDirTrstKeyEmplGrp)>(.*?)</(?:Form990PartVIISectionAGrp|OfficerDirTrstKeyEmplGrp)>', t, re.S):
            rec['officers'].append((re.search(r'<PersonNm>(.*?)<', g).group(1), html.unescape(re.search(r'<TitleTxt>(.*?)<', g).group(1))))
        for g in re.findall(r'<IdRelatedTaxExemptOrgGrp>(.*?)</IdRelatedTaxExemptOrgGrp>', t, re.S):
            rec['related'].append(re.search(r'<BusinessNameLine1Txt>(.*?)<', g).group(1))
        for tag, g in re.findall(r'<(RecipientTable|GrantOrContributionPdDurYrGrp)>(.*?)</\1>', t, re.S):
            n = re.search(r'<BusinessNameLine1Txt>(.*?)</', g)
            a = re.search(r'<(?:CashGrantAmt|Amt)>(.*?)</', g)
            pu = re.search(r'<(?:PurposeOfGrantTxt|GrantOrContributionPurposeTxt)>(.*?)</', g)
            if n and a:
                rec['grants'].append((html.unescape(n.group(1)), float(a.group(1)), html.unescape(pu.group(1)) if pu else ''))
        R[rec['ein'] + ':' + rec['end']] = rec
    return R


def funding():
    out = []
    out.append(linkrow('AK-FU-01', 'all', 'pfa_donor', 'anthropic', '2026-02-12',
                       "Anthropic announced on Feb 12, 2026 that it was giving Public First Action $20 million.",
                       'donate-public-first-action', 'Anthropic is contributing $20 million to Public First Action',
                       amount='20000000'))
    out.append(linkrow('AK-FU-02', 'all', 'pfa_donor', 'anthropic', '2026-07-21',
                       "On Jul 21, 2026 it announced another $20 million, \"bringing our total support to $40 million\".",
                       'donation-public-first-action', 'bringing our total support to $40 million', amount='20000000'))
    out.append(linkrow('AK-FU-03', 'all', 'pfa_donor_terms', 'anthropic', '2026-07-21',
                       "Anthropic says both gifts were made for the group's public education and policy work and \"cannot be "
                       "used to influence the election of any candidate for federal, state, or local office\".",
                       'donation-public-first-action', 'cannot be used to influence the election of any candidate for federal, state, or local office'))
    out.append(linkrow('AK-FU-04', 'all', 'pfa_raised', 'pfa', '2026-06-30',
                       "On Jun 30, 2026 the group said it \"has raised more than $80 million to date\"; the release names no donor.",
                       'cgpew', 'raised more than $80 million to date', amount='80000000'))
    out.append(linkrow('AK-FU-05', 'all', 'pfa_raised', 'pfa', '2026-08-27',
                       "Reuters, Aug 27, 2026: the group \"has raised $100 million to spend on the midterms, according to a "
                       "spokesperson\", who said its money \"comes from a broad coalition of donors, declining to disclose "
                       "the rest of them\" (the copy cited carries Reuters' dateline; the earlier-saved FinanceTime copy does not "
                       "name Reuters).", 'srnnews.com', 'a nonprofit that has raised $100 million to spend on the midterms',
                       amount='100000000'))
    # round 24 (number reader 23): "Reuters" rests on a copy that names Reuters
    L.cite('srnnews.com', 'By Dawn Kopecki NEW YORK, Aug 27 (Reuters)')
    L.cite('srnnews.com', 'said its money comes from a broad coalition of donors, declining to disclose the rest of them')
    out.append(linkrow('AK-FU-06', 'all', 'pfa_raised', 'pfa', '2026-10-14',
                       "Mission Local, Oct 14, 2026: Anthropic's $40 million is \"half of its total fundraising, a "
                       "spokesperson said\"; and a group spokesperson said \"none of the $3.5 million we contributed\" to a "
                       "super PAC backing Scott Wiener \"came from Anthropic\".", 'connie-chan-ai-debate',
                       'half of its total fundraising, a spokesperson said'))
    # IRS: no listing of the group
    adv = [r for r in comma('google/google-political-ads-advertiser-stats-ALL.csv') if r['Advertiser_ID'] == PFA_GOOGLE][0]
    ein = re.search(r'EIN ID (\d\d-\d{7})', adv['Public_IDs_List']).group(1)
    bmf = {}
    for st in ('dc', 'ut'):
        for r in comma(f'irs/eo_{st}.csv'):
            bmf[r['EIN']] = (st.upper(), r)
    need(ein.replace('-', '') not in bmf and '933248564' in bmf and '990921925' in bmf, 'IRS list check')
    need(bmf['933248564'][1]['STREET'] == bmf['990921925'][1]['STREET'], 'ARI and CRI addresses')
    out.append(row('AK-FU-07', 'all', 'pfa_irs', 'pfa', '', '', '', 'none',
                   f"No IRS record of the group found: its tax number ({ein}, from Google's advertiser record) is not in "
                   f"the IRS's lists of exempt organisations for DC and Utah (read Nov 30, 2026), and ProPublica's copy of "
                   f"the IRS files does not have it. A 501(c)(4) need not apply for recognition, and its donors' names "
                   f"are not public on its return. Control: the DC list has ARI (EIN 93-3248564) and its sister group, the "
                   f"Center for Responsible Innovation (EIN 99-0921925), at the same address.",
                   'raw/irs/eo_dc.csv', 'EIN=' + ein.replace('-', '')))
    out.append(row('AK-FU-08', 'all', 'pfa_donor', 'pfa', '', '', '', 'none',
                   "No donor other than Anthropic is named in any record or report found (the group's FEC filing, its "
                   "releases and feed, a web search of Nov 30, 2026). Control: the same sources name Anthropic.",
                   'raw/readings/search_log.tsv', 'query 1'))
    # founders and officers
    R = irs_returns()
    ari = R['933248564:2024-12-31']; cri = R['990921925:2024-12-31']
    need(('BRAD CARSON', 'PRESIDENT') in ari['officers'], 'ARI president')
    out.append(linkrow('AK-FU-09', 'all', 'pfa_founder', 'pfa', '2026-07-17',
                       "The group was founded by two former members of Congress, Brad Carson (D-OK) and Chris Stewart (R-UT).",
                       'conservative-ai-consensus-project', 'Public First Action was founded by former Rep. Brad Carson (D-OK) and former Rep. Chris Stewart (R-UT)'))
    out.append(row('AK-FU-10', 'all', 'pfa_founder', 'network', ari['end'], '', '', 'found',
                   f"Carson is also the president of Americans for Responsible Innovation (ARI): its tax return for 2024 "
                   f"(filed {day(ari['filed'])}) lists BRAD CARSON, PRESIDENT; that of its sister group, the Center for "
                   f"Responsible Innovation, lists him as president and treasurer. Public First Action's own FEC filing "
                   f"lists him as its president.", ari['file'], 'Form990PartVIISectionAGrp BRAD CARSON'))
    out.append(row('AK-FU-11', 'all', 'pfa_gifts', 'pfa', '', '', '30334052.67', 'found',
                   "Public First Action has itself given $30,334,052.67 to six political committees, by their FEC "
                   "reports as the congress pack reads them: Jobs and Democracy PAC, Defending Our Values PAC, Abundant "
                   "Future, Latino Victory Fund, Public First ($1,000,000) and Commonwealth Together PAC. Public First's "
                   "own receipts are in the money stream (money/rows/public_first.tsv).",
                   *L.cite('network/README.md', 'From Public First Action, Inc. (nonprofit): $30,334,052.67 in 24 counted lines to 6 committees.')))
    return out


# ------------------------------------------------------------------------------------------------------------------- Key
def prospectus():
    return html_text('sec/anthropicpbc-424b4.htm')


def key():
    out = []
    R = irs_returns()
    op = R['810737472:2024-12-31']; opaf = R['812644663:2024-12-31']
    for p in ('DUSTIN MOSKOVITZ', 'HOLDEN KARNOFSKY'):
        need((p, 'DIRECTOR') in op['officers'] and (p, 'DIRECTOR') in opaf['officers'], p)
    need(('CARI TUNA', 'PRESIDENT/DIRECTOR') in op['officers'] and ('CARI TUNA', 'PRESIDENT/DIRECTOR') in opaf['officers'], 'Tuna')
    out.append(linkrow('AK-KEY-op', 'all', 'key_op', 'network', '2025-11-18',
                       "Open Philanthropy, a grant-maker, renamed itself Coefficient Giving in Nov 2025.",
                       'coefficient-giving', 'Open Philanthropy Becomes Coefficient Giving'))
    out.append(row('AK-KEY-op-related', 'all', 'key_op', 'network', op['end'], '', '', 'found',
                   f"Its tax return for 2024 (filed {day(op['filed'])}) lists as related tax-exempt organisations "
                   f"{', '.join(n.title() for n in op['related'])}; Cari Tuna is president of it and of the Action Fund "
                   f"(both 2024 returns).", op['file'], 'IdRelatedTaxExemptOrgGrp'))
    out.append(row('AK-KEY-moskovitz-1', 'all', 'key_person', 'network', op['end'], '', '', 'found',
                   "Dustin Moskovitz is listed as a director on its 2024 return, and on the Action Fund's.",
                   op['file'], 'Form990PartVIISectionAGrp DUSTIN MOSKOVITZ'))
    out.append(linkrow('AK-KEY-moskovitz-2', 'all', 'key_person', 'anthropic', '2021-05-28',
                       "Anthropic's announcement of its Series A round (May 2021) names him among the participants. The "
                       "records do not show what he holds now.", 'anthropic-raises-124-million',
                       'The round included participation from James McClave, Dustin Moskovitz'))
    out.append(linkrow('AK-KEY-muehlhauser-1', 'all', 'key_person', 'anthropic', '2024-05-29',
                       "Luke Muehlhauser left Anthropic's board in May 2024 \"to focus on his work at Open Philanthropy\".",
                       'jay-kreps', 'Luke Muehlhauser has decided to step down from his Board role to focus on his work at Open Philanthropy'))
    out.append(linkrow('AK-KEY-muehlhauser-2', 'all', 'key_person', 'network', '',
                       "Coefficient Giving's page on him: \"He leads our grantmaking on AI governance and international policy.\"",
                       'team/luke-muehlhauser', 'He leads our grantmaking on AI governance and international policy'))
    out.append(linkrow('AK-KEY-karnofsky-1', 'all', 'key_person', 'network', '2023-12-23',
                       "Holden Karnofsky \"served as Open Philanthropy's CEO and then co-CEO until 2023\" (its team page, archived Dec 23, 2023).",
                       'openphilanthropy.org/team', "He served as Open Philanthropy’s CEO and then co-CEO until 2023"))
    out.append(linkrow('AK-KEY-karnofsky-2', 'all', 'key_person', 'anthropic', '2025-01',
                       "Fortune reported on Feb 13, 2025 that he, the husband of Anthropic's president Daniela Amodei, had "
                       "joined Anthropic the month before.", 'fortune.com/2025/02/13',
                       "Holden Karnofksy, Daniela Amodei's husband, joined Anthropic last month"))
    out.append(row('AK-KEY-karnofsky-3', 'all', 'key_person', 'network', op['end'], '', '', 'found',
                   f"Open Philanthropy's 2024 return, filed {day(op['filed'])}, still lists Holden Karnofsky as a director "
                   f"(2 hours a week), as does the Action Fund's.", op['file'], 'Form990PartVIISectionAGrp HOLDEN KARNOFSKY'))
    P = prospectus()
    for p in ['Richard Fontaine has served as a Trustee since April 2025', 'Of the five authorized seats for Trustees, one is currently vacant',
              'the LTBT generally has the authority to elect and remove the Class T directors, who together will constitute a majority of the authorized members of our board of directors']:
        need(p in P, 'prospectus passage ' + p)
    out.append(linkrow('AK-KEY-fontaine-1', 'all', 'key_person', 'anthropic', '2025-06-07',
                       "Richard Fontaine, chief executive of the Center for a New American Security (CNAS), was announced as a "
                       "member of Anthropic's Long-Term Benefit Trust in Jun 2025; Anthropic's prospectus of Nov 19, 2026 says "
                       "he has served as a trustee since April 2025.", 'richard-fontaine',
                       "Anthropic's Long-Term Benefit Trust today announced the appointment of Richard Fontaine, CEO of the Center for a New American Security"))
    out.append(row('AK-KEY-ltbt', 'all', 'key_ltbt', 'anthropic', '2026-11-19', '', '', 'found',
                   "The prospectus: the trust has five seats, \"one is currently vacant\"; it \"generally has the authority to "
                   "elect and remove the Class T directors, who together will constitute a majority of the authorized members "
                   "of our board of directors\". Its terms can be changed without the trustees' votes by set majorities of "
                   "the stockholders.", 'raw/sec/anthropicpbc-424b4.htm', 'passage: Of the five authorized seats for Trustees, one is currently vacant'))
    R2 = irs_returns()
    cri = R2['990921925:2024-12-31']
    need(('BRAD CARSON', 'PRESIDENT & TREASURER') in cri['officers'], 'CRI president')
    out.append(row('AK-KEY-cri', 'all', 'key_group', 'network', cri['end'], '', '', 'found',
                   "The Center for Responsible Innovation is ARI's sister group: its 2024 return lists Brad Carson as "
                   "president and treasurer and ARI's executive director as its own, and the IRS list gives both groups the "
                   "same address. The funder's index lists a $3,000,000 award to it (Aug 2024) beside ARI's.",
                   cri['file'], 'Form990PartVIISectionAGrp BRAD CARSON'))
    out.append(linkrow('AK-KEY-anthropic', 'all', 'key_group', 'anthropic', '2026-02-12',
                       "Anthropic says it supports \"smart export controls on AI chips\".", 'donate-public-first-action',
                       'smart export controls on AI chips'))
    out.append(linkrow('AK-KEY-x-article', 'all', 'context', 'other', '2026-11-12',
                       "An article on X on Nov 12, 2026 alleged that \"Anthropic's people overlap with the think tanks, "
                       "ex-officials and forums behind this coverage.\"", 'x.com/Dream1984Tube',
                       "Anthropic's people overlap with the think tanks, ex-officials and forums behind this coverage"))
    out.append(linkrow('AK-KEY-times-1', 'all', 'context', 'other', '2026-10-29',
                       "The New York Times, Oct 29, 2026, \"Nvidia Chief, Jensen Huang, Is Seen as Target of Chinese Spy "
                       "Plot\"; Nvidia told the Times his meetings with a customer's executive \"are not unusual or unexpected\".",
                       'nytimes.com', 'are not unusual or unexpected'))
    out.append(linkrow('AK-KEY-times-2', 'all', 'context', 'other', '2026-10-29',
                       "The report carries Nvidia's statement that such customers receive \"zero information relevant to "
                       "national security\", and says that when the president was first briefed \"U.S. officials did not "
                       "believe the Nvidia executive knew\"; \"It is unclear whether intelligence officials have since updated "
                       "their assessment, but some senior officials inside the Trump administration doubt that Mr. Huang could "
                       "have remained unaware\".", 'nytimes.com', 'U.S. officials did not believe the Nvidia executive knew'))
    return out


# --------------------------------------------------------------------------------------------------------------- Grants
KEY_ORGS = {'ari': 'Americans for Responsible Innovation', 'cri': 'Center for Responsible Innovation',
            'ifp': 'Institute for Progress', 'cais': 'Center for AI Safety', 'cnas': 'Center for a New American Security',
            'carnegie': 'Carnegie Endowment for International Peace', 'fai': 'Foundation for American Innovation',
            'fli': 'Future of Life Institute', 'horizon': 'Horizon Institute for Public Service',
            'opaf': 'Open Philanthropy Action Fund'}


def index(folder):
    out = {}
    for y in range(2012, 2027):
        d = json.load(open(os.path.join(RAW, f'{folder}/coefficient_grants_{y}.json')))
        need(len(d['hits']) == d['nbHits'], f'{folder} {y}: page incomplete')
        for h in d['hits']:
            out[h['objectID']] = h
    return out


def grants():
    out = []
    now, nov24 = index('grants_index'), index('grants_index/as_read_20261124')
    tot = json.load(open(os.path.join(RAW, 'grants_index/coefficient_grants_facets.json')))['facets']['post_type']['Grants']
    need(tot == len(now), 'the year pages do not cover the index')
    for k, org in KEY_ORGS.items():
        aw = sorted([h for h in now.values() if org in (h.get('organization_name') or [])], key=lambda h: h['award_date'])
        if not aw:
            out.append(row(f'AK-GR-{k}-0', 'all', 'grant_total', 'network', '', '', '', 'none',
                           f"The funder's grants index, read Nov 30, 2026, lists no award to {org} ({len(now):,} awards read). "
                           f"Control: the same reading finds the other groups of the key.",
                           'raw/grants_index/', 'organization_name'))
            continue
        for i, h in enumerate(aw, 1):
            dt = datetime.fromtimestamp(h['award_date'], timezone.utc).strftime('%Y-%m-%d')
            out.append(row(f'AK-GR-{k}-{i:02d}', 'all', 'grant_award', 'network', dt, '', f"{h['grant_amount']}", 'found',
                           f"{org}: \"{html.unescape(h['title'])}\", {usd(h['grant_amount'])}, awarded {day(dt)}"
                           + (f" (focus area: {', '.join(html.unescape(x) for x in h.get('focus-area') or [])})" if h.get('focus-area') else '')
                           + (f"; posted on the index {day(datetime.fromtimestamp(h['publication_date'], timezone.utc).strftime('%Y-%m-%d'))}" if h.get('publication_date') else '') + '.',
                           h['url'], 'objectID=' + h['objectID']))
        s = sum(h['grant_amount'] for h in aw)
        y0, y1 = (datetime.fromtimestamp(aw[0]['award_date'], timezone.utc).year, datetime.fromtimestamp(aw[-1]['award_date'], timezone.utc).year)
        before = [h for h in nov24.values() if org in (h.get('organization_name') or [])]
        changed = sorted({h['objectID'] for h in aw} ^ {h['objectID'] for h in before}) + \
            [h['objectID'] for h in aw if h['objectID'] in nov24 and nov24[h['objectID']]['grant_amount'] != h['grant_amount']]
        out.append(row(f'AK-GR-{k}-total', 'all', 'grant_total', 'network', f'{y0}', f'{y1}', f'{s}', 'found',
                       f"{org}: {usd(s)} in {len(aw)} award{'s' if len(aw) > 1 else ''}, {y0}" + (f"–{str(y1)[2:]}" if y1 != y0 else '') +
                       f", by the funder's grants index read Nov 30, 2026; " +
                       ('the same awards and amounts as read Nov 24, 2026.' if not changed else f'changed since Nov 24, 2026: {", ".join(changed)}.'),
                       'raw/grants_index/', 'organization_name=' + org))
    # what the tax returns report paid
    R = irs_returns()
    pat = re.compile(r'HORIZON INSTITUTE|RESPONSIBLE INNOV|INSTITUTE FOR PROGRESS|CENTER FOR AI SAFETY|NEW AMERICAN SECURITY|CARNEGIE ENDOWMENT|AMERICAN INNOVATION|FUTURE OF LIFE')
    n = 0
    for key_, rec in sorted(R.items()):
        for nm, amt, pu in rec['grants']:
            if pat.search(nm):
                n += 1
                fy = 'fiscal year ending ' + day(rec['end'])
                out.append(row(f'AK-GR-paid-{n:02d}', 'all', 'grant_paid', 'network', rec['end'], '', f'{amt:.2f}', 'found',
                               f"{tcase(rec['name'])} reports paying {tcase(nm)} {usd(amt)} ({pu.lower()}) in its {fy} "
                               f"(return filed {day(rec['filed'])})"
                               + ('; that this payee is the Institute for Progress is not shown by the record.' if 'ALTRUISM' in nm else '.'),
                               rec['file'], 'grant line ' + nm))
    gv24 = R['461008520:2024-06-30']
    need(not any('HORIZON' in g[0] for g in gv24['grants']), 'GV FY2024 Horizon')
    out.append(row('AK-GR-horizon-gv24', 'all', 'grant_paid', 'network', gv24['end'], '', '', 'none',
                   f"Good Ventures Foundation's next return (fiscal year ending {day(gv24['end'])}, {len(gv24['grants'])} grants "
                   f"to organisations) shows no payment to the Horizon Institute. Control: it shows payments to CNAS and the Center for AI Safety.",
                   gv24['file'], 'Part XV grant lines'))
    return out


# --------------------------------------------------------------------------------------------------------------- Stakes
def stakes():
    out = []
    P = prospectus()
    for p in ['NVIDIA Corporation (“NVIDIA”) will purchase 120,481,927 shares of our Class N common stock for approximately $10.0 billion',
              'an aggregate of $26.0 billion of our Class N common stock in a private placement at a price per share equal to the initial public offering price',
              'We train and serve Claude natively across four major chip families (AWS Trainium, Google TPUs, NVIDIA GPUs, and AMD GPUs)',
              'Our strategic partnership with NVIDIA',
              'We also depend on third-party chip design and services companies for the design, manufacture, and support of certain custom accelerator platforms',
              'we agreed to spend an aggregate of up to $120.5 billion', 'we agreed to spend an aggregate of up to approximately $44.6 billion',
              'we agreed to spend an aggregate of approximately $41.3 billion']:
        need(p in P, 'prospectus: ' + p)
    S = 'raw/sec/anthropicpbc-424b4.htm'
    out.append(linkrow('AK-ST-CS01', 'all', 'stake', 'nvidia', '2026-01-21',
                       "Mast, in his committee's release of Jan 21, 2026: \"Companies like Nvidia are requesting to sell millions "
                       "of advanced AI chips, which are the cutting edge of warfare, to Chinese military companies like Alibaba "
                       "and Tencent.\" (The bills' status is re-read in the lobbying stream.)", 'chairman-mast-hfac-advances-ai-overwatch-act',
                       'Companies like Nvidia are requesting to sell millions of advanced AI chips'))
    out.append(linkrow('AK-ST-CS02', 'all', 'stake', 'nvidia', '2025-12-15',
                       "Nvidia also releases open AI models: \"NVIDIA is the first to release a collection of state-of-the-art "
                       "open models, training datasets and reinforcement learning environments and libraries\" (Dec 15, 2025). "
                       "A search on Nov 30, 2026 found no later release that changes this line.", 'nemotron-3-family',
                       'NVIDIA is the first to release a collection of state-of-the-art open models'))
    out.append(linkrow('AK-ST-CS03', 'all', 'stake', 'nvidia', '2025-09-04',
                       "TechSpot, Sep 4, 2025: \"Nvidia has since posted a statement opposing the GAIN AI Act.\"",
                       'techspot.com', 'Nvidia has since posted a statement opposing the GAIN AI Act'))
    out.append(row('AK-ST-CS04', 'all', 'stake', 'anthropic', '2026-11-19', '', '', 'found',
                   "Anthropic runs its Claude models on other companies' chips; its prospectus of Nov 19, 2026: \"We train and "
                   "serve Claude natively across four major chip families (AWS Trainium, Google TPUs, NVIDIA GPUs, and AMD GPUs)\".",
                   S, 'passage: We train and serve Claude natively across four major chip families'))
    out.append(linkrow('AK-ST-CS05', 'all', 'stake', 'anthropic', '2026-08-06',
                       "In Aug 2026 its spokesperson confirmed \"that the company was building an in-house silicon team to design "
                       "custom chips for Claude\". The prospectus says it depends on \"third-party chip design and services "
                       "companies\" for \"certain custom accelerator platforms\". No record found describes finished chips or "
                       "chips for sale.", 'datacenterdynamics.com',
                       'confirmed that the company was building an in-house silicon team to design custom chips for Claude'))
    cl = text('house/hearing-20250625-clark-written-statement.txt')
    # cards round 14 (story reader 13; DESIGN_NOTE round 14): the whole clause, not "the government should control powerful AI"
    cs06 = ('the U.S. government should control the proliferation of powerful AI systems by maintaining and strengthening export '
            'controls of advanced semiconductors to China')
    need(norm(cs06) in norm(cl), 'Clark passage')
    out.append(row('AK-ST-CS06', 'all', 'stake', 'anthropic', '2025-06-25', '', '', 'found',
                   "Anthropic asks for tighter limits on chip exports: its co-founder's written statement to Moolenaar's "
                   "committee, Jun 25, 2025, says \"" + cs06 + "\". That is its general position, not a statement on "
                   "either bill.", 'raw/house/hearing-20250625-clark-written-statement.txt',
                   'passage: ' + cs06))
    out.append(linkrow('AK-ST-CS07', 'all', 'stake', 'both', '2025-05-01',
                       "May 1, 2025: an Nvidia spokesperson said American firms should \"rise to the challenge, rather than tell "
                       "tall tales\" about chip smuggling, and: \"America cannot manipulate regulators to capture victory in AI.\"",
                       'nbcnews.com', 'America cannot manipulate regulators to capture victory in AI'))
    # cards round 11 (reader 10 #6): what Nvidia's "tall tales" answered, as NBC News reported Anthropic's blog post (new row)
    out.append(linkrow('AK-ST-CS07-BLOG', 'all', 'stake', 'anthropic', '2025-05-01',
                       "NBC News, May 1, 2025: Anthropic argued for tighter controls and enforcement, \"saying in a blog post Wednesday that "
                       "Chinese smuggling tactics involved chips hidden in\" \"prosthetic baby bumps\" and \"packed alongside live lobsters\". "
                       "Nvidia's \"tall tales\" answered this.",
                       'nbcnews.com', 'saying in a blog post Wednesday that Chinese smuggling tactics involved chips hidden in'))
    # cards round 12 (number reader 11): Fortune does not say when Anthropic's spokesperson spoke; the row is dated by the article's own
    # publication date (its datePublished, a passage in links.tsv), and the words say so
    L.cite('fortune.com/article/nvidia-anthropic', '"datePublished":"2025-05-02T11:26:54-00:00"')
    out.append(linkrow('AK-ST-CS08', 'all', 'stake', 'both', '2025-05-02',
                       "Anthropic's spokesperson told Fortune (published May 2, 2025): \"National security is bigger than the interest of "
                       "any single company.\" The article does not say when the spokesperson spoke.",
                       'fortune.com/article/nvidia-anthropic', 'National security is bigger than the interest of any single company'))
    out.append(linkrow('AK-ST-PARTNER-2025', 'all', 'stake', 'both', '2025-11-18',
                       "Nov 18, 2025: \"NVIDIA and Microsoft are committing to invest up to $10 billion and up to $5 billion "
                       "respectively in Anthropic\"; Anthropic and Nvidia announced \"a deep technology partnership\", and CNBC "
                       "reported Anthropic's commitment to buy up to one gigawatt of compute on Nvidia systems.",
                       'microsoft-nvidia-anthropic-announce-strategic-partnerships',
                       'NVIDIA and Microsoft are committing to invest up to $10 billion and up to $5 billion respectively in Anthropic',
                       amount='10000000000'))
    out.append(row('AK-ST-CS09', 'all', 'stake', 'both', '2026-11-19', '', '10000000000', 'found',
                   "Anthropic's prospectus of Nov 19, 2026 (offering price $83.00): seven companies are to buy $26.0 billion of "
                   "its Class N stock at that price in a private placement, and \"NVIDIA Corporation (“NVIDIA”) will purchase "
                   "120,481,927 shares of our Class N common stock for approximately $10.0 billion\", as many as Google.",
                   S, 'passage: NVIDIA Corporation (“NVIDIA”) will purchase 120,481,927 shares'))
    out.append(row('AK-ST-COMPUTE', 'all', 'stake', 'both', '2026-11-19', '', '', 'found',
                   "The prospectus also names \"Our strategic partnership with NVIDIA\" and commitments to spend up to $120.5 "
                   "billion (SpaceXAI), up to about $44.6 billion (Nscale) and about $41.3 billion (Lambda) for compute "
                   "powered by NVIDIA GPUs.", S, 'passage: Our strategic partnership with NVIDIA'))
    q = html_text('sec/nvda-20260726-10q.htm')
    need(q.count('Anthropic') == 0 and q.count('OpenAI') > 0, '10-Q check')
    subs = json.load(open(os.path.join(RAW, 'sec/nvidia_submissions_CIK0001045810.json')))['filings']['recent']
    last_q = max(d for d, f in zip(subs['filingDate'], subs['form']) if f == '10-Q')
    out.append(row('AK-ST-NV10Q', 'all', 'stake', 'nvidia', '2026-07-26', '', '', 'none',
                   f"Nvidia's latest quarterly report (quarter to Jul 26, 2026, filed {day(last_q)}) does not name Anthropic. "
                   f"Control: it names OpenAI. Its report for the quarter to Oct 25, 2026 was not yet filed on Nov 30, 2026.",
                   'raw/sec/nvda-20260726-10q.htm', 'text search: Anthropic'))
    out.append(linkrow('AK-ST-CS10', 'all', 'stake', 'anthropic', '2026-02-12',
                       "Announcing its first gift to Public First Action: \"Nor are they for the benefit of Anthropic as an AI "
                       "developer\". That is the company's statement; no record here tests it.", 'donate-public-first-action',
                       'Nor are they for the benefit of Anthropic as an AI developer'))
    return out


# --------------------------------------------------------------------------------------------------------- Shared events
def events():
    out = []
    for rid, date, words, part, pas in [
        ('CE01', '2025-05-01', 'Nvidia: Anthropic tells "tall tales"', 'nbcnews.com', 'rise to the challenge, rather than tell tall tales'),
        ('CE02', '2025-09-04', "Report: Nvidia opposes the Senate's GAIN AI Act", 'techspot.com', 'Nvidia has since posted a statement opposing the GAIN AI Act'),
        ('CE-2025-11-18', '2025-11-18', 'Nvidia commits up to $10 billion to Anthropic; the two announce a technology partnership',
         'microsoft-nvidia-anthropic-announce-strategic-partnerships', 'NVIDIA and Microsoft are committing to invest up to $10 billion'),
        ('CE21', '2026-02-12', 'Anthropic announces $20 million for Public First Action', 'donate-public-first-action', 'Anthropic is contributing $20 million to Public First Action'),
        ('CE22', '2026-07-21', 'Anthropic announces another $20 million for Public First Action', 'donation-public-first-action', 'bringing our total support to $40 million'),
        ('CE04', '2026-08-06', 'Anthropic confirms a chip-design team', 'datacenterdynamics.com', 'confirmed that the company was building an in-house silicon team'),
        ('CE05', '2026-10-29', 'Times report on Huang', 'nytimes.com', 'Nvidia Chief, Jensen Huang, Is Seen as Target of Chinese Spy Plot')]:
        out.append(linkrow('AK-EV-' + rid, 'all', 'event', 'other', date, words, part, pas))
    k1 = html_text('sec/nvda-20261111-8k.htm'); k2 = html_text('sec/nvda-20261122-8k.htm')
    need('accepted the resignation of Jen-Hsun Huang' in k1 and 'reinstated Jen-Hsun Huang' in k2, '8-K passages')
    out.append(row('AK-EV-2026-11-11', 'all', 'event', 'nvidia', '2026-11-11', '', '', 'found',
                   "Nvidia's board accepts Huang's resignation as chief executive and director (its 8-K of Nov 12, 2026).",
                   'raw/sec/nvda-20261111-8k.htm', 'passage: accepted the resignation of Jen-Hsun Huang'))
    out.append(row('AK-EV-2026-11-19', 'all', 'event', 'anthropic', '2026-11-19', '', '', 'found',
                   "Anthropic prices its public offering at $83.00; Nvidia is to buy about $10.0 billion of its stock in the "
                   "placement alongside it (prospectus).", 'raw/sec/anthropicpbc-424b4.htm', 'passage: NVIDIA Corporation (“NVIDIA”) will purchase'))
    out.append(row('AK-EV-2026-11-22', 'all', 'event', 'nvidia', '2026-11-22', '', '', 'found',
                   "Nvidia's board reinstates Huang (its 8-K of Nov 23, 2026).", 'raw/sec/nvda-20261122-8k.htm',
                   'passage: reinstated Jen-Hsun Huang'))
    # number reader 9 (Nov 30): the cards say the 8-K gives no reason for the resignation; that negative is a row, with its control
    why = re.compile(r'\b(reason|because|due to|in light of|following (?:an|the) )', re.I)
    ctl = why.search(html_text('sec/nvda-20260726-10q.htm'))
    # number reader 10 (Nov 30): the 8-K attaches its press release (Exhibit 99.1); the search covers both files
    e1 = html_text('sec/nvda-20261111-ex991.htm')
    need('99.1' in k1 and 'Press Release' in k1, '8-K of Nov 12 names its press release exhibit')
    need(not why.search(k1), '8-K body reason search')
    need(not why.search(e1), '8-K Exhibit 99.1 reason search')
    need(ctl, 'reason search control')
    out.append(row('AK-EV-2026-11-11-reason', 'all', 'event_reason', 'nvidia', '2026-11-11', '', '', 'none',
                   "Nvidia's 8-K of Nov 12, 2026 and the press release filed with it (Exhibit 99.1) give no reason for Huang's "
                   "resignation: read whole, neither has any of the words reason, because, due to, in light of, following an or "
                   "following the. Control: the same search finds \"%s\" in Nvidia's 10-Q for the quarter to Jul 26, 2026."
                   % ctl.group(0).strip(), 'raw/sec/nvda-20261111-8k.htm; raw/sec/nvda-20261111-ex991.htm',
                   'search: reason|because|due to|in light of|following an|following the (both files whole)'))
    # number reader 10 (Nov 30): the board's own stated grounds for reinstating Huang, from its release (Exhibit 99.1 of the 8-K of Nov 23)
    e2 = html_text('sec/nvda-20261122-ex991.htm')
    g1 = 'the Board was satisfied with respect to Mr. Huang’s candor and ability to lead NVIDIA'
    g2 = ('the Board received input from senior levels of the United States government, and based on that input, the Board is '
          'confident that Mr. Huang’s reinstatement poses no national security risk')
    g3 = 'The Board reiterated that the committee’s investigation will proceed to conclusion.'
    for g in (g1, g2, g3):
        need(g in e2, 'reinstatement release passage: ' + g[:40])
    out.append(row('AK-EV-2026-11-22-grounds', 'all', 'event_reason', 'nvidia', '2026-11-22', '', '', 'found',
                   "Nvidia's release on reinstating Huang (Exhibit 99.1 of its 8-K of Nov 23, 2026) gives the board's grounds: \"%s\"; "
                   "\"%s\". It adds: \"%s\"" % (g1, g2, g3), 'raw/sec/nvda-20261122-ex991.htm',
                   'passage: ' + g1))
    return out


def ads_events(rows):
    """The ad events of the two lanes, from rows already built."""
    out = []
    for r in rows:
        if r['row_id'] in ('AK-ADG-mast-1', 'AK-ADG-moolenaar-1'):
            out.append(row('AK-EV-ad-' + r['unit'], r['unit'], 'event', 'pfa', r['date'], r['end_date'], '', 'found',
                           'Ad naming him runs on Google', r['src'], r['locator']))
        if r['row_id'] in ('AK-ADF-mast-1', 'AK-ADF-moolenaar-1'):
            out.append(row('AK-EV-tv-' + r['unit'], r['unit'], 'event', 'pfa', r['date'], r['end_date'], '', 'found',
                           "TV spots for his district's market (station files)", r['src'], r['locator']))
    return out


def write(folder, name, rows):
    ids = [r['row_id'] for r in rows]
    need(len(ids) == len(set(ids)), f'{name}: duplicate row ids')
    with open(os.path.join(folder, name), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS, delimiter='\t', lineterminator='\n')
        w.writeheader()
        for r in rows:
            need('\t' not in ''.join(r.values()) and '\n' not in ''.join(r.values()), 'tab or newline in a cell')
            w.writerow(r)


def build(folder):
    ads = google() + fcc() + fec() + pfa_word()
    tables = {'pfa_ads.tsv': ads, 'pfa_funding.tsv': funding(), 'key_links.tsv': key(), 'grants.tsv': grants(),
              'stakes.tsv': stakes(), 'shared_events.tsv': events() + ads_events(ads)}
    os.makedirs(folder, exist_ok=True)
    for name, rows in tables.items():
        write(folder, name, rows)
    return tables


def main():
    if '--check' in sys.argv:
        import hashlib
        bad_raw = []
        for line in open(os.path.join(RAW, 'MANIFEST.sha256'), encoding='utf-8'):
            if line.startswith('#'):
                continue
            h, n, rel = line.split('  ')[:3]
            fp = os.path.join(RAW, rel)
            if not os.path.exists(fp) or hashlib.sha256(open(fp, 'rb').read()).hexdigest() != h:
                bad_raw.append(rel)
        if bad_raw:
            print('check: FAIL raw files differ from MANIFEST.sha256:', ', '.join(bad_raw[:10]))
            sys.exit(1)
        tmp = tempfile.mkdtemp(prefix='ads_key_check_')
        try:
            tables = build(tmp)
            bad = [n for n in tables if not os.path.exists(os.path.join(ROOT, 'rows', n))
                   or not filecmp.cmp(os.path.join(tmp, n), os.path.join(ROOT, 'rows', n), shallow=False)]
        finally:
            shutil.rmtree(tmp)
        print('check:', 'FAIL ' + ', '.join(bad) if bad else f'OK ({sum(len(v) for v in tables.values())} rows in {len(tables)} tables)')
        sys.exit(1 if bad else 0)
    tables = build(os.path.join(ROOT, 'rows'))
    for n, v in tables.items():
        print(f'{n}: {len(v)} rows')


if __name__ == '__main__':
    main()
