"""Dated landmarks for the timelines and the list cards, from the streams' rows.

Each event: dict(date, end, lane ('him' | 'anth' | 'nv' | 'net' | 'all'), shape, fill, label (short, for the figure),
text (the list card's sentence), tag, src). Events from streams not yet done come from the published repo's events table and
are marked interim=True; the final build refuses an interim event (build_cards.py --final).
"""
import csv, os, re
import data as D
from kit import INK, ANTH, ANTH_D, NET, NV, TV_BAND, dfmt

REPO_EVENTS = next((p for p in (os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'research', 'nv13_events.csv'),
                                 os.path.expanduser('~/code/huang-three-chairmen-ties/research/nv13_events.csv')) if os.path.exists(p)), '')


def ev(date, lane, shape, fill, label, text, tag, src, end='', interim=False):
    return dict(date=date, end=end, lane=lane, shape=shape, fill=fill, label=label, text=text, tag=tag, src=src, interim=interim)


def short_title(title):
    """A bill's title without its year: 'GAIN AI Act of 2025' -> 'GAIN AI Act'; 'Intelligence Authorization Act for Fiscal Year 2027' ->
    'Intelligence Authorization Act'."""
    return re.sub(r' (of \d{4}|for Fiscal Year \d{4})$', '', title.strip())


def timeline_bills(unit):
    """Story reader 25 #3 (round 26; DESIGN_NOTE round 26): ONE rule for the bills drawn on each chairman's gift timeline: every bill of his
    that a lobbying report read here names (filed for Anthropic, for Nvidia, or for the groups' action funds), i.e. the bills on his
    bills card. Before, the rule was "a report for Anthropic or Nvidia names", which left out only Mast's H.R. 5300 (named by the action
    funds' reports alone), so his timeline drew one bill and the three-day test ran on fewer events for him than for the others."""
    import money_cards as M
    # number reader 26 #3, #4 (round 27): the rule has a period, 2025-26, the counting rule of the bills cards (8, 11, 16): a bill named
    # only by reports of 2024 (H.R. 8315, the ENFORCE Act, for Mast and Moolenaar) is not in it; earlier_named_bills gives those
    named = {r['bill'] for r in D.rows('lobbying', 'reports_naming_bills', unit=unit, status='found') if r['year'] >= '2025'}
    out = [r for r in D.rows('lobbying', 'bills', unit=unit, kind='bill_role') if r['bill'] in named]
    assert {r['bill'] for r in out} == named, (unit, named)
    # the old rule's bills named in 2025-26 are all kept; the rule adds only bills the groups' reports alone name
    _early = {b['bill'] for b, _ in earlier_named_bills(unit)}
    assert {b['bill'] for b in M.chip_bills(unit)} - _early <= {r['bill'] for r in out}, unit
    # every bill a report names, of any year, is either in the rule or among the earlier bills (none is lost between the two)
    anyyear = [r for r in D.rows('lobbying', 'bills', unit=unit, kind='bill_role')
               if D.num(r['reports_anthropic']) or D.num(r['reports_nvidia']) or D.num(r['reports_network'])]
    assert {r['bill'] for r in anyyear} == named | {b['bill'] for b, _ in earlier_named_bills(unit)}, unit
    return out


def earlier_named_bills(unit):
    """Number reader 26 #3, #4 (round 27; one rule for the three bills cards): bills of his that only reports before 2025 name, each with
    those reports. Cards 8, 11 and 16 each say them (or nothing, when there are none) in the same words."""
    old = [r for r in D.rows('lobbying', 'reports_naming_bills', unit=unit, status='found') if r['year'] < '2025']
    new = {r['bill'] for r in D.rows('lobbying', 'reports_naming_bills', unit=unit, status='found') if r['year'] >= '2025'}
    out = []
    for b in sorted({r['bill'] for r in old} - new):
        bl = [r for r in D.rows('lobbying', 'bills', unit=unit, kind='bill_role') if r['bill'] == b]
        assert len(bl) == 1 and bl[0]['role_date'][:4] < '2025', (unit, b)
        out.append((bl[0], [r for r in old if r['bill'] == b]))
    return out


def earlier_bills_sentence(unit):
    """The one sentence the three bills cards give for earlier_named_bills (empty when there are none)."""
    out = []
    for b, rs in earlier_named_bills(unit):
        sides = sorted({r['side'] for r in rs})
        who = {'anthropic': 'Anthropic', 'nvidia': 'Nvidia', 'network': 'action-fund'}
        n = len({r['uuid'] for r in rs})
        yrs = sorted({r['year'] for r in rs})
        role = {'sponsor': 'he sponsored', 'original cosponsor': 'he was an original cosponsor of', 'cosponsor': 'he cosponsored'}[b['role']]
        out.append('In %s %s %s, the %s; %s %s report%s of %s name%s it.' % (
            b['role_date'][:4], role, b['bill'].replace(' ', '\u00a0'), b['title'], _word(n), ' and '.join(who[x] for x in sides),
            '' if n == 1 else 's', ' and '.join(yrs), 's' if n == 1 else ''))
    return ' '.join(out)


def _word(n):
    return ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'][n] if n <= 10 else str(n)


def bill_events(unit):
    out = []
    for b in timeline_bills(unit):
        role = b['role']
        verb = {'sponsor': 'Introduces', 'original cosponsor': 'Original cosponsor of', 'cosponsor': 'Cosponsors'}.get(role, role)
        # reader 2 (Nov 30): name the bill before its number
        out.append(ev(b['role_date'], 'him', 'up', INK, '%s the %s (%s)' % (verb.split(' of')[0], short_title(b['title']), b['bill']),
                      '%s %s, the %s.' % (verb, b['bill'], b['title'].replace(' of 2025', '')), 'bill', 'lobbying/rows/bills.tsv ' + b['row_id']))
    return out


def vote_events(unit):
    """Committee votes to report one of the bills drawn on his timeline (timeline_bills: the bills a report read here names)."""
    titles = {b['bill']: b['title'] for b in timeline_bills(unit)}
    mine = set(titles)
    out, seen = [], set()
    for v in D.rows('lobbying', 'committee_actions', unit=unit, kind='committee_vote_record'):
        if not v['words'].split('vote "')[-1].lower().startswith('to report') or v['bill'] not in mine:
            continue
        k = (v['date'], v['bill'])
        if k in seen:
            continue
        seen.add(k)
        assert 'House Foreign Affairs Committee' in v['words'][:40], v['row_id']   # every vote drawn is a Foreign Affairs vote (reader 2)
        name = 'the %s (%s)' % (short_title(titles[v['bill']]), v['bill'])
        out.append(ev(v['date'], 'him', 'down', INK, 'Foreign Affairs approves %s, %s–%s' % (name, v['yeas'], v['nays']),
                      ('His committee, Foreign Affairs, approves %s, %s–%s.' % (name, v['yeas'], v['nays']) if unit == 'mast' else
                       'Foreign Affairs approves %s, which he backs, %s–%s.' % (name, v['yeas'], v['nays'])),
                      'vote', 'lobbying/rows/committee_actions.tsv ' + v['row_id']))
    # DESIGN_NOTE round 11 (reader 10 #3): the chairman's own committee's vote on his own bill, where that bill is not a Foreign Affairs
    # bill (Crawford's Intelligence Authorization Act: Intelligence ordered it reported by voice vote, row LB-CA0224)
    for b in timeline_bills(unit):
        if b['role'] != 'sponsor' or 'Foreign Affairs' in b['committees']:
            continue
        com = re.match(r'(.+?)(?: \(Permanent Select\))? Committee$', b['committees'].split(';')[0].strip()).group(1)
        for v in D.rows('lobbying', 'committee_actions', unit=unit, kind='bill_action'):
            if v['bill'] != b['bill'] or 'Ordered to be Reported' not in v['words']:
                continue
            m = re.search(r'by (Voice Vote|Unanimous Consent|the Yeas and Nays: (\d+) - (\d+))\.$', v['words'])
            assert m, v['row_id']
            how = 'by voice vote' if m.group(1) == 'Voice Vote' else ('by unanimous consent' if m.group(1) == 'Unanimous Consent'
                                                                     else '%s–%s' % (m.group(2), m.group(3)))
            name = 'the %s (%s)' % (short_title(b['title']), b['bill'])
            out.append(ev(v['date'], 'him', 'down', INK, '%s approves %s, %s' % (com, name, how),
                          'His committee, %s, approves %s, %s.' % (com, name, how), 'vote', 'lobbying/rows/committee_actions.tsv ' + v['row_id']))
    return out


def report_events(unit, side='anthropic'):
    """One event per quarter's posting of reports naming his bills (the first posting date of the quarter)."""
    by_q = {}
    for r in D.rows('lobbying', 'reports_naming_bills', unit=unit, side=side, status='found'):
        q = (r['year'], r['quarter'])
        by_q.setdefault(q, []).append(r)
    out = []
    for q, rs in sorted(by_q.items()):
        d = min(r['posted'][:10] for r in rs)
        uu = sorted({r['uuid'] for r in rs})
        bills = sorted({r['bill_title'].replace(' of 2025', '') for r in rs})
        # reader 6 #4 (Nov 30): the groups' lobbying reports are the two action funds': name them, from the rows' clients
        AF = {'OPEN PHILANTHROPY ACTION FUND': 'Open Philanthropy’s action fund', 'CENTER FOR AI SAFETY ACTION FUND, INC.': 'the Center for AI Safety’s action fund'}
        who = 'Anthropic' if side == 'anthropic' else ('Nvidia' if side == 'nvidia' else ' and '.join(sorted({AF[r['client']] for r in rs})))
        out.append(ev(d, 'anth' if side == 'anthropic' else side, 'doc', ANTH if side == 'anthropic' else NV,
                      '%s Q%s report%s' % (q[0], q[1][-1], 's' if len(uu) > 1 else ''),
                      '%d lobbying report%s filed for %s for %s %s name%s the %s.' % (len(uu), 's' if len(uu) > 1 else '', who, q[1], q[0],
                                                                         '' if len(uu) > 1 else 's', ', the '.join(bills[:-1]) + (' and the ' if len(bills) > 1 else '') + bills[-1]),
                      'lobbying', 'lobbying/rows/reports_naming_bills.tsv'))
    return out


def _units(r):
    return (r.get('unit') or '').split()


ANTH_EVENTS = {'AK-EV-CE21': 'Anthropic gives the group $20M', 'AK-EV-CE22': 'Anthropic gives it $20M more'}
NV_EVENTS = {'AK-EV-CE-2025-11-18': 'Nvidia commits up to $10B to Anthropic', 'AK-EV-CE05': 'The Times report on Huang',
             'AK-EV-2026-11-11': 'Huang resigns', 'AK-EV-2026-11-19': 'Nvidia to buy ~$10B of Anthropic stock', 'AK-EV-2026-11-22': 'Huang reinstated'}
# reader 11 #4 (Nov 30): Moolenaar wrote to Huang on Apr 16, 2025, before the three chairmen's letters: "first" means first joint letter
SUMMONS = {'SU-20261105-letter': 'First joint letter to Huang', 'SU-20261112-second': 'Second letters: interview or subpoena',
           'SU-20261117-agree': 'Huang agrees to appear Dec. 1'}


def stream_events(unit):
    """Curated events from the ads/key and committees streams. Lanes: 'him' and 'anth' are drawn in the timeline; 'nv' and
    'ctx' appear only in the list card."""
    out = []
    if D.stream_ready('ads'):
        for r in D.rows('ads', 'shared_events', status='found'):
            us = _units(r)
            if us not in (['all'], []) and unit not in us:
                continue
            rid = r['row_id']
            if rid.startswith('AK-EV-ad-'):
                out.append(ev(r['date'], 'anth', 'bar', ANTH, 'Ad naming him runs online', 'Public First Action’s online ad naming him runs on Google (to %s).' % dfmt(r['end_date']),
                              'adrun', 'ties/ads_key/rows/shared_events.tsv ' + rid, end=r['end_date']))
            elif rid.startswith('AK-EV-tv-'):
                out.append(ev(r['date'], 'anth', 'bar', TV_BAND, 'TV spots', 'The group’s TV spots for his district’s market are scheduled (to %s).' % dfmt(r['end_date']),
                              'tvrun', 'ties/ads_key/rows/shared_events.tsv ' + rid, end=r['end_date']))
            elif rid in ANTH_EVENTS:
                out.append(ev(r['date'], 'anth', 'star', ANTH, ANTH_EVENTS[rid], r['words'].rstrip('.') + '.', 'event', 'ties/ads_key/rows/shared_events.tsv ' + rid))
            elif rid in NV_EVENTS:
                out.append(ev(r['date'], 'nv', 'diamond', NV, NV_EVENTS[rid], r['words'].rstrip('.') + '.', 'nvidia', 'ties/ads_key/rows/shared_events.tsv ' + rid))
    if D.stream_ready('committees'):
        for r in D.rows('committees', 'summons', status='found'):
            if r['row_id'] in SUMMONS and unit in _units(r):
                lane = 'him' if r['kind'] == 'letter' else 'nv'
                out.append(ev(r['date'], lane, 'letter' if lane == 'him' else 'diamond', INK if lane == 'him' else NV, SUMMONS[r['row_id']],
                              r['words'].split(' (')[0].rstrip('.') + '.' if len(r['words']) < 200 else SUMMONS[r['row_id']] + '.', 'summons',
                              'ties/committees/rows/summons.tsv ' + r['row_id']))
        # reader 11 #4, DESIGN_NOTE round 12: every letter to Huang a chairman signed is drawn on his own lane (statements rows, kind letter)
        import re as _re
        for r in D.rows('committees', 'statements', unit=unit, kind='letter', status='found'):
            # round 23: the row words the letter's subject from the letter ("of their concerns about the possible use ...")
            m = _re.match(r"^(\w+) and the Select Committee's ranking member wrote to Huang on [A-Z][a-z]{2} \d+, \d{4} (?:of their concerns )?about (.+)\.$", r['words'])
            if not m:
                assert 'to Huang' not in r['words'], r['row_id']      # a letter to Huang in another form would need its own wording
                continue
            assert m.group(1) == D.WHO[unit]['short'], r['row_id']
            out.append(ev(r['date'], 'him', 'letter', INK, 'He and his committee’s senior minority member write to Huang',
                          r['words'], 'ownletter', 'ties/committees/rows/statements.tsv ' + r['row_id']))
        seen = set()
        for r in D.rows('committees', 'testimony', unit=unit, status='found'):
            if r['kind'] not in ('testimony', 'roundtable') or 'Anthropic' not in r['words'] or r['date'] in seen:
                continue
            if r['kind'] == 'testimony' and 'question' in r['row_id'] or 'qfr' in r['row_id']:
                continue
            seen.add(r['date'])
            # reader 3 (Nov 30): name the person and the committee; quote Buchanan's phrase whole, no ellipsis hiding words
            if unit == 'crawford':
                assert 'an outside advisor to AI and cybersecurity companies, such as Anthropic' in r['words'] and 'Intelligence Committee' in r['words']
            if unit == 'mast':
                assert 'Dario Amodei' in r['words']
            # reader 7 #24 (Nov 30): before whom; round 8: Crawford's committee is two cards on, so no "next card"
            lab = {'mast': 'Roundtable with Anthropic’s chief executive', 'moolenaar': 'Anthropic co-founder Jack Clark testifies at his committee',
                   'crawford': 'Ben Buchanan testifies at his committee'}[unit]   # his own words on card 16 and in the legend (round 7 look: the longer label ran off the card)
            txt = {'mast': 'He hosts a closed roundtable of his committee with Anthropic’s chief executive, Dario Amodei.',
                   'moolenaar': 'Anthropic’s co-founder Jack Clark testifies to his committee, with him presiding.',
                   'crawford': 'Ben Buchanan, who calls himself an outside adviser to Anthropic, testifies to his committee.'}[unit]
            out.append(ev(r['date'], 'him', 'cross', INK, lab, txt, 'hearing',
                          'ties/committees/rows/testimony.tsv ' + r['row_id']))
    return out


def interim_events(unit):
    """Until the ads/key and committees streams are done: the published repo's dated events for this chairman (marked interim)."""
    out = []
    with open(REPO_EVENTS, newline='') as f:
        for r in csv.DictReader(f):
            if r['lane'] not in ('all', unit) or r['kind'] in ('bill',):
                continue
            if r['kind'] == 'adrun' and D.stream_ready('ads'):
                continue
            shape = {'letter': 'letter', 'hearing': 'down', 'ad': 'star', 'adrun': 'bar', 'money': 'star', 'press': 'star', 'clash': 'star'}.get(r['kind'], 'dot')
            lane = 'him' if r['kind'] in ('letter', 'hearing') else 'anth'
            fill = INK if lane == 'him' else ANTH
            out.append(ev(r['date'], lane, shape, fill, r['words'], r['words'] + '.', r['kind'], 'repo nv13_events ' + r['row_id'], end=r['end'], interim=True))
    return out


def all_events(unit):
    out = bill_events(unit) + vote_events(unit) + report_events(unit)
    st = stream_events(unit)
    out += st if (D.stream_ready('ads') and D.stream_ready('committees')) else st + interim_events(unit)
    return sorted(out, key=lambda e: e['date'])
