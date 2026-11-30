"""Check the three-chairmen figure (v4) against its tables, and the tables against the primary records saved in data/.
Standard library only. Run: python3 scripts/verify_nv13.py          (exit 0 if every check passes, 1 otherwise)

Three routes meet here. (1) The figure (figures/nv13-three-chairmen.html) must print what the tables in research/ hold.
(2) The tables must equal what scripts/derive_research.py makes from data/*/rows/ (it is run with --check). (3) Where a
number can be recounted from the saved primary records without the stream builders' code, it is recounted here a second
way: each employee's gift against its line in the committee's own FEC filing, AnthroPAC's, ARI's and the trade groups'
gifts against their filings, the lobbyists' gifts against their LD-203 items, the reports naming the chairmen's bills
against the Senate's lobbying-disclosure answers, every grant against the funder's index, the ads against Google's report
and the Census Bureau's table, the page counts against the page list. It fetches nothing. Passages whose source is a
copy in data/ are looked up in that copy; the others are a link and a passage in research/evidence.tsv."""
import csv, html as H, json, math, re, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; R = ROOT / 'research'; D = ROOT / 'data'
csv.field_size_limit(10**9)
THREE = ['mast', 'moolenaar', 'crawford']
CAND = {'mast': 'H6FL18097', 'moolenaar': 'H4MI04126', 'crawford': 'H0AR01083'}
FAIL = []


def table(name, delimiter=','):
    kw = dict(delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\') if delimiter == '\t' else {}
    return list(csv.DictReader(open(R / name, newline='', encoding='utf-8'), **kw))


def rows(stream, name):
    return list(csv.DictReader(open(D / stream / 'rows' / f'{name}.tsv', newline='', encoding='utf-8'), delimiter='\t',
                               quoting=csv.QUOTE_NONE if stream == 'committees' else csv.QUOTE_MINIMAL))


def check(ok, what, detail=''):
    print(('PASS  ' if ok else 'FAIL  ') + what + (f'   [{detail}]' if detail and not ok else ''))
    if not ok:
        FAIL.append(what)


def norm(s):
    s = H.unescape(s)
    for a, b in (('’', "'"), ('‘', "'"), ('“', '"'), ('”', '"'), ('–', '-'), ('—', '-'), ('\xa0', ' '), ('​', ''), ('ﬁ', 'fi'), ('ﬂ', 'fl'), ('ʼ', "'")):
        s = s.replace(a, b)
    return re.sub(r'\s+', ' ', s).strip().lower()


def money(v):
    v = float(v)
    return (f'${v / 1e6:,.1f}M' if v < 100e6 else f'${v / 1e6:,.0f}M') if v >= 1e6 else f'${v:,.0f}'


def usd(v):
    v = float(v)
    return f'${v:,.2f}' if round(v * 100) % 100 else f'${v:,.0f}'


def near(word, target, k):
    """Edit distance of word and target is at most k."""
    if abs(len(word) - len(target)) > k: return False
    prev = list(range(len(target) + 1))
    for i, a in enumerate(word, 1):
        cur = [i] + [0] * len(target)
        for j, b in enumerate(target, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a != b))
        prev = cur
    return prev[-1] <= k


def names_company(field, company='ANTHROPIC', k=2):
    return any(near(w, company, k) for w in re.findall(r'[A-Z]+', field.upper()))


def fec_line(cid, file, line):
    with open(D / 'money' / 'raw' / 'fec' / 'efile' / cid / f'{file}.fec', encoding='utf-8', errors='replace') as f:
        for i, l in enumerate(f, 1):
            if i == line:
                return [x.strip().strip('"') for x in l.rstrip('\n').split('\x1c')]
    return None


def main():
    # ------------------------------------------------------------------ route 2: the tables are what the rows give
    r = subprocess.run([sys.executable, '-I', str(ROOT / 'scripts' / 'derive_research.py'), '--check'], capture_output=True, text=True)
    check(r.returncode == 0, 'research/ equals what scripts/derive_research.py makes from data/*/rows/', (r.stdout + r.stderr)[-300:])
    N = {x['key']: x['value'] for x in table('nv13_numbers.csv')}
    ties = table('nv13_ties.csv'); key = {x['id']: x for x in table('nv13_key.csv')}; glance = table('nv13_glance.csv'); who = {x['key']: x for x in table('nv13_members.csv')}
    gifts = table('employee_gifts.csv'); lg = table('lobbyist_gifts.csv'); ev = table('evidence.tsv', '\t')
    html = (ROOT / 'figures' / 'nv13-three-chairmen.html').read_text(encoding='utf-8'); flat = H.unescape(re.sub(r'<[^>]+>', ' ', html)); flat = re.sub(r'\s+', ' ', flat)
    NV = 'The same records for Nvidia' in flat
    tie = lambda m, sec, typ: [t for t in ties if t['member'] == m and t['section'] == sec and t['type'].startswith(typ)]

    # ------------------------------------------------------------------ employees' gifts: every line against the committee's own filing
    bad = []
    for g in gifts:
        m_ = re.match(r'FEC file (\d+) line (\d+)', g['file_line']); l = fec_line(g['committee_id'], m_.group(1), int(m_.group(2))) if m_ else None
        ok = bool(l) and l[0].startswith('SA11') and l[1] == g['committee_id'] and g['date'].replace('-', '') in l and f'{float(g["usd"]):.2f}' in [f'{float(x):.2f}' for x in l if re.fullmatch(r'-?\d+\.\d\d', x)] \
            and any(names_company(x) for x in (g['employer_as_filed'], g['occupation_as_filed'])) and (g['employer_as_filed'] in l and g['occupation_as_filed'] in l)
        if not ok: bad.append(g['row_id'])
    check(not bad and len(gifts) == sum(int(N[f'emp_lines:anthropic:{m}']) for m in THREE), f'each of the {len(gifts)} employees\' gift lines is on its committee\'s FEC filing, with that date, amount, employer and occupation, '
          'and the employer or occupation names Anthropic (a misspelling within two letters counts)', str(bad[:5]))
    tot3 = 0.0; win = 0.0; people3 = set()
    for m in THREE:
        gs = [g for g in gifts if g['member'] == m and g['side'] == 'anthropic']; u = sum(float(g['usd']) for g in gs); p = {g['person_id'] for g in gs}
        tot3 += u; people3 |= p; win += sum(float(g['usd']) for g in gs if '2026-04-29' <= g['date'] <= '2026-05-20')
        t = tie(m, 'anthropic', 'employee_gifts')[0]
        check(N[f'emp:anthropic:{m}'] == f'{u:.0f}' and N[f'emp_people:anthropic:{m}'] == str(len(p)) and t['first'] == min(g['date'] for g in gs) and t['last'] == max(g['date'] for g in gs)
              and t['words'].startswith(f'{usd(u)} from ') and abs(float(t['usd']) - u) < 0.005,
              f'{m}: Anthropic employees gave {usd(u)} ({len(p)} people, {len(gs)} lines, {t["first"]} to {t["last"]}), as the panel says')
        check(not [g for g in gifts if g['member'] == m and g['side'] == 'nvidia'] and N[f'emp:nvidia:{m}'] == '0', f'{m}: no line from anyone who gave Nvidia as employer or occupation')
        # receipts: the per-report sums equal the total and the FEC summary file (two routes in the row); the share is the part in the campaign's own receipts
        cr = next(x for x in rows('money', 'campaign_receipts') if x['unit'] == m and x['status'] == 'found')
        per = sum(float(x.split()[-1]) for x in cr['reports'].split('; '))
        camp = sum(float(g['usd']) for g in gs if g['committee_kind'] == 'campaign committee')
        et = next(x for x in rows('money', 'employee_totals') if x['unit'] == m)
        share = float(et['in_campaign_receipts_usd']) / float(cr['usd']) * 100
        check(abs(per - float(cr['usd'])) < 0.005 and abs(float(cr['route2_weball26_usd']) - float(cr['usd'])) < 0.005 and N[f'receipts:{m}'] == f'{float(cr["usd"]):.2f}'
              and float(et['in_campaign_receipts_usd']) >= camp and N[f'share:{m}'] == f'{share:.2f}' and f'is {share:.2f}% of the {usd(cr["usd"])}' in t['words'],
              f'{m}: campaign receipts {usd(cr["usd"])} (sum of its {len(cr["reports"].split("; "))} reports = FEC summary file); the part in its own receipts is {share:.2f}% of them')
        rk = int(N[f'rank:{m}'])
        check(rk == int(et['members_with_more']) + 1 == int(et['rank_house_read_lines_only']) and et['house_members'] == N['house_members'] == '433',
              f'{m}: rank {rk} of 433 House members (1 + the {et["members_with_more"]} members with more; the same on lines read on file only)')
    check(N['emp:anthropic:three'] == f'{tot3:.0f}' and N['emp:anthropic:three:window'] == f'{win:.0f}' and N['emp_people:anthropic:three'] == str(len(people3))
          and f'{money(win)} of the {money(tot3)} that Anthropic employees gave the three chairmen' in flat,
          f'the three together: {money(tot3)} from {len(people3)} people, of which {money(win)} is dated Apr 29 to May 20, 2026')
    # base rate across Congress: the row's counts against its own fields, and the tile
    b1 = next(x for x in rows('money', 'base_rates') if x['row_id'] == 'BAS001')
    lines = dict(kv.split('=') for kv in b1['lines_by_standing'].split(';'))
    check(int(b1['house_with_gift']) + int(b1['senate_with_gift']) == int(b1['members']) and sum(map(int, lines.values())) == int(b1['lines'])
          and sum(int(x) for x in re.findall(r'(\d+) (?:Democrats|Republicans|independents?)', b1['parties'])) == int(b1['members'])
          and f'{b1["members"]} of {b1["serving"]}' in flat and b1['parties'] in flat and f'{int(b1["lines"]):,} lines' in flat,
          f'across Congress: {b1["members"]} of {b1["serving"]} serving members ({b1["parties"]}; {b1["lines"]} lines), as the tile says')
    ordn = lambda v: v + ('th' if v[-2:] in ('11', '12', '13') else {'1': 'st', '2': 'nd', '3': 'rd'}.get(v[-1], 'th'))
    check(all(f'{k.capitalize()} ranks {ordn(N[f"rank:{k}"])}' in flat or f'{k.capitalize()} {ordn(N[f"rank:{k}"])}' in flat for k in THREE), 'the tile gives the three ranks', str([N[f'rank:{k}'] for k in THREE]))

    # ------------------------------------------------------------------ lobbyists' gifts: each line against its LD-203 item
    items = [json.loads(l) for l in open(D / 'money' / 'raw' / 'lda' / 'ld203_items_three.jsonl', encoding='utf-8')]
    byu = defaultdict(list)
    for it in items:
        for c in it.get('contribution_items_matching', []): byu[it['filing_uuid']].append(c)
    bad = [x['item'] for x in lg if not any(c['date'] == x['date'] and abs(float(c['amount']) - float(x['amount_usd'])) < 0.005 and c['payee_name'] == x['payee'] for c in byu[x['filing_uuid']])]
    check(not bad and all(x['registered_from'] <= x['date'] and (not x['registration_ended'] or x['date'] <= x['registration_ended']) for x in lg),
          f'each of the {len(lg)} lobbyists\' gifts is an item of its LD-203 report (date, amount, payee) and is dated inside the firm\'s registration for the client', str(bad[:5]))
    for side in ('anthropic', 'network', 'nvidia'):
        for m in THREE:
            rs = [x for x in lg if x['side'] == side and x['member'] == m]; u = sum(float(x['amount_usd']) for x in rs)
            t = tie(m, 'nvidia' if side == 'nvidia' else side, 'lobbyists'); tu = float(t[0]['usd']) if t and t[0]['usd'] else 0.0
            check(N[f'lob:{side}:{m}:total'] == f'{u:.0f}' and N[f'lob:{side}:{m}:items'] == str(len(rs)) and abs(tu - u) < 0.005, f'{m}, firms registered for {side}: {money(u)} in {len(rs)} gifts, as the panel says')
        check(N[f'lob:{side}:three'] == f'{sum(float(x["amount_usd"]) for x in lg if x["side"] == side):.0f}', f'firms registered for {side}: {N[f"lob:{side}:three"]} to the three together')
    com = [x for x in lg if x['filer_type'] == 'lobbyist' and x['own_money'] == 'no']
    check(all('under another contributor\'s name' in tie(x['member'], x['side'], 'lobbyists')[0]['words'] for x in com) and (not [x for x in com if NV or x['side'] != 'nvidia'] or 'under another contributor\'s name, and the panel says so' in flat),
          f'{len(com)} line(s) a lobbyist\'s report lists under another contributor\'s name: the panel and the notes say so')
    title = re.sub(r'<[^>]+>', '', re.search(r'<h1>(.*?)</h1>', html, re.S).group(1))
    check(f'gave their committees {money(tot3)}' in title and (NV or 'Nvidia' not in title), 'the title\'s amount is the employees\' total' + ('' if NV else ', and it names no sum for Nvidia'), title)

    # ------------------------------------------------------------------ PAC money against the PACs' own filings
    for m in THREE:
        a = [x for x in rows('money', 'anthropac') if x['unit'] == m and x['kind'] == 'anthropac_gift' and x['status'] == 'found']
        ok = True
        for x in a:
            f, ln = re.match(r'FEC file (\d+) line (\d+)', x['locator']).groups(); l = fec_line('C00946111', f, int(ln))
            ok &= bool(l) and l[0] == 'SB23' and x['date'].replace('-', '') in l and f'{float(x["usd"]):.2f}' in l and CAND[m] in l
        t = tie(m, 'anthropic', 'company_pac')[0]
        check(ok and ((not a and not t['usd']) or (a and abs(float(t['usd']) - float(a[0]['usd'])) < 0.005)), f'{m}: AnthroPAC {usd(a[0]["usd"]) if a else "none"}, its Schedule B line names his candidate id')
        x = [x for x in rows('money', 'ari_pac') if x['unit'] == m and x['status'] == 'found'][0]
        cid = re.search(r'efile/(C\d+)/', x['src']).group(1); f, ln = re.match(r'FEC file (\d+) line (\d+)', x['locator']).groups(); l = fec_line(cid, f, int(ln))
        t = tie(m, 'network', 'ari_pac')[0]
        check(bool(l) and l[0] == 'SB23' and x['date'].replace('-', '') in l and f'{float(x["usd"]):.2f}' in l and abs(float(t['usd']) - float(x['usd'])) < 0.005,
              f'{m}: ARI\'s PAC {usd(x["usd"])} on {x["date"]}, its Schedule B line')
    b3 = next(x for x in rows('money', 'base_rates') if x['row_id'] == 'BAS003'); b4 = next(x for x in rows('money', 'base_rates') if x['row_id'] == 'BAS004')
    check(f'{b3["members"]} of {b1["serving"]}' in flat and money(b3['usd']) in flat and b3['members_to_sep30'] == b3['members'], f'AnthroPAC: {b3["members"]} serving members, {money(b3["usd"])}, as the tile says')
    check(b4['candidates'] in flat and money(b4['usd']) in flat and b4['route2_itpas2_candidates'] == b4['candidates_to_sep30'] and abs(float(b4['route2_itpas2_usd']) - float(b4['usd_to_sep30'])) < 0.005,
          f'ARI\'s PACs: {b4["candidates"]} candidates, {money(b4["usd"])}; to Sep 30 the PACs\' reports and the FEC\'s file agree ({b4["candidates_to_sep30"]}, {money(b4["usd_to_sep30"])})')
    tg = table('trade_pac_gifts.csv'); ok = True
    for x in tg:
        cid = {'sia': 'C00613521', 'iti': 'C00419036'}[x['group']]; f, ln = re.match(r'FEC file (\d+) line (\d+)', x['file_line']).groups(); l = fec_line(cid, f, int(ln))
        ok &= bool(l) and l[0] == 'SB23' and x['date'].replace('-', '') in l and f'{float(x["usd"]):.2f}' in l
    for m in THREE:
        u = sum(float(x['usd']) for x in tg if x['member'] == m); t = tie(m, 'nvidia', 'trade_pacs')[0]
        ok &= N[f'trade:nvidia:{m}'] == f'{u:.0f}' and abs((float(t['usd']) if t['usd'] else 0.0) - u) < 0.005
    check(ok and all(x['lists_nvidia'] == 'yes' and x['lists_anthropic'] == 'no' for x in tg), f'trade groups\' PACs: {len(tg)} gifts to Mast, each on its PAC\'s Schedule B, from groups that list Nvidia and not Anthropic')
    if not NV:
        check(not any(x in flat for x in ('Nvidia\'s firms and trade groups', 'Lobbyists and a PAC at Nvidia\'s firms', 'His posts on Nvidia')), 'no record of Nvidia\'s side is drawn')
        check('Nvidia\'s employees and its PAC gave the three chairmen nothing' in flat and f'lobbyists and PACs at firms registered to lobby for Nvidia gave them {money(float(N["lob:nvidia:three"]))}' in flat
              and f'the PACs of two trade groups that list Nvidia gave Mast {money(float(N["trade:nvidia:three"]))}' in flat
              and f'({N["lobby:nvidia:mast:any"]} Mast\'s, {N["lobby:nvidia:moolenaar:any"]} Moolenaar\'s, {N["lobby:nvidia:crawford:any"]} Crawford\'s)' in flat,
              'the notes say what the figure leaves out, with the tables\' sums')
    ff = (D / 'ads_key' / 'raw' / 'fec' / '1952561.fec').read_text(encoding='utf-8', errors='replace').splitlines()
    check(sum(1 for l in ff if l.startswith('F9')) >= 1 and not any(l.startswith('F92') for l in ff) and 'it reports $0 in donations and names no donor' in flat,
          'Public First Action\'s one FEC filing is a notice of spending on an ad (Form 9) with no donor line (Form 92), as the key says')

    # ------------------------------------------------------------------ lobbying reports: recounted from the Senate's answers
    reps = {}
    for f in sorted((D / 'lobbying' / 'raw' / 'lda').glob('*.json')):
        side = 'anthropic' if f.name.startswith('anthropic') else 'nvidia' if f.name.startswith('nvidia') else 'network'
        js = json.loads(f.read_text(encoding='utf-8'))
        for x in (js['results'] if isinstance(js, dict) else js):
            if x['filing_type'] in ('RR', 'RA'): continue
            k = (side, x['registrant']['id'], x['client']['id'], x['filing_year'], x['filing_period'])
            if k not in reps or x['dt_posted'] > reps[k]['dt_posted']: reps[k] = x
    def named(side, rx, years):
        return {x['filing_uuid'] for (s, *_), x in reps.items() if s == side and x['filing_year'] in years and any(re.search(rx, a['description'] or '') for a in x['lobbying_activities'])}
    fam = {x['key']: x for x in table('lobbying_family_reports.csv')}
    for bill, meas, rx in (('H.R. 6875', 'AI OVERWATCH Act', r'H\.?\s?R\.?\s?6875\b'), ('H.R. 5885', 'GAIN AI Act', r'H\.?\s?R\.?\s?5885\b'), ('H.R. 3447', 'Chip Security Act', r'H\.?\s?R\.?\s?3447\b'),
                           ('H.R. 8170', 'MATCH Act', r'H\.?\s?R\.?\s?8170\b'), ('H.R. 2683', 'Remote Access Security Act', r'H\.?\s?R\.?\s?2683\b')):
        for side in ('anthropic', 'nvidia', 'network'):
            got = named(side, rx, (2025, 2026)); want = fam[f'{side}:{meas}']
            check(len(got) == int(want['by_own_number']) and got <= set(want['uuids'].split()), f'{bill}: {len(got)} current reports filed for {side} give its number (recounted from the lobbying-disclosure answers)', f'{len(got)} vs {want["by_own_number"]}')
    check(f'is named by its number in {fam["anthropic:AI OVERWATCH Act"]["reports"]} lobbying reports filed for Anthropic' in tie('mast', 'anthropic', 'lobbying:hr6875')[0]['words']
          and f'and in {fam["nvidia:AI OVERWATCH Act"]["reports"]} filed for Nvidia' in tie('mast', 'anthropic', 'lobbying:hr6875')[0]['words'], 'Mast\'s panel gives the counts for H.R. 6875')
    g = fam['anthropic:GAIN AI Act']; gn = fam['nvidia:GAIN AI Act']
    check(f'is named in {g["reports"]} lobbying reports filed for Anthropic' in tie('moolenaar', 'anthropic', 'lobbying:hr5885')[0]['words'] and f'Of {gn["reports"]} filed for Nvidia' in tie('moolenaar', 'anthropic', 'lobbying:hr5885')[0]['words']
          and (int(g['by_own_number']), int(g['by_senate_companion_number']), int(g['by_senate_amendment']), int(g['by_name_only'])) == (1, 1, 1, 1)
          and (int(gn['by_own_number']), int(gn['by_senate_amendment'])) == (1, 2), f'Moolenaar\'s panel: the GAIN AI Act in {g["reports"]} reports for Anthropic (1 each by number, companion, amendment, name) and {gn["reports"]} for Nvidia')
    sa = named('anthropic', r'S\.?\s?3150\b', (2025,)) | named('anthropic', r'3505', (2025,)); sn = named('nvidia', r'3505', (2025,))
    check(len(sa) == 2 and len(sn) == 2, 'the GAIN AI Act by its Senate number or amendment: 2 reports for Anthropic and 2 for Nvidia (recounted)', f'{len(sa)} {len(sn)}')

    # ------------------------------------------------------------------ the at-a-glance table repeats the tables, and the figure draws it
    rows_a = {x['label']: x for x in glance if x['group'] != 'nvidia'}
    e = rows_a['Its employees\' own gifts']
    check(all(e[k] == f'{money(float(N[f"emp:anthropic:{k}"]))} · {N[f"emp_people:anthropic:{k}"]} people' for k in THREE) and rows_a['Gifts from lobbyists at its firms']['crawford'] == usd(N['lob:anthropic:crawford:total']),
          'the at-a-glance table\'s money cells equal the numbers above')
    check(all(f'>{H.escape(x[k], quote=False)}<' in html for x in glance for k in THREE if NV or x['group'] != 'nvidia'), 'every cell of the at-a-glance table that the figure draws is drawn as the table has it')
    quiet = lambda v: v.startswith('–') or v in ('$0', 'none found')
    sd = lambda x: 'nvidia' if x['group'] == 'nvidia' else 'aside'
    held = {(s, k): sum(1 for x in glance if sd(x) == s and not quiet(x[k])) for s in ('aside', 'nvidia') for k in THREE}
    check(all(N[f'glance:held:{s}:{k}'] == str(held[(s, k)]) for s, k in held) and f'Mast has {held[("aside", "mast")]} of {sum(1 for x in glance if sd(x) == "aside")}, Moolenaar {held[("aside", "moolenaar")]} and Crawford {held[("aside", "crawford")]}, the fewest' in flat
          and held[('aside', 'crawford')] < min(held[('aside', 'mast')], held[('aside', 'moolenaar')]), f'lines of the table that hold a record: {[held[("aside", k)] for k in THREE]}; Crawford\'s are the fewest')

    # ------------------------------------------------------------------ every record of the drawn panels, key, stake and events is printed as its table words it
    drawn = [t for t in ties if NV or t['section'] != 'nvidia']
    miss = [t['row_id'] for t in drawn if norm(t['words']) not in norm(flat)]
    check(not miss, f'each of the {len(drawn)} records drawn in the panels is printed as nv13_ties.csv words it', str(miss[:6]))
    miss = [k for k, x in key.items() if norm(x['words']) not in norm(flat)]
    check(not miss, f'each of the {len(key)} lines of the key is printed as nv13_key.csv words it', str(miss[:6]))
    miss = [x['row_id'] for x in table('nv13_stake.csv') if norm(x['words']) not in norm(flat)]
    check(not miss, 'each line on what is at stake is printed as nv13_stake.csv words it', str(miss[:6]))
    evs = table('nv13_events.csv'); miss = [x['row_id'] for x in evs if norm(x['words']) not in norm(flat)]
    check(not miss, f'each of the {len(evs)} dated events is on the timeline', str(miss[:6]))

    # ------------------------------------------------------------------ the timeline's marks: one dollar scale for the three shapes, and nothing off the canvas
    per = []
    usd1 = lambda tip: float(re.search(r'\$([\d,]+(?:\.\d+)?)', tip).group(1).replace(',', ''))
    for m in re.finditer(r'<circle cx="([-\d.]+)" cy="[-\d.]+" r="([\d.]+)"[^>]*><title>([^<]*)</title>', html):
        per.append((usd1(H.unescape(m.group(3))), math.pi * float(m.group(2)) ** 2, float(m.group(1))))
    for m in re.finditer(r'<rect x="([-\d.]+)" y="[-\d.]+" width="([\d.]+)" height="([\d.]+)"[^>]*><title>([^<]*)</title>', html):
        per.append((usd1(H.unescape(m.group(4))), float(m.group(2)) * float(m.group(3)), float(m.group(1))))
    for m in re.finditer(r'<path d="M([-\d.]+),([-\d.]+) L([-\d.]+),([-\d.]+) L[^"]*Z"[^>]*><title>([^<]*)</title>', html):
        q = float(m.group(3)) - float(m.group(1)); per.append((usd1(H.unescape(m.group(5))), 2 * q * q, float(m.group(1))))
    k_ = [a / u for u, a, x in per]
    shown = [x for x in lg if NV or x['side'] != 'nvidia']
    early = [x for x in shown if x['date'] < '2025-01-01']
    want = len(shown) - len(early) + len(gifts) + sum(1 for t in ties if t['type'] in ('company_pac', 'ari_pac') and t['usd']) + (len(tg) if NV else 0)
    check(len(per) == want and max(k_) / min(k_) < 1.02 and min(x for u, a, x in per) > 0, f'the timeline draws {len(per)} gifts, equal dollars with equal areas whatever the shape; {len(early)} gifts dated 2024 are announced, not drawn', f'{len(per)} vs {want}')

    # ------------------------------------------------------------------ the key: grants against the funder's index; people from tax returns
    idx = {}
    for f in (D / 'ads_key' / 'raw' / 'grants_index').glob('coefficient_grants_*.json'):
        js = json.loads(f.read_text(encoding='utf-8'))
        for h in (js.get('hits') if isinstance(js, dict) else js) or []:
            idx[h.get('objectID')] = h
    gr = table('grants_cited.csv'); bad = [x['object_id'] for x in gr if x['object_id'] not in idx or int(idx[x['object_id']].get('grant_amount', -1)) != int(float(x['amount_usd']))]
    check(idx and not bad, f'each of the {len(gr)} awards in grants_cited.csv is in the funder\'s index as saved, with that amount', str(bad[:5]) if idx else 'index not read')
    by = defaultdict(list)
    for x in gr: by[x['link']].append(x)
    for k, xs in by.items():
        if k == 'cri': continue
        tot = sum(float(x['amount_usd']) for x in xs); ys = sorted(x['year'] for x in xs); span = ys[0] if ys[0] == ys[-1] else f'{ys[0]}–{ys[-1][2:]}'
        check(key[k]['words'].startswith(f'{money(tot)} in awards, {span}') or f'{money(tot)} in awards, {span}' in key[k]['words'], f'key, {k}: {len(xs)} awards sum to {money(tot)} ({span}), as the key says', key[k]['words'][:80])

    # ------------------------------------------------------------------ the ads as run: Google's report and the Census table
    ads = list(csv.DictReader(open(D / 'ads_key' / 'raw' / 'google' / 'google-political-ads-creative-stats.csv', newline='', encoding='utf-8')))
    pfa = [x for x in ads if x['Advertiser_Name'] == 'Public First Action Inc']
    check(N['pfa_google_entries'] == str(len(pfa)), f'Google\'s report lists {len(pfa)} entries by Public First Action')
    cz = [l.split('|') for l in (D / 'ads_key' / 'raw' / 'census' / 'tab20_cd11920_zcta520_natl.txt').read_text(encoding='utf-8-sig').splitlines() if re.match(r'\d+\|\d{4}\|', l)]
    fl21 = {l[8] for l in cz if l[1] == '1221' and l[8]}; also = {l[8] for l in cz if l[1] != '1221' and l[8] in fl21}
    for t in ties:
        if t['type'] != 'ad_run': continue
        cr = re.search(r'Ad_ID=(CR\d+)', ' '.join(x for x in t['q'].split(' || ') + t['src'].split(' || '))) or re.search(r'(CR\d{10,})', t['rows'] + ' ' + t['q'])
        aid = {'mast': 'CR08230337604738875393', 'moolenaar': 'CR04292619503667249153'}[t['member']]; x = next(a for a in ads if a['Ad_ID'] == aid)
        lo, hi = (int(v) for v in x['Impressions'].split('-'))
        check(x['Advertiser_Name'] == 'Public First Action Inc' and x['Ad_Type'] == 'VIDEO' and x['Date_Range_Start'] == t['first'] and x['Date_Range_End'] == t['last']
              and f'{lo:,} to {hi:,} showings' in t['words'] and f'${int(x["Spend_Range_Min_USD"]):,} to ${int(x["Spend_Range_Max_USD"]):,} spent' in t['words'], f'{t["member"]}: the ad\'s dates, showings and spending match Google\'s report line {aid}')
        if t['member'] == 'mast':
            z = set(re.findall(r'(\d{5}),Florida', x['Geo_Targeting_Included']))
            check(z == fl21 and f'aimed at {len(z)} Florida zip codes' in t['words'] and N['fl21_zip_areas'] == str(len(fl21)) and N['fl21_zip_areas_shared'] == str(len(also)),
                  f'mast: the ad\'s {len(z)} zip codes are exactly the zip-code areas the Census table places wholly or partly in FL-21; {len(also)} of them also lie in another district')
        else:
            check(x['Geo_Targeting_Included'].startswith('MI-2 '), 'moolenaar: the ad\'s target on Google\'s report line is MI-2')

    # ------------------------------------------------------------------ page counts in the panel headers
    pages = table('story_pages.tsv', '\t')
    for k in THREE:
        n = sum(1 for p in pages if p['names_' + k] == 'yes')
        check(n == int(who[k]['pages_naming']) and len(pages) == int(who[k]['pages_total']) and f'named on {n} of the {len(pages):,} news pages saved' in flat, f'{k}: named on {n} of the {len(pages):,} saved news pages (story_pages.tsv)')

    # ------------------------------------------------------------------ evidence: every row has it; every passage with a copy here is found in the copy
    by = defaultdict(list)
    for x in ev: by[x['row_id']].append(x)
    used = re.search(r'<!-- rows: (.*?) -->', html).group(1).split()
    check(all(i in by for i in used), f'each of the {len(used)} rows the figure rests on has evidence lines', str([i for i in used if i not in by][:5]))
    check(all(x['copy_in_repo'] or x['url'] for x in ev), f'all {len(ev)} evidence lines give a copy in this repository or a link')
    cache = {}; n_q = n_ok = 0; miss = []; by_eye = []

    def text_of(p):
        if p not in cache:
            files = [p] if p.is_file() else sorted(q for q in p.rglob('*') if q.is_file() and q.stat().st_size < 20_000_000) if p.is_dir() else sorted(p.parent.glob(p.name))
            t = ''
            for q in files[:400]:
                raw = q.read_text(encoding='utf-8', errors='replace')
                if q.suffix in ('.json', '.jsonl') or raw[:1] in '{[':
                    try: raw = raw + ' ' + json.dumps(json.loads(raw), ensure_ascii=False)
                    except ValueError: pass
                t += ' ' + re.sub(r'<[^>]+>', ' ', raw.replace('\\"', '"'))
            cache[p] = norm(t)
        return cache[p]
    for x in ev:
        if not x['quote'] or not x['copy_in_repo'] or x['src'].startswith('http'): continue      # a row whose first source is a page: its passage is that page's (a link)
        if 'read by eye' in x['src']:                                                            # a page image with no text layer: listed, not machine-checked
            by_eye.append(x['row_id']); continue
        for qq in x['quote'].split(' || '):
            qq = qq.strip()
            if not qq: continue
            n_q += 1; t = ' '.join(text_of(ROOT / c) for c in x['copy_in_repo'].split())
            parts = [norm(p_.rstrip('.').strip('"')) for p_ in re.split(r' \| |; ', qq)]      # a witness listing is quoted as name | position (fields of the record), several joined by '; '
            if all(p_ in t or p_[:60] in t for p_ in parts): n_ok += 1
            else: miss.append((x['row_id'], x['data_row'], qq[:50]))
    check(n_ok == n_q, f'{n_q} passages have a copy of their source in data/ and all are found in it', str(miss[:4]))
    linked = sum(1 for x in ev if not x['copy_in_repo'])
    print(f'Read by eye from page images with no text layer, not machine-checked: {len(by_eye)} passage(s) of rows {sorted(set(by_eye))}.')
    print(f'\n{len(ev)} evidence lines: {len(ev) - linked} with a copy in data/; {linked} are a link and a passage for a reader to open (research/evidence.tsv).')
    print('ALL CHECKS PASS' if not FAIL else f'{len(FAIL)} CHECK(S) FAILED')
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
