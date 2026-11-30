"""Card functions. Each takes (unit, ctx) and returns dict(kicker, headline, body, rows, nxt). ctx carries n, N, series line, sources."""
import math, collections, re, datetime
import data as D
import money_cards as M
import events as E
from kit import *

SERIES = 'The chairmen who summoned Huang'
SRC_MONEY = 'Sources: the committees’ own FEC reports through Oct. 14, 2026; Senate lobbying filings through the third quarter of 2026.'
FAIR = '<b>A person’s gift is that person’s own money. A record shows a date, not a motive.</b>'


def card(ctx, kicker, headline, body, deck='', kcls='', nxt=None, cls='card', src=None, fair=True):
    u = ctx['unit']
    top = mast(SERIES if u == 'all' else '%s · %s' % (D.WHO[u]['short'], SERIES), ctx['n'], ctx['N'])
    fair = fair and ctx.get('fair', True)
    foot_txt = (FAIR + ' ' if fair else '') + (src or ctx.get('src', SRC_MONEY))
    return dict(kicker=kicker, headline=headline, html=page(top + head(kicker, headline, deck, kcls) + body + foot(foot_txt, nxt), cls))


# ------------------------------------------------------------------ the dot timeline ("In order")
def in_order(u, ctx):
    W = D.WHO[u]
    g = D.gifts(u)
    tot = sum(v for _, v, *_ in g)
    a, b, s, n = M.densest_window(g)
    people_w = len({p for d, v, p, *_ in g if a <= d <= b})
    evs = E.all_events(u)
    money = [(d, v, 'jfc' if 'joint' in k else 'emp') for d, v, p, c, k in g]
    for r in D.rows('money', 'anthropac', unit=u, kind='anthropac_gift', status='found'):
        money.append((r['date'], D.num(r['usd']), 'pac'))
    for r in D.rows('money', 'lobbyist_gifts', unit=u, kind='lobbyist_gift', side='anthropic', status='found'):
        money.append((r['date'], D.num(r['usd']), 'lob'))
    # reader 3 (Nov 30): card 17 rested on ARI's PAC gifts that no earlier card showed
    ari = D.rows('money', 'ari_pac', unit=u, kind='ari_pac_gift', status='found')
    for r in ari:
        money.append((r['date'], D.num(r['usd']), 'netpac'))
    first = min([d for d, *_ in money] + [e['date'] for e in evs if e['lane'] == 'him' and e['date'] >= '2025-01-01'])
    evs = [e for e in evs if e['date'] >= first[:8] + '01']
    t0 = '%s-%02d-01' % (first[:4], int(first[5:7]))
    lanes_him = [(e['date'], e['shape'], e['fill'], None, e['end'] or None) for e in evs if e['lane'] == 'him']
    lanes_anth = [(e['date'], e['shape'], e['fill'], None, e['end'] or None) for e in evs if e['lane'] == 'anth']
    cand, joined = [], []
    for e in evs:
        if e['tag'] == 'hearing':
            cand.append((0, e['date'], '%s: %s' % (dfmt(e['date']), (e['label'][0].lower() + e['label'][1:]) if e['label'].startswith('An ') else e['label']), INK))
        elif e['tag'] == 'bill' and e['label'].startswith('Introduces'):
            cand.append((1, e['date'], '%s: he introduces %s' % (dfmt(e['date']), e['label'].split(' ', 1)[1]), INK))
        elif e['tag'] == 'vote' and not e['label'].startswith('Foreign Affairs'):
            # DESIGN_NOTE round 11: his own committee's vote on his own bill (label after the bill's introduction)
            cand.append((2, e['date'], '%s: his committee approves it, %s' % (dfmt(e['date']), e['label'].rsplit(', ', 1)[1]), INK))
        elif e['tag'] == 'vote' and u == 'mast':
            # the bill is named in the label before it (he introduces the AI OVERWATCH Act); the vote is his committee's
            # story reader 26 #12 (round 27): H.R. 5300's vote (Sept. 17, 2025), drawn since round 26, was unlabelled; a vote within 14 days of
            # his introducing that bill joins the introduction's label, a later one has its own (every Mast vote mark is labelled)
            _bn = re.search(r'\((H\.R\. \d+)\)', e['label']).group(1)
            _in = [x for x in evs if x['tag'] == 'bill' and x['label'].startswith('Introduces') and '(%s)' % _bn in x['label']]
            assert len(_in) == 1, (_bn, e['label'])
            if (datetime.date.fromisoformat(e['date']) - datetime.date.fromisoformat(_in[0]['date'])).days <= 14:
                joined.append((_in[0]['date'], e))
            else:
                cand.append((2, e['date'], '%s: Foreign Affairs approves it, %s' % (dfmt(e['date']), e['label'].rsplit(', ', 1)[1]), INK))
    for _d, _v in joined:
        _i = [i for i, c_ in enumerate(cand) if c_[1] == _d and ': he introduces ' in c_[2]]
        assert len(_i) == 1, (_d, _v['label'])
        k_, d_, t_, c_ = cand[_i[0]]
        # round 27 look: the joined label ran past two lines and was set smaller; the bill is named by its row's plain words (card 8's
        # gloss), shortened, before its number (reader 2: the name before the number)
        _bn = re.search(r'\((H\.R\. \d+)\)', _v['label']).group(1)
        _pw = [r['plain_words'] for r in D.rows('lobbying', 'bills', unit=u, kind='bill_role') if r['bill'] == _bn][0]
        assert _pw.startswith('a State Department policy bill'), _pw
        cand[_i[0]] = (k_, d_, '%s: he introduces a State Department bill (%s); Foreign Affairs approves it %s, %s' % (
            dfmt(_d), _bn, dfmt(_v['date'], False), _v['label'].rsplit(', ', 1)[1]), c_)
    ads = [e for e in evs if e['tag'] == 'adrun']
    if ads:
        cand.append((3, ads[0]['date'], '%s: an ad praising him runs' % dfmt(ads[0]['date']), ANTH_D))
    # reader 11 #4 (Nov 30): a letter to Huang he signed himself (Moolenaar, Apr 16, 2025) has its own label
    for e in evs:
        if e['tag'] == 'ownletter':
            cand.append((4, e['date'], '%s: he and his committee’s senior minority member write to Huang' % dfmt(e['date']), INK))
    letters = [e for e in evs if e['shape'] == 'letter' and e['tag'] == 'summons']
    if letters:
        assert letters[-1]['date'][:4] == '2026'
        # number reader 4 (Nov 30): the first letter is dated Nov 4 (released Nov 5); dates from the letters' own rows
        su = {r['row_id']: r for r in D.rows('committees', 'summons')}
        l1, l2 = su['SU-20261104-letter-pdf']['date'], su['SU-20261112-letter-huang']['date']
        assert l1[:7] == l2[:7] and '(letter dated Nov 4)' in su['SU-20261105-letter']['words']
        cand.append((4, letters[-1]['date'], '%s and %d, %s: the letters to Huang' % (dfmt(l1, False), int(l2[8:10]), l1[:4]), INK))
    # reader 8 #5 (Nov 30): an event the deck's "began N days after" names is marked on the timeline too
    near_txt, near_evs = _near(evs, a, b, u, ctx.get('where', {}))
    for ne in near_evs:
        # the letters, the ad and his hearing or bill already have a label; a Foreign Affairs vote on a bill of another chairman may not
        if ne['tag'] == 'vote' and not any(d == ne['date'] for _, d, _, _ in cand):
            cand.append((1.5, ne['date'], '%s: %s' % (dfmt(ne['date']), ne['label']), INK))
    # reader 11 #4 (Nov 30): Moolenaar's own letter of Apr 16, 2025 adds a sixth label; the joint letters keep theirs
    top = [(d, txt, c) for _, d, txt, c in sorted(cand)[:6]]
    top.append((a, '%s: %s from %d %s' % (M.span_text(a, b) if a != b else dfmt(a), usd(s), people_w, 'person' if people_w == 1 else 'people'), ANTH_D))
    top.sort()
    # reader 4 (Nov 30; DESIGN_NOTE 2): the row was named "his committee" yet holds Foreign Affairs votes on his bills; name it for what
    # it holds, from the shapes drawn in it
    sh = {x[1] for x in lanes_him}
    n_up = len({e['label'] for e in evs if e['lane'] == 'him' and e['shape'] == 'up'})
    # reader 12 #17 (Nov 30): a row of one bill is named so; round 26: Mast's row draws his two bills (events.timeline_bills)
    held = [w for k, w in (('up', 'his bills' if n_up > 1 else 'his bill'), ('cross', 'his committee'), ('letter', 'the letters to Huang')) if k in sh]
    if u == 'mast' and 'down' in sh and 'his committee' not in held:
        held.insert(1, 'his committee')
    lane_title = '%s: %s' % (W['short'], ', '.join(held[:-1]) + ' and ' + held[-1] if len(held) > 1 else held[0]) if held else W['short']
    ml = {'title': '', 'gifts': money, 'running': True, 'run_label': 'Running total of Anthropic employees’ gifts', 'run_end': '2026-11-20'}
    svg = dot_timeline([(lane_title, lanes_him), ('Anthropic, and the group it funds', lanes_anth)],
                       t0, '2026-12-01', money_lane=ml, events_top=top, window=(a, b, ''))
    kinds = {k for _, _, k in money} | {e['shape'] for e in evs if e['lane'] in ('him', 'anth')} | {e['tag'] for e in evs}
    # reader 8 #18 (Nov 30): gifts on nearby days drop below one another (the chart's beeswarm): say so
    # story reader 20 #15 (round 21): a dot labelled with its date (kit: a gift outside the window that dropped under gifts inside it) is explained
    items = [('<svg width="10" height="10"><circle cx="5" cy="5" r="4" fill="%s"/></svg>' % ANTH, 'employee’s gift, sized by amount; gifts on nearby days stack downward'
              # story reader 21 #6 (round 22): undated dots outside the band read as inside: say what the band is
              # story reader 22 #12 (round 23): one plain sentence
              # story reader 23 #5 (round 24): the sentence looped; the band named, and the dated dot said to fall before it (dates from the kit)
              + (('; the shaded band is the headline’s window; the dot marked %s falls outside it' % ' and '.join(dfmt(x, False) for x in sorted(set(ml['dated']))))
                 if ml.get('dated') else ''))]
    if 'jfc' in kinds:
        items.append(('<svg width="12" height="12"><circle cx="6" cy="6" r="5.2" fill="%s"/><circle cx="6" cy="6" r="2.4" fill="none" stroke="#FFFFFF"/></svg>' % ANTH, 'to a joint fundraising committee'))
    if 'pac' in kinds:
        items.append((legend_icon('square', ANTH_D), 'AnthroPAC, Anthropic’s own PAC'))
    if 'netpac' in kinds:
        items.append((legend_icon('square', NET), 'ARI’s PAC (ARI: a policy group Open Philanthropy has funded)'))
    if 'lob' in kinds:
        items.append((legend_icon('diamond', ANTH_D), 'lobbyist at a firm Anthropic hired'))
    # story reader 25 #3 (round 26): the bills drawn follow one rule on the three cards (events.timeline_bills); the mark's words follow
    # the roles drawn (Mast sponsors both of his)
    _roles = {b['role'] for b in E.timeline_bills(u) if b['role_date'] >= t0}
    if 'up' in kinds:
        # story reader 26 #14 (round 27; also 24 #17): one wording on the three cards, true for a sponsor and a cosponsor
        items.append((legend_icon('up'), 'he signs on to a bill (sponsor or cosponsor)'))
    if 'down' in kinds:
        own = any(e['tag'] == 'vote' and not e['label'].startswith('Foreign Affairs') for e in evs)
        items.append((legend_icon('down'), 'his committee’s vote on it (Foreign Affairs)' if u == 'mast' else
                      ('vote on it in Foreign Affairs (Mast’s committee), or in his own committee for his own bill' if own else
                       'vote on it in Foreign Affairs (Mast’s committee)')))   # reader 6 #28: the full sentence once, on card 12
    if 'cross' in kinds:
        # reader 8 #17 (Nov 30): one mark, one wording on the three cards (the numbered label says who)
        # story reader 20 #2 (round 21): "appearing before" is for testimony; Mast's mark is a closed roundtable (row kinds asserted)
        _tk = {r['kind'] for r in D.rows('committees', 'testimony', unit=u, side='anthropic', status='found') if r['kind'] in ('roundtable', 'testimony')}
        assert _tk == ({'roundtable'} if u == 'mast' else {'testimony'}), (u, _tk)
        items.append((legend_icon('cross'), {'mast': 'Anthropic’s chief executive at a closed roundtable of his committee',
                                             'moolenaar': 'Anthropic’s co-founder testifying at his committee',
                                             # story reader 21 #8 (round 22): his own words, as cards 16 and 18 give them
                                             'crawford': 'a witness who calls himself an outside adviser to companies such as Anthropic, testifying at his committee'}[u]))
    if 'letter' in kinds:
        items.append((legend_icon('letter'), 'letter to Huang'))
    if 'doc' in kinds:
        items.append((legend_icon('doc', ANTH), 'Anthropic lobbying reports naming his bills'))   # reader 6 #23
    if 'star' in kinds:
        items.append((legend_icon('star', ANTH), 'Anthropic’s gift to the group'))
    # reader 4 (Nov 30): the online ad and the TV spots are two shades with one legend line; key them apart
    if 'adrun' in kinds:
        items.append(('<svg width="14" height="8"><rect width="14" height="8" rx="2" fill="%s"/></svg>' % ANTH, 'the group’s online ad runs'))
    if 'tvrun' in kinds:
        items.append(('<svg width="14" height="8"><rect width="14" height="8" rx="2" fill="%s"/></svg>' % TV_BAND, 'its TV spots ordered'))   # reader 11 #11: card 6's colour   # reader 9 #20: the ads card's term
    leg = legend(items, size=10.6)   # reader 13 #11 (round 14): the legend was about 9 px on a phone
    # reader 12 #10 (Nov 30): the bill row drew triangles a reader could not name; a key names each bill's marks, in date order, from the
    # same events the chart draws (Mast's one bill is labelled on the chart already)
    tri, num_, up_d = collections.OrderedDict(), {}, {}
    for e in sorted((e for e in evs if e['lane'] == 'him' and e['shape'] in ('up', 'down') and e['date'] >= t0), key=lambda e: e['date']):
        m_ = re.search(r'the (.+?) \((H\.R\. \d+)\)', e['label'])
        assert m_, e['label']
        num_[m_.group(1)] = m_.group(2)
        if e['shape'] == 'up':
            up_d.setdefault(m_.group(1), e['date'])
        tri.setdefault(m_.group(1), []).append(('▲' if e['shape'] == 'up' else '▼') + '\u00a0' + MONTHS[int(e['date'][5:7]) - 1] + '\u00a0' + e['date'][:4])
    # story reader 25 #3 (round 26): on every gift card, one or more bills, the bills drawn are the bills the reports read here name (the
    # bills card's set); before, this ran only where more than one bill was drawn, and Mast's one bill passed unchecked
    named = {r['bill'] for r in D.rows('lobbying', 'reports_naming_bills', unit=u, status='found') if r['year'] >= '2025'}
    assert set(num_.values()) == named, (u, sorted(num_.values()), sorted(named))
    if len(tri) > 1:
        # reader 16 #7 (round 17): the bill-by-bill key named five or six bills before their card; one line points to that card
        before = []
        for k in tri:
            if not any(x.startswith('▼') for x in tri[k]):
                ord_ = [r for r in D.rows('lobbying', 'committee_actions', kind='bill_action')
                        if r['words'].startswith(num_[k] + ':') and 'Ordered to be Reported' in r['words']]
                if ord_:
                    assert ord_[0]['date'] < up_d[k], (k, ord_[0]['date'], up_d[k])
                    before.append('the %s’s (%s, %s) came before he signed on (%s)' % (
                        k, ord_[0]['committee'].replace(' Committee', ''), dfmt(ord_[0]['date']), dfmt(up_d[k])))
        own_v = any(e['tag'] == 'vote' and not e['label'].startswith('Foreign Affairs') for e in evs)
        bl_card = ctx.get('where', {}).get(('bill_lobbying', u))
        # story reader 25 #3 (round 26): the rule is stated where the marks are keyed, the same words on the three cards
        leg += ('<div class="cap" style="margin:4px 2px 0;font-size:10.6px;color:#4A4843">The ▲ and ▼ in his row are the %s bills on card %d, '
                'every bill of his that a lobbying report of 2025–26 names: ▲ he signs on (sponsor or cosponsor), ▼ %s approves it%s.</div>'
                % (word_n(len(tri)), bl_card,
                   'a committee (Foreign Affairs, or his own for his own bill)' if own_v else 'Foreign Affairs',
                   ('; one vote is not drawn: ' + '; '.join(before)) if before else ''))
    if False:
        # a bill with no ▼ whose committee did vote (in another committee, before he signed on) says why its vote is not drawn
        for k in tri:
            if not any(x.startswith('▼') for x in tri[k]):
                ord_ = [r for r in D.rows('lobbying', 'committee_actions', kind='bill_action')
                        if r['words'].startswith(num_[k] + ':') and 'Ordered to be Reported' in r['words']]
                if ord_:
                    assert ord_[0]['date'] < up_d[k], (k, ord_[0]['date'], up_d[k])
                    # number reader 15 (round 16): card 11 prints the vote but neither date: both dates here, from the rows
                    cm = ord_[0]['committee'].replace(' Committee', '')
                    tri[k].append('approved by %s on %s, before he signed on, %s' % (cm, dfmt(ord_[0]['date']), dfmt(up_d[k])))
        # reader 15 #17 (round 16): the key's ▼ says which committee, as the legend does
        own_v = any(e['tag'] == 'vote' and not e['label'].startswith('Foreign Affairs') for e in evs)
        leg += ('<div class="cap" style="margin:4px 2px 0;font-size:10.6px;color:#4A4843">Bills in his row, ▲ he signs on, ▼ %s approves it: %s.</div>'
                % ('a committee (Foreign Affairs, or his own for his own bill)' if own_v else 'Foreign Affairs',
                   '; '.join('%s (%s)' % (k, ', '.join(v)) for k, v in tri.items())))
    share = 100 * s / tot
    # DESIGN_NOTE round 10 (readers 6, 8, 9): a headline total that includes joint-committee money names the route
    jw = sum(v for d, v, p, c, k in g if a <= d <= b and 'joint' in k)
    # reader 12 #17 (Nov 30): "his $57,000" did not say whose gifts: the headline names the givers
    if a == b:
        hl = ('%s of the %s from Anthropic’s employees went to his joint fundraising committee on a single day, %s' if abs(jw - s) < 0.005 else
              '%s of the %s from Anthropic’s employees came on a single day, %s') % (usd(s), usd(tot), dfmt(a))
    else:
        hl = "%s of the %s from Anthropic’s employees came in %d days, %s" % (usd(s), usd(tot), M.days_between(a, b), M.span_text(a, b))
    # reader 10 #9/#11 (Nov 30): card 7's headline carried a second sum; the route goes into the deck (DESIGN_NOTE round 10 still met)
    route_deck = ''
    if 0.005 < jw < s - 0.005:
        # story reader 18 #10 (round 19): the amount was told twice (deck and "The money"); the deck names the route, the note the amount
        # story reader 19 #14 (round 20): $52,000 meant the window here and the joint committees' total on cards 1 and 19: name it
        route_deck = ' Part of the window’s %s went to his joint fundraising committee (note below).' % usd(s)
    assert jw < 0.005 or 'joint fundraising committee' in hl or route_deck
    npeople = len({x[2] for x in g})
    if people_w == 1:
        who = 'The %s came from one person.' % usd(s)
    else:
        who = '%s gave in that window.' % ('All %d people' % npeople if people_w == npeople else '%d of the %d people' % (people_w, npeople))
    # reader 3 (Nov 30): the deck is the window and who else these people gave to, counted over all his givers (card 10's count, over
    # the window only, read against cards 7 and 19); the route of the money and what the running total leaves out (AnthroPAC, ARI's
    # PAC, lobbyists' gifts) go into a note under the chart
    pac = D.rows('money', 'anthropac', unit=u, kind='anthropac_gift', status='found')
    lob = D.rows('money', 'lobbyist_gifts', unit=u, kind='lobbyist_gift', side='anthropic', status='found')
    across = ''
    gv = ctx.get('where', {}).get(('givers', 'all'))
    if gv:
        to = {}
        for r in D.rows('money', 'employee_people', unit='three', kind='employee_person_across', status='found'):
            to[r['person_id']] = re.search(r'to \d of the three \(([a-z, ]+)\)', r['words']).group(1).split(', ')
            assert len(to[r['person_id']]) == int(r['chairmen'])
        allp = sorted({p for d, v, p, *_ in g})
        assert all(p in to and u in to[p] for p in allp) and len(allp) == npeople
        win = sorted({p for d, v, p, *_ in g if a <= d <= b})
        multi = [p for p in allp if len(to[p]) > 1]
        name = lambda us: ' and '.join(D.WHO[x]['short'] for x in D.UNITS if x in us)
        groups = collections.OrderedDict()
        for p in sorted(multi, key=lambda p: -len(to[p])):
            groups.setdefault(tuple(x for x in to[p] if x != u), []).append(p)
        if multi:
            parts = [('%s also gave to %s' if i == 0 else '%s more to %s') % (word_n(len(ps)), name(o)) for i, (o, ps) in enumerate(groups.items())]
            tail = ''
            body_ = ', and '.join(parts) if len(parts) == 2 else ', '.join(parts)
            if people_w == 1:
                # reader 4 (Nov 30): "..., the giver of the $35,000 among them" read as garbled; say it in its own clause
                o0, ps0 = list(groups.items())[0]
                assert win[0] in ps0 and len(groups) == 1 and len(ps0) >= 2
                across = ' %s of his %d givers also gave to %s; one of those %s gave the %s (card %d).' % (
                    word_n(len(ps0)).capitalize(), npeople, name(o0), word_n(len(ps0)), usd(s), gv)
            elif people_w == npeople:      # all gave in the window: "of them" reads on from the sentence before
                across = '; %s%s (card %d).' % (body_[0].lower() + body_[1:], tail, gv)
                across = across.replace('; ' + word_n(len(list(groups.values())[0])) + ' also', '; %s of them also' % word_n(len(list(groups.values())[0])), 1)
            else:
                across = ' Of all %d, %s%s (card %d).' % (npeople, body_, tail, gv)
    if across:
        # reader 12 #7, DESIGN_NOTE round 13: the givers' overlap is told on card 4 (and the lead); here only a pointer
        # story reader 18 #9 (round 19): a sentence, not a fragment
        across = ('. Card %d shows who else they gave to.' % gv if people_w == npeople else
                  ' Card %d shows who else %s gave to.' % (gv, 'that person' if people_w == 1 else 'they'))
    held_r = [r for r in D.rows('money', 'where_it_went', unit=u, kind='jfc_reach') if r['status'].startswith('not_public')]
    route_in_deck = people_w == 1 and held_r and abs(sum(D.num(r['usd']) for r in held_r) - s) < 0.005
    if route_in_deck:
        # reader 5 #5 (Nov 30): the headline's "came" needs its one qualification in the deck: where the money went, and that it was still held
        nl = len([x for x in g if a <= x[0] <= b])
        jn = sorted({re.search(r'given to ([A-Z][A-Z ]+?) by ', r['words']).group(1).title() for r in held_r if r['usd']})
        assert len(jn) == 1
        # round 10: the headline now names the committee as the route; the deck says who gave and that it was still held
        who = ('The %s came from one person, in %s %s; %s still held it on Oct. 14 (its next report is public from %s).'
               % (usd(s), word_n(nl), 'gift' if nl == 1 else 'gifts', jn[0], dfmt(held_r[0]['status'].split(':', 1)[1]).replace(' ', '\u00a0')))
    elif people_w == 1:
        who = 'The %s came from one person.' % usd(s)
    elif people_w == npeople:
        who = 'All %d people who listed Anthropic as employer or occupation gave in that window' % npeople
        # reader 9 #15 (Nov 30): a gift outside the window sits on the chart beside "all ... gave in that window": say it
        outg = sorted((d, v) for d, v, *_ in g if not (a <= d <= b))
        if outg:
            who += (' (%s, %s, fell outside it)' % ('one gift' if len(outg) == 1 else '%s gifts' % word_n(len(outg)),
                                                    ' and '.join('%s on %s' % (usd(v), dfmt(d)) for d, v in outg)))
    else:
        who = '%d of the %d people who listed Anthropic as employer or occupation gave in that window.' % (people_w, npeople)
    deck = who + (across if across else ('.' if not who.endswith('.') else '')) + route_deck
    # reader 7 #10 (Nov 30): say what the window falls near, only from this timeline's own events (his acts and the ad naming him);
    # never an outside date (DESIGN_NOTE round 8)
    # reader 11 #6, DESIGN_NOTE round 12: the deck carries the finding and its one qualification (no event drawn falls on that day or
    # in the window); the day counts and the near-gift sentence go to the note under the chart
    if near_txt.startswith('No other event drawn'):
        near_first, near_rest = near_txt.split('. ', 1)
        near_first += '.'
    else:
        near_first, near_rest = near_txt, ''
    # DESIGN_NOTE round 11 (reader 10 #3): every gift outside the window that falls within three days of an event drawn here is named,
    # with its distance, computed (Crawford: AnthroPAC's $1,000 two days before his bill; an employee's $3,500 the day after Buchanan)
    near_deck, near_gift_note = _near_gifts(u, money, evs, a, b, ctx.get('where', {}))
    deck += ' ' + near_first + ' ' + near_deck
    near_note = (near_rest + ' ' + near_gift_note).strip()
    # round 23: the deck's count of near gifts equals the computation, and each gift it names is told in the note
    _n = len(re.findall(r'\([A-Z][a-z]+\.? \d+, \d{4}\) came ', near_gift_note))
    assert (_n == 0) == near_deck.startswith('No gift'), (near_deck, near_gift_note)
    assert _n == 0 or all(gv in near_gift_note for gv in re.findall(r'\$\d[\d,]*\d', near_deck)), (near_deck, near_gift_note)
    # reader 7 #21 (Nov 30): the AI OVERWATCH Act is named here before its own card explains it: say what it does, from its bill row
    # story reader 17 #23 (round 18): the date in the sentence, the card pointer alone in the brackets
    ow_card = ctx.get('where', {}).get(('bill_lobbying', u), 8)
    for _which in ('deck', 'note'):
        _s = deck if _which == 'deck' else near_note
        if re.search(r'the AI OVERWATCH Act \([^)]+\)', _s):
            ow = D.one('lobbying', 'bills', row_id='LB-BL031')
            assert ow['unit'] == u and 'licence before certain integrated circuits (advanced AI chips) are exported' in ow['words']
            _s = re.sub(r'the AI OVERWATCH Act \(([^)]+)\)', lambda m: 'his AI OVERWATCH Act on %s, a bill to license exports of advanced AI chips (card %d),'
                        % (m.group(1), ow_card), _s, count=1)
            for _p in '.;)':      # the appositive's closing comma, unless the sentence or clause ends there
                _s = _s.replace('(card %d),%s' % (ow_card, _p), '(card %d)%s' % (ow_card, _p))
            if _which == 'deck':
                deck = _s
            else:
                near_note = _s
            break
    left = []
    if pac:
        left.append('AnthroPAC’s %s' % ' and '.join('%s (%s)' % (usd(r['usd']), dfmt(r['date'])) for r in pac))
    # story readers 24 #4 and 25 #8 (round 26, rule 4): the groups' side was used here before card 19 defines it, and ARI's PAC stood apart
    # from the phrase: the groups' items are one item, led by the side's name; its definition (card 19's words) at its first use
    grp = []
    if ari:
        _to = lambda r: 'his joint fundraising committee' if re.search(r'to [A-Z ]*(VICTORY|FUND)[A-Z ]* on ', r['words']) else 'his campaign'
        grp.append('ARI’s PAC’s %s' % ' and '.join('%s (%s, to %s)' % (usd(r['usd']), dfmt(r['date']), _to(r)) for r in ari))
    # story reader 19 #18 (round 20): card 19 counts the groups' lobbyists' gifts to him; the reader met them first there
    import cards_money2 as _M2
    gl = [r[3] for r in _M2._side_rows(u)[0] if r[0] == 'network' and r[1] == 'Lobbyists at their firms']
    assert len(gl) == 1
    if gl[0] > 0.005:
        # story reader 20 #3 (round 21): which groups: the policy groups Open Philanthropy has funded, counted apart on card 19 (rows LOB030, LOB034)
        # number reader 21 (round 22): $1,000 of Mast's came via Open Philanthropy Action Fund's firm, not a policy group's: each client
        # named from the rows, with its amount; the firms' own PACs are in the sum (rule RUL005: filer type "organization")
        _CL = {'FUTURE OF LIFE INSTITUTE': 'the Future of Life Institute', 'OPEN PHILANTHROPY ACTION FUND': 'Open Philanthropy Action Fund',
               'AMERICANS FOR RESPONSIBLE INNOVATION': 'ARI', 'CENTER FOR AI SAFETY ACTION FUND': 'the Center for AI Safety Action Fund'}
        _g = [r for r in D.rows('money', 'lobbyist_gifts', unit=u, kind='lobbyist_gift', side='network', status='found') if r['rule_firm'] == 'counted']
        _by = {}
        for r in _g:
            _by[_CL[r['client'].strip()]] = _by.get(_CL[r['client'].strip()], 0) + D.num(r['usd'])
        assert abs(sum(_by.values()) - gl[0]) < 0.005, (u, _by, gl[0])
        _pac = any(r['filer_type'] == 'organization' for r in _g)
        # story reader 22 #13 (round 23): no parentheses inside parentheses
        # story readers 25 #8 and 26 #6 (round 27, rule 4): the paragraph was dense with brackets; the groups' lobbyists' money is one sum,
        # "firms they hired" (the side as card 19 defines it: Open Philanthropy, the groups it has funded and their action funds, so Open
        # Philanthropy Action Fund's firm is among them; number reader 21's point holds), the client split stays in the rows
        assert set(_by) <= {'the Future of Life Institute', 'Open Philanthropy Action Fund', 'ARI', 'the Center for AI Safety Action Fund'}
        grp.append('%s from lobbyists%s of firms they hired' % (usd(gl[0]), ' and PACs' if _pac else ''))
    if lob:
        # round 8: Crawford's lobbyists' gifts are two cards on now (lobby_committee); the number is computed
        left.append('%s from %s at firms Anthropic hired (card %d)' % (usd(sum(D.num(r['usd']) for r in lob)),
                                                                        'a lobbyist' if len(lob) == 1 else '%s lobbyists' % word_n(len(lob)),
                                                                        ctx.get('where', {}).get(('lobby_committee', u)) or ctx.get('where', {}).get(('bill_lobbying', u), 0)))
    if grp:
        _wh = ctx.get('where', {})
        _c19 = _wh.get(('every_side_three', 'all'), 19)
        _first = min((_wh[('in_order', k)], k) for k in D.UNITS if ('in_order', k) in _wh)[1] if any(('in_order', k) in _wh for k in D.UNITS) else u
        _def = ('Open Philanthropy, the policy groups it has funded and their action funds; card %d' % _c19) if _first == u else 'card %d' % _c19
        left.append('on the groups’ side (%s), not either company’s: %s' % (_def, ' and '.join(grp)))
    # reader 12 #18 (Nov 30): a gift the near-event sentence already named is not given again in full in the list below it
    left = [('that AnthroPAC gift' if x.startswith('AnthroPAC’s ') and x[len('AnthroPAC’s '):] in near_note else x) for x in left]
    # DESIGN_NOTE round 16 (reader 15 #7): the reader meets both sides where the reader meets the chairman: Nvidia's side for him, counted
    # as card 19 counts it, beside Anthropic's side counted the same way (build check: one sentence holds both figures)
    import cards_money2 as M2
    sf = M2.side_for(u)
    nv_parts = []
    if sf['nv_lob'] > 0.005:
        # number reader 21 (round 22): the firms' own PACs are in this sum where the rows hold one (filer type "organization"; rule RUL005)
        _npac = any(r['filer_type'] == 'organization' for r in D.rows('money', 'lobbyist_gifts', unit=u, kind='lobbyist_gift', side='nvidia', status='found')
                    if r['rule_firm'] == 'counted')
        nv_parts.append('%s from %s %s firms it hired' % (usd(sf['nv_lob']), 'a lobbyist' if sf['nv_lob_items'] == 1 else 'lobbyists',
                                                          'and PACs of' if _npac else 'at'))
    if sf['nv_trade'] > 0.005:
        nv_parts.append('%s from %s trade groups’ PACs' % (usd(sf['nv_trade']), word_n(sf['nv_trade_groups'])))
    assert nv_parts and abs(sf['nv_lob'] + sf['nv_trade'] - sf['nv']) < 0.005
    # round 16 look: one part is named without repeating the amount ("$2,875 ($2,875 from ...)" on card 10)
    if len(nv_parts) == 1:
        nv_txt = '%s, all from %s (its employees and PAC nothing)' % (usd(sf['nv']), nv_parts[0].split(' from ', 1)[1].replace(
            'a lobbyist at firms it hired', 'a lobbyist at a firm it hired'))
    else:
        nv_txt = '%s (%s; its employees and PAC nothing)' % (usd(sf['nv']), ' and '.join(nv_parts))
    # reader 16 #8 (round 17): both sides in one short sentence; the note in two labelled parts, timing and money
    # story readers 25 #8 and 26 #6 (round 27, rule 4): both sides' totals and the one fact a reader needs (Nvidia's employees and PAC gave
    # nothing); the parts of each side are card 19's table
    assert nv_txt.startswith(usd(sf['nv'])) and 'its employees and PAC nothing' in nv_txt
    both = ('Both sides for him, counted as on card %d: Anthropic’s side %s; Nvidia’s side %s, none of it from its employees or PAC.' % (
        ctx.get('where', {}).get(('every_side_three', 'all'), 19), usd(sf['ant']), usd(sf['nv'])))
    money_note = ((('' if route_in_deck else went(u, jfc_card=ctx.get('where', {}).get(GLOSS_FIRST['jfc']), window=(jw, s) if a != b else None)) + (
        ' Not in the running total: %s.' % '; '.join(left) if left else '')).strip() + ' ' + both).strip()
    body = ('<div class="box chart">' + svg + leg + '</div>' +
            '<div class="note"><b>Timing.</b> %s</div><div class="note" style="margin-top:4px"><b>The money.</b> %s</div>' % (
                e_(near_note), e_(money_note)))
    return card(ctx, '%s: the gifts in order' % W['short'], hl, body, deck, nxt=ctx.get('nxt'))


def _clause(e, u=None, where=None):
    """A past-tense clause for an event of a chairman's timeline (his acts, and the ad naming him), from its label, with its date."""
    lab = e['label']
    when = dfmt(e['date'], False)
    if e['tag'] == 'vote' and not lab.startswith('Foreign Affairs'):
        m = re.match(r'(\w+) approves (the .+?) \((H\.R\. \d+)\), (.+)$', lab)
        assert m, lab
        return 'his committee approved his %s (%s, %s)' % (m.group(2)[4:], when, m.group(4))
    if e['tag'] == 'vote':
        m = re.match(r'Foreign Affairs approves (the .+?) \((H\.R\. \d+)\), \d+–\d+$', lab)
        assert m, lab
        if u and u != 'mast':
            # reader 8 #5 (Nov 30): the bill and why a Foreign Affairs vote counts for him, where the bill is first named
            br = [r for r in D.rows('lobbying', 'bills', unit=u, kind='bill_role') if r['bill'] == m.group(2)]
            assert len(br) == 1 and br[0]['plain_words'], (u, m.group(2))
            role = 'sponsors' if br[0]['role'] == 'sponsor' else 'cosponsors'
            card_n = (where or {}).get(('bill_lobbying', u))
            pw = br[0]['plain_words']
            what = ('to restrict exports of ' + pw[len('export restrictions on '):]) if pw.startswith('export restrictions on ') else 'on ' + pw
            # reader 9 #10, DESIGN_NOTE round 10: why a Foreign Affairs vote counts for him, once; reader 10 #9 (Nov 30): the gloss is its
            # own sentence (_near adds it on its first card), so this clause stays short
            fa = 'Foreign Affairs' if ('in_order', u) == GLOSS_FIRST['fa_chip'] else 'Foreign Affairs (Mast’s committee; card %d)' % (
                (where or {}).get(GLOSS_FIRST['fa_chip'], 0))
            # number reader 14 (round 15): card 11 does not print the vote's date; the pointer is dropped
            return ('%s approved %s, which he %s, %s (%s)' % (fa, m.group(1), role, what, when))
        return 'Foreign Affairs approved %s (%s)' % (m.group(1), when)
    if e['tag'] == 'adrun':
        assert lab.startswith('Ad naming him runs'), lab
        return 'the ad naming him began to run (%s)' % when
    if e['tag'] == 'hearing':
        m = re.match(r'(.+?) testifies at his committee$', lab)
        assert m, lab
        who = m.group(1)
        if who == 'Ben Buchanan':
            # reader 8 #6 (Nov 30): introduce him where he is first named, as he describes himself (row TS-crawford-buchanan)
            rb = [r for r in D.rows('committees', 'testimony') if r['row_id'] == 'TS-crawford-buchanan']
            assert len(rb) == 1 and 'an outside advisor to AI and cybersecurity companies, such as Anthropic' in rb[0]['words']
            # reader 10 #8 (Nov 30): introduced once, here, with the title the witness list gives him (card 16 points back)
            assert 'listed as "Dmitri Alperovitch Assistant Professor, Johns Hopkins School of Advanced International Studies"' in rb[0]['words']
            # reader 15 #20 (round 16): his spelling, said once where his words first appear (the post's own word is "adviser")
            # story reader 17 #13 (round 18): the aside on his spelling is dropped; the quotation shows it
            # story readers 18 #8 and 19 #9 (round 20): the description sat inside the day count; it follows as its own sentence (BUCHANAN_WHO)
            who = 'Ben Buchanan'
        return '%s testified at his committee (%s)' % (who, when)
    if e['tag'] == 'ownletter':
        return 'he and his committee’s senior minority member wrote to Huang (%s)' % when
    if e['tag'] == 'summons':
        assert lab.startswith('First joint letter to Huang'), lab
        # number reader 8 (Nov 30): the days run to the release; say so, with the letter's own date (rows SU-20261105-letter, -20261104-letter-pdf)
        su = {r['row_id']: r for r in D.rows('committees', 'summons')}
        assert e['date'] == su['SU-20261105-letter']['date'] and '(letter dated Nov 4)' in su['SU-20261105-letter']['words']
        return 'the chairmen released their first joint letter to Huang (%s; it is dated %s)' % (when, dfmt(su['SU-20261104-letter-pdf']['date'], False))
    if e['tag'] == 'bill':
        m = re.match(r'(Introduces|Original cosponsor|Cosponsors) (the .+?) \(H\.R\. \d+\)$', lab)
        assert m, lab
        return ({'Introduces': 'he introduced %s', 'Original cosponsor': 'he became an original cosponsor of %s',
                 'Cosponsors': 'he cosponsored %s'}[m.group(1)] % m.group(2)) + ' (%s)' % when
    raise AssertionError('no clause for %s %s' % (e['tag'], lab))


NEAR_DAYS = 3      # "within a few days" (DESIGN_NOTE round 11)


def _short(e, u=None, brief=False):
    """A short past-tense phrase for a drawn event, for the near-gift sentence. brief (round 26, story readers 24 #8 and 25 #9): a
    report is named by the bills it names, without which of the quarter's reports it was (the note's long clause)."""
    lab = e['label']
    if e['tag'] == 'bill':
        m = re.match(r'(Introduces|Original cosponsor|Cosponsors) (the .+?) \((H\.R\. \d+)\)$', lab)
        return ('he introduced %s' if m.group(1) == 'Introduces' else 'he cosponsored %s') % m.group(2)
    if e['tag'] == 'vote':
        m = re.match(r'(\w+(?: \w+)?) approves (the .+?) \((H\.R\. \d+)\), (.+)$', lab)
        return ('Foreign Affairs approved %s' if m.group(1) == 'Foreign Affairs' else 'his committee approved %s') % m.group(2)
    if e['tag'] == 'hearing':
        m = re.match(r'(.+?) testifies at his committee$', lab)
        return ('%s testified at his committee' % m.group(1).split()[-1]) if m else lab[0].lower() + lab[1:]
    if e['tag'] == 'adrun':
        return 'the ad naming him began to run'
    if e['tag'] == 'summons':
        return 'the chairmen released a letter to Huang'
    if e['tag'] == 'ownletter':
        return 'he wrote to Huang'
    # number reader 16 (round 17): the check runs over every drawn mark, Anthropic's lane too
    if e['tag'] == 'lobbying':
        qy, qn = re.match(r'(\d{4}) Q(\d) report', lab).groups()
        span = {'1': 'Jan.–Mar.', '2': 'Apr.–June', '3': 'July–Sept.', '4': 'Oct.–Dec.'}[qn]
        # DESIGN_NOTE round 18 (story reader 17 #4, number reader 17): the report names its own bill, from the rows of the report posted
        # first that quarter, so no later clause can bind it to another bill
        if u:
            first = [r for r in D.rows('lobbying', 'reports_naming_bills', unit=u, side='anthropic', status='found')
                     if r['year'] == qy and r['quarter'][-1] == qn and r['posted'][:10] == e['date']]
            assert first, (u, lab, e['date'])
            names = sorted({r['bill_title'].replace(' of 2025', '') for r in first})
            nm = ' and the '.join(names)
            if brief:
                # round 26 look: "the A and the B and the C" read as a run-on; a list
                nmb = names[0] if len(names) == 1 else ', the '.join(names[:-1]) + (',' if len(names) > 2 else '') + ' and the ' + names[-1]
                return 'a lobbying report for Anthropic naming the %s was posted' % nmb
            return ('a lobbying report for Anthropic naming the %s, the first of its reports for %s %s to name a bill of his, was posted'
                    % (nm, span, qy))
        return 'the first of Anthropic’s lobbying reports for %s %s that name a bill of his was posted' % (span, qy)
    if e['tag'] == 'event' and re.match(r'Anthropic gives (the group|it) \$\d+M', lab):
        # a noun phrase (the banned-phrase check refuses "Anthropic gave", which elsewhere counted employees' money as the company's)
        m = re.match(r'Anthropic gives (?:the group|it) (\$\d+M)( more)?$', lab)
        return 'Anthropic’s %s%s gift to Public First Action' % ('second ' if m.group(2) else '', m.group(1))
    if e['tag'] == 'tvrun':
        return 'the group’s TV spots began to run'
    raise AssertionError(lab)


def letter_subject(r):
    """Round 23 (number reader 22): a letter's subject as its row words it from the letter's own text (DESIGN_NOTE round 22 rule 2); the
    cards print this, never a typed gloss."""
    m = re.search(r' (?:about|on) ((?:the possible use|Nvidia).+?)\.$', r['words'])
    assert m, r['words']
    return m.group(1).replace("'", '’')   # the rows keep straight apostrophes; the cards print curly ones


def _near_gifts(u, money, evs, a, b, where):
    # number reader 16 (round 17): every mark the chart draws (his lane and Anthropic's), not only his own events
    mine = [e for e in evs if e['lane'] in ('him', 'anth')]
    # a TV run that starts with the online ad is one start, said once
    _ad = {e['date'] for e in mine if e['tag'] == 'adrun'}
    mine = [e for e in mine if not (e['tag'] == 'tvrun' and e['date'] in _ad)]
    who = {'emp': 'an employee’s', 'jfc': 'an employee’s', 'pac': 'AnthroPAC’s', 'netpac': 'ARI’s PAC’s', 'lob': 'a lobbyist’s'}
    parts = []
    # DESIGN_NOTE round 16 (reader 15 #8): every gift drawn is checked (the window's too), and the result is said on all three cards
    for d, v, k in sorted(money):
        near = []
        for e in sorted(mine, key=lambda e: e['date']):
            gap = M.days_between(min(d, e['date']), max(d, e['date'])) - 1
            if gap <= NEAR_DAYS:
                rel = 'the same day as' if gap == 0 else '%s %s' % ('a day' if gap == 1 else '%s days' % word_n(gap), 'after' if e['date'] < d else 'before')
                near.append((rel, _short(e, u, brief=True), dfmt(e['date'], False)))
        if near:
            # DESIGN_NOTE round 18 (story reader 17 #4): one sentence per gift; each event its own clause with its own date, in date order,
            # every bill named (no "that bill", which bound a report's bill to the committee's vote on another)
            if len(near) == 1:
                rel, ph, dd = near[0]
                parts.append('%s %s (%s) came %s %s (%s).' % (who[k], usd(v), dfmt(d), rel, ph, dd))
            else:
                parts.append('%s %s (%s) came within %s days of %s events drawn here: %s.' % (
                    who[k], usd(v), dfmt(d), word_n(NEAR_DAYS), word_n(len(near)), '; '.join('%s (%s)' % (ph, dd) for _, ph, dd in near)))
    # story reader 22 #7 (round 23): the result goes into the deck on all three gift cards in one form (cards 7 and 10 had it only in the
    # note, card 14's two gifts only in the small print); the per-gift sentences stay in the note. Returns (deck sentence, note text).
    # story reader 23 #6 (round 24): a gift and a mark that look close at the chart's scale but pass the test: the nearest such pair
    # within a week is named with both dates, on every gift card alike
    miss = []
    for d, v, k in sorted(money):
        for e in mine:
            gap = M.days_between(min(d, e['date']), max(d, e['date'])) - 1
            if NEAR_DAYS < gap <= 7:
                miss.append((gap, d, v, k, e))
    miss_note = ''
    if miss:
        gap, d, v, k, e = min(miss, key=lambda x: (x[0], x[1]))
        _e = _short(e, u, brief=True)
        miss_note = ('The nearest pair beyond the test is %s days apart: %s %s came on %s, and %s on %s.'
                     % (word_n(gap), who[k], usd(v), dfmt(d), _e, dfmt(e['date'], False)))
        assert re.search(r' (was|were|is|are|approved|approves|introduced|introduces|testified|testifies|wrote|signed|ran|began|announced|gave|named|posted)\b', _e), _e
    if not parts:
        # story reader 23 #4 (round 24): why three days: one clause, the same on the three gift cards
        return 'No gift falls within %s days of an event drawn here (the test used on each chairman’s card).' % word_n(NEAR_DAYS), miss_note
    gifts = [('%s %s' % (who[k], usd(v))) for d, v, k in sorted(money) if any(p.startswith('%s %s (%s)' % (who[k], usd(v), dfmt(d))) for p in parts)]
    assert len(gifts) == len(parts), (gifts, parts)
    if len(parts) == 1:
        head = 'One gift, %s, falls within %s days of an event drawn here, the test used on each chairman’s card (note below).' % (gifts[0], word_n(NEAR_DAYS))
    else:
        head = '%s gifts, %s, fall within %s days of events drawn here, the test used on each chairman’s card (note below).' % (word_n(len(parts)).capitalize(), and_list(gifts), word_n(NEAR_DAYS))
    note = ' '.join(p[0].upper() + p[1:] for p in parts)
    assert 'that bill' not in note, note
    if miss_note:
        note += ' ' + miss_note
    return head, note


def _near(evs, a, b, u=None, where=None):
    """What a gift window falls near: his own events (lane him) and the ad naming him, from the timeline's rows; and the events named."""
    mine = [e for e in evs if (e['lane'] == 'him' or e['tag'] == 'adrun')]
    inside = [e for e in mine if a <= e['date'] <= b]
    # number reader 16 (round 17): "none of the events drawn ... falls in the window" covers Anthropic's lane too: checked here
    if not inside:
        assert not [e for e in evs if e['lane'] == 'anth' and a <= e['date'] <= b], [(e['date'], e['label']) for e in evs if e['lane'] == 'anth' and a <= e['date'] <= b]
    if inside:
        return ('In the window: %s.' % '; '.join(_clause(e, u, where) for e in sorted(inside, key=lambda e: e['date'])), inside)
    bef = max((e for e in mine if e['date'] < a), key=lambda e: e['date'], default=None)
    aft = min((e for e in mine if e['date'] > b), key=lambda e: e['date'], default=None)
    parts = []
    one = a == b
    if bef:
        parts.append('%s %d days after %s' % ('came' if one else 'began', M.days_between(bef['date'], a) - 1, _clause(bef, u, where)))
    if aft:
        parts.append('%s%d days before %s' % ('' if one else 'ended ', M.days_between(b, aft['date']) - 1, _clause(aft, u, where)))
    # number reader 8 (Nov 30): other things happened in the window (an unrelated bill of Mast's, say); the claim is about what is drawn
    # reader 8 #18 (Nov 30): "it began" could be read as the timeline; the clause says the window (or the day)
    # reader 9 #15 (Nov 30): one long chain with two dates; split it in two sentences
    # reader 11 #6, DESIGN_NOTE round 12: the deck keeps the first sentence (the qualification); the day counts go to the note under the
    # chart, where "It" would be unclear: name the day or the window
    # story reader 23 #4 (round 24): the window is itself marked on the chart: "no other event"
    txt = (('No other event drawn on this timeline falls on that day. That day %s.' if one else
            'No other event drawn on this timeline falls in the window. The window %s.') % ' and '.join(parts))
    if any(x and x['label'].startswith('Ben Buchanan testifies') for x in (bef, aft)):
        txt += ' ' + BUCHANAN_WHO
    # reader 14 #16 (round 15): a lobbying report drawn in Anthropic's lane can sit nearer the window than any of his own events
    # (Mast: the first posting of Anthropic's reports for Jan.-Mar. 2026, Apr 19, ten days before his window); name the nearest mark
    lob = max((e for e in evs if e['lane'] == 'anth' and e['tag'] == 'lobbying' and e['date'] < a), key=lambda e: e['date'], default=None)
    if lob and (not bef or lob['date'] > bef['date']):
        qy, qn = re.match(r'(\d{4}) Q(\d) report', lob['label']).groups()
        span = {'1': 'Jan.–Mar.', '2': 'Apr.–June', '3': 'July–Sept.', '4': 'Oct.–Dec.'}[qn]
        txt += (' The nearest mark drawn before %s is the first of Anthropic’s lobbying reports for %s %s that name a bill of his, '
                'posted %s, %d days before.' % ('that day' if one else 'the window', span, qy, dfmt(lob['date'], False),
                                               M.days_between(lob['date'], a) - 1))
    if u and ('in_order', u) == GLOSS_FIRST['fa_chip'] and 'Foreign Affairs approved' in txt:
        txt += ' ' + fa_chip_gloss()
    return (txt, [x for x in (bef, aft) if x])


# DESIGN_NOTE round 10: one gloss table. Each term is spelled out and explained once, on the card named in GLOSS_FIRST; every other
# card uses the short form. build_cards.check_glosses() refuses a post where the long form is on another card, or where a card
# before the first one uses the term.
ACTION_FUND_CLIENTS = ('OPEN PHILANTHROPY ACTION FUND', 'CENTER FOR AI SAFETY ACTION FUND, INC.')


def action_funds_gloss():
    """The two action funds whose lobbying reports name the chairmen's bills, and each one's tie to Open Philanthropy, from the rows."""
    rel = D.one('ads', 'key_links', row_id='AK-KEY-op-related')['words']
    assert 'Open Philanthropy Action Fund' in rel and 'Cari Tuna is president of it and of the Action Fund' in rel
    cais = D.one('ads', 'grants', row_id='AK-GR-cais-total')
    n_cais = int(re.search(r'in (\d+) awards', cais['words']).group(1))
    return ('the Open Philanthropy Action Fund, a related organization with the same president, and the Center for AI Safety Action '
            'Fund (Open Philanthropy’s $%.1fM in %d awards, %s–%s, went to the Center for AI Safety itself)'
            % (D.num(cais['usd']) / 1e6, n_cais, cais['date'][:4], cais['end_date'][2:4]))


def fa_chip_gloss():
    """Why the chip bills are voted in Foreign Affairs: every chip-export bill of the three that a report names was referred there."""
    chip = [b for k in D.UNITS for b in M.chip_bills(k)]
    rows = {r['bill']: r for k in D.UNITS for r in D.rows('lobbying', 'bills', unit=k)}
    other = {'H.R. 9340', 'H.R. 9624'}     # the Ratepayer Protection Act and the Intelligence Authorization Act: not chip-export bills
    assert all('Foreign Affairs Committee' in rows[b['bill']]['committees'] for b in chip if b['bill'] not in other)
    assert all('Foreign Affairs' not in rows[b]['committees'] for b in other if b in rows)
    return GLOSS_LONG['fa_chip'] + ', Mast’s committee.'


GLOSS_LONG = {'fa_chip': 'The House referred every chip-export bill here to Foreign Affairs',
              'funds': 'the Open Philanthropy Action Fund, a related organization with the same president',
              'ari': 'Americans for Responsible Innovation (ARI)',
              'cri': 'the Center for Responsible Innovation (CRI)',
              'jfc': 'which split money among several committees'}     # reader 11 #5: glossed on its first card, the lead
GLOSS_TERM = {'fa_chip': r'chip bills sit|chip-export bill here', 'funds': r'[Aa]ction [Ff]und', 'ari': r'\bARI\b', 'cri': r'\bCRI\b',
              'jfc': r'joint fundraising committee'}
GLOSS_FIRST = {'fa_chip': ('in_order', 'moolenaar'), 'funds': ('circle', 'all'), 'ari': ('the_ads', 'all'), 'cri': ('circle', 'all'),   # ari: round 21 (the ads card comes first)
               'jfc': ('lead_three', 'all')}


def and_list(xs):
    """'a', 'a and b', 'a, b and c' (round 21)."""
    xs = list(xs)
    assert xs
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def word_n(n):
    return {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six'}.get(n, str(n))


# story readers 18 #8 and 19 #9 (round 20): Buchanan introduced in a sentence of its own, after the day count (row TS-crawford-buchanan)
# story readers 24 #8 and 25 #9 (round 26, rule 4): card 14's Timing was 12-13 lines; his listing is card 16's (it prints it whole), his
# words stay here, where he is first named
BUCHANAN_WHO = 'Buchanan calls himself “an outside advisor to AI and cybersecurity companies, such as Anthropic”.'


def went(u, named=None, jfc_card=None, window=None):
    """Where the gifts went, from where_it_went.tsv and employee_totals.tsv (reader 1: say what a joint fundraising committee is).
    named: the amount the sentence before named (reader 2: do not repeat it; 'It went to ...')."""
    t = D.total(u)
    rows = [r for r in D.rows('money', 'where_it_went', unit=u, kind='jfc_reach')]
    jfc_in = sum(D.num(r['usd']) for r in rows)
    names = sorted({re.search(r'given to ([A-Z][A-Z ]+?) by ', r['words']).group(1).title() for r in rows if r['usd']})
    assert len(names) <= 1, names
    # reader 8 #19 (Nov 30): the term is explained once, on the givers card; here a pointer to it (or the old gloss where no card holds it)
    # number reader 9 (Nov 30): the pointer sits on the term, not on the committee's name (card 4 does not print the name or the amount)
    jfc = 'his joint fundraising committee' + (' (defined on card %d)' % jfc_card if jfc_card else '') + (', %s' % names[0] if names else '')
    gloss = '' if jfc_card else 'A joint fundraising committee raises money and splits it among the committees it serves.'
    held = [r for r in rows if r['status'].startswith('not_public')]
    if held:
        h = sum(D.num(r['usd']) for r in held)
        due = dfmt(held[0]['status'].split(':', 1)[1])
        assert all(r['status'] == held[0]['status'] for r in held)
        subj = 'It' if named is not None and abs(named - h) < 0.005 else 'The %s' % usd(h)
        return ('%s went to %s, which still held it on Oct. 14; its next report, public from %s, will show where it goes. %s' % (subj, jfc, due, gloss)).strip()
    found = [r for r in rows if r['status'] == 'found']
    if found:
        reached = D.num(t['jfc_reached_own_committees_usd'])
        # story reader 19 #14 (round 20): when all of it came in the headline's window, say it is part of the window's sum
        part = ('%s of the window’s %s' % (usd(jfc_in), usd(window[1]))) if window and abs(window[0] - jfc_in) < 0.005 else usd(jfc_in)
        return ('%s went to %s; %s of that reached his campaign and his PAC by Oct. 14. %s' % (part, jfc, usd(reached), gloss)).strip()
    return 'All %s went straight to his campaign.' % usd(t['usd'])


# ------------------------------------------------------------------ the list card
def the_list(u, ctx):
    """The text version of the timeline: gifts grouped in bursts (gaps of at most 7 days), his own bill and its votes, the
    hearing, the lobbying reports by quarter, the group's money and ads, the letters."""
    g = sorted(D.gifts(u))
    evs = E.all_events(u)
    starts = [g[0][0]] + [e['date'] for e in evs if e['tag'] == 'hearing']
    t0 = min(starts)[:8] + '01'
    items, run = [], 0.0
    bursts = []
    for d, v, p, c, k in g:
        if bursts and (M.D2(d) - M.D2(bursts[-1][-1][0])).days <= 7:
            bursts[-1].append((d, v, p, c, k))
        else:
            bursts.append([(d, v, p, c, k)])
    for b in bursts:
        run += sum(x[1] for x in b)
        ppl = len({x[2] for x in b})
        cs = sorted({x[3].title().replace('For ', 'for ') for x in b})
        jfc = any('joint' in x[4] for x in b)
        if len(b) == 1:
            txt = 'A gift to %s' % cs[0]
        else:
            txt = '%d gifts from %d %s, to %s' % (len(b), ppl, 'person' if ppl == 1 else 'people', ' and '.join(cs))
        items.append(dict(date=b[0][0], date2=b[-1][0], cls='anthring' if jfc else 'anth', tag=('gift', 'anth'), text=txt,
                          val=usd(sum(x[1] for x in b)), sub='total %s' % usd(run)))
    ads = [e for e in evs if e['tag'] in ('adrun', 'tvrun')]
    for e in evs:
        if e['date'] < t0 or e['tag'] in ('adrun', 'tvrun') or (e['lane'] == 'nv' and e['tag'] != 'summons'):
            continue
        if e['tag'] == 'bill' and not e['label'].startswith('Introduces'):
            continue
        items.append(dict(date=e['date'], cls='' if e['lane'] == 'him' else ('nv' if e['lane'] == 'nv' else 'pfa'),
                          tag=({'summons': 'letters', 'hearing': 'hearing', 'lobbying': 'lobbying', 'event': 'group'}.get(e['tag'], e['tag']),
                               'anth' if e['lane'] == 'anth' else ('nv' if e['lane'] == 'nv' else '')),
                          text=e['text'].replace("'", '’'), val='', sub=''))
    if ads:
        on = [e for e in ads if e['tag'] == 'adrun']
        tv = [e for e in ads if e['tag'] == 'tvrun']
        txt = 'Public First Action’s ad naming him runs online%s%s.' % (' to %s' % dfmt(on[0]['end'], False) if on else '',
                                                                       ', with TV spots scheduled to %s' % dfmt(tv[0]['end'], False) if tv else '')
        items.append(dict(date=min(e['date'] for e in ads), cls='pfa', tag=('ad', 'anth'), text=txt, val='', sub=''))
    for r in D.rows('money', 'anthropac', unit=u, kind='anthropac_gift', status='found'):
        items.append(dict(date=r['date'], cls='anth', tag=('PAC', 'anth'), text='AnthroPAC, Anthropic’s own political committee', val=usd(r['usd']), sub=''))
    for r in D.rows('money', 'lobbyist_gifts', unit=u, kind='lobbyist_gift', side='anthropic', status='found'):
        items.append(dict(date=r['date'], cls='anth', tag=('lobbyist', 'anth'), text='A lobbyist at a firm Anthropic hired', val=usd(r['usd']), sub=''))
    items.sort(key=lambda x: x['date'])
    li = []
    for it in items:
        d2_ = it.get('date2')
        if d2_ and d2_ != it['date']:
            ds = M.span_text(it['date'], d2_)
        else:
            ds = dfmt(it['date'])
        tg = '<span class="tg %s">%s</span>' % (it['tag'][1], e_(it['tag'][0]))
        v = '<span class="v">%s<small>%s</small></span>' % (it['val'], it['sub']) if it['val'] else '<span></span>'
        li.append('<li class="%s"><span class="d">%s</span><span class="x">%s%s</span>%s</li>' % (it['cls'], ds, tg, e_(it['text']), v))
    body = '<div class="box"><ul class="feed">%s</ul></div>' % ''.join(li)
    return card(ctx, 'The record, in order', 'Every gift and every dated step, one row each', body,
                'The timeline before this, as text. Gifts days apart are grouped; the running total is in grey.', nxt=ctx.get('nxt'))


def e_(s):
    return e(s)


# ------------------------------------------------------------------ how common
def how_common(u, ctx):
    W = D.WHO[u]
    tot = M.house_totals()
    me = tot[W['bioguide']]
    rank = 1 + sum(1 for v in tot.values() if v > me)
    zero = sum(1 for v in tot.values() if v == 0)
    hl = {}
    for k in D.UNITS:
        b = D.WHO[k]['bioguide']
        r = 1 + sum(1 for v in tot.values() if v > tot[b])
        hl[b] = '%s · #%d · %s' % (D.WHO[k]['short'], r, usd(tot[b]))
    svg = rank_strip(list(tot.items()), hl)
    nb = D.rows('money', 'rank_neighbours', unit=u)
    above = [r for r in nb if D.num(r['difference_usd']) > 0]
    below = [r for r in nb if D.num(r['difference_usd']) < 0]
    deck = ('Every member of the House, ranked by gifts from people who listed Anthropic as employer or occupation. %d received nothing. '
            '%d members sit within $5,000 above him and %d within $5,000 below.' % (zero, len(above), len(below)))
    hl_txt = 'Of 433 House members, %d received more from Anthropic employees than %s' % (rank - 1, W['short'])
    import re
    br = D.one('money', 'base_rates', kind='anthropac_base_rate')['words']
    m1 = re.search(r'committees of (\d+) of the (\d+) serving members, \$([\d,]+)', br)
    ari = D.one('money', 'base_rates', kind='ari_pac_base_rate')['words']
    m2 = re.search(r'campaign committees of (\d+) candidates, \$([\d,]+), (\d{4}-\d\d-\d\d) to (\d{4}-\d\d-\d\d)', ari)
    assert m1 and m2, 'base-rate rows changed shape'
    tiles = ('<div class="two" style="margin-top:9px"><div class="tile"><div class="tn anth">%s of %s</div><div class="tl">members of Congress paid by '
             'AnthroPAC, Anthropic’s own PAC ($%s)</div></div><div class="tile"><div class="tn net">%s</div><div class="tl">candidates paid by the PACs of '
             'ARI, a group Open Philanthropy has funded ($%s, %s–%s)</div></div></div>') % (
        m1.group(1), m1.group(2), m1.group(3), m2.group(1), m2.group(2), dfmt(m2.group(3)), dfmt(m2.group(4)))
    body = '<div class="box chart">' + svg + '</div>' + tiles
    return card(ctx, 'How common', hl_txt, body, deck, nxt=ctx.get('nxt'))
