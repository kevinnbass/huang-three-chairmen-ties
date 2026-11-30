"""Story cards: lead, summons, rivals, the ad, who paid, his bill, lobbying. Every number from the rows (data.py)."""
import collections, html, os, re
import data as D
import money_cards as M
import cards_core as C
import events as EV
from kit import *

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES_SRC = os.environ.get('NV13_FRAMES') or next((p for p in (os.path.join(os.path.dirname(HERE), 'research', 'nv13_frames'),
                                                                 os.path.expanduser('~/code/huang-three-chairmen-ties/research/nv13_frames'))
                                                        if os.path.isdir(p)), '')
# crop boxes (x0, y0, x1, y1) in the 640x390 saved frames: the player's black top band, its progress bar and, for Mast's
# frames, Google's sidebar from x=582 (looked at 2026-11-30)
# readers 16 #17 and 17 #18 (round 18): the player's "Skip Ad" button sat at the bottom right (from y=312 of the saved frame); the crop ends
# above it (looked at the uncropped pair: the button's top edge at about 298 px into the old crop; text and faces end above 290)
CROP = {'mast': (0, 14, 582, 308), 'moolenaar': (29, 14, 611, 308)}   # mast: the saved frame itself ends at x=582
def _src_summons():
    # number reader 4 (Nov 30): the span starts at the first letter's own date (Nov 4) and ends at the newest release in the indexes
    su = {r['row_id']: r for r in D.rows('committees', 'summons')}
    newest = re.search(r'newest (\d{4}-\d\d-\d\d)', su['SU-subpoena-none']['words']).group(1)
    a, b = su['SU-20261104-letter-pdf']['date'], newest
    assert a[:7] == b[:7]
    # reader 16 #14 (round 17): the filings' dates against the events' dates (Nov. 11, 22): each filed the next day, from the event rows
    ev = {r['row_id']: r for r in D.rows('ads', 'shared_events')}
    fd = [re.search(r"8-K of (\w+ \d+), 2026", ev[k]['words']).group(1) for k in ('AK-EV-2026-11-11', 'AK-EV-2026-11-22')]
    assert fd == ['Nov 12', 'Nov 23'] and [ev[k]['date'] for k in ('AK-EV-2026-11-11', 'AK-EV-2026-11-22')] == ['2026-11-11', '2026-11-22']
    return ('Sources: the three committees’ releases and letters, %s–%d, %s; Nvidia’s filings, each made the day after the event (Nov. 12 and '
            '23, 2026); The New York Times, Oct. 29, 2026.' % (dfmt(a, False), int(b[8:10]), a[:4]))


def tok(s):
    return s.split()


def words(stream, name, row_id):
    return D.one(stream, name, row_id=row_id)['words'].strip('"').replace('""', '"')


def quote_in(text, n=0):
    """The n-th passage in double quotes of a row's words."""
    q = re.findall(r'"([^"]{8,})"', text)
    return q[n] if len(q) > n else ''


def _re_s(pat, text):
    m = re.search(pat, text)
    if not m:
        raise LookupError('row text changed shape: %r' % pat)
    return m.group(1)


def W(u):
    return D.WHO[u]


# ------------------------------------------------------------------ 1. lead
def _cone_st(rid):
    """One committees statements row by id (found)."""
    rs = [r for r in D.rows('committees', 'statements') if r['row_id'] == rid]
    assert len(rs) == 1 and rs[0]['status'] == 'found', rid
    return rs[0]


def n_reports(u, side, bill=None):
    """Distinct lobbying reports (2025 on) filed for one side that name the member's bills (or one bill)."""
    return len({r['uuid'] for r in M.reports_naming(u, side, bill) if r['year'] >= '2025'})


def lead(u, ctx):
    w = W(u)
    t = D.total(u)
    tot, people, gifts = D.num(t['usd']), int(t['people']), int(t['gifts'])
    more = int(t['members_with_more'])
    pts = [('ink', 'On Nov. 12 he and two other chairmen told Nvidia’s Jensen Huang to sit for an interview or face a subpoena. Huang agreed to appear.')]
    if u == 'mast':
        pts.append(('', 'Lobbying reports filed for Anthropic named his chip-export bill %d times; Nvidia’s named it %d times.' % (
            n_reports(u, 'anthropic', 'H.R. 6875'), n_reports(u, 'nvidia', 'H.R. 6875'))))
        pts.append(('', 'A group Anthropic gave $40 million ran an online ad and TV spots praising him for backing chip export controls.'))
    elif u == 'moolenaar':
        pts.append(('', 'Anthropic’s co-founder testified before his committee and urged tighter limits on chip exports.'))
        pts.append(('', 'Anthropic’s lobbying reports named his chip bills %d times. A group it funds ran ads praising him.' % n_reports(u, 'anthropic')))
    else:
        lt = D.one('money', 'lobbyist_gifts', unit=u, kind='lobbyist_total', side='anthropic')
        pts.append(('', 'Lobbyists at two firms Anthropic hired gave %s to committees tied to him, the only one of the three they paid.' % usd(lt['usd'])))
        pts.append(('', 'Anthropic’s lobbying reports named chip bills he cosponsors %d times; Nvidia’s, %d.' % (n_reports(u, 'anthropic'), n_reports(u, 'nvidia'))))
    li = ''.join('<li class="%s">%s</li>' % (c, x) for c, x in pts)
    role = '%s (%s) · Chairman, %s' % (w['party'], w['district'], {'mast': 'House Foreign Affairs Committee', 'moolenaar': 'House Select Committee on the CCP',
                                                                   'crawford': 'House Intelligence Committee'}[u])
    body = (mast('%s · %s' % (w['short'], C.SERIES), ctx['n'], ctx['N']) +
            '<div class="who"><div class="name">%s</div><div class="role">%s</div></div>' % (w['name'], role) +
            '<div class="hero"><div class="n">%s</div><div class="l">from <em>%d people who listed Anthropic as their employer</em>: more than all but %d of the House’s 433 members got</div>'
            '<div class="s">%d gifts, %s–%s, in his committees’ own reports to the FEC</div></div>' % (
                usd(tot), people, more, gifts, dfmt(t['first']), dfmt(t['last'])) +
            '<ul class="pts">%s</ul>' % li + foot(C.FAIR, ctx.get('nxt')))
    return dict(kicker='Lead', headline=w['name'], html=page(body, 'lead'))


# ------------------------------------------------------------------ vertical dated ladder (day-scaled)
def ladder(events, a, b, width=362, px_day=8.2, label_x=34, on_label=False):
    """events: [(iso, label, colour, shape, sub)]; one mark per event on a day-scaled vertical line at the left; each label
    (date first) is pushed down so labels never touch, with a leader line to the true day. on_label: each mark sits on its own label's
    line, in date order, without a day scale (story reader 6 #13: leader lines matched marks to the wrong labels)."""
    ax_x = 10
    y0 = 10
    def y(iso):
        return y0 + (d2(iso) - d2(a)).days * px_day
    parts = ['<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1.4"/>' % (ax_x, y0 - 4, ax_x, y(b) + 4, RULE)]
    last = -99
    for iso, lab, col, shp, sub in sorted(events, key=lambda e: e[0]):
        yy = y(iso)
        subs = sub.split('\n') if sub else []      # a sub-line may run to a second line (round 11: the board's grounds, Nov. 22)
        ly = max(yy, last + (29 if sub else 17)) if not on_label else (last + 21 if last > 0 else y0 + 4)
        last = ly + 13 * len(subs)
        if on_label:
            yy = ly
        if shp == 'open':
            parts.append('<circle cx="%d" cy="%.1f" r="4.2" fill="#FFFFFF" stroke="%s" stroke-width="1.6"/>' % (ax_x, yy, col))
        else:
            parts.append(shape(shp, ax_x, yy, 4.6, col))
        if abs(ly - yy) > 1:
            parts.append('<path d="M%d,%.1f L%d,%.1f L%d,%.1f" fill="none" stroke="%s" stroke-width="0.8"/>' % (ax_x + 6, yy, label_x - 9, ly, label_x - 4, ly, '#B8B2A6'))
        else:
            parts.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="0.8"/>' % (ax_x + 6, yy, label_x - 4, ly, '#B8B2A6'))
        parts.append('<text x="%d" y="%.1f" font-family="\'Inter\',sans-serif" font-size="10.4"><tspan font-weight="700" fill="%s">%s</tspan>'
                     '<tspan font-weight="600" fill="%s">  %s</tspan></text>' % (label_x, ly + 3.6, INK2, dfmt(iso, False), col, e(lab)))
        for i_, s_ in enumerate(subs):
            parts.append(T(label_x, ly + 16.5 + 13 * i_, s_, 9.2, 400, INK2))
    h = max(last + 14, y(b) + 14) if not on_label else last + 14
    if on_label:
        parts[0] = '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1.4"/>' % (ax_x, y0 - 2, ax_x, last + 4, RULE)
    return '<svg width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>' % (width, h, width, h, ''.join(parts))


# ------------------------------------------------------------------ 2. the summons (shared)
def summons(u, ctx):
    su = {r['row_id']: r for r in D.rows('committees', 'summons')}
    ev = {r['row_id']: r for r in D.rows('ads', 'shared_events')}
    E = []
    assert 'gathering information for the Chinese' in su['SU-nyt-knew']['words'] and 'Singaporean company' in su['SU-nyt-debunk']['words']
    assert 'customers like Megaspeed' in su['SU-nyt-zero']['words']
    # round 11 (number reader 10 #3, card height): the sub-line repeated the deck; dropped to make room for the Nov. 22 grounds
    # story readers 16 and 23 #16 (round 24): the newspaper had Nvidia's mark: a press mark of its own
    PRESS = '#B08A3E'
    E.append((su['SU-nyt-rizzo']['date'], 'The Times on Alice Huang, a Megaspeed executive', PRESS, 'tick', ''))
    # number reader 3 (Nov 30): the release is of Nov 5, the letter itself dated Nov 4
    assert '(letter dated Nov 4)' in su['SU-20261105-letter']['words'] and su['SU-20261105-letter']['date'] == '2026-11-05'
    # reader 6 #18 (Nov 30): who was asked to brief; no row says whether the briefing took place, only that the second letters came first
    assert 'asked Huang to brief their committees, closed-door, on Nov 18, 2026' in su['SU-20261105-letter']['words']
    assert su['SU-20261112-second']['date'] < '2026-11-18'
    # reader 9 #18 (Nov 30): the sub-line in words, its dates from the rows
    _MON = {m: i + 1 for i, m in enumerate(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])}
    _bm = re.search(r'closed-door, on ([A-Z][a-z]{2}) (\d+), (\d{4})', su['SU-20261105-letter']['words'])
    _brief_iso = '%s-%02d-%02d' % (_bm.group(3), _MON[_bm.group(1)], int(_bm.group(2)))
    E.append((su['SU-20261105-letter']['date'], 'Joint letter 1 released: Jensen Huang asked to brief them', INK, 'letter',
              'letter dated %s; asked for a closed-door briefing on %s' % (dfmt(su['SU-20261104-letter-pdf']['date'], False), dfmt(_brief_iso, False))))
    assert su['SU-20261104-letter-pdf']['date'] == '2026-11-04'
    # reader 3 (Nov 30): two Huangs; name Jensen Huang where the plain surname could be either
    # reader 8 #13 (Nov 30): a newcomer will fill in a reason; the 8-K the row cites (read whole) gives none: say so, checked on the saved filing
    r11 = ev['AK-EV-2026-11-11']
    assert r11['src'] == 'raw/sec/nvda-20261111-8k.htm' and "its 8-K of Nov 12, 2026" in r11['words']
    # number reader 9 (Nov 30): the negative rests on its own row (with a control), not on a reading of the file here
    rr = ev['AK-EV-2026-11-11-reason']
    # number reader 10 (Nov 30): the search covers the 8-K and the press release filed with it (Exhibit 99.1)
    assert rr['status'] == 'none' and "give no reason for Huang's resignation" in rr['words'] and 'Control:' in rr['words']
    assert r11['src'] in rr['src'] and 'ex991' in rr['src']
    E.append((r11['date'], 'Jensen Huang resigns as Nvidia’s chief executive', NV, 'tick', 'Nvidia’s filing and its release give no reason'))
    E.append((su['SU-20261112-letter-huang']['date'], 'Joint letter 2: an interview on Dec. 1, or a subpoena', INK, 'letter',
              'sent before the Nov. 18 briefing date'))
    # reader 4 (Nov 30): "the two" was unclear on Nov. 23; the general counsel is named in the rows (SU-20261117-agree, -reinstated)
    assert 'Huang and Teter had "voluntarily agreed to appear"' in su['SU-20261117-agree']['words'] and 'the general counsel on Dec 2' in su['SU-20261117-agree']['words']
    # reader 8 #13 (Nov 30): whose general counsel
    # round 9 look: the name in the label ran past the panel; it goes to the sub-line
    E.append((su['SU-20261117-agree']['date'], 'Huang and Nvidia’s general counsel agree to appear', NV, 'tick', 'the general counsel: Tim Teter'))
    if u == 'mast':
        # round 11: readers 8 #23, 9 #16, 10 #16 asked why Nov. 19 belongs in the summons; on the shared card it gives way to the board's
        # grounds of Nov. 22 (the card keeps its height)
        assert 'Nvidia\'s and AMD\'s AI-chip sales to China' in su['SU-20261119-licences']['words']
        E.append((su['SU-20261119-licences']['date'], 'Mast publishes chip-license data on China', INK, 'tick', 'on Nvidia’s and AMD’s AI-chip sales there'))
    # number reader 10 (Nov 30): Nvidia's side of the reinstatement, as the resignation has its note: the board's own grounds (its release)
    gr = ev['AK-EV-2026-11-22-grounds']
    assert gr['status'] == 'found' and gr['date'] == ev['AK-EV-2026-11-22']['date']
    for ps in ('Mr. Huang’s candor', 'input from senior levels of the United States government', 'poses no national security risk',
               'investigation will proceed to conclusion'):
        assert ps in gr['words'], ps
    # number reader 12 (Nov 30): the release's subject is the reinstatement, not Huang ("confident that Mr. Huang’s reinstatement poses no ...")
    assert 'confident that Mr. Huang’s reinstatement poses no national security risk' in gr['words']
    # number reader 13 (round 14, DESIGN_NOTE round 14): "his candor" dropped "and ability to lead NVIDIA", and "senior U.S. officials"
    # paraphrased "senior levels of the United States government": the release's own words, whole
    g_sat = 'satisfied with respect to Mr. Huang’s candor and ability to lead NVIDIA'
    g_inp = 'input from senior levels of the United States government'
    for ps in (g_sat, g_inp, 'confident', 'poses no national security risk'):
        assert ps in gr['words'], ps
    E.append((ev['AK-EV-2026-11-22']['date'], 'Nvidia’s board reinstates Jensen Huang', NV, 'tick',
              'its release: “satisfied with respect to Mr. Huang’s candor and ability\nto lead NVIDIA”; after “input from senior levels of the United States\n'
              'government”, “confident” his reinstatement “poses no national security risk”'))
    assert 'Jensen Huang and Tim Teter have confirmed they will appear' in su['SU-20261123-reinstated']['words']
    E.append((su['SU-20261123-reinstated']['date'], 'Chairmen: Huang and Teter “confirmed they will appear”', INK, 'letter', ''))
    # reader 10 #16 (Nov 30): whose interview on which day, from the letters' rows
    assert 'interview on Dec 1, 2026' in su['SU-20261112-letter-huang']['words'] and 'interview on Dec 2, 2026' in su['SU-20261112-letter-gc']['words']
    E.append(('2026-12-01', 'Huang’s transcribed interview; Teter’s, Dec. 2', INK, 'tick_open', 'not yet held when these cards were built; no subpoena announced'))
    svg = ladder(E, '2026-10-29', '2026-12-02', px_day=6.4, on_label=True)
    rizzo = quote_in(su['SU-nyt-rizzo']['words'].replace('""', '"'))
    # reader 2 (Nov 30): the deck stated the charge as fact; the Times's own sentence, quoted whole, says whose belief it reports
    # number reader 14 (round 15): the middle of the sentence alone turned the officials' belief at the first briefing (2025) into the
    # report's finding now, and left out the doubt the report gives next: the sentence whole, with its time clause, and the next one
    knew = ('When Mr. Trump was initially briefed on the intelligence last year, U.S. officials did not believe the Nvidia executive knew that '
            'Ms. Huang was gathering information for the Chinese.')
    assert su['SU-nyt-knew']['quote'] == knew, su['SU-nyt-knew']['quote']
    doubt = 'some senior officials inside the Trump administration doubt that Mr. Huang could have remained unaware'
    assert doubt in su['SU-nyt-unclear']['quote'] and su['SU-nyt-unclear']['quote'].startswith('It is unclear whether intelligence officials')
    # reader 3 (Nov 30): say in plain words what was alleged, and by whom, before the Times's own sentence
    asset = 'a publicly reported People\'s Republic of China (PRC) intelligence asset'
    assert asset in su['SU-20261105-letter']['words']
    # reader 6 #13 (Nov 30): a shorter deck (the timeline shows that both agreed to appear; no subpoena: SU-subpoena-none, on the timeline's end)
    assert D.one('committees', 'summons', row_id='SU-subpoena-none')['status'] == 'none'
    # reader 9 #14 (Nov 30): a newcomer asks whether the two Huangs are related; no row says (checked: no summons or posts row speaks
    # of a relation; the control search finds "related" in the key rows)
    _rel = re.compile(r'no relation|not related|unrelated to|her (father|uncle|relative)|his (daughter|niece|relative)', re.I)
    assert not any(_rel.search(r['words'] + ' ' + (r.get('quote') or '')) for r in D.rows('committees', 'summons') + D.rows('committees', 'posts'))
    assert any(re.search(r'related', r['words']) for r in D.rows('ads', 'key_links'))
    about = ('a New York Times report on Alice Huang, an executive of Megaspeed, a Singapore company that buys Nvidia’s chips; their first joint letter '
             'called her “%s”. What the report said of Jensen Huang is quoted below. No record here says whether the two Huangs are related.'
             # reader 13 #12 (round 14): a shorter deck: the letter's words shortened by an ellipsis, each part verbatim (the quote check reads parts)
             % ('a publicly reported … intelligence asset'))
    if u == 'all':
        # reader 5 #24 (Nov 30): the China committee's own name, from the committees' rows
        assert any('Select Committee on the Chinese Communist Party' in r['words'] for r in D.rows('committees', 'people', unit='moolenaar'))
        # reader 8 #13 (Nov 30): a shorter deck; card 1 gives the three committees, so only the China committee's full name stays here
        # story readers 25 #15 and 26 #18 (round 27, rule 4): the parenthetical split the list and named one committee of three; each named
        assert all(any(c in r['words'] for r in D.rows('committees', 'people', unit=k)) for k, c in
                   (('mast', 'Foreign Affairs'), ('moolenaar', 'Select Committee on the Chinese Communist Party'), ('crawford', 'Intelligence')))
        deck = ('Mast (Foreign Affairs), Moolenaar (the Select Committee on the Chinese Communist Party, or China committee) and Crawford '
                '(Intelligence) wrote after ' + about)
    else:
        other = {'mast': 'Moolenaar (China committee) and Crawford (Intelligence)', 'moolenaar': 'Mast (Foreign Affairs) and Crawford (Intelligence)',
                 'crawford': 'Mast (Foreign Affairs) and Moolenaar (China committee)'}[u]
        deck = 'He wrote with %s after %s' % (other, about)
    # reader 4 (Nov 30): the timeline's marks had no key
    # reader 5 #17 (Nov 30): the triangle and the open circle had no key
    # reader 6 #27 (Nov 30): one meaning per mark across the post: letters are letters (as on the gift cards); every other event a tick
    # reader 11 #12 (Nov 30): a key only for marks drawn (the chairman's-act tick is drawn on Mast's own copy only)
    kk = [(legend_icon('letter'), 'the chairmen’s letters and statements')]
    if any(x[2] == INK and x[3] == 'tick' for x in E):
        kk.append((legend_icon('tick', INK), 'a chairman’s act'))
    kk.append((legend_icon('tick', NV), 'Nvidia and Jensen Huang'))
    kk.append((legend_icon('tick', PRESS), 'the press'))
    if any(x[3] == 'tick_open' for x in E):
        kk.append((legend_icon('tick_open', INK), 'still to come'))
    assert {x[3] for x in E} <= {'letter', 'tick', 'tick_open'}
    key = legend(kk)
    # story reader 17 #7 (round 18; fairness): the summons was not the first time a chairman wrote to Huang; one line, from the row, before
    # the gift cards (card 10 draws the letter)
    pre = ''
    if u == 'all':
        l25 = D.one('committees', 'statements', row_id='ST-moolenaar-letter-nvidia-20250416')
        assert l25['status'] == 'found' and l25['date'] == '2025-04-16' and 'wrote to Huang on Apr 16, 2025' in l25['words']
        # round 23 (number reader 22): the letter's subject from its row, which words it from the letter ("concerns about the potential use")
        pre = ('<div class="note" style="margin-top:8px">This was not the first letter to Huang: Moolenaar and his committee’s senior minority '
               'member wrote to him on %s about %s (card %d).</div>' % (dfmt(l25['date']), _ds_gloss(C.letter_subject(l25)), ctx.get('where', {}).get(('said', 'all'), 17)))   # story reader 18 #13 (round 19): card 17 prints the letter's subject
    body = ('<div class="box chart">%s%s</div>' % (svg, key) + pre +
            '<div class="box"><div class="qs" style="margin:0 0 9px"><b>The Times report</b>, Oct. 29, 2026: “%s” Then: “%s”%s</div>'
            '<div class="q nv">“%s”</div><div class="qs"><b>Nvidia’s spokesperson</b>, to the Times, Oct. 29, 2026</div></div>'
            % (e(knew.replace('the Nvidia executive', 'the Nvidia executive [Jensen Huang]')), e(su['SU-nyt-unclear']['quote']),
               '' if su['SU-nyt-unclear']['quote'].endswith('.') else '.', e(rizzo)))
    return C.card(ctx, 'The summons', ('Three chairmen' if u == 'all' else 'He and two other chairmen') + ' gave Jensen Huang a choice: an interview, or a subpoena', body, deck, kcls='ink',
                  nxt=ctx.get('nxt'), src=_src_summons())


# ------------------------------------------------------------------ 3. rivals and partners (shared)
def rivals(u, ctx):
    st = {r['row_id']: r for r in D.rows('ads', 'stakes')}
    q_nv = quote_in(st['AK-ST-CS07']['words'].replace('""', '"'), 0)
    assert 'nbcnews.com' in st['AK-ST-CS07']['src']   # reader 12 #23: the label names NBC News
    q_an = quote_in(st['AK-ST-CS08']['words'].replace('""', '"'), 0)
    cs09 = st['AK-ST-CS09']
    total = float(re.search(r'\$([\d.]+) billion of its Class N', cs09['words']).group(1))
    nv = D.num(cs09['usd']) / 1e9
    other = total - 2 * nv
    # placement bar: Nvidia, Google (same number of shares), five other buyers; names and amounts under each segment
    Wd, x0 = 356, 2
    segs = [('Nvidia', nv, NV), ('Google', nv, '#B8B2A6'), ('Five others', other, '#D9D3C6')]
    parts, x = [], x0
    for lab, v, col in segs:
        w = Wd * v / total
        parts.append('<rect x="%.1f" y="22" width="%.1f" height="18" rx="3" fill="%s"/>' % (x, w - 2, col))
        parts.append(T(x + 1, 55, lab, 9.8, 700, INKT))
        parts.append(T(x + 1, 68, '$%.1f billion' % v, 9.4, 500, INK2))
        x += w
    parts.append(T(2, 12, 'Buyers in Anthropic’s $%.1f billion private sale (amounts rounded)' % total, 9.6, 700, INKT))   # round 15 look: the longer title ran past the box   # reader 14 #19; number reader 14: "will purchase"
    bar = '<svg width="362" height="72" viewBox="0 0 362 72">%s</svg>' % ''.join(parts)
    body = ('<div class="two" style="margin-top:11px">'
            '<div class="tile"><div class="sec" style="color:#4A4843">Nvidia’s spokesperson, as NBC News reported (May 1, 2025)</div><div class="q nv" style="font-size:12.6px">American firms should “%s”</div></div>'
            '<div class="tile"><div class="sec" style="color:#9A3E20">Anthropic’s spokesperson, to Fortune (published %s)</div><div class="q" style="font-size:12.6px">“%s”</div></div></div>' % (e(q_nv), dfmt(st['AK-ST-CS08']['date']), e(q_an)) +
            '<div class="box">%s<div class="note">Nvidia had committed, on Nov. 18, 2025, to invest up to $10 billion in Anthropic; the prospectus for Anthropic’s public offering, which describes this sale, does not say whether '
            'this purchase is that money. Anthropic trains and serves its Claude models on four families of chips, Nvidia’s among them, and is building a team to design its own.</div></div>' % bar)
    # reader 3 (Nov 30): the quotation shown does not name Anthropic; the reports of that day say it answered Anthropic (AK-EV-CE01)
    assert 'Anthropic tells' in D.one('ads', 'shared_events', row_id='AK-EV-CE01')['words']
    # reader 4 #20: "Answering it" left unclear who answered whom; the order of the day from the rows (CS07 Nvidia, CS08 Anthropic's reply)
    cs7, cs8 = D.one('ads', 'stakes', row_id='AK-ST-CS07'), D.one('ads', 'stakes', row_id='AK-ST-CS08')
    # number reader 11 (Nov 30): Fortune does not say when Anthropic's spokesperson spoke; its reply is dated by the article (published May 2)
    assert cs8['words'].startswith("Anthropic's spokesperson told Fortune (published ") and 'does not say when the spokesperson spoke' in cs8['words']
    assert cs7['date'] < cs8['date']
    assert cs7['words'].startswith('May 1, 2025: an Nvidia spokesperson said')
    # reader 6 #6 (Nov 30): say what Nvidia was answering, as far as the rows hold it (CS07: "about chip smuggling"; the day's reports: AK-EV-CE01)
    assert 'about chip smuggling' in cs7['words']
    tt = re.search(r'should "+(rise to the challenge, rather than tell tall tales)"+', cs7['words']).group(1)
    # reader 7 #17 (Nov 30): the quotation is in the box below; the deck says who answered whom, and about what
    assert tt in q_nv, (tt, q_nv)
    # reader 9 #17 (Nov 30): "Anthropic's case" read as a lawsuit
    # reader 10 #6 (Nov 30): what Anthropic had said, from the new row (NBC News on Anthropic's blog post), and the date on the answer
    blog = D.one('ads', 'stakes', row_id='AK-ST-CS07-BLOG')
    for ps in ('prosthetic baby bumps', 'packed alongside live lobsters', 'blog post'):
        assert ps in blog['words'], ps
    assert blog['date'] == cs7['date']
    # reader 11 #14 (Nov 30): "(left)" next to the quote it marks; number reader 11: Anthropic's answer dated by Fortune's publication
    # number reader 14 (round 15): "two largest buyers" scoped to the private sale; the row's count of companies
    _n7 = re.search(r'(\w+) companies are to buy', cs09['words']).group(1)
    assert _n7 == 'seven', _n7
    # story reader 17 #16, reader 16 #22 (round 18): what the post said comes before the answer to it
    deck = ('Anthropic argues for tighter limits on selling advanced AI chips to China. On %s, NBC News reported an Anthropic blog post that '
            'described smuggled chips hidden in “prosthetic baby bumps” and “packed alongside live lobsters”; Nvidia, which makes the chips, '
            'answered it (left), and Anthropic’s spokesperson answered in Fortune (right). Nvidia is also, with Google, the largest of the %s '
            'companies due to buy $%.1f billion of Anthropic’s shares in a private sale.' % (dfmt(cs7['date']), _n7, total))
    # reader 8 #24 (Nov 30): one word for the clash on cards 1 and 3, and the year of the exchange shown (rows CS07, CS08)
    assert st['AK-ST-CS07']['date'][:4] == st['AK-ST-CS08']['date'][:4]
    # reader 13 #13 (round 14): the kicker said more than the card shows (they also do business together); the deck's NBC clause untangled
    return C.card(ctx, 'Two companies, two sides', 'Anthropic and Nvidia clashed over chip exports in %s, and do business together' % st['AK-ST-CS07']['date'][:4],
                  body, deck, nxt=ctx.get('nxt'),
                  src='Sources: NBC News, May 1, 2025; Fortune, May 2, 2025; Anthropic’s and Nvidia’s announcements, Nov. 18, 2025; Anthropic’s prospectus, Nov. 19, 2026.')


# ------------------------------------------------------------------ 4. the ad
def frames(u):
    from PIL import Image
    out = []
    os.makedirs(os.path.join(HERE, 'assets'), exist_ok=True)
    for nm in ('backing', 'call'):
        src = os.path.join(FRAMES_SRC, '%s-%s.png' % (u, nm))
        dst = os.path.join(HERE, 'assets', '%s-%s-crop.png' % (u, nm))
        im = Image.open(src)
        assert im.size == (640, 390), (src, im.size)
        im.crop(CROP[u]).save(dst)
        out.append(dst)
    return out


def the_ad(u, ctx):
    w = W(u)
    rows = {}
    for r in D.for_unit('ads', 'pfa_ads', u, shared=False, status='found'):
        if r['kind'] not in rows or (r['date'] and not rows[r['kind']]['date']):
            rows[r['kind']] = r
    g, tv = rows['google_ad'], rows['tv_buy']
    gw, tw = g['words'].replace('""', '"'), tv['words'].replace('""', '"')
    shows = re.search(r'with ([\d,]+ to [\d,]+) showings', gw).group(1)
    spent = re.search(r'and (\$[\d,]+ to \$[\d,]+) spent', gw).group(1)
    n_ord = re.search(r'orders for (\d+) thirty-second spots, (\$[\d,]+) gross', tw)
    n_air = re.search(r'show (\d+) of them aired, (\$[\d,]+)', tw)
    aired = re.findall(r'(Aug \d+) at', tw)
    vo = quote_in(rows['ad_voiceover']['words'].replace('""', '"'), 0).replace("'", '’')
    f1, f2 = frames(u)
    # strip figure: Google run and TV order window, each aired spot a diamond (same-day spots stacked)
    import datetime as _dt
    lo = min(g['date'], tv['date']); hi = max(g['end_date'], tv['end_date'])
    a = (d2(lo) - _dt.timedelta(days=3)).isoformat(); b = (d2(hi) + _dt.timedelta(days=3)).isoformat()
    ax = TimeAxis(a, b, 70, 358)
    P = []
    day = d2(a)
    while day <= d2(b):
        if day.weekday() == 0:
            xx = ax.x(day.isoformat())
            P.append('<line x1="%.1f" y1="0" x2="%.1f" y2="70" stroke="%s" stroke-width="0.7"/>' % (xx, xx, FAINT))
            P.append(T(xx, 82, dfmt(day.isoformat(), False), 8.4, 600, GREY, 'middle'))
        day += _dt.timedelta(days=1)
    def band(y, lab, s, t_, col, sub):
        P.append(T(0, y + 9, lab, 9.6, 700, INKT))
        P.append(T(0, y + 21, sub, 8.6, 400, GREY))
        P.append('<rect x="%.1f" y="%d" width="%.1f" height="11" rx="2.5" fill="%s"/>' % (ax.x(s), y + 1, ax.x(t_) - ax.x(s), col))
    band(4, 'Google', g['date'], g['end_date'], ANTH, 'online video')
    band(38, 'TV', tv['date'], tv['end_date'], ANTH_T, 'spots ordered')
    seen = collections.Counter()
    for d in aired:
        iso = '2026-08-%02d' % int(d.split()[1])
        k = seen[iso]; seen[iso] += 1
        P.append(shape('diamond', ax.x(iso), 44.5 + 11 * k, 4.4, ANTH_D))
    strip = '<svg width="362" height="86" viewBox="0 0 362 86">%s</svg>' % ''.join(P)
    leg = legend([('<svg width="14" height="8"><rect width="14" height="8" rx="2" fill="%s"/></svg>' % ANTH, 'online run'),
                  ('<svg width="14" height="8"><rect width="14" height="8" rx="2" fill="%s"/></svg>' % ANTH_T, 'TV order window'),
                  (legend_icon('diamond', ANTH_D), 'a spot that aired (station invoices)')])
    tiles = ('<div class="two" style="margin-top:8px"><div class="tile"><div class="tn anth" style="font-size:18px">%s</div><div class="tl">showings on Google, %s spent</div></div>'
             '<div class="tile"><div class="tn anth" style="font-size:18px">%s of %s spots</div><div class="tl">aired on local TV, %s of %s ordered (stations’ files)</div></div></div>') % (
        shows.replace(' to ', '–'), spent.replace(' to ', '–'), n_air.group(1), n_ord.group(1), n_air.group(2), n_ord.group(2))
    body = ('<div class="frames" style="margin-top:11px"><img src="%s"><img src="%s"></div>' % (img_data(f1), img_data(f2)) +
            '<div class="cap">Two frames of the online video, as Google’s ad library shows it.</div>' +
            '<div class="box" style="margin-top:8px"><div class="q" style="font-size:13.4px">“%s”</div><div class="qs">The voice-over</div></div>' % e(vo) +
            '<div class="box chart">%s%s</div>' % (strip, leg) + tiles)
    deck = ('Public First Action, a group Anthropic funds, paid for it in August 2026. At two stations, the forms filed for its TV spots name him.' if u == 'mast'
            else 'Public First Action, a group Anthropic funds, paid for it in August 2026. One station’s own form names him; the group’s forms give the issue as artificial intelligence.')
    return C.card(ctx, 'The ad', 'A group Anthropic funds ran an ad praising him for backing export controls on AI chips', body, deck,
                  nxt=ctx.get('nxt'), src='Sources: Google’s political-ads report (read Nov. 30, 2026); the political files of the stations in his market (FCC); the video as saved.')


# ------------------------------------------------------------------ 5. who paid for the group (Crawford: the ads that named someone else)
def who_paid(u, ctx):
    fu = {r['row_id']: r for r in D.rows('ads', 'pfa_funding')}
    an1, an2 = D.num(fu['AK-FU-01']['usd']), D.num(fu['AK-FU-02']['usd'])
    r80, r100 = D.num(fu['AK-FU-04']['usd']), D.num(fu['AK-FU-05']['usd'])
    fec = D.one('ads', 'pfa_ads', row_id='AK-ADE-all-1')
    mx = r100
    P, y = [], 4
    BW = 262                                   # bar length for the largest amount; values sit after the bar's end
    def row(lab, sub, segs, value):
        nonlocal y
        P.append(T(0, y + 9, lab, 10.2, 700, INKT))
        P.append(T(0, y + 21, sub, 8.8, 400, GREY))
        x = 0
        for v, col, txt in segs:
            w = BW * v / mx
            P.append('<rect x="%.1f" y="%.1f" width="%.1f" height="12" rx="2.5" fill="%s"/>' % (x, y + 27, max(w - 2, 1.5), col))
            if txt:
                P.append(T(x + 5, y + 36.5, txt, 8.8, 700, '#FFFFFF'))
            x += w
        P.append(T(x + 6, y + 37, value, 10, 700, INKT))
        y += 50
    row('Anthropic’s gifts, as it announced them', 'Feb. 12 and July 21, 2026', [(an1, ANTH, '$20M'), (an2, ANTH_D, '$20M')], '$%d million' % ((an1 + an2) / 1e6))
    row('What the group said it had raised', 'June 30, 2026, its release', [(r80, '#D9D3C6', '')], 'more than $%d million' % (r80 / 1e6))
    row('What it said later', 'Aug. 27, 2026, a spokesperson to Reuters', [(r100, '#CFC8B8', '')], '$%d million' % (r100 / 1e6))
    fec = D.one('ads', 'pfa_ads', row_id='AK-ADE-all-1')
    assert 'reports $0 in donations received for it and names no donor' in fec['words'] and 'naming Nikki Budzinski (IL-13)' in fec['words']
    fec_usd = float(_re_s(r'\$([\d,.]+) for a TV ad', fec['words']).replace(',', ''))
    # reader 3 (Nov 30): a plain sentence
    row('Donors it reported to the FEC', 'its one report, for a %s TV ad naming Rep. Nikki Budzinski (IL-13), March 2026' % usd(round(fec_usd)), [(0, '#CFC8B8', '')],
        '$0 in donations; no donor named')
    # reader 4 #14: whether the ads naming Mast and Moolenaar appear in the group's FEC reports (rows AK-ADE-<unit>-0)
    none_fec = [k for k in ('mast', 'moolenaar') if D.one('ads', 'pfa_ads', row_id='AK-ADE-%s-0' % k)['status'] == 'none']
    assert none_fec == ['mast', 'moolenaar'] and all('by Public First Action or by any committee it gave to' in D.one('ads', 'pfa_ads', row_id='AK-ADE-%s-0' % k)['words'] for k in none_fec)
    svg = '<svg width="362" height="%d" viewBox="0 0 362 %d">%s</svg>' % (y, y, ''.join(P))
    terms = quote_in(fu['AK-FU-03']['words'].replace('""', '"'), 0)
    ml = fu['AK-FU-06']
    assert '"half of its total fundraising' in ml['words'].replace('""', '"') and ml['date'] == '2026-10-14'
    half = ('On %s a spokesperson told the news site Mission Local that Anthropic’s $%d million was “half of its total fundraising”: about $%d million, '
            'not the $%d million cited in August.' % (dfmt(ml['date'], False), (an1 + an2) / 1e6, 2 * (an1 + an2) / 1e6, r100 / 1e6))
    body = ('<div class="box">%s<div class="note">%s No record found names any other donor. The FEC holds no report by the group on the ads '
            'naming Mast or Moolenaar: neither of the FEC’s two kinds of report on such ads (independent expenditures, electioneering '
            'communications) names either.</div></div>' % (svg, half) +
            '<div class="two" style="margin-top:9px"><div class="tile"><div class="sec">Its founders</div><div class="tl" style="font-size:11px;color:#141413">'
            'Two former members of Congress: Brad Carson (D‑Okla.), its president and ARI’s (card %d), and Chris Stewart (R‑Utah).</div></div>'
            '<div class="tile"><div class="sec">Anthropic’s terms</div><div class="tl" style="font-size:11px;color:#141413">Its gifts are for public '
            'education and policy work and “%s”.</div></div></div>' % (ctx.get('where', {}).get(('circle', 'all'), 4), e(terms)))
    if u == 'crawford':
        cr = D.one('ads', 'pfa_ads', row_id='AK-ADF-crawford-0')['words']
        n_sp = re.search(r'(\d+) spots, (\$[\d,]+) gross', cr)
        body = body.replace('<div class="box">', '<div class="box"><div class="note" style="margin:0 0 8px">In Arkansas the group bought %s TV spots, %s, '
                            'in July 2026, every station form naming Sen. Tom Cotton. No ad, filing or announcement of the group names Crawford.</div>' % (n_sp.group(1), n_sp.group(2)), 1)
        hl = 'A group Anthropic funds advertised in his state, for Sen. Tom Cotton, not for him'
    else:
        hl = 'Anthropic is the only donor to Public First Action that any record names'
    # reader 3 (Nov 30): the qualification a fair reader needs, as far as the rows go (AK-FU-05)
    coal = quote_in(fu['AK-FU-05']['words'].replace('""', '"'), 1)
    # reader 6 #21 (Nov 30): the group's own FEC filing lists Carson as its president (AK-FU-10)
    assert "Public First Action's own FEC filing lists him as its president" in fu['AK-FU-10']['words']
    assert coal.startswith('comes from a broad coalition of donors'), coal
    deck = ('Public First Action is a nonprofit of a kind that does not have to name its donors. Anthropic announced its own gifts; '
            'the group has named no one else, and says the rest of its money comes from “a broad coalition of donors”.')
    return C.card(ctx, 'Who paid', hl, body, deck, nxt=ctx.get('nxt'),
                  src='Sources: Anthropic’s announcements, Feb. 12 and July 21, 2026; the group’s release, June 30, 2026; Reuters, Aug. 27, 2026; Mission Local, Oct. 14, 2026; FEC.')


# ------------------------------------------------------------------ 6. his bill
def his_bill(u, ctx):
    w = W(u)
    bills = {b['bill']: b for b in D.rows('lobbying', 'bills', unit=u, kind='bill_role')}
    st = {r['row_id']: r for r in D.rows('committees', 'statements')}
    if u == 'mast':
        b = bills['H.R. 6875']
        v = [r for r in D.rows('lobbying', 'committee_actions', unit=u, kind='committee_vote_record', bill='H.R. 6875')
             if r['words'].split('vote "')[-1].lower().startswith('to report')][0]
        vb = vote_bar(int(v['yeas']), int(v['nays']), 'House Foreign Affairs, %s: to report the bill' % dfmt(v['date']))
        amo = [r for r in D.rows('lobbying', 'committee_actions', unit=u, kind='committee_vote_record', bill='H.R. 6875') if r is not v and r['yeas']]
        q = quote_in(st['ST-mast-overwatch-advances']['words'].replace('""', '"'))
        backers = st['ST-mast-overwatch-intro-ari']['words']
        ax = st['ST-anthropic-iti-20260908']['words'].replace('""', '"')
        body = ('<div class="box"><dl class="kv"><dt>Bill</dt><dd><b>%s, the %s</b></dd><dt>Introduced</dt><dd>%s, by him</dd><dt>What it does</dt><dd>Requires %s.</dd></dl></div>'
                % (b['bill'], b['title'], dfmt(b['role_date']), e(b['plain_words'].rstrip('.'))) +
                '<div class="box chart" style="padding:10px 4px 6px">%s</div>' % vb +
                '<div class="box"><div class="q ink">“%s”</div><div class="qs"><b>Mast</b>, in his committee’s release the day it passed</div></div>' % e(q) +
                '<div class="note">His committee’s release introducing the bill listed Americans for Responsible Innovation, a group Open Philanthropy '
                'has funded, among its supporters. Axios reported on Sept. 8, 2026, of his bill and two other chip bills, that “%s”.</div>' % e(quote_in(ax).split(' and is ending')[0]))
        hl = 'His bill would require a license to export advanced AI chips; his committee passed it %s–%s' % (v['yeas'], v['nays'])
        ab = int(re.search(r'Abs (\d+)', v['words']).group(1))
        am = [r for r in amo if 'Amendment' in r['words']][0]
        deck = 'It passed with %s abstaining, after an amendment he voted against failed %s–%s. The full House has not voted on it.' % (
            {1: 'one member'}.get(ab, '%d members' % ab), am['yeas'], am['nays'])
    elif u == 'moolenaar':
        b = bills['H.R. 5885']
        ari = st['ST-network-ari-gain-20250904']['words'].replace('""', '"')
        nvq = st['ST-nvidia-gain-20250904']['words'].replace('""', '"')
        others = [x for k, x in bills.items() if k != 'H.R. 5885' and (D.num(x['reports_anthropic']) or D.num(x['reports_nvidia'])) and x['role_date'] >= '2025']
        vrows = {}
        for r in D.rows('lobbying', 'committee_actions', unit=u, kind='committee_vote_record'):
            if r['words'].split('vote "')[-1].lower().startswith('to report'):
                vrows[r['bill']] = r
        tr = ''.join('<tr><td><b>%s</b> <span style="color:#77736A">%s</span></td><td>%s</td><td class="r">%s</td></tr>' % (
            x['title'].replace(' of 2025', ''), x['bill'], x['role'].replace('original ', 'original<br>'),
            '%s–%s' % (vrows[x['bill']]['yeas'], vrows[x['bill']]['nays']) if x['bill'] in vrows else '–')
            for x in sorted(others, key=lambda x: x['role_date']))
        li = ('<table style="width:100%%;border-collapse:collapse;font-size:10.6px;line-height:1.3"><tr style="color:#77736A;font-size:8.6px;'
              'letter-spacing:.6px;text-transform:uppercase"><td>Bill</td><td>He is</td><td class="r">Foreign Affairs vote</td></tr>%s</table>'
              '<style>td{padding:4px 3px;border-top:1px solid #EEEBE2;vertical-align:top}td.r{text-align:right;font-weight:700;white-space:nowrap}</style>') % tr
        body = ('<div class="box"><dl class="kv"><dt>Bill</dt><dd><b>%s, the %s</b></dd><dt>Introduced</dt><dd>%s, by him; sent to Foreign Affairs, no vote yet</dd>'
                '<dt>What it does</dt><dd>%s.</dd></dl></div>' % (b['bill'], b['title'].replace(' of 2025', ''), dfmt(b['role_date']), e(b['plain_words'][0].upper() + b['plain_words'][1:].rstrip('.'))) +
                '<div class="two" style="margin-top:9px"><div class="tile"><div class="sec" style="color:#5B4182">Americans for Responsible Innovation</div>'
                '<div class="tl" style="color:#141413;font-size:11px">called the Senate’s version a “major win” (TechSpot, Sept. 4, 2025)</div></div>'
                '<div class="tile"><div class="sec">Nvidia</div><div class="tl" style="color:#141413;font-size:11px">“has since posted a statement opposing the GAIN AI Act” (the same report)</div></div></div>'
                '<div class="box"><div class="sec">His other bills that lobbying reports name</div>%s</div>' % li)
        hl = 'His bill would make chip exporters serve American buyers first, an idea Nvidia opposed'
        deck = 'The GAIN AI Act was first offered in the Senate, as an amendment to the defense bill; he introduced the House version. Lobbying reports for Anthropic or Nvidia name it and %d other bills he backs.' % len(others)
    else:
        own = bills.get('H.R. 9624')
        chip = [x for x in M.chip_bills(u) if x['bill'] != 'H.R. 9624' and x['role_date'] >= '2025']
        vrows = {}
        for r in D.rows('lobbying', 'committee_actions', unit=u, kind='committee_vote_record'):
            if r['words'].split('vote "')[-1].lower().startswith('to report'):
                vrows[r['bill']] = r
        tr = ''.join('<tr><td><b>%s</b> <span style="color:#77736A">%s</span><div style="color:#4A4843;font-size:9.8px">%s</div></td><td>%s</td><td class="r">%s</td></tr>' % (
            x['title'].replace(' of 2025', ''), x['bill'], e(x['plain_words'][0].upper() + x['plain_words'][1:].rstrip('.')), dfmt(x['role_date']),
            '%s–%s' % (vrows[x['bill']]['yeas'], vrows[x['bill']]['nays']) if x['bill'] in vrows else 'no vote')
            for x in sorted(chip, key=lambda x: x['role_date']))
        li = ('<table style="width:100%%;border-collapse:collapse;font-size:10.6px;line-height:1.3"><tr style="color:#77736A;font-size:8.6px;'
              'letter-spacing:.6px;text-transform:uppercase"><td>Bill</td><td>Cosponsor from</td><td class="r">Foreign Affairs vote</td></tr>%s</table>'
              '<style>td{padding:5px 3px;border-top:1px solid #EEEBE2;vertical-align:top}td.r{text-align:right;font-weight:700;white-space:nowrap}</style>') % tr
        body = ('<div class="box">%s</div>' % li +
                '<div class="note">He sponsors one bill a lobbying report for Anthropic names: his committee’s yearly %s (%s). Anthropic’s report for the '
                'second quarter of 2026 names its Senate twin, a quarter before he introduced it.</div>' % (own['title'], own['bill']))
        hl = 'He cosponsored %d chip-export bills that lobbyists for both companies named' % len(chip)
        deck = 'All four sit in Foreign Affairs, Mast’s committee, not his own. The one bill he sponsors that a report names is his committee’s funding bill.'
    return C.card(ctx, 'His bill' if u != 'crawford' else 'His bills', hl, body, deck, kcls='ink', nxt=ctx.get('nxt'),
                  src='Sources: Congress.gov bill records; the committees’ markup records and releases; TechSpot, Sept. 4, 2025; Axios, Sept. 8, 2026.')


# ------------------------------------------------------------------ 7. lobbying, quarter by quarter
QUARTERS = ['2025 Q2', '2025 Q3', '2025 Q4', '2026 Q1', '2026 Q2', '2026 Q3']


def lobbying(u, ctx):
    rs = [r for r in D.rows('lobbying', 'reports_naming_bills', unit=u, status='found') if r['year'] >= '2025']
    def q(r):
        return '%s Q%s' % (r['year'], r['quarter'][-1])
    by = collections.defaultdict(dict)       # (side) -> {quarter: {uuid: in_house}}
    for r in rs:
        by[r['side']].setdefault(q(r), {})[r['uuid']] = r['in_house'] == 'yes'
    def cells(side):
        return {qq: ['in' if ih else 'firm' for _, ih in sorted(d.items(), key=lambda kv: not kv[1])] for qq, d in by[side].items()}
    nA = len({r['uuid'] for r in rs if r['side'] == 'anthropic'})
    nN = len({r['uuid'] for r in rs if r['side'] == 'nvidia'})
    nW = len({r['uuid'] for r in rs if r['side'] == 'network'})
    rows = [('Anthropic', '%d reports' % nA, cells('anthropic'), ANTH), ('Nvidia', '%d reports' % nN, cells('nvidia'), NV)]
    if nW:
        rows.append(('Groups it has funded*', '%d reports' % nW, cells('network'), NET))
    qs = [x for x in QUARTERS if any(x in by[s] for s in by)] if u == 'mast' else QUARTERS
    qs = QUARTERS[QUARTERS.index(qs[0]):]
    grid = quarter_grid(rows, [x.replace(' ', ' ') for x in qs], width=362)
    leg = legend([('<svg width="14" height="8"><rect width="14" height="8" rx="1.5" fill="%s"/></svg>' % INK2, 'filed by the company’s own staff'),
                  ('<svg width="14" height="8"><rect x="0.6" y="0.6" width="12.8" height="6.8" rx="1.5" fill="#FFF" stroke="%s" stroke-width="1.2"/></svg>' % INK2, 'filed by a firm it hired')])
    # a per-bill count table
    bills = collections.OrderedDict()
    for r in sorted(rs, key=lambda r: r['role_date']):
        bills.setdefault(r['bill'], {'title': r['bill_title'], 'anthropic': set(), 'nvidia': set(), 'network': set(), 'role': r['role']})[r['side']].add(r['uuid'])
    tr = ''.join('<tr><td><b>%s</b> <span style="color:#77736A">%s</span></td><td class="a">%s</td><td class="n">%s</td><td class="w">%s</td></tr>' % (
        e(v['title'].replace(' of 2025', '')), k, len(v['anthropic']) or '–', len(v['nvidia']) or '–', len(v['network']) or '–') for k, v in bills.items())
    table = ('<table style="width:100%%;border-collapse:collapse;font-size:10.6px;line-height:1.3">'
             '<tr style="color:#77736A;font-size:8.6px;letter-spacing:.6px;text-transform:uppercase"><td>His bill</td><td class="a">Anthropic</td><td class="n">Nvidia</td><td class="w">Groups*</td></tr>%s</table>'
             '<style>td{padding:3px 2px;border-top:1px solid #EEEBE2}td.a,td.n,td.w{text-align:right;font-weight:700;width:58px}td.a{color:#9A3E20}td.n{color:#4A4843}td.w{color:#5B4182}</style>') % tr
    if u == 'mast':
        hl = 'Anthropic’s lobbying reports named his bill in every quarter of 2026: %d times' % nA
        deck = 'Each square is one quarterly report to Congress that names his AI OVERWATCH Act. Nvidia’s reports named it %d times.' % nN
    else:
        hl = 'Lobbying reports for Anthropic named his chip bills %d times; Nvidia’s, %d' % (nA, nN)
        deck = ('Each square is one quarterly report to Congress naming at least one of the bills he %s, by number, by its Senate twin or by name.'
                % ('sponsors or cosponsors' if u == 'moolenaar' else 'cosponsors'))
    body = ('<div class="box chart">%s%s</div>' % (grid, leg) + '<div class="box">%s</div>' % table +
            '<div class="note">*Americans for Responsible Innovation, the Center for AI Safety’s action fund and Open Philanthropy’s action fund. '
            'A report names a bill among others; it does not say which side of it the lobbyist took.</div>')
    return C.card(ctx, 'The lobbying', hl, body, deck, nxt=ctx.get('nxt'),
                  src='Sources: lobbying reports (LD-2) filed with the Senate and the House, 2025 to the third quarter of 2026.')


# ================================================================== the single post (one post of at most 20 cards)
def lead_three(u, ctx):
    """Card 1: the three chairmen side by side, and every House member's employee-gift total as a rank strip."""
    tot = M.house_totals()
    cols, hl = [], {}
    for k in D.UNITS:
        w, t = W(k), D.total(k)
        rank = int(t['members_with_more']) + 1
        hl[w['bioguide']] = '%s #%d' % (w['short'], rank)
        cols.append('<div class="tile" style="padding:6px 9px"><div class="sec" style="margin:0 0 2px">%s</div>'
                    '<div class="tl" style="margin:0 0 4px;font-size:9.4px">%s</div><div class="tn anth" style="font-size:22px">%s</div>'
                    '<div class="tl" style="font-size:9.8px">from %s people<br><b style="color:#141413">#%d</b> of 433 members</div></div>' % (
                        w['short'], {'mast': 'Foreign Affairs', 'moolenaar': 'House China committee', 'crawford': 'Intelligence'}[k],   # reader 10 #15: card 2 ties it to the full name; reader 15 #12: House
                        usd(t['usd']), t['people'], rank))
    svg = rank_strip(list(tot.items()), hl, width=388, height=48, left_label='Ranked by amount, %d House members got gifts', label_top=9, label_step=9.5)   # round 25: 10 px of the strip to the why-Anthropic sentence (story readers 23, 24)   # round 19: 8 px for the named parts (#5)   # round 12 look: 8 px given to the like-for-like line; round 13: 1 more for the timing fact (lead holds 538 px)
    split = D.one('money', 'base_rates', kind='employee_base_rate_house')      # number reader 2: the strip's 150 / 283 rests on this row
    nz = sum(1 for v in tot.values() if v > 0.005)
    assert (nz, len(tot) - nz, len(tot)) == (int(split['members']), int(split['received_nothing']), int(split['serving'])), (nz, split['words'])
    three = sum(D.num(D.total(k)['usd']) for k in D.UNITS)
    held_rows = [r for k in D.UNITS for r in D.rows('money', 'where_it_went', unit=k, kind='jfc_reach') if r['status'].startswith('not_public')]
    assert {r['unit'] for r in held_rows} == {'crawford'}, 'the cap names Crawford only'
    held = sum(D.num(r['usd']) for r in held_rows)
    # reader 6 #3 (Nov 30): the totals count gifts to joint fundraising committees in full; say how much was not on the chairmen's own reports
    jn_t = sum(v[1] for v in M.jfc_not_on_own().values())
    jg_t = sum(v[0] for v in M.jfc_not_on_own().values())
    assert jg_t >= jn_t >= held
    # DESIGN_NOTE round 10: a headline total that includes joint-committee money names the route
    title = 'Anthropic’s employees gave %s to the three chairmen who summoned Jensen Huang and to their fundraising committees' % usd(three)
    # reader 5 #3 (Nov 30): the lobbying line needs its counterweight where a reader first meets it: Nvidia's counts, as cards 9, 12, 16 count
    # (the counts, 8/6, 12/12, 12/12, are on the bill cards and card 18; the lead's 538 px holds only the two sides)
    assert all(n_reports(k, sd) > 0 for k in D.UNITS for sd in ('anthropic', 'nvidia'))
    # reader 3 (Nov 30): the three tiles read as 16 givers; say how many different people, and that two gave to all three
    t3 = D.one('money', 'employee_totals', kind='employee_total_three')
    all3 = [x for x in t3['given_to_all_three'].split(';') if x]
    assert abs(D.num(t3['usd']) - three) < 0.005
    # reader 10 #13 (Nov 30): the lead's yardstick, Nvidia's side counted the same way (computed as card 19 computes it)
    # reader 11 #3, DESIGN_NOTE round 12: like for like: Nvidia's $22,000 beside Anthropic's side counted the same way (employees,
    # AnthroPAC, lobbyists at its firms), never beside the employees' total alone (build check: one sentence holds both)
    import cards_money2 as M2
    ant, nvt = M2.side_totals()
    # reader 13 #7 (round 14): "lobbyists at firms it hired" on both sides, and Nvidia's $22,000 named by its parts (as card 19 names them)
    # reader 14 #7 (round 15): the parenthesis listed other kinds than Anthropic's: say that Nvidia's employees and PAC gave nothing (rows)
    nv0 = [D.one('money', 'employee_gifts', unit=k, kind='employee_gift', side='nvidia') for k in D.UNITS] + \
          [D.one('money', 'anthropac', unit=k, kind='company_pac:nvidia') for k in D.UNITS]
    assert all(r['status'] == 'none' for r in nv0), [r['row_id'] for r in nv0 if r['status'] != 'none']
    # reader 15 #12 (round 16): what the ranks rank is said on the strip ("Ranked by amount"); the tiles' 433 is the base-rate row's
    assert int(split['serving']) == 433
    # story reader 18 #5 (round 19): "lobbyists at firms it hired" includes colleagues the firm did not name for that company: both
    # sides' named parts, in the sentence card 19 prints (M2.named_sentence; build check: one side's part never without the other's)
    nl = M2.named_lobby()
    # story reader 19 #3 (round 20): "(... of ... named for it): $143,750" read as if only the named part were counted, and "two trade groups'
    # PACs $22,000" as the trade groups' sum: each side's total first, then its parts in one form, then both named parts in one sentence
    nv_lob = sum(M2.side_for(k)['nv_lob'] for k in M2.UNITS); nv_tr = sum(M2.side_for(k)['nv_trade'] for k in M2.UNITS)
    assert abs(nv_lob + nv_tr - nvt) < 0.005 and abs(nv_lob - nl['nvidia'][0]) < 0.005
    # the lead holds 1614 px (4:5): the named parts are printed on card 19 only (they took it to 1692 px; a parenthesis naming them, 1653)
    # story reader 20 #4 (round 21): AnthroPAC's part printed too, so the reader can add the side's parts to its total
    apac = sum(D.num(r['usd']) for r in D.rows('money', 'anthropac', kind='anthropac_gift', status='found') if r['unit'] in D.UNITS)
    assert abs(D.num(t3['usd']) + apac + nl['anthropic'][0] - ant) < 0.005, (t3['usd'], apac, nl['anthropic'][0], ant)
    # number reader 21 (round 22): the firms' sums include their own PACs' gifts (rule RUL005): one term for both sides
    # story readers 21 #5 and 22 #3 (round 23, rule 4): the lead's sides note was card 19's arithmetic before the reader knew its terms: one
    # line that keeps both sides, counted alike (like-for-like check), and Nvidia's employees and PAC at nothing; the parts are card 19's
    # story reader 23 #3 and #10 (round 24): Nvidia's $22,000 holds two trade groups' PACs, which "counted the same way" left out, so the
    # named parts added to $17,500; and "side" put people's own gifts under a company's name: a side is defined once, here, with every
    # part, and the caveat that no record shows a company directing a gift (the trade rule was read only for SIA, ITI and TechNet)
    trade_lists = {r['kind'].split(':')[1]: r['words'] for r in D.rows('money', 'trade_pacs') if r['kind'].startswith('member_list:')}
    assert all('Nvidia listed, Anthropic not listed' in trade_lists[g] for g in ('sia', 'iti')) and 'Anthropic listed' in trade_lists['technet']
    assert abs(D.num(t3['usd']) + apac + nl['anthropic'][0] - ant) < 0.005 and abs(nv_lob + nv_tr - nvt) < 0.005
    ppl = ('%s people; %s gave to all three (card %d). A side is a company’s employees, PAC, and lobbyists and PACs of firms it hired, '
           'and for Nvidia two trade groups’ PACs; no record shows either company directing a gift. Anthropic’s side: %s; Nvidia’s: %s, '
           '%s of it the trade groups’; its employees and PAC gave nothing (card %d).' % (
               t3['people'], C.word_n(len(all3)), ctx.get('where', {}).get(('givers', 'all'), 4),
               usd(ant), usd(nvt), usd(nv_tr), ctx.get('where', {}).get(('every_side_three', 'all'), 19)))
    # DESIGN_NOTE round 10 (readers 2-6, 9): the lead carries the reinstatement; other lead text is cut to hold 538 px
    ev = {r['row_id']: r for r in D.rows('ads', 'shared_events')}
    assert 'resignation' in ev['AK-EV-2026-11-11']['words'] and 'reinstates' in ev['AK-EV-2026-11-22']['words']
    # round 25: the why-Anthropic sentence rests on card 3's rows: the partnership (Anthropic's and Nvidia's announcement) and the clash
    _pt = D.one('ads', 'stakes', row_id='AK-ST-PARTNER-2025')
    assert 'a deep technology partnership' in _pt['words'] and 'Anthropic and Nvidia announced' in _pt['words'], _pt['words'][:160]
    _cs7 = D.one('ads', 'stakes', row_id='AK-ST-CS07')
    assert 'nbcnews.com' in _cs7['src'] and D.one('ads', 'stakes', row_id='AK-ST-CS08')['words']
    assert _cs7['date'] < _pt['date'], (_cs7['date'], _pt['date'])   # the clash (May 2025) came before the partnership (Nov. 2025)
    # "now": the prospectus of Nov. 19, 2026 still names the partnership (row AK-ST-COMPUTE)
    assert 'Our strategic partnership with NVIDIA' in D.one('ads', 'stakes', row_id='AK-ST-COMPUTE')['words']
    # story readers 25 #6 and 26 #3 (round 27, rule 4): "now Nvidia's partner" was vaguer than card 3; what card 3 draws instead: Nvidia is
    # among the buyers due to buy Anthropic's shares in its private sale (row AK-ST-CS09, Nvidia's amount in its usd column)
    _c9 = D.one('ads', 'stakes', row_id='AK-ST-CS09')
    assert D.num(_c9['usd']) > 0 and 'NVIDIA' in _c9['words'].upper() and 'Class N' in _c9['words'], _c9['words'][:160]
    # the clause printed, "which Nvidia is to invest in": Nvidia committed on Nov 18, 2025 to invest up to $10 billion (the announcement's
    # words, row AK-ST-PARTNER-2025) and is due to buy its shares in the private sale (AK-ST-CS09); both are future acts, said as such
    assert 'NVIDIA and Microsoft are committing to invest up to $10 billion' in _pt['words'], _pt['words'][:120]
    # reader 12 #4, DESIGN_NOTE round 13: the one timing fact a fair reader needs on the lead: every gift counted here is dated before
    # the Times report the letters followed (latest gift from the rows; the Times row's date)
    last = max(r['date'] for r in D.rows('money', 'employee_gifts') if r['unit'] in D.UNITS and r['kind'] == 'employee_gift' and r['status'] == 'found')
    times = ev['AK-EV-CE05']
    assert times['words'] == 'Times report on Huang' and last < times['date'], (last, times['date'])
    assert last <= D.one('money', 'base_rates', kind='employee_base_rate_house')['end_date'], 'a gift dated after the reports counted'
    body = (mast(C.SERIES, ctx['n'], ctx['N']) +
            '<div class="who"><div class="name" style="font-size:20px;line-height:1.14">%s</div>' % title +
            # round 12 look: the lead held 1614 px only with this clause shorter (the reinstatement stays in it: DESIGN_NOTE round 10)
            # reader 14 #7 (round 15): "the letters" was used before any letter was introduced: they wrote
            # round 27: "told" for "wrote to" and "the letters" for "their letters" give the lead the room for the concrete clause (1614 px)
            '<div class="role" style="font-size:11.1px">On Nov. 12, 2026 three House chairmen told Huang, who resigned as '
            # round 14: the negative scoped ("no record here", the canon rule for negatives); reader 13 #4: the two companies named
            # story readers 23 #9 and 24 #3 (round 25, rule 4): why Anthropic: card 3's finding in one sentence, both halves of it (the
            # partnership: row AK-ST-PARTNER-2025 "a deep technology partnership"; the clash: AK-ST-CS07/CS08, before it), short enough for
            # the frame (no card pointer: card 3 is two cards on, and the pointer pushed the lead past 1614 px)
            'Nvidia’s chief %s (reinstated %s): sit for an interview or face a subpoena. Anthropic, which Nvidia is to invest in, clashed with '
            'it over chip exports. Each gift here (FEC, to %s) predates '
            # story reader 17 #8 (round 18): kept: a pointer to card 2 pushes "(card 3)" onto a line of its own and the lead past its 4:5
            # frame (1614 px); card 2, next, tells the report
            # story readers 19 #23 and 21 #5 (round 22): the clash sentence is card 3's; cut so the lead holds its frame with the held money said
            'the %s Times report behind the letters; no record here links the gifts to the summons.</div></div>' % (
                dfmt(ev['AK-EV-2026-11-11']['date'], False), dfmt(ev['AK-EV-2026-11-22']['date'], False),
                dfmt(split['end_date'], False),
                dfmt(times['date'], False).replace(' ', '&nbsp;')) +
            # number reader 14 (round 15): the rows count employer or occupation (one giver listed Anthropic only as occupation)
            '<div class="sec" style="margin:4px 0 3px;color:#9A3E20">Givers listing Anthropic as employer or occupation</div>'   # one line: the lead holds 1614 px (round 25: 3 px to the why-Anthropic sentence)
            '<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px">%s</div>' % ''.join(cols) +
            '<div class="cap" style="margin-top:2px">%s</div>' % ppl +
            '<div style="margin-top:2px">%s</div>' % svg +
            # reader 3 (Nov 30): the held money needs a noun and a gloss the lead has no room for; card 14 tells it (the lead stays 538 px)
            # reader 7 #3, #4 (Nov 30): the term glossed at first use, and the joint-committee amount with the part not passed on
            # reader 8 #4 (Nov 30): the term is explained on the givers card; here a pointer to it
            # reader 8 #27 asked for the top bar's amount: it does not fit the lead's 538 px (kept off; the ranks carry the scale)
            # DESIGN_NOTE round 11 (reader 10 #11): the joint-committee figure labelled with its parts (card 7's $52,000 is another sum)
            # reader 11 #5 (Nov 30): the parts are on the gift cards (7 and 14), not on card 4; the term is glossed here, at its first use
            # reader 12 #5 (Nov 30): a lighter caption; the part not yet passed on is told on cards 14 and 19 (the lead makes room for the timing fact)
            # reader 13 #8 (round 14): the ranks' period, from the base-rate row (FEC reports through its end date)
            # story readers 19 #14 and 20 #6 (round 21): the joint-committee money is given by its parts only; its sum equals card 7's window
            # sum, and one amount with two meanings was merged by readers (build check: one_meaning_hold)
            # story reader 21 #4 (round 22): "came through" implied the money reached the chairmen; it went to the committees, and the part
            # not on the chairmen's own reports by the reports' end date is said in the same sentence (the round-7 "reached" class)
            '<div class="cap">%s went to joint fundraising committees, %s; %s of it was not on the chairmen’s own reports by %s.</div>'
            % (C.and_list(['%s’s %s' % (W(k)['short'], usd(v[0])) for k, v in M.jfc_not_on_own().items() if v[0] > 0.005]), C.GLOSS_LONG['jfc'],
               usd(jn_t), dfmt(split['end_date'], False)) +
            # DESIGN_NOTE round 10: the ads-and-lobbying bullet is cut to make room for the reinstatement (cards 6, 8, 11, 15 carry them)
            foot(C.FAIR, ctx.get('nxt')))
    return dict(kicker='Lead', headline=title, html=page(body, 'lead'))


# TV_BAND (kit.py): reader 5 #19, 7 #19 (Nov 30): the ordered-spots band was too pale to see


def the_ads(u, ctx):
    """Both ads (Mast, Moolenaar) on one card; none for Crawford."""
    import datetime as _dt
    per = {}
    for k in ('mast', 'moolenaar'):
        rows = {}
        for r in D.for_unit('ads', 'pfa_ads', k, shared=False, status='found'):
            if r['kind'] not in rows or (r['date'] and not rows[r['kind']]['date']):
                rows[r['kind']] = r
        per[k] = rows
    imgs = ''.join('<div><img src="%s"><div class="cap" style="margin-top:2px"><b style="color:#141413">%s</b></div></div>' % (
        img_data(frames(k)[0]), W(k)['short']) for k in ('mast', 'moolenaar'))
    vo = quote_in(per['mast']['ad_voiceover']['words'].replace('""', '"'), 0).replace("'", '’').replace('Brian Mast', '[name]')
    assert vo.startswith('But in the wrong hands')
    vo = '…' + vo[4:]
    # one strip: each chairman's Google run and TV order window, aired spots as diamonds
    lo = min(per[k][x]['date'] for k in per for x in ('google_ad', 'tv_buy'))
    hi = max(per[k][x]['end_date'] for k in per for x in ('google_ad', 'tv_buy'))
    # reader 15 #15 (round 16): the axis ended on its Aug. 31 tick while Mast's run went on to Sept. 2: it runs to the next Monday tick
    bb = d2(hi) + _dt.timedelta(days=2)
    while bb.weekday() != 0:
        bb += _dt.timedelta(days=1)
    a = (d2(lo) - _dt.timedelta(days=2)).isoformat(); b = bb.isoformat()
    ax = TimeAxis(a, b, 84, 358)
    P, y = [], 4
    day = d2(a)
    while day <= d2(b):
        if day.weekday() == 0:
            xx = ax.x(day.isoformat())
            P.append('<line x1="%.1f" y1="0" x2="%.1f" y2="122" stroke="%s" stroke-width="0.7"/>' % (xx, xx, FAINT))
            P.append(T(xx, 134, dfmt(day.isoformat(), False), 8.4, 600, GREY, 'middle'))
        day += _dt.timedelta(days=1)
    for k in ('mast', 'moolenaar'):
        g, tv = per[k]['google_ad'], per[k]['tv_buy']
        P.append(T(0, y + 10, W(k)['short'], 10, 700, INKT))
        P.append(T(0, y + 22, 'online', 8.6, 400, GREY))
        P.append(T(0, y + 42, 'TV', 8.6, 400, GREY))
        P.append('<rect x="%.1f" y="%d" width="%.1f" height="10" rx="2.5" fill="%s"/>' % (ax.x(g['date']), y + 14, ax.x(g['end_date']) - ax.x(g['date']), ANTH))
        P.append('<rect x="%.1f" y="%d" width="%.1f" height="10" rx="2.5" fill="%s"/>' % (ax.x(tv['date']), y + 34, ax.x(tv['end_date']) - ax.x(tv['date']), TV_BAND))
        seen = collections.Counter()
        for d in re.findall(r'(Aug \d+) at', tv['words']):
            iso = '2026-08-%02d' % int(d.split()[1])
            P.append(shape('tick', ax.x(iso), y + 39 + 9 * seen[iso], 4.2, ANTH_D)); seen[iso] += 1   # reader 6 #27: a dated event, not a diamond
        y += 60
    strip = '<svg width="362" height="138" viewBox="0 0 362 138">%s</svg>' % ''.join(P)
    leg = legend([('<svg width="14" height="8"><rect width="14" height="8" rx="2" fill="%s"/></svg>' % ANTH, 'online run (Google)'),
                  ('<svg width="14" height="8"><rect width="14" height="8" rx="2" fill="%s"/></svg>' % TV_BAND, 'TV spots ordered'),
                  # reader 8 #14 (Nov 30): two spots on one day are drawn as two stacked ticks: say so
                  (legend_icon('tick', ANTH_D), 'a spot that aired (stacked: spots on the same day)')])
    tiles = []
    for k in ('mast', 'moolenaar'):
        gw, tw = per[k]['google_ad']['words'], per[k]['tv_buy']['words']
        shows = re.search(r'with ([\d,]+ to [\d,]+) showings', gw).group(1).replace(' to ', '–')
        n_ord = re.search(r'orders for (\d+) thirty-second spots, (\$[\d,]+) gross', tw)
        n_air = re.search(r'show (\d+) of them aired, (\$[\d,]+)', tw)
        # DESIGN_NOTE round 8: the two tiles become one caption line, to make room for who paid
        tiles.append('<b style="color:#141413">%s</b>: %s showings online; %s of %s TV spots aired (%s of %s ordered)' % (
            W(k)['short'], shows, n_air.group(1), n_ord.group(1), n_air.group(2), n_ord.group(2)))
    cr = D.one('ads', 'pfa_ads', row_id='AK-ADF-crawford-0')['words']
    n_sp = re.search(r'(\d+) spots, (\$[\d,]+) gross', cr)
    paid_svg, paid_note = _paid_panel()
    body = ('<div class="frames" style="margin-top:11px">%s</div>' % imgs +
            '<div class="box" style="margin-top:8px"><div class="q" style="font-size:12.2px">“%s”</div><div class="qs">The voice-over of both ads, each with his name</div></div>' % e(vo) +
            '<div class="box chart">%s%s<div class="cap" style="margin-top:4px">%s.</div></div>' % (strip, leg, '. '.join(tiles)) +
            '<div class="note">None of the group’s ads names Crawford; its %s TV spots in Arkansas, Crawford’s state (%s, July 2026), named Sen. Tom Cotton.</div>' % (n_sp.group(1), n_sp.group(2)) +
            '<div class="box"><div class="sec" style="margin:0 0 5px">Who paid for the group</div>%s<div class="note" style="margin-top:6px">%s</div></div>' % (paid_svg, paid_note))
    # story reader 19 #4 (round 20): the group's president also leads ARI (card 5), whose letter and PAC come back on cards 9 and 18
    fu10 = D.one('ads', 'pfa_funding', row_id='AK-FU-10')['words']
    assert 'Carson is also the president of Americans for Responsible Innovation' in fu10 and "Public First Action's own FEC filing lists him as its president" in fu10
    deck = ('Public First Action, a group Anthropic funds, paid for both, online and on local TV, %s to %s; the stations’ filings name each '
            'chairman. Anthropic is the only donor to the group that any record names. The group’s president, Brad Carson, also leads %s, '
            'a policy group Open Philanthropy has funded (card %d).'
            % (dfmt(lo, False), dfmt(hi), C.GLOSS_LONG['ari'], ctx.get('where', {}).get(('circle', 'all'), 6)))
    # story readers 19 #5 and 20 #7 (round 21): the ads come before the who-is-who; ARI is spelled out here, at its first use (GLOSS_FIRST)
    return C.card(ctx, 'The ads, and who paid', 'A group Anthropic funds ran ads praising Mast and Moolenaar for backing export controls on AI chips', body, deck,
                  nxt=ctx.get('nxt'), src='Sources: Google’s political-ads report (Nov. 30, 2026); the stations’ FCC files; the videos as saved; Anthropic’s '
                  'announcements; the group’s release; Reuters; Mission Local; FEC.')


def _paid_panel():
    """Who paid for Public First Action, as a panel of the ads card (DESIGN_NOTE round 8: the who-paid card folds in here):
    three tiles (Anthropic's gifts, what the group says it raised, what it reported to the FEC) and one note."""
    fu = {r['row_id']: r for r in D.rows('ads', 'pfa_funding')}
    an1, an2 = D.num(fu['AK-FU-01']['usd']), D.num(fu['AK-FU-02']['usd'])
    r80, r100 = D.num(fu['AK-FU-04']['usd']), D.num(fu['AK-FU-05']['usd'])
    d1, d2 = dfmt(fu['AK-FU-01']['date'], False), dfmt(fu['AK-FU-02']['date'], False)
    ml = fu['AK-FU-06']
    assert '"half of its total fundraising' in ml['words'].replace('""', '"') and ml['date'] == '2026-10-14'
    half = 2 * (an1 + an2)
    lo_, hi_ = min(r80, half), max(r100, half)
    fec = D.one('ads', 'pfa_ads', row_id='AK-ADE-all-1')
    assert 'reports $0 in donations received for it and names no donor' in fec['words'] and 'naming Nikki Budzinski (IL-13)' in fec['words']
    fec_usd = float(_re_s(r'\$([\d,.]+) for a TV ad', fec['words']).replace(',', ''))
    none_fec = [k for k in ('mast', 'moolenaar') if D.one('ads', 'pfa_ads', row_id='AK-ADE-%s-0' % k)['status'] == 'none']
    assert none_fec == ['mast', 'moolenaar'] and all('by Public First Action or by any committee it gave to' in D.one('ads', 'pfa_ads', row_id='AK-ADE-%s-0' % k)['words'] for k in none_fec)
    tile = ('<div class="tile" style="padding:7px 8px"><div class="tn%s" style="font-size:17px">%s</div>'
            '<div class="tl" style="font-size:9.6px;line-height:1.3;color:#4A4843">%s</div></div>')
    tiles = ('<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px">%s%s%s</div>' % (
        # story reader 17 #17 (round 18): card 14 says "Anthropic's second $20M gift": the split, from the rows
        tile % (' anth', '$%dM' % ((an1 + an2) / 1e6), 'from Anthropic: $%dM on %s and $%dM on %s, 2026' % (an1 / 1e6, d1, an2 / 1e6, d2)),
        # reader 13 #23 (round 14): each statement named, so the sources line's Mission Local supports a statement on the card
        tile % ('', '$%d–%dM' % (lo_ / 1e6, hi_ / 1e6), 'what it said it had raised: its release, %s; Reuters, %s; Mission Local, %s' % tuple(
            dfmt(fu[k]['date'], False).replace(' ', '\u00a0') for k in ('AK-FU-04', 'AK-FU-05', 'AK-FU-06'))),   # reader 12 #16
        # story reader 21 #7 (round 22): what the $0 is (the row: its one FEC report, on an ad naming another member, lists $0 in donations)
        # story readers 24 #16 and 25 #17 (round 26, rule 4): the tile in plain words, the same facts (rows AK-ADE-all-1, AK-ADE-*-0)
        tile % ('', '$0', 'in donations on its only FEC report (for an ad about another member); it filed no FEC report on these ads')))
    assert fu['AK-FU-04']['date'] == '2026-06-30' and r80 == 80e6 and r100 == 100e6 and half == 80e6 and fec_usd > 0
    terms = quote_in(fu['AK-FU-03']['words'].replace('""', '"'), 0)
    coal = quote_in(fu['AK-FU-05']['words'].replace('""', '"'), 1)
    assert coal.startswith('comes from a broad coalition of donors'), coal
    # reader 7 #11 (Nov 30): Anthropic's terms beside the ads invite a reader to infer a breach the record does not show: say what it shows
    # the row quotes Reuters' sentence: the spokesperson's words end at "donors"; "declining to disclose the rest of them" is Reuters'
    said, rest = coal.split(', declining to disclose')
    assert said == 'comes from a broad coalition of donors' and rest.strip() == 'the rest of them', (said, rest)
    # number reader 16 (round 17): Reuters gives the spokesperson's answer in indirect speech: the quoted words are Reuters's, said so
    # story reader 20 #5 (round 21): the reporter's clause "declining to disclose the rest of them" sat inside the spokesperson's quoted
    # words; only the spokesperson's words (to "donors") are quoted, Reuters' clause is told as Reuters' report
    # story readers 19 #26 and 22 #17 (round 23): Anthropic's statement on its first gift, beside its other statement on these gifts (card 20
    # points here; the quotation from the stakes row AK-ST-CS10)
    st10 = D.one('ads', 'stakes', row_id='AK-ST-CS10')
    q10 = re.search(r'"([^"]+)"', st10['words'].replace('""', '"')).group(1).replace('Nor are they ', '')
    note = ('The group need not name its donors; Reuters wrote that a spokesperson said its money “%s”, and that the spokesperson '
            'declined to name the others. Anthropic says its gifts “%s”; on its first gift, it said the policies it backs are not “%s”. '
            'No record shows whose money paid for these ads.' % (e(said), e(terms), e(q10)))   # reader 8 #14: said once
    return tiles, note


CMTE_SHORT = {'Intelligence': 'Intel.', 'Energy and Commerce': 'E&C'}


def _own_cmte_votes(u, only=None):
    """number reader 8 (Nov 30): a bill that no Foreign Affairs vote record covers can still have its own committee's vote, in its
    Congress.gov actions (lobbying rows committee_actions, kind bill_action): {bill: (tally, committee)}, the committee from the action
    "Reported ... by the Committee on X"."""
    acts = D.rows('lobbying', 'committee_actions', kind='bill_action')
    out = {}
    for r in acts:
        if r['unit'] != u or (only is not None and r['words'].split(':')[0] not in only):
            continue
        m = re.match(r'(H\.R\. \d+): .*?Ordered to be Reported.*? by (?:the Yeas and Nays: (\d+) - (\d+)|(Voice Vote)|(Unanimous Consent))', r['words'])
        if not m:
            continue
        cm = [re.search(r'by the Committee on ([A-Z][^.]+?)\.', x['words']).group(1) for x in acts
              if x['words'].startswith(m.group(1) + ':') and re.search(r'Reported .*by the Committee on [A-Z]', x['words'])]
        if not cm:
            continue
        tally = '%s–%s' % (m.group(2), m.group(3)) if m.group(2) else ('voice' if m.group(4) else 'consent')
        out[m.group(1)] = (tally, cm[0])
    return out


def _ds_gloss(subj):
    """Story readers 25 #16a and 26 #19 (round 27, rule 4): DeepSeek glossed at its first use in the post (card 2), from the letter's own
    text: it names "Hangzhou DeepSeek Artificial Intelligence Basic Technology Research Co., Ltd. (DeepSeek)", and the committee's letter of
    Jul 18, 2025 sets DeepSeek among "PRC AI companies"."""
    l1 = D.saved_text('committees', 'letters/2025-04-16_Nvidia-Letter.txt')
    l2 = D.saved_text('committees', 'letters/2025-07-18_letter-to-commerce-h20-chip.txt')
    assert 'Hangzhou DeepSeek Artificial Intelligence Basic Technology Research Co., Ltd. (DeepSeek)' in l1
    assert 'Beyond their use by DeepSeek, there is growing evidence that Nvidia’s H20 chips are being used by PRC AI companies' in l2
    assert subj.count('by DeepSeek of ') == 1, subj
    return subj.replace('by DeepSeek of ', 'by DeepSeek, a Chinese AI company, of ')


def bill_lobbying(u, ctx):
    """His bill or bills, the committee votes, and the lobbying reports naming them, quarter by quarter."""
    w = W(u)
    rs = [r for r in D.rows('lobbying', 'reports_naming_bills', unit=u, status='found') if r['year'] >= '2025']
    by = collections.defaultdict(dict)
    for r in rs:
        by[r['side']].setdefault('%s Q%s' % (r['year'], r['quarter'][-1]), {})[r['uuid']] = r['in_house'] == 'yes'
    def cells(side):
        return {q: ['in' if ih else 'firm' for _, ih in sorted(d.items(), key=lambda kv: not kv[1])] for q, d in by[side].items()}
    n = {s: len({r['uuid'] for r in rs if r['side'] == s}) for s in ('anthropic', 'nvidia', 'network')}
    rows = [('Anthropic', '%d reports' % n['anthropic'], cells('anthropic'), ANTH), ('Nvidia', '%d reports' % n['nvidia'], cells('nvidia'), NV)]
    if n['network']:
        # reader 4 #6: not all are grantees; the label stays short (the long one ran into the grid) and the footnote says what the groups are
        # reader 6 #4 (Nov 30): the row is the two action funds' lobbying: say so (the footnote names them and their ties)
        # story reader 22 #5 (round 23): on Mast's card the action funds' reports name only H.R. 5300, his State Department bill, not the
        # chip bill of the headline: the row says which bill when its reports name one alone (from the rows)
        _nb = sorted({r['bill'] for r in rs if r['side'] == 'network'})
        rows.append(('Action funds²', ('%d reports, on %s' % (n['network'], _nb[0])) if len(_nb) == 1 else '%d reports' % n['network'], cells('network'), NET))
    qs = QUARTERS[QUARTERS.index(min(q for s in by for q in by[s])):] if u == 'mast' else QUARTERS
    grid = quarter_grid(rows, qs, width=362)
    leg = legend([('<svg width="14" height="8"><rect width="14" height="8" rx="1.5" fill="%s"/></svg>' % INK2, 'filled: filed by its own staff (in each row’s colour)'),   # story reader 17 #21 (round 18)
                  ('<svg width="14" height="8"><rect x="0.6" y="0.6" width="12.8" height="6.8" rx="1.5" fill="#FFF" stroke="%s" stroke-width="1.2"/></svg>' % INK2, 'outline: by a firm it hired'),
                  ('', 'one block = one quarterly report')])   # reader 8 #20: the marks are blocks
    votes = {}
    for r in D.rows('lobbying', 'committee_actions', unit=u, kind='committee_vote_record'):
        if r['words'].split('vote "')[-1].lower().startswith('to report'):
            votes[r['bill']] = r
    bills = collections.OrderedDict()
    for r in sorted(rs, key=lambda r: r['role_date']):
        bills.setdefault(r['bill'], {'title': r['bill_title'].replace(' of 2025', ''), 'role': r['role'], 'anthropic': set(), 'nvidia': set(), 'network': set()})[r['side']].add(r['uuid'])
    # a count that rests only on reports naming the Senate version's number gets a dagger and a line in the note (reader 2, Nov 30)
    comp = {}
    for (k, sd) in {(r['bill'], r['side']) for r in rs}:
        hn = {r['how_named'] for r in rs if r['bill'] == k and r['side'] == sd}
        if all(h.startswith('companion number') for h in hn):
            comp[(k, sd)] = sorted({re.search(r'\((S\. \d+)\)', h).group(1) for h in hn})
    def cnt(k, sd, v):
        return ('%d†' % len(v[sd]) if (k, sd) in comp else len(v[sd])) if v[sd] else '–'
    # reader 7 #25 (Nov 30): a bill whose own description is not about chips gets that description, from its bill row (plain_words)
    rr = {r['bill']: r for r in D.rows('lobbying', 'bills', unit=u, kind='bill_role')}
    def gloss(k):
        pw = rr[k]['plain_words'] if k in rr else ''
        pw = re.sub(r'"([^"]*)"', '“\\1”', pw).replace("'", '’')
        pw = re.split(r'(?<=[a-z])[;:]\s|,\s(?:and|or|which)\s', pw)[0]   # reader 10 #22 (Nov 30): shorter, its first clause
        pw = re.sub(r'\s*\([^)]*\)', '', pw)                                  # and without its parentheses
        # reader 12 #22 (Nov 30): two chip bills no card explains (Remote Access, Chip Security) get their row's first clause too
        if k in ('H.R. 2683', 'H.R. 3447') and pw:
            return '; ' + re.split(r',\s(?:such as|under)\s', pw)[0]
        return ('; ' + pw) if pw and not re.search(r'chip|semiconductor|integrated circuit|export|artificial intelligence|\bAI\b', pw, re.I) else ''
    own_v = _own_cmte_votes(u, set(bills))
    def vcell(k):
        if k in votes:
            return '%s–%s' % (votes[k]['yeas'], votes[k]['nays'])
        if k in own_v:
            t_, c_ = own_v[k]
            return '%s<div style="font-size:8px;font-weight:600;color:#77736A">%s</div>' % (t_, e(CMTE_SHORT.get(c_, c_)))
        return '–'
    # DESIGN_NOTE round 9 (reader 8 #7): on Crawford's card the shared bills are marked as such (card 11 holds the same reports)
    moo_bills = ({r['bill'] for r in D.rows('lobbying', 'reports_naming_bills', unit='moolenaar', status='found') if r['year'] >= '2025'}
                 if u == 'crawford' else set())
    c_moo = ctx.get('where', {}).get(('bill_lobbying', 'moolenaar'))
    # reader 11 #22 (Nov 30): a bill number never breaks across lines
    tr = ''.join('<tr><td><b>%s</b> <span style="color:#77736A;white-space:nowrap">%s</span><div style="font-size:9.4px;color:#77736A">%s</div></td><td class="r">%s</td>'
                 '<td class="a">%s</td><td class="n">%s</td><td class="w">%s</td></tr>' % (
                     e(v['title']), k, ('he sponsors it' if v['role'] == 'sponsor' else 'he cosponsors it') + e(gloss(k)) +
                     ('; Moolenaar’s too (card %d)' % c_moo if k in moo_bills and c_moo else ''),
                     vcell(k), cnt(k, 'anthropic', v), cnt(k, 'nvidia', v), cnt(k, 'network', v)) for k, v in bills.items())
    dagger = ' '.join('†%s: the report%s named only %s, the Senate version.' % (k, '' if len(bills[k][sd]) == 1 else 's', ' and '.join(ss))
                      for (k, sd), ss in sorted(comp.items()))
    # reader 11 #22 (Nov 30): the column heads at one size, spaced evenly (ANTHROPIC had been set smaller to fit 40 px)
    table = ('<table style="width:100%%;border-collapse:collapse;font-size:10.4px;line-height:1.28"><tr style="color:#77736A;font-size:8.6px;'
             'font-weight:700"><td>Bill</td><td class="r">Vote¹</td><td class="a">Anthropic</td><td class="n">Nvidia</td><td class="w">Funds²</td></tr>%s</table>'
             '<style>td{padding:3px 2px;border-top:1px solid #EEEBE2;vertical-align:top}td.r,td.a,td.n,td.w{text-align:right;font-weight:700;white-space:nowrap;width:48px}'
             'td.a{color:#9A3E20}td.n{color:#4A4843}td.w{color:#5B4182}</style>') % tr
    names = {'CENTER FOR AI SAFETY ACTION FUND, INC.': 'the Center for AI Safety’s action fund', 'OPEN PHILANTHROPY ACTION FUND': 'Open Philanthropy’s action fund',
             'AMERICANS FOR RESPONSIBLE INNOVATION': 'Americans for Responsible Innovation'}
    rel = D.one('ads', 'key_links', row_id='AK-KEY-op-related')['words']
    assert 'Open Philanthropy Action Fund' in rel and 'Cari Tuna is president of it and of the Action Fund' in rel
    cais = D.one('ads', 'grants', row_id='AK-GR-cais-total')
    n_cais = int(re.search(r'in (\d+) awards', cais['words']).group(1))
    tie = {'OPEN PHILANTHROPY ACTION FUND': 'Open Philanthropy’s action fund (the Open Philanthropy Action Fund, a related organization with the same president)',
           'CENTER FOR AI SAFETY ACTION FUND, INC.': 'the Center for AI Safety Action Fund (Open Philanthropy’s %s in %d awards, %s–%s, went to the '
                                                     'Center for AI Safety itself)' % (
                                                         '$%.1fM' % (D.num(cais['usd']) / 1e6), n_cais, cais['date'][:4], cais['end_date'][2:4]),
           'AMERICANS FOR RESPONSIBLE INNOVATION': 'Americans for Responsible Innovation'}
    # DESIGN_NOTE 3 (reader 4 #13): the table's columns and the groups are defined once, on the first bill card; the others point to it
    bl = [k for k in D.UNITS if ('bill_lobbying', k) in ctx.get('where', {})]
    first_bl = bl[0] if bl else u
    all_net = [r for k in D.UNITS for r in D.rows('lobbying', 'reports_naming_bills', unit=k, status='found') if r['year'] >= '2025' and r['side'] == 'network']
    gl = sorted({tie.get(r['client'], r['client'].title()) for r in all_net})
    groups = ' and '.join(gl) if gl else 'none'
    others_n = [ctx['where'][('bill_lobbying', k)] for k in bl if k != first_bl]
    cms_here = sorted({c_ for (_, c_) in _own_cmte_votes(u, set(bills)).values()})
    if u == first_bl:
        # reader 5 #8, #22 (Nov 30): one named set for the groups (card 4 defines it); two marks for two notes
        # number reader 8 (Nov 30): a bill another committee sent to the House shows that committee's vote, named under it
        # reader 9 #24 (Nov 30): each card defines only the committee abbreviations its own table uses
        cms = cms_here
        # reader 9 #11 (Nov 30): the action funds are introduced on card 5 (C.action_funds_gloss); the footnote points there
        defn = ('¹Vote: the vote of the committee that sent the bill to the House, Foreign Affairs unless another is named under it%s. '
                '²Action funds: the two that lobby on these bills (card %d), here and on cards %s. One report can name several bills.'
                % ((' (%s)' % '; '.join('%s: %s' % (CMTE_SHORT.get(c_, c_), c_) for c_ in cms if CMTE_SHORT.get(c_, c_) != c_)) if cms else '',
                   ctx.get('where', {}).get(C.GLOSS_FIRST['funds'], 5), ' and '.join(str(x) for x in others_n)))
        assert all(r['client'] in tie for r in all_net), 'a groups-side client without a stated tie'
        assert {r['client'] for r in all_net} <= set(C.ACTION_FUND_CLIENTS), 'the network row holds a client other than the two action funds'
    else:
        # reader 8 #20 (Nov 30): "a report names a bill" is said once per card, in the deck
        ab = '; '.join('%s: %s' % (CMTE_SHORT.get(c_, c_), c_) for c_ in cms_here if CMTE_SHORT.get(c_, c_) != c_)
        defn = ('¹Votes and ²action funds as on card %d%s; one report can name several bills.'
                % (ctx['where'][('bill_lobbying', first_bl)], ' (%s)' % ab if ab else ''))
    lobby_box, chart_title, extra = '', 'Reports naming any of his bills', ''
    net_bills = sorted({r['bill'] for r in rs if r['side'] == 'network'})
    if u == 'mast':
        v = votes['H.R. 6875']
        assert 'high-risk actors' in D.rows('lobbying', 'bills', row_id='LB-BL031')[0]['plain_from']   # the bill's long title
        # round 14 (quote check): "high-risk actors" was not the title's words; quote them as the bill row copies them (its long short
        # title, which the Senate version shares: "same title")
        _comp = D.rows('lobbying', 'bills', row_id='LB-BL031')[0]['senate_companions']
        assert 'same title' in _comp and 'to Covered High-Risk Actors Act' in _comp, _comp
        # story reader 20 #23 (round 21): "either of his bills" implied he has two; the same title as the other bill cards
        # reader 2 (Nov 30): one finding in the headline; the counts are of reports naming the AI bill itself
        ai = {sd: len({r['uuid'] for r in rs if r['side'] == sd and r['bill'] == 'H.R. 6875'}) for sd in ('anthropic', 'nvidia')}
        assert ai['anthropic'] == n['anthropic'], (ai, n)
        hl = ('Anthropic’s lobbyists named Mast’s AI chip-export bill in %d reports; Nvidia’s named it in %d' % (ai['anthropic'], ai['nvidia']))
        # reader 5 #4 (Nov 30): the same rule for the three (every bill he sponsors or cosponsors); Mast cosponsors none of the others' chip bills
        others_chip = {r['bill'] for k in D.UNITS if k != u for r in D.rows('lobbying', 'reports_naming_bills', unit=k, status='found')
                       if r['year'] >= '2025'} - {r['bill'] for r in rs}
        mine_roles = {r['bill'] for r in D.rows('lobbying', 'bills', unit=u, kind='bill_role')}
        assert others_chip and not (others_chip & mine_roles), others_chip & mine_roles
        oth = [ctx['where'][('bill_lobbying', k)] for k in D.UNITS if k != u and ('bill_lobbying', k) in ctx.get('where', {})]
        # reader 6 #8 (Nov 30): the deck keeps the bill, the vote, Anthropic's support and the one qualification; the counting rule and
        # ARI (a backer whose own reports are not in the action funds' row) go to the note
        # reader 7 #13 (Nov 30): Nvidia's position too, if a row holds it (none does: asserted, as for Anthropic and GAIN on card 12)
        nv_ow = [r for r in D.rows('committees', 'statements') + D.rows('ads', 'stakes') if r['side'] == 'nvidia' and 'overwatch' in r['words'].lower()]
        assert not nv_ow, 'a row now gives Nvidia’s position on the AI OVERWATCH Act: say it'
        # the support is Axios's report (row ST-anthropic-iti-20260908), not a statement of Anthropic's that a row holds: attribute it
        ax = D.one('committees', 'statements', row_id='ST-anthropic-iti-20260908')
        assert 'Anthropic supports all three bills' in ax['words'] and 'AI OVERWATCH Act' in ax['words']
        # reader 8 #15 (Nov 30): the committee's listing of ARI among the backers goes into the deck, out of the long note
        ari_b = _cone_st('ST-mast-overwatch-intro-ari')
        assert 'Americans for Responsible Innovation' in ari_b['quote'] and "His committee's release introducing the AI OVERWATCH Act" in ari_b['words']
        # reader 11 #13 (Nov 30): "passed" read as the House; the release listed ARI among the bill's backers (not the committee's)
        # number reader 14 (round 15): the words are the spelled-out short title's, not the official ("full") title's
        # reader 15 #14 (round 16): "spelled-out short title" was jargon: the term, and where it comes from, in plain words
        deck = ('His AI OVERWATCH Act would require a license to export advanced AI chips to “Covered High-Risk Actors” (the bill’s own term); '
                'his committee approved it %s–%s on '
                'Jan. 21, 2026. The committee’s release introducing it listed ARI, a policy group Open Philanthropy has funded (card %d), among the bill’s backers. Axios '
                'reported that Anthropic supports it; no record here gives Nvidia’s position. A report names a bill, not the side the lobbyist took.'
                # story reader 21 #16 (round 22): the fact cited is the funding, set out on the who-is-who card (GLOSS_FIRST['funds'])
                % (v['yeas'], v['nays'], ctx['where'][C.GLOSS_FIRST['funds']]))
        assert net_bills == ['H.R. 5300'], net_bills
        # number reader 2: the third report covers Oct-Dec 2025 and was filed Jan 20, 2026, after the AI bill was introduced
        assert all(r['period'].startswith('2025-') for r in rs if r['side'] == 'network')
        ari_no = D.one('lobbying', 'none', row_id='LB-NO013')
        assert ari_no['status'] == 'none' and 'Americans for Responsible Innovation' in ari_no['words']
        n_ari = int(re.search(r'None of the (\d+) current reports filed for Americans for Responsible Innovation', ari_no['words']).group(1))
        # number reader 7 (Nov 30): "none of the other chip bills" holds for the window counted (2025-26); in 2024 he cosponsored the
        # ENFORCE Act, which two Nvidia reports of 2024 name: say the window, and the 2024 bill, from the rows
        old = [r for r in D.rows('lobbying', 'reports_naming_bills', unit=u, status='found') if r['year'] < '2025']
        old_b = sorted({r['bill'] for r in old})
        assert old_b == ['H.R. 8315'] and {r['side'] for r in old} == {'nvidia'}, (old_b, {r['side'] for r in old})
        bl_old = [r for r in D.rows('lobbying', 'bills', unit=u, kind='bill_role') if r['bill'] == old_b[0]]
        assert len(bl_old) == 1 and bl_old[0]['date'][:4] == '2024' and 'the ENFORCE Act' in bl_old[0]['words']
        n_old = len({r['uuid'] for r in old})
        assert 'a State Department policy bill' in rr['H.R. 5300']['plain_words']   # the table says what H.R. 5300 is (gloss)
        oth_n = [D.WHO[k]['short'] for k in D.UNITS if k != u and ('bill_lobbying', k) in ctx.get('where', {})]
        # number reader 11 (Nov 30): ARI's one replaced report (LB-RP137) was replaced by a second report for that quarter, not an amendment
        ari_rep = [r for r in D.rows('lobbying', 'reports') if 'RESPONSIBLE INNOVATION' in r['client'].upper() and r['what'].startswith('report (replaced')]
        assert len(ari_rep) == 1, len(ari_rep)
        ari_how = 'an amended report counted once' if 'amendment' in ari_rep[0]['what'] else 'one quarter’s report filed twice, counted once'
        note = ('The action funds’ %d reports, all for periods of 2025, named only his other bill, H.R. 5300. '
                'None of the %d lobbying reports filed for ARI, 2024–26 (%s), names any of the three chairmen’s bills.' % (n['network'], n_ari, ari_how))
        # reader 9 #11 (Nov 30): the counting rule and the 2024 bill in a short note of their own
        # reader 12 #3, DESIGN_NOTE round 13: "Mast cosponsors none of the bills counted for Moolenaar and Crawford" was true to the letter but
        # hid the overlap a reader meets on cards 11, 15 and 18: both cosponsor his AI OVERWATCH Act (bill rows), so its reports count for them
        co_ow = [k for k in D.UNITS if k != u and any(r['bill'] == 'H.R. 6875' for r in D.rows('lobbying', 'bills', unit=k, kind='bill_role'))]
        assert co_ow == [k for k in D.UNITS if k != u], co_ow
        # number reader 13 (round 14): "Mast cosponsors none of their other bills" was wrong as worded: he has a role on other bills of
        # theirs (e.g. H.R. 5563, Crawford's); what holds is that none of those is named in a report (others_chip & mine_roles is empty)
        their_roles = {r['bill'] for k in D.UNITS if k != u for r in D.rows('lobbying', 'bills', unit=k, kind='bill_role')}
        shared_unnamed = (their_roles & mine_roles) - {'H.R. 6875'}
        assert shared_unnamed and not (shared_unnamed & others_chip), (len(shared_unnamed), shared_unnamed & others_chip)
        extra += ('<div class="note">How reports are counted, here and on cards %s: every bill a chairman sponsors or cosponsors that a '
                  'report of 2025–26 names. %s cosponsor his AI OVERWATCH Act, so its reports count for them too; their other bills that '
                  'reports name are not his, so they are not counted here. %s</div>'
                  % (' and '.join(str(x) for x in oth), ' and '.join(D.WHO[k]['short'] for k in co_ow), EV.earlier_bills_sentence(u)))
        # number reader 26 #3, #4 (round 27): the earlier bill's sentence comes from one function for the three bills cards
        assert EV.earlier_bills_sentence(u) == 'In 2024 he cosponsored %s, the ENFORCE Act; %s Nvidia reports of 2024 name it.' % (
            old_b[0].replace(' ', '\u00a0'), C.word_n(n_old)), EV.earlier_bills_sentence(u)
        # reader 15 #14 (round 16): the card cites 2024 reports (ARI's, Nvidia's on H.R. 8315) and shows no post on X
        assert n_old and ari_no
        src = 'Sources: lobbying reports (LD-2), 2024 to the third quarter of 2026; Congress.gov; Foreign Affairs markup records and releases; Axios, Sept. 8, 2026.'
    elif u == 'moolenaar':
        # reader 6 #10 (Nov 30): one finding (the two sides named his bills equally often); Anthropic's position on GAIN is in no row: say so
        if n['anthropic'] == n['nvidia']:
            hl = 'Anthropic’s and Nvidia’s lobbyists each named bills Moolenaar sponsors or cosponsors in %d reports' % n['anthropic']
        else:
            hl = 'Anthropic’s lobbyists named bills Moolenaar sponsors or cosponsors in %d reports; Nvidia’s, in %d' % (n['anthropic'], n['nvidia'])
        anth_gain = [r for st_ in ('statements',) for r in D.rows('committees', st_) if r['side'] == 'anthropic' and 'gain ai' in r['words'].lower()]
        anth_gain += [r for r in D.rows('ads', 'stakes') if r['side'] == 'anthropic' and 'gain ai' in r['words'].lower()]
        assert not anth_gain, 'a row now gives Anthropic’s position on GAIN: say it'
        # story reader 22 #6 (round 23): the deck first says which bills the 12 name most, per side, from the rows (the Chip Security Act
        # leads for Nvidia, Mast's AI OVERWATCH Act for Anthropic); then his own bill
        _pb = collections.defaultdict(lambda: collections.defaultdict(set))
        for r in rs:
            if r['side'] in ('anthropic', 'nvidia'):
                _pb[r['bill']][r['side']].add(r['uuid'])
        _top = sorted(_pb, key=lambda b: -(len(_pb[b]['anthropic']) + len(_pb[b]['nvidia'])))[:2]
        _sp = {r['bill']: D.WHO[k]['short'] for k in D.UNITS for r in D.rows('lobbying', 'bills', unit=k, kind='bill_role') if r['role'] == 'sponsor'}
        _tt = {r['bill']: r['bill_title'].replace(' of 2025', '') for r in rs}
        def _bn(b):
            own = _sp.get(b)
            return ('%s’s %s' % (own, _tt[b])) if own and own != w['short'] else 'the %s' % _tt[b]
        def _cnt(b):
            a_, n_ = len(_pb[b]['anthropic']), len(_pb[b]['nvidia'])
            return ('Nvidia’s %d, Anthropic’s %d' % (n_, a_)) if n_ >= a_ else ('Anthropic’s %d, Nvidia’s %d' % (a_, n_))
        assert len(_top) == 2 and all(b not in ('H.R. 5885',) for b in _top), _top
        deck = ('The bills these reports name most are %s (%s reports) and %s (%s). '
                % (_bn(_top[0]), _cnt(_top[0]), _bn(_top[1]), _cnt(_top[1])))
        deck += ('His own bill, the GAIN AI Act, would make chip exporters certify that American buyers come first. Nvidia said it opposed the idea; '
                'ARI, which Open Philanthropy has funded, called it a “major win”. No record here gives Anthropic’s '
                'position on it: a report names a bill, not a side.')
        ari = [r for r in D.rows('committees', 'posts', row_id='PO-moolenaar-reposts-ari') if r['status'] == 'found']
        assert len(ari) == 1 and 'calling on Congress to pass the GAIN AI Act' in ari[0]['words'] and '(release of Oct 30, 2025)' in ari[0]['words']
        assert "his committee's account, @ChinaSelect, reposted" in ari[0]['words']
        # number reader 17 (round 18): ARI's post says experts are calling on Congress; give its own first sentence, from the saved repost
        _rt = ari[0]['quote']
        assert _rt.startswith('RT @americans4ri: '), _rt[:40]
        ari_said = _rt[len('RT @americans4ri: '):].split('. ')[0] + '.'
        assert ari_said == 'This week, national security experts including former officials are calling on Congress to pass the GAIN AI Act.', ari_said
        # reader 2 (Nov 30): shorter, and whose account; the Senate-amendment sentence goes to the deck
        deck += ' It was first offered in the Senate, as an amendment to the defense bill; reports naming that version are counted.'
        # DESIGN_NOTE round 10: why the votes are Foreign Affairs votes is said once, on his gifts card; here a pointer
        note = ('The chip bills’ votes are in Foreign Affairs, Mast’s committee (card %d). On %s his own committee’s X account, @ChinaSelect, reposted a post by '
                'ARI: “%s”' % (ctx.get('where', {}).get(C.GLOSS_FIRST['fa_chip'], 0), dfmt(ari[0]['date']), ari_said))
        # number reader 26 #4 (round 27): his 2024 bill named by 2024 reports is said as on card 8, from the same function
        _eb = EV.earlier_bills_sentence(u)
        assert _eb.startswith('In 2024 he was an original cosponsor of H.R.\u00a08315, the ENFORCE Act;'), _eb
        note += ' ' + _eb
        src = ('Sources: lobbying reports (LD-2), %s to the third quarter of 2026; Congress.gov; Foreign Affairs markup records; TechSpot, Sept. 4, 2025; posts on X.'
               % min(r['year'] for b_, rs_ in EV.earlier_named_bills(u) for r in rs_))
    else:
        # DESIGN_NOTE round 8 (readers 3 #19, 4 #4, 5 #7, 7 #7): Crawford gets a bills card like the others'; his lobbyists' gifts and his
        # committee are the next card (lobby_committee)
        FULL_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
        # number reader 26 #3, #4 (round 27): one rule for the three bills cards; Crawford has no bill named only by earlier reports
        assert EV.earlier_bills_sentence(u) == '' and not EV.earlier_named_bills(u)
        iaa = [r for r in rs if r['bill'] == 'H.R. 9624' and r['side'] == 'anthropic']
        assert len({r['uuid'] for r in iaa}) == 1 and iaa[0]['how_named'].startswith('companion number') and iaa[0]['period'] < iaa[0]['role_date']
        # number reader 3 (Nov 30): the report covers April to June and was filed July 20, after the House bill of July 9: word it by its period
        pa, pb = re.match(r'(\d{4}-\d\d-\d\d) to (\d{4}-\d\d-\d\d)', iaa[0]['period']).groups()
        sen = re.search(r'\((S\. \d+)\)', iaa[0]['how_named']).group(1)
        moo_rs = [r for r in D.rows('lobbying', 'reports_naming_bills', unit='moolenaar', status='found') if r['year'] >= '2025']
        ov = {sd: len({r['uuid'] for r in rs if r['side'] == sd} & {r['uuid'] for r in moo_rs if r['side'] == sd}) for sd in ('anthropic', 'nvidia')}
        c12 = ctx.get('where', {}).get(('bill_lobbying', 'moolenaar'), 12)
        moo_b = {r['bill'] for r in moo_rs}
        shared = [k for k in bills if k in moo_b]
        # DESIGN_NOTE round 9 (reader 8 #2, #7): the overlap with Moolenaar's card is the finding; what differs is his own bill's one report
        own_sp = sorted({r['bill'] for r in rs if r['role'] == 'sponsor'})
        assert own_sp == ['H.R. 9624'] and {r['side'] for r in rs if r['role'] == 'sponsor'} == {'anthropic'}, own_sp
        ov['network'] = len({r['uuid'] for r in rs if r['side'] == 'network'} & {r['uuid'] for r in moo_rs if r['side'] == 'network'})
        # DESIGN_NOTE round 12 (readers 8, 10, 11: card 15 reprinted card 11's per-bill table): the overlap is one strip, and what differs,
        # his own bill's one report, is the only other line; no per-bill counts (they are card 11's)
        same = all(ov[sd] == n[sd] for sd in ('anthropic', 'nvidia', 'network'))
        chip = {b['bill'] for b in M.chip_bills(u)}
        assert shared == [k for k in bills if k != 'H.R. 9624'] and set(shared) <= chip, (shared, chip)
        ivt = _own_cmte_votes(u).get('H.R. 9624')
        assert ivt and ivt[1] == 'Intelligence', ivt
        when_v = dfmt([r['date'] for r in D.rows('lobbying', 'committee_actions', kind='bill_action')
                       if r['words'].startswith('H.R. 9624:') and 'Ordered to be Reported' in r['words']][0])
        # reader 12 #3 (Nov 30): one of the four is Mast's own bill: say so where the overlap is told (card 8 says it from his side)
        mast_sp = sorted({r['bill'] for r in D.rows('lobbying', 'bills', unit='mast', kind='bill_role') if 'sponsor' in r['words'].lower()
                          and 'cosponsor' not in r['words'].lower()} & set(shared))
        assert mast_sp == ['H.R. 6875'], mast_sp
        if same:
            # reader 11 #8 (Nov 30): the headline as the reader proposed it; reader 12 #3: Mast's bill named among the four
            # reader 13 #6 (round 14): he cosponsors them ("his bills" read as his own); the reports' counts in the headline
            # reader 14 #6 (round 15): one finding (the reports are the same); the bills and Mast's among them go to the deck
            n_co = {sd: len({r['uuid'] for r in rs if r['side'] == sd and r['bill'] in shared}) for sd in ('anthropic', 'nvidia')}
            assert n_co == {sd: n[sd] for sd in ('anthropic', 'nvidia')} == {sd: ov[sd] for sd in ('anthropic', 'nvidia')}, (n_co, n, ov)
            # reader 15 #3 (round 16): the headline was a counting rule; a finding about Crawford, with the overlap
            assert n_co['anthropic'] == n_co['nvidia']
            # story reader 18 #4 (round 19): the headline is the finding the card draws (its table: the reports); the witness listings,
            # drawn in the committee section below, go to the deck
            # story readers 20 #9 and 22 #9 (round 23, rule 4): the headline repeated card 11; it states the card's new finding (the table's
            # second row: no report names his own bill by its number), and the shared 12 open the deck
            # story reader 23 #8 (round 24; readers 22 and 23 on this headline): "by its own number" was a technicality the headline leaned
            # on; the plain finding, true of every report (no report names H.R. 9624, asserted below); the Senate counterpart stays in the footnote
            # number reader 24 and story reader 24 #6 (round 25): round 24's headline said no report named it, while row LB-BL529 counts
            # one Anthropic report by the companion rule the cards use for every bill (S. 4615); the headline states both, within the
            # reports read (Anthropic's and Nvidia's), true without its footnote (build check: own_bill_count_hold)
            # story readers 24 #6 and 25 #4 (round 26, rule 4): round 25's headline needed two readings and read against the table's "1†"; the
            # headline is the card's main finding (the 12 reports each, the same as Moolenaar's), computed; his own bill's one report goes
            # to the deck's first sentence, within the reports read, "by its number" (own_bill_count_hold)
            hl = ('Lobbyists for Anthropic and for Nvidia named chip bills Crawford cosponsors in %d reports each, the same reports as for Moolenaar'
                  % n_co['anthropic'])
            # DESIGN_NOTE round 18 (story reader 17 #3, #15; number reader 17): "each named the four" read as every report naming all four,
            # and Nvidia's reports name three of them; "named it, under its Senate number" called a Senate bill named before his House bill
            # existed his own. The route from the rows: one or more of the bills, per side; the Senate bill by its number and title, and
            # his House bill's date after that quarter. No report names H.R. 9624 by its own number (asserted).
            named = {sd: {r['bill'] for r in rs if r['side'] == sd and r['bill'] in shared} for sd in ('anthropic', 'nvidia')}
            assert named['anthropic'] == set(shared), named
            miss_nv = [k for k in shared if k not in named['nvidia']]
            assert miss_nv == ['H.R. 8170'] and 'name 3 (H.R. 3447, H.R. 5885, H.R. 6875)' in D.one('lobbying', 'none', row_id='LB-NO044')['words'], miss_nv
            assert [r['how_named'] for r in rs if r['bill'] == 'H.R. 9624'] == ['companion number (S. 4615)'], [r['how_named'] for r in rs if r['bill'] == 'H.R. 9624']
            assert [r['side'] for r in rs if r['bill'] == 'H.R. 9624'] == ['anthropic']   # round 23: the deck says "one Anthropic report"
            assert iaa[0]['role_date'] > pb and iaa[0]['role_date'] == '2026-07-09', (iaa[0]['role_date'], pb)
            sen_row = D.one('lobbying', 'committee_actions', row_id='LB-CA0222')
            assert sen_row['words'].startswith('%s, the %s, the Senate bill of the same title as H.R. 9624' % (sen, bills['H.R. 9624']['title'])), sen_row['words'][:120]
            # round 18 look: nine deck lines; Mast's bill among the four is named in the table row below ("AI OVERWATCH Act (Mast’s)")
            # story reader 18 #4 (round 19): S. 4615 told once (the dagger); the five bills card 14 points to are the table's two rows
            # (the four shared, by title, and his own); the listings finding in one clause, from the committee rows (asserted below)
            # story reader 19 #15 (round 20): "Each of the 12 names one or more of the four in the table" was hard to parse
            # story readers 20 #9, 22 #9 and 26 #5 (the 12-reports headline repeated card 11) and 24 #6, 25 #4 (the own-bill headline was
            # tangled), round 27: the headline is the committee finding (set below, from crawford_cmte); the 12 reports open the deck
            deck = ('Anthropic’s and Nvidia’s lobbyists named chip bills he cosponsors in %d reports each, as for Moolenaar '
                    '(card %d): each names one or more of the %s bills the two share (the table), and Nvidia’s never '
                    'named the %s. No report for Anthropic or Nvidia named his own bill by its number (H.R.\u00a09624); one Anthropic report, for a '
                    'quarter that ended before he introduced it, named the Senate bill of the same title (†). His bill passed his committee by %s '
                    'vote on %s. A report names a bill, not a side.'
                    % (n_co['anthropic'], c12, C.word_n(len(shared)), bills[miss_nv[0]]['title'],
                       'voice' if ivt[0] == 'voice' else 'a %s' % ivt[0], when_v))
            assert 'AI OVERWATCH Act (Mast’s)' in ', '.join(bills[k]['title'] + (' (Mast’s)' if k in mast_sp else '') for k in shared)
        else:
            hl = 'Anthropic’s lobbyists named bills Crawford sponsors or cosponsors in %d reports; Nvidia’s, in %d' % (n['anthropic'], n['nvidia'])
            deck = ('%d of the %d Anthropic and %d of the %d Nvidia reports here are also counted on card %d. A report names a bill, not the '
                    'side the lobbyist took.' % (ov['anthropic'], n['anthropic'], ov['nvidia'], n['nvidia'], c12))
        assert dagger.count('†') == 1 and sen in dagger, (dagger, sen)
        # reader 11 #17 (Nov 30): that quarter has three Anthropic reports here; the one naming his own bill names three shared bills too,
        # so it is named by what it holds: S. 4615 alone of that bill's numbers (rows: how_named "companion number")
        q_n = len({r['uuid'] for r in rs if r['side'] == 'anthropic' and r['period'] == iaa[0]['period']})
        in_shared = iaa[0]['uuid'] in {r['uuid'] for r in rs if r['side'] == 'anthropic' and r['bill'] in shared}
        assert in_shared
        # number reader 12 (Nov 30): Anthropic filed 10 reports that quarter; 3 name a bill of his: say both, from the quarter row
        lq = D.one('lobbying', 'lobbying_by_quarter', unit=u, kind='quarter', side='anthropic', date=pa)
        assert int(lq['reports_naming']) == q_n, (lq['reports_naming'], q_n)
        # number reader 20 (round 21): the report was posted Jul 20, after he introduced the bill; it is FOR a quarter that ended before
        assert pb < iaa[0]['role_date'], (pb, iaa[0]['role_date'])
        dagger = ('†One of the %s Anthropic reports for %s to %s that name a bill of his (of %s filed that quarter) named the Senate’s bill of '
                  'the same title, %s, for a quarter that ended before he introduced %s on %s; the table counts it, as it does a same-title Senate bill for every bill; that report also names shared bills, so it is one of the %d.') % (
            C.word_n(q_n), FULL_MONTHS[int(pa[5:7]) - 1], FULL_MONTHS[int(pb[5:7]) - 1] + ' ' + pb[:4], lq['reports_filed'],
            sen.replace(' ', '\u00a0'), iaa[0]['bill'].replace(' ', '\u00a0'), dfmt(iaa[0]['role_date']), n['anthropic'])
        # the strip: two rows, the shared bills and his own
        shared_names = ', '.join(bills[k]['title'] for k in shared)
        shared_names = ', '.join(bills[k]['title'] + (' (Mast’s)' if k in mast_sp else '') for k in shared)
        # reader 13 #14 (round 14): why card 11's six bills and these four give the same reports: every report naming Moolenaar's other
        # bills also names one of the four (computed per side)
        moo_other = sorted(moo_b - set(shared))
        for sd in ('anthropic', 'nvidia', 'network'):
            o_u = {r['uuid'] for r in moo_rs if r['side'] == sd and r['bill'] in moo_other}
            s_u = {r['uuid'] for r in moo_rs if r['side'] == sd and r['bill'] in shared}
            assert o_u <= s_u, (sd, o_u - s_u)
        mb = {r['bill']: r for r in D.rows('lobbying', 'bills', unit='moolenaar', kind='bill_role')}
        other_names = ' and '.join('the %s' % mb[k]['title'] for k in moo_other)
        strip_rows = [('Four bills he shares with Moolenaar' if len(shared) == 4 else '%s bills he shares with Moolenaar' % C.word_n(len(shared)).capitalize(),
                       '%s; the same reports as on card %d: every report naming Moolenaar’s other %s, %s, also names one of these'
                       % (e(shared_names), c12, 'two bills' if len(moo_other) == 2 else 'bills', e(other_names)),
                       [len({r['uuid'] for r in rs if r['side'] == sd and r['bill'] in shared}) for sd in ('anthropic', 'nvidia', 'network')]),
                      # story reader 18 #4 (round 19): his own bill is the row (reports naming it by its own number: none); the one report
                      # that named its Senate counterpart is the dagger's
                      ('His own bill: H.R.\u00a09624', 'the %s, introduced %s' % (e(bills['H.R. 9624']['title']), dfmt(iaa[0]['role_date'])),
                       [len({r['uuid'] for r in rs if r['side'] == sd and r['bill'] == 'H.R. 9624'})
                        for sd in ('anthropic', 'nvidia', 'network')])]
        # round 25 (number reader 24): the own-bill row prints the bill row's counts (LB-BL529 reports_*), companion numbers included
        own_row = D.one('lobbying', 'bills', row_id='LB-BL529')
        assert own_row['bill'] == 'H.R. 9624' and own_row['named_how'] == 'anthropic: companion number', own_row['named_how']
        assert strip_rows[0][2] == [n['anthropic'], n['nvidia'], n['network']] and strip_rows[1][2] == [int(own_row['reports_' + sd]) for sd in ('anthropic', 'nvidia', 'network')] == [1, 0, 0], strip_rows
        # control: round 24's cell (own-number namings only, printed "–") fails the same comparison with the row
        _r24 = [len({r['uuid'] for r in rs if r['side'] == sd and r['bill'] == 'H.R. 9624' and r['how_named'] == 'own number'}) for sd in ('anthropic', 'nvidia', 'network')]
        assert _r24 == [0, 0, 0] and _r24 != [int(own_row['reports_' + sd]) for sd in ('anthropic', 'nvidia', 'network')], _r24
        assert len({r['uuid'] for r in rs if r['side'] == 'anthropic' and r['bill'] == 'H.R. 9624'}) == 1   # the dagger's one report
        trs = ''.join('<tr><td><b>%s</b><div style="font-size:9.4px;color:#77736A">%s</div></td><td class="a">%s</td><td class="n">%s</td>'
                      '<td class="w">%s</td></tr>' % (lab, sub, *[(str(v) if v else '–') + ('†' if (i == 1 and j == 0) else '') for j, v in enumerate(vals)])
                      for i, (lab, sub, vals) in enumerate(strip_rows))
        table_c = ('<table style="width:100%%;border-collapse:collapse;font-size:10.4px;line-height:1.28"><tr style="color:#77736A;font-size:8.6px;'
                   'font-weight:700"><td>Reports naming</td><td class="a">Anthropic</td><td class="n">Nvidia</td><td class="w">Funds²</td></tr>%s</table>'
                   '<style>td{padding:3px 2px;border-top:1px solid #EEEBE2;vertical-align:top}td.a,td.n,td.w{text-align:right;font-weight:700;white-space:nowrap;width:58px}'
                   'td.a{color:#9A3E20}td.n{color:#4A4843}td.w{color:#5B4182}</style>') % trs
        note = ''
        # round 12 look: the strip prints no Foreign Affairs vote now (card 11 has them); the sources say what this card rests on
        src = ('Sources: lobbying reports (LD-2), 2025 to the third quarter of 2026; Congress.gov; the Intelligence Committee’s markup record.')
    # DESIGN_NOTE round 9: Crawford's grid repeated Moolenaar's block for block; his card keeps the table only
    grid_box = '' if u == 'crawford' else '<div class="box chart"><div class="sec" style="margin:0 0 4px">%s</div>%s%s</div>' % (chart_title, grid, leg)
    if u == 'crawford':
        table = table_c
        # reader 16 #18 (round 17): no ¹ on this card, so the mark is an asterisk
        defn = '²Action funds as on card %d; one report can name several bills.' % ctx['where'][('bill_lobbying', first_bl)]
    body = (grid_box + lobby_box + '<div class="box">%s</div>' % table +
            '<div class="note">%s %s</div>' % (defn, (note + ' ' + dagger).strip()) + extra)
    if u == 'crawford':
        # reader 12 #6, DESIGN_NOTE round 13: his committee on this card, as Mast's and Moolenaar's have theirs; card 16 keeps the gifts
        clause, cm_html, cm_src, n_wit = crawford_cmte(u, ctx)
        # story readers 24 #6 and 25 #5 (round 26, rule 4): the 82-listings sentence was said twice (deck and committee section): once,
        # in the section that draws it
        # DESIGN_NOTE round 18 rule 3, story reader 18 #4 (round 19): the headline is the lobbying finding the card's table draws; the
        # committee's witness finding is the deck's last clause (the committee section below draws it)
        assert strip_rows[1][2] == [1, 0, 0]
        assert 'none comes from Anthropic, Nvidia or a policy group Open Philanthropy has funded' in cm_html and str(n_wit) in clause
        assert str(n_wit) in cm_html and str(n_wit) not in deck, (n_wit, deck)
        # round 27 (see the deck above): the headline is his committee's witness finding, with its period, and the one witness tied to
        # Anthropic by his own description (story reader 18 #3: the listing and his own words must not read against each other)
        _bb = D.one('committees', 'testimony', row_id='TS-crawford-buchanan')
        assert 'an outside advisor to AI and cybersecurity companies, such as Anthropic' in _bb['words']
        assert 'none comes from Anthropic, Nvidia or a policy group Open Philanthropy has funded' in cm_html and 'since Jan. 2025' in cm_html
        # round 27 look: five lines; shorter. "advises Anthropic": his words name Anthropic among the companies he advises (asserted above)
        hl = 'No witness listed at Crawford’s committee since Jan. 2025 came from Anthropic or Nvidia, though one says he advises Anthropic'
        body += cm_html
        src = src.rstrip('.') + '; ' + cm_src + '.'
    kick = {'mast': 'Mast: his bills and the lobbying', 'moolenaar': 'Moolenaar: his bills and the lobbying',
            'crawford': 'Crawford: his bills and his committee'}[u]
    return C.card(ctx, kick, hl, body, deck, kcls='ink', nxt=ctx.get('nxt'), src=src, fair=False)


def lobby_committee(u, ctx):
    """Crawford: the gifts from lobbyists at the companies' firms, and his committee's open record (DESIGN_NOTE round 8)."""
    from cards_money2 import month_span
    import cards_ties as T
    w = W(u)
    lt = {sd: D.one('money', 'lobbyist_gifts', unit=u, kind='lobbyist_total', side=sd) for sd in ('anthropic', 'nvidia', 'network')}
    others = [k for k in D.UNITS if k != u and D.num(D.one('money', 'lobbyist_gifts', unit=k, kind='lobbyist_total', side='anthropic')['usd']) > 0]
    assert not others, others
    gifts = sorted(D.rows('money', 'lobbyist_gifts', unit=u, kind='lobbyist_gift', status='found'), key=lambda r: r['date'])
    ga = [r for r in gifts if r['side'] == 'anthropic']
    assert abs(sum(D.num(r['usd']) for r in ga) - D.num(lt['anthropic']['usd'])) < .01
    def firm(r):
        return _re_s(r'reported by (.+?) \(', r['words']).split(' (')[0].replace(' LLC', '').title()
    lis = []
    for r in gifts:
        listed = 'a lobbyist listed there for' in r['words']
        co = 'Anthropic' if r['side'] == 'anthropic' else 'Nvidia'
        to = 'his campaign' if 'FOR CONGRESS' in r['words'] else 'his PAC'
        lis.append('<li class="%s"><span class="d">%s</span><span class="x">At %s, a firm %s hired: a lobbyist %s, to %s</span>'
                   '<span class="v%s">%s</span></li>' % ('anth' if co == 'Anthropic' else 'nv', dfmt(r['date']), e(firm(r)), co,
                                                         ('on the firm’s %s filings' % co) if listed else ('not on the firm’s %s filings' % co), to,
                                                         '' if co == 'Anthropic' else '" style="color:#4A4843', usd(r['usd'])))
    pub = D.one('money', 'lobbyist_gifts', unit=u, kind='lobbyist_total', side='other')['status'].split(':', 1)[1]
    nvl = {k: D.one('money', 'lobbyist_gifts', unit=k, kind='lobbyist_total', side='nvidia') for k in ('mast', 'moolenaar')}
    assert all(D.num(r['usd']) > 0 and r['status'] == 'found' for r in nvl.values())
    assert D.num(lt['network']['usd']) == 0
    lobby_box = ('<div class="box"><div class="sec" style="margin:0 0 7px">Gifts to Crawford from lobbyists at the companies’ firms, Jan. 2024 to June 2026</div>'
                 '<ul class="feed">%s</ul><div class="cap" style="margin-top:6px">Dot: orange, a firm Anthropic hired; grey, a firm Nvidia hired. '
                 'Mast and Moolenaar got none from lobbyists at Anthropic’s '
                 'firms. Lobbyists at firms hired by the policy groups Open Philanthropy has funded gave Crawford none. Reports for July '
                 'to Dec. 2026 are public on %s.</div></div>'
                 % (''.join(lis), dfmt(pub)))
    lst = [r for r in ga if 'a lobbyist listed there for' in r['words']]
    assert len(lst) == 1 and len(ga) == 2, (len(lst), len(ga))
    # reader 7 #9 (Nov 30): the weight of the headline: only part came from a lobbyist on Anthropic's filings; the other two got none
    # reader 8 #10 (Nov 30): "one on Anthropic's filings" was hard to read; the row says he is listed for Anthropic on the firm's filings
    # reader 9 #9 (Nov 30): one finding in the headline; the split of the $6,000 goes into the deck, each fact told once
    hl = ('Only %s got gifts from lobbyists at firms Anthropic hired: %s, in %s'
          % (w['short'], usd(lt['anthropic']['usd']), month_span([r['date'] for r in ga])))
    nv_me = D.num(lt['nvidia']['usd'])
    assert lt['nvidia']['status'] == 'found' and nv_me > 0
    unl = [r for r in ga if r not in lst]
    # story reader 17 #19 (round 18): two firms, so "the firm's" was unclear: each firm named, from the rows
    assert len(unl) == 1 and firm(unl[0]) != firm(lst[0]), (firm(lst[0]), [firm(r) for r in unl])
    # story reader 22 #8, number reader 22 (round 23): Mast's $13,625 includes $3,500 from a firm's own PAC (LOB003, LOB014; rule RUL005):
    # the term the other cards use since round 22, from the rows
    _nv_pac = any(r['filer_type'] == 'organization' for k in D.UNITS for r in D.rows('money', 'lobbyist_gifts', unit=k, kind='lobbyist_gift', side='nvidia', status='found')
                  if r['rule_firm'] == 'counted')
    deck = (('Of the %s, %s came from a %s lobbyist on its Anthropic filings and %s from a %s lobbyist who is not on its Anthropic filings. '
             + ('Lobbyists and PACs of firms Nvidia hired' if _nv_pac else 'Lobbyists at firms Nvidia hired') + ' gave him %s, Mast %s and Moolenaar %s (card\u00a0%d).')
            % (usd(lt['anthropic']['usd']), usd(lst[0]['usd']), e(firm(lst[0])), usd(unl[0]['usd']), e(firm(unl[0])), usd(nv_me), usd(nvl['mast']['usd']),
               usd(nvl['moolenaar']['usd']), ctx.get('where', {}).get(('every_side_three', 'all'), 19)))
    # reader 12 #6, DESIGN_NOTE round 13: his committee moves to his bills card (card 15), as Mast's and Moolenaar's have their own; this
    # card keeps the lobbyists' gifts alone
    body = lobby_box
    src = 'Sources: lobbyists’ contribution reports (LD-203) and lobbying reports (LD-2) filed with Congress.'
    # story readers 19 #29 and 20 #28 (round 21): kicker colour means one thing: money cards rust (the default), records slate, Open Philanthropy purple
    return C.card(ctx, 'Crawford: lobbyists’ gifts', hl, body, deck, nxt=ctx.get('nxt'), src=src, fair=True)


def crawford_cmte(u, ctx):
    """Crawford's committee, Intelligence: the feed (briefing, hearing, roundtable), its key and the witness note, from the committees rows;
    on his bills card since round 13 (reader 12 #6: card 15 thin, card 16 two jobs). Returns (deck clause, html, sources clause)."""
    import cards_ties as T
    # his committee: the feed (briefing, hearing, roundtable) and the witness chart, from the committees rows (cards_ties._crawford_committee)
    feed, wblock, wn = T._crawford_committee(u, intro_card=ctx.get('where', {}).get(('in_order', u)))
    bu = D.one('committees', 'testimony', row_id='TS-crawford-buchanan')
    br = D.one('committees', 'testimony', row_id='TS-crawford-industry-briefing')
    nw = D.one('committees', 'testimony', row_id='TS-crawford-nvidia-witness')
    aw = D.one('committees', 'testimony', row_id='TS-crawford-anthropic-witness')
    assert 'an outside advisor to AI and cybersecurity companies, such as Anthropic' in bu['words'] and br['status'] == 'not_decidable'
    assert nw['status'] == 'none' and 'names no company or person' in br['words']
    assert aw['status'] == 'none' and "names Anthropic in the witness's position" in aw['words']
    # reader 7 #8 / number reader 7 (Nov 30): under which affiliation the witness list gives him, from the row
    listed = _re_s(r'listed as "([^"]+)"', bu['words'])
    assert 'Johns Hopkins' in listed, listed
    n_list = re.search(r'(\d+) listings', nw['words']).group(1)
    assert int(n_list) == wn, (n_list, wn)
    # reader 7 #8 (Nov 30): "no witness from Anthropic" and his own description must not trip over each other
    ev = D.one('committees', 'testimony', row_id='TS-crawford-events')
    nev = int(re.search(r'lists (\d+) events', ev['words']).group(1))
    # the witness grid is left off this card (DESIGN_NOTE round 8: two subjects on one card, under about 2:1); its counts are in the note
    iw = D.one('committees', 'testimony', row_id='TS-crawford-index-witnesses')['words']
    br_ = re.search(r'\(([^)]*Johns Hopkins University 1)\)', iw).group(1)
    # number reader 8 (Nov 30): the row counts 4, Buchanan's own listing under Johns Hopkins among them (card 9 counts by the same rule)
    oth = [(nm, int(c)) for nm, c in re.findall(r'([A-Z][A-Za-z ]+?) (\d+)(?:;|$)', br_)]
    assert sum(c for _, c in oth) == int(re.search(r'Counted more widely, (\d+) witness listings', iw).group(1)), (oth, iw[:120])
    assert any('Johns Hopkins' in nm for nm, _ in oth)
    # the Sept. 15 roundtable's CSIS briefers are not among the witness listings (its release names them; the listings' CSIS 2 are another
    # witness at two hearings): say so, so the feed's "three briefers" and the count do not read against each other
    rtq = D.one('committees', 'testimony', row_id='TS-crawford-ai-roundtable')['quote']
    brief = re.findall(r'(?:Mr|Ms|Dr)\. ([A-Z][a-z]+ [A-Z][a-z]+)', rtq)
    wit = ' '.join(r['quote'] for r in D.rows('committees', 'witnesses', unit=u, kind='witness', status='found'))
    assert len(brief) == 3 and not any(b in wit for b in brief), brief
    com_note = ('Of its %s witness listings at %d events since Jan. 2025, none comes from Anthropic, Nvidia or a policy group Open Philanthropy '
                'has funded. %s come from other organizations Open Philanthropy has given to, mostly '
                'for other work (%s). The %s roundtable’s %s CSIS briefers left no witness listing; the %s CSIS listings are from other events.' % (
                    n_list, nev, C.word_n(sum(c for _, c in oth)).capitalize(),
                    ', '.join('%s %d%s' % (nm.replace('Council', 'the Council'), c, ': Buchanan’s own listing' if 'Johns Hopkins' in nm else '')
                              for nm, c in oth), dfmt(D.one('committees', 'testimony', row_id='TS-crawford-ai-roundtable')['date'], False),
                    C.word_n(len(brief)), C.word_n(dict(oth)['CSIS'])))
    # story reader 22 #22 (round 23): the briefers are CSIS's (the release), the two listings another CSIS witness's (asserted above)
    _bd = re.split(r'(?:Mr|Ms|Dr)\. ', rtq)[1:]
    assert len(_bd) == len(brief) == 3 and all('CSIS' in x for x in _bd) and dict(oth).get('CSIS', 0) >= 1, (rtq[:200], oth)
    # reader 12 #20 (Nov 30): card 18's "–" for people tied to the groups on his committee or staff rests on this row: say it here
    hz = D.one('committees', 'people', row_id='PP-crawford-horizon')
    assert hz['status'] == 'none' and 'lists no fellow with the Intelligence Committee, nor with the personal office of any of the three' in hz['words']
    assert not [r for r in D.rows('committees', 'people', unit=u, side='network', status='found')]
    com_note += (' Horizon’s fellows page lists no fellow with his committee or his office (it lists fellows with Foreign Affairs and the '
                 'China committee); no record here places anyone tied to these groups on his staff.')
    # reader 8 #10, 9 #9 (Nov 30): the committee half gets one deck clause; Buchanan is told in the feed, the breakdown in the note
    # story reader 18 #3/#4 (round 19): the finding in the deck, with its count and the funded groups, as the note below states it
    clause = ('None of his committee’s %s witness listings since Jan. 2025 came from Anthropic, Nvidia or a policy group Open Philanthropy '
              'has funded (below).' % n_list)
    ckey = ('<div class="cap" style="margin-top:6px">Dot: orange ring, a witness who calls himself an adviser to companies such as '
            'Anthropic; dashed, a briefing whose release names no one; navy, an open event.</div>')
    html = ('<div class="sec" style="margin:10px 0 4px">His committee, Intelligence</div>' +
            '<div class="box"><ul class="feed">%s</ul>%s</div>' % (feed, ckey) + '<div class="note">%s</div>' % com_note)
    return clause, html, 'the Intelligence Committee’s witness lists, hearing statement and release', int(n_list)
