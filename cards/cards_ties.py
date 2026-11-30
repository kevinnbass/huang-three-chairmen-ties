"""Cards on the ties for the one post on the three chairmen (CARDS lists the forms the post uses):

  circle('all')          who is who: Open Philanthropy, Anthropic, the people with a role on both sides, the groups (node-link
                         diagram), and where each chairman meets that circle (a small matrix)
  committee('mast')      what came before Mast's committee (closed meetings with Amodei and Huang, every witness listing as a unit
                         chart) and the people around it (Horizon fellow, former aide lobbying for Open Philanthropy's action fund,
                         Nvidia's lobbyist who interned there)
  committee('moolenaar') Anthropic's co-founder testifying with Moolenaar presiding; every witness listing
  people('moolenaar')    four people between his committee and the groups, dated from House pay records (bars)
  said('all')            the three compared: own posts on Nvidia, Huang or chips, none naming Anthropic; Moolenaar's letters and
                         hearing remarks; the Sacks post
Also still built, not used by the post: circle(<one chairman>), committee('crawford'), people('mast'), people('crawford'),
said(<one chairman>).

Every number, date and quotation is read from the rows tables (ties/ads_key/rows, ties/committees/rows, money/rows).

Local helpers (kit.py and data.py are not edited):
  _crows / _cone  the committees stream writes plain TSV without CSV quoting; data.py's csv reader (default quoting) joins a row
                  whose field starts with a double quote to the row before it (posts.tsv: 339 records read as 338; the lost
                  row is PO-nvidia-2003111533979836620). These read the committees tables with csv.QUOTE_NONE.
  _tw / _wrap     text width from the card fonts (PIL when present, else an estimate), to wrap SVG text inside its box.
  _m              short money for diagram edge labels ($3M, $14.6M); every other amount uses kit usd().
"""
import csv, os, re, collections
from datetime import date
import data as D
import cards_core as C
from kit import *

# ------------------------------------------------------------------ rows
_CC = {}


def C_join(ns):
    """'8, 11 and 15'."""
    ns = [str(x) for x in ns]
    return ns[0] if len(ns) == 1 else ', '.join(ns[:-1]) + ' and ' + ns[-1]


def _ctab(name):
    if name not in _CC:
        p = os.path.join(D.ROWS_ROOT, D.STREAMS['committees'], name + '.tsv')
        with open(p, newline='', encoding='utf-8') as f:
            _CC[name] = list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))
    return _CC[name]


def _crows(name, **where):
    out = []
    for r in _ctab(name):
        ok = True
        for k, v in where.items():
            rv = r.get(k, '')
            ok = v(rv) if callable(v) else (rv in v if isinstance(v, (list, tuple, set)) else rv == v)
            if not ok:
                break
        if ok:
            out.append(r)
    return out


def _cone(name, **where):
    r = _crows(name, **where)
    if len(r) != 1:
        raise LookupError('committees/%s %r: %d rows' % (name, where, len(r)))
    return r[0]


def _cunit(name, u, **where):
    """Committee rows whose unit column names u among several (e.g. 'mast moolenaar')."""
    return [r for r in _crows(name, **where) if u in (r.get('unit') or '').split()]


def _re(pat, s, n=1):
    m = re.search(pat, s)
    if not m:
        raise LookupError('row text changed shape: %r not in %r' % (pat, s[:200]))
    return m.group(n)


# ------------------------------------------------------------------ text
try:
    from PIL import ImageFont
except Exception:      # pragma: no cover
    ImageFont = None
_FC = {}


def _tw(s, size, w=400):
    if ImageFont is not None:
        key = w if ('Inter', w) in FONTS else 400
        if key not in _FC:
            try:
                _FC[key] = ImageFont.truetype(os.path.join(FONT_DIR, FONTS[('Inter', key)]), 100)
            except Exception:
                _FC[key] = None
        if _FC[key] is not None:
            return _FC[key].getlength(s) * size / 100.0
    return len(s) * size * (0.56 if w >= 600 else 0.53)


def _wrap(s, width, size, w=400):
    out, cur = [], ''
    for wd in s.split(' '):
        t = (cur + ' ' + wd).strip()
        if not cur or _tw(t, size, w) <= width:
            cur = t
        else:
            out.append(cur)
            cur = wd
    if cur:
        out.append(cur)
    return out


def _mt(x, y, lines, size, w=400, fill=INK2, anchor='start', lh=None, halo=False):
    lh = lh or size * 1.22
    return ''.join(T(x, y + i * lh, s, size, w, fill, anchor, halo=halo) for i, s in enumerate(lines))


def _m(v):
    v = float(v)
    if v >= 1e6:
        return '$%dM' % round(v / 1e6) if abs(v / 1e6 - round(v / 1e6)) < 1e-9 else '$%.1fM' % (v / 1e6)
    return usd(v)


def _my(iso):
    y, m = int(iso[:4]), int(iso[5:7])
    return '%s %d' % (MONTHS[m - 1], y)


def _mspan(a, b):
    """Round 23: months of a run, "Aug. 2026" or "Aug.–Sept. 2026" (or across years), from its start and end dates."""
    if a[:7] == b[:7]:
        return _my(a)
    if a[:4] == b[:4]:
        return '%s–%s %s' % (MONTHS[int(a[5:7]) - 1], MONTHS[int(b[5:7]) - 1], a[:4])
    return '%s–%s' % (_my(a), _my(b))


def _yy(a, b):
    return '%s–%s' % (a[:4], b[2:4]) if a[:4] != b[:4] else a[:4]


NUMW = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']


def _nw(n, cap=False):
    s = NUMW[n] if 0 <= n < len(NUMW) else str(n)
    return s[0].upper() + s[1:] if cap else s


def _svg(w, h, body, defs=''):
    return '<svg width="%d" height="%d" viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">%s%s</svg>' % (
        w, h, w, h, ('<defs>%s</defs>' % defs) if defs else '', body)


def _arrow(x, y, d, col, s=4.2):
    if d == 'right':
        p = (x, y, x - s * 1.3, y - s * .8, x - s * 1.3, y + s * .8)
    elif d == 'left':
        p = (x, y, x + s * 1.3, y - s * .8, x + s * 1.3, y + s * .8)
    elif d == 'up':
        p = (x, y, x - s * .8, y + s * 1.3, x + s * .8, y + s * 1.3)
    else:
        p = (x, y, x - s * .8, y - s * 1.3, x + s * .8, y - s * 1.3)
    return '<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="%s"/>' % (p + (col,))


def _sw(fill, stroke=None, kind='square', dash=False, size=10):
    st = ' stroke="%s" stroke-width="1.3"%s' % (stroke, ' stroke-dasharray="2 1.6"' if dash else '') if stroke else ''
    if kind == 'circle':
        mk = '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"%s/>' % (size / 2, size / 2, size / 2 - 1, fill, st)
    elif kind == 'line':
        mk = '<rect x="0" y="%.1f" width="%d" height="4" rx="1.5" fill="%s"/>' % (size / 2 - 2, size, fill)
    elif kind == 'hatch':
        mk = ('<rect x="0.6" y="0.6" width="%.1f" height="%.1f" rx="1.5" fill="%s" stroke="%s" stroke-width="1"/>'
              '<path d="M0,%d L%d,0 M%d,%d L%d,%d" stroke="%s" stroke-width="1.2"/>') % (
            size - 1.2, size - 1.2, NET_T, NET, size, size, size / 2, size, size, size / 2, NET)
    else:
        mk = '<rect x="0.7" y="0.7" width="%.1f" height="%.1f" rx="1.5" fill="%s"%s/>' % (size - 1.4, size - 1.4, fill, st)
    return '<svg width="%d" height="%d" style="display:inline-block;vertical-align:-1.5px;flex:none">%s</svg>' % (size, size, mk)


def _keyrows(items, size=10.2):
    """items: [(swatch_html, html_text)] as a vertical key, one per line."""
    return ''.join('<div style="display:flex;gap:6px;align-items:flex-start;font-size:%.1fpx;line-height:1.36;color:#4A4843;margin-top:4px">'
                   '<span style="padding-top:2px">%s</span><span>%s</span></div>' % (size, sw, tx) for sw, tx in items)




def _floor_note(u):
    a = D.WHO[u]['short']
    ra = _cone('statements', row_id='CR-%s-anthropic-none' % u)
    rn = _cone('statements', row_id='CR-%s-nvidia-none' % u)
    assert ra['status'] == 'none' and rn['status'] == 'none' and 'Control' in ra['words']
    n = _re(r'In the (\d+) Congressional Record sections', ra['words'])
    return 'No floor passage of %s’s in the Congressional Record names Anthropic or Nvidia (%s sections searched; a control search finds another member’s).' % (a, n)


def _search_line():
    r = _cone('posts', row_id='PO-mast-anthropic-none')
    assert r['status'] == 'none'
    tot = '{:,}'.format(int(_re(r'posted (\d+) times in that window', r['words'])))
    ctl = _re(r'the same words find (\d+) posts from three other members', r['words'])
    return tot, ctl


def _iso_from_words(s):
    m = re.match(r'(\w+) (\d+), (\d{4})', s)
    mon = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'].index(m.group(1)[:3]) + 1
    return '%s-%02d-%02d' % (m.group(3), mon, int(m.group(2)))


def _mini_list(title, items, extra='', dw=74, key=None):
    """A compact dated list: items [(iso or date text, marker, text)]; markers net | pfa | ink | hatch | nv | star."""
    mk = {'net': '<svg width="9" height="9"><circle cx="4.5" cy="4.5" r="4" fill="%s"/></svg>' % NET,
          'pfa': '<svg width="9" height="9"><rect x="0.7" y="0.7" width="7.6" height="7.6" rx="1.4" fill="%s" stroke="%s" stroke-width="1.2"/></svg>' % (ANTH_T, ANTH_D),
          'ink': '<svg width="9" height="9"><circle cx="4.5" cy="4.5" r="3.4" fill="#FFFFFF" stroke="%s" stroke-width="1.6"/></svg>' % INK,
          'hatch': _sw(NET, kind='hatch', size=9), 'nv': '<svg width="9" height="9"><rect x="0.5" y="0.5" width="8" height="8" rx="1.4" fill="%s"/></svg>' % NV,
          'letter': '<svg width="10" height="9" viewBox="-5 -4.5 10 9">%s</svg>' % shape('letter', 0, 0, 4.4, INK),
          'star': '<svg width="10" height="10" viewBox="-5 -5 10 10">%s</svg>' % shape('star', 0, 0, 4.2, ANTH),
          'bullet': '<svg width="9" height="9"><circle cx="4.5" cy="4.5" r="2.2" fill="%s"/></svg>' % INK2}   # a plain bullet: no meaning of its own
    fmt = lambda d: dfmt(d) if re.match(r'^\d{4}-\d\d-\d\d$', d) else e(d)
    rows = ''.join('<div style="display:grid;grid-template-columns:10px %dpx 1fr;gap:0 6px;align-items:baseline;margin-top:5px">'
                   '<span style="position:relative;top:1px">%s</span><span style="font-size:9.8px;font-weight:700;color:#4A4843">%s</span>'
                   '<span style="font-size:10.5px;line-height:1.36;color:#141413">%s</span></div>' % (dw, mk[m], fmt(d), e(t)) for d, m, t in items)
    head = '<div class="sec" style="margin-bottom:2px">%s</div>' % e(title) if title else ''
    if key:
        # story reader 6 #22 (Nov 30): the list's marks need a key of their own (only the marks the list uses)
        used = [m for m in dict.fromkeys(m for _, m, _ in items) if m in key]
        rows += legend([(mk[m], e(key[m])) for m in used]).replace('margin:2px 4px 0', 'margin:7px 0 0')
    return '<div class="box" style="padding:10px 12px 9px">%s%s%s</div>' % (head, rows, extra)


# The policy groups Open Philanthropy has funded (until round 7, "the groups this post follows"): the published repository's key (ties/committees/build_committees.py KEY_GROUPS) plus ARI's sister CRI.
_KEY_EXPECTED = {'Center for a New American Security', 'Carnegie Endowment for International Peace', 'Foundation for American Innovation',
                 'Americans for Responsible Innovation', 'Horizon Institute', 'Institute for Progress', 'Center for AI Safety',
                 'Future of Life Institute', 'Open Philanthropy'}
_bc = open(os.path.join(D.ROWS_ROOT, os.path.dirname(D.STREAMS['committees']), 'build_committees.py')).read()
_kg = _bc[_bc.index('KEY_GROUPS = {'):_bc.index('}', _bc.index('KEY_GROUPS = {'))]
assert set(re.findall(r"'([^']+)':", _kg)) == _KEY_EXPECTED, 'the key changed: update FOLLOWED'
# reader 4 (Nov 30): the acronyms were expanded only in the sources line; spell each out here, where the list is given
# reader 6 #4 (Nov 30): the post's own label asked a reader to hold a list for fifteen cards; name the funder instead. "Policy groups" keeps
# them apart from the other organizations Open Philanthropy has given to (the grey outlines on the committee grids).
# reader 8 #8 (Nov 30): the list shorter (the action funds are named where they appear, on the bill cards)
# reader 11 #7 (Nov 30): shorter; CNAS is spelled out in its box in the figure, ARI and CRI in the deck and their box (one fact once)
CNAS_BOX = 'Center for a New American Security (CNAS)'
# round 14 (reader 13 #5, #22): the list moves to card 20 (the scope of every "none from the policy groups" negative stays stated);
# Horizon gets its full name at this first mention
# story reader 17 #9 (round 18): card 9 cites "the nine named on card 5": the number is printed with the list, computed
N_FOLLOWED = len(_KEY_EXPECTED - {'Open Philanthropy'}) + 1
FOLLOWED = ('The %s policy groups this post follows, each funded by Open Philanthropy or its related foundation, Good Ventures: CNAS, the Carnegie '
            'Endowment for International Peace, the Foundation for American Innovation (FAI), ARI and CRI, the Horizon Institute for Public '
            'Service, the Institute for Progress, the Center for AI Safety and the Future of Life Institute.' % _nw(N_FOLLOWED))
# reader 5 #8, #9 (Nov 30): the deck says the set in one sentence; card 4 carries the full list as a small line; Public First Action is
# on Anthropic's side, not among the groups
FOLLOWED_SHORT = ('Each line is a role or a payment on record, not a sign of anyone acting for another. Left: Open Philanthropy (now '
                  'Coefficient Giving) and the policy groups it has funded, listed below. Right: Anthropic, its trust, and Public First Action, '
                  'the group Anthropic funds.')
assert all(g in FOLLOWED for g in _KEY_EXPECTED - {'Horizon Institute', 'Center for a New American Security', 'Americans for Responsible Innovation'})
assert 'Horizon Institute' in FOLLOWED and 'Center for a New American Security' in CNAS_BOX   # ARI: C.GLOSS_LONG['ari'] in the deck
# round 17: how many groups card 5 names (the key without the funder itself, plus ARI's sister CRI), for card 9's definition
_fl = re.split(r', | and ', FOLLOWED.split(': ', 1)[1].rstrip('.'))
assert 'ARI and CRI' in FOLLOWED and len(_fl) == N_FOLLOWED, _fl


ANTH_SELF = '#D9967C'   # story reader 18 #3 (round 19): a self-described tie, lighter than ANTH_D


def _circle_matrix(extra=False, title='WHERE EACH MEETS IT', people_card=None):
    """Where each of the three chairmen meets the circle: only ties with a found row or a checked negative for every chairman."""
    U = D.UNITS
    cells = collections.OrderedDict()
    pac = {}
    for k in U:
        rs = D.rows('money', 'ari_pac', unit=k, kind='ari_pac_gift', status='found')
        assert len(rs) == 1
        r = rs[0]
        to = _re(r'to (.+?) on \d{4}', r['words'])
        pac[k] = (usd(r['usd']), 'joint committee' if 'VICTORY' in to or 'FUND' in to else 'campaign', r['date'][:4])
    yrs = sorted({v[2] for v in pac.values()})
    cells['ARI’s PAC gave, %s' % (_yy(yrs[0], yrs[-1]))] = {k: ('net', pac[k][0], pac[k][1]) for k in U}
    lt = _crows('statements', kind='letter_to_chairmen', status='found')
    assert len(lt) == 1
    lt = lt[0]
    to = _re(r'wrote on \w+ \d+, \d{4} to (.+?): ', lt['words'])
    # reader 11 #19 (Nov 30): as card 9 words it, from the letter's row: a hearing on chip smuggling and Nvidia
    assert 'smuggl' in lt['words'].lower() and 'Nvidia' in lt['words'], lt['words'][:200]
    cells['ARI’s president wrote to him urging a hearing on chip smuggling and Nvidia (%s)' % dfmt(lt['date'])] = {
        k: ('net', 'yes', '') if D.WHO[k]['short'] in to else ('none', '', '') for k in U}
    ad = {}
    for k in U:
        f = D.rows('ads', 'pfa_ads', row_id='AK-ADG-%s-1' % k, status='found')
        n = D.rows('ads', 'pfa_ads', row_id='AK-ADG-%s-0' % k, status='none')
        assert len(f) + len(n) == 1
        # story reader 22 #19 (round 23): the run's months, start to end, from the row (Mast's ran Aug. 19 to Sept. 2)
        ad[k] = ('pfa', 'yes', _mspan(f[0]['date'], f[0]['end_date'] or f[0]['date'])) if f else ('none', '', '')
    mon = sorted({v[2] for v in ad.values() if v[2]})
    cells['Named in a Public First Action ad'] = ad
    wit = {}
    for k in U:
        t = _cone('testimony', row_id='TS-%s-network-witnesses' % k)
        n = len(_crows('witnesses', unit=k, side='network', status='found'))
        if t['status'] == 'found':
            assert n == int(_re(r'^(\d+) people from', t['words']))
            small = '; '.join('%s %s' % ({'Center for a New American Security': 'CNAS', 'Carnegie Endowment for International Peace': 'Carnegie',
                                          'Foundation for American Innovation': 'FAI'}[g], c)
                              for g, c in re.findall(r'(Center for a New American Security|Carnegie Endowment for International Peace|Foundation for American Innovation) (\d+)', t['words']))
        else:
            assert n == 0
            small = ''
        wit[k] = ('net', str(n), small) if n else ('none', '', '')
    cells['Witness listings from policy groups Open Philanthropy has funded'] = wit
    if extra:
        # side by side (reader 1, Nov 30: the table gets its own card): two more ties checked for every chairman, from the same rows as
        # cards_money2._three_cells
        import cards_money2 as M2
        tc = M2._three_cells()
        bf = {}
        for k in U:
            has, big, sub = tc['before'][2][k]
            assert has
            d = re.search(r'(\w+ \d+, \d{4})', sub).group(1)
            iso = [r['date'] for r in D.rows('committees', 'testimony', unit=k, side='anthropic', status='found') if dfmt(r['date']) == d]
            assert iso, (k, d)
            # reader 5 #13 (Nov 30): Buchanan's tie is his own description of it
            when = _my(iso[0]).replace('March', 'Mar.').replace('August', 'Aug.').replace('September', 'Sept.')
            # story reader 18 #3 (round 19): a tie the person describes himself is drawn apart (lighter), not level with the CEO and a co-founder
            bf[k] = ('anth_self' if big == 'Outside adviser' else 'anth', {'Its CEO': 'CEO', 'Co-founder': 'co-founder', 'Outside adviser': 'an adviser'}[big],
                     ('self-described, ' + when) if big == 'Outside adviser' else when)
        # reader 2 (Nov 30): Nvidia's side of the same check (card 9 showed Huang's closed meeting with Mast's committee)
        nvm = {}
        for k in U:
            assert _cone('testimony', row_id='TS-%s-nvidia-witness' % k)['status'] == 'none'
            meet = [r for r in D.rows('committees', 'testimony', unit=k, kind='meeting', side='nvidia', status='found')]
            nd = D.rows('committees', 'testimony', unit=k, kind='briefing', status='not_decidable')
            # DESIGN_NOTE round 11 (reader 10 #4): a dash means a check that a closed meeting would also have shown; the witness
            # listings would not (Huang's closed meeting with Mast's committee left none), so where no meeting is on record: "?"
            nvm[k] = ('nv', 'met', 'by %s' % _my(meet[0]['date']).replace('March', 'Mar.')) if meet else ('nd', '?', '')
        assert [nvm[k][0] for k in U] == ['nv', 'nd', 'nd'], nvm
        new = collections.OrderedDict()
        # reader 5 #13 (Nov 30): the lobbying counts card 1 leads with, both sides, as the bill cards count them (reports of 2025 on)
        lob = {}
        for k in U:
            rs_ = [r for r in D.rows('lobbying', 'reports_naming_bills', unit=k, status='found') if r['year'] >= '2025']
            na, nn = (len({r['uuid'] for r in rs_ if r['side'] == sd}) for sd in ('anthropic', 'nvidia'))
            lob[k] = ('split', '%d / %d' % (na, nn), '')   # reader 13 #16 (round 14): Nvidia's count in Nvidia's colour
        new['Lobbying reports naming his bills, Anthropic / Nvidia, 2025–26'] = lob
        new['Someone tied to Anthropic at his committee: a closed meeting or a hearing'] = bf
        new['Nvidia’s chief at his committee: a closed meeting'] = nvm
        for kk, vv in cells.items():
            new[kk] = vv
            if kk.startswith('Named in a Public First Action ad'):
                pp = {}
                for k in U:
                    has, big, sub = tc['people'][2][k]
                    # story reader 19 #6 (round 20): the count names its kinds (Mast: a Horizon fellow and an ex-aide who lobbies for an
                    # action fund, as card 9 lists them; Moolenaar: card 13's four), so it can be traced
                    pp[k] = ('net', big.split()[0], sub) if has else ('none', '', '')
                # story reader 25 #11 (round 26): card 13's qualification travels with the count: one of Moolenaar's two ex-staff began as an
                # intern of the minority staff, and the pay records do not mark his later post's side (row PP-moolenaar-dorshow)
                _dor = _cone('people', row_id='PP-moolenaar-dorshow')
                _w = _dor['words']
                assert 'paid intern of the committee (2024-01-09 to 2024-05-07, marked minority)' in _w and 'POLICY ASSISTANT from 2024-06-03' in _w
                assert 'marked' not in _w.split('POLICY ASSISTANT', 1)[1].split('. The Speaker', 1)[0], _w
                assert pp['moolenaar'][2].endswith('2 ex-staff'), pp['moolenaar']
                # story reader 26 #16 (round 27): the cell wrapped to seven lines; a mark in the cell, the note under the table (meets())
                pp['moolenaar'] = (pp['moolenaar'][0], pp['moolenaar'][1], pp['moolenaar'][2] + '*')
                # reader 16 #5 (round 17): worded as card 13 words it; round 20: "at or for", since Mast's ex-aide lobbies for an action fund
                # through a firm (card 9) and holds no post at it
                new['People who have worked both on his committee or staff and at or for these groups'] = pp
                # reader 7 #12 (Nov 30): Nvidia's side of the same check (lobbyists' covered positions, rows PP-mast-nvidia-lobbyist-intern
                # and PP-nvidia-lobbyists)
                nvi = _cone('people', row_id='PP-mast-nvidia-lobbyist-intern')
                nvn = _cone('people', row_id='PP-nvidia-lobbyists')
                assert nvi['status'] == 'found' and nvn['status'] == 'none' and 'None names Moolenaar, Crawford' in nvn['words']
                assert 'Intern, House Foreign Affairs Committee' in nvi['words'] and 'does not date it' in nvi['words']
                new['Someone tied to Nvidia who has worked on his committee or staff'] = {'mast': ('nv', 'yes', 'ex-intern, undated'),
                                                                           'moolenaar': ('none', '', ''), 'crawford': ('none', '', '')}
        cells = new
    LW, CW0 = 186, (BOXW - 186) / 3
    parts = [T(LW + CW0 * (i + 0.5), 10, D.WHO[k]['short'], 9.8, 700, INKT, 'middle') for i, k in enumerate(U)]
    parts.append('<text x="0" y="10" font-family="\'Inter\',sans-serif" font-size="9.2" font-weight="700" fill="%s" letter-spacing="1">%s</text>' % (GREY, title))
    y = 18
    for lab, row in cells.items():
        ls = _wrap(lab, LW - 8, 9.6)
        # a cell's small line wraps inside its own column (look, Nov 30: "CNAS 3; Carnegie 2; FAI 1" ran under the next column)
        sm = {k: (_wrap(row[k][2], CW0 - 6, 8.4) if row[k][2] else []) for k in U}
        nsm = max(len(v) for v in sm.values())
        rh = max(len(ls) * 11.4 + 6, (20 + 9.6 * nsm) if nsm else 20)
        parts.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="0.8"/>' % (y, BOXW, y, FAINT))
        parts.append(_mt(0, y + 13, ls, 9.6, 500, INKT, 'start', 11.4))
        for i, k in enumerate(U):
            kind, big, small = row[k]
            cx = LW + CW0 * (i + 0.5)
            if kind in ('none', 'nd'):
                parts.append(T(cx, y + 14, big or '–', 10.4, 700, '#A8A296', 'middle'))
            elif kind == 'split':
                a_, b_ = big.split(' / ')
                parts.append('<text x="%.1f" y="%.1f" font-family="\'Inter\',sans-serif" font-size="10.4" font-weight="700" text-anchor="middle">'
                             '<tspan fill="%s">%s</tspan><tspan fill="%s"> / </tspan><tspan fill="%s">%s</tspan></text>' % (cx, y + 14, ANTH_D, a_, GREY, '#4A4843', b_))
            else:
                col = ANTH_D if kind in ('pfa', 'anth') else (ANTH_SELF if kind == 'anth_self' else ('#4A4843' if kind == 'nv' else NET_D))
                if big == 'yes':
                    # round 7 (reader 6 #27, one meaning per mark): a word, not a dot or a square, which mean gifts on other cards
                    parts.append(T(cx, y + 14, 'yes', 10.4, 700, col, 'middle'))
                else:   # a long word gets a smaller size so neighbouring cells do not run together (look, Nov 30)
                    parts.append(T(cx, y + 14, big, 10.4 if len(big) <= 7 else 9.4, 700, col, 'middle'))
            if small:
                parts.append(_mt(cx, y + 25.5, sm[k], 8.4, 500, GREY, 'middle', 9.6))
        y += rh
    out = _svg(BOXW, y, ''.join(parts))
    return (out, cells) if extra else out


# ================================================================== 1. who is who
def circle(u, ctx):
    W = D.WHO[u]
    G = lambda rid: D.one('ads', 'grants', row_id=rid)
    K = lambda rid: D.one('ads', 'key_links', row_id=rid)
    F = lambda rid: D.one('ads', 'pfa_funding', row_id=rid)
    awards = lambda pre: sorted(D.rows('ads', 'grants', kind='grant_award', status='found', row_id=lambda v: v.startswith(pre)), key=lambda r: r['date'])

    cnas_t = G('AK-GR-cnas-total')
    n_cnas = int(_re(r'in (\d+) awards', cnas_t['words']))
    assert n_cnas == len(awards('AK-GR-cnas-'))
    ari_a, cri_a = awards('AK-GR-ari-'), awards('AK-GR-cri-')
    assert abs(sum(D.num(r['usd']) for r in ari_a) - D.num(G('AK-GR-ari-total')['usd'])) < 1
    assert abs(sum(D.num(r['usd']) for r in cri_a) - D.num(G('AK-GR-cri-total')['usd'])) < 1
    pfa_g = sorted(D.rows('ads', 'pfa_funding', kind='pfa_donor', side='anthropic', status='found'), key=lambda r: r['date'])
    pfa_tot = sum(D.num(r['usd']) for r in pfa_g)

    e_cnas = 'received %s in %d awards, %s' % (_m(cnas_t['usd']), n_cnas, _yy(cnas_t['date'], cnas_t['end_date']))
    # reader 7 #6 (Nov 30): one award per line under each group's name (the dates broke across lines)
    # reader 11 #24 (Nov 30): each amount with its date in brackets, the group named on its first line
    # round 12 look: in the narrow box a line per award broke inside its brackets; one sentence wraps at its spaces instead
    e_ari = ' and '.join('%s (%s)' % (_m(r['usd']), _my(r['date'])) for r in ari_a)
    e_cri = ' and '.join('%s (%s)' % (_m(r['usd']), _my(r['date'])) for r in cri_a)
    # reader 3 (Nov 30): ARI's PAC is introduced here, before card 17 rests on it (money rows ari_pac)
    ari_pac = D.rows('money', 'ari_pac', kind='ari_pac_gift', status='found')
    assert sorted({r['unit'] for r in ari_pac}) == sorted(D.UNITS)
    fu7 = F('AK-FU-07')
    assert "its donors' names are not public" in fu7['words']
    # reader 7 #20 (Nov 30): the ads card gives the two gifts and their dates; here the total and a pointer
    e_pfa = 'received %s from Anthropic (card %d)' % (_m(pfa_tot), ctx.get('where', {}).get(('the_ads', 'all'), 6))

    op = K('AK-KEY-op')
    tuna = 'Cari Tuna' if 'Cari Tuna is president' in K('AK-KEY-op-related')['words'] else None
    k_m1, k_m2 = K('AK-KEY-moskovitz-1'), K('AK-KEY-moskovitz-2')
    k_h1, k_h2, k_h3 = K('AK-KEY-karnofsky-1'), K('AK-KEY-karnofsky-2'), K('AK-KEY-karnofsky-3')
    k_l1, k_l2 = K('AK-KEY-muehlhauser-1'), K('AK-KEY-muehlhauser-2')
    k_f, k_t, k_c = K('AK-KEY-fontaine-1'), K('AK-KEY-ltbt'), K('AK-KEY-cri')
    f_found, f_pres = F('AK-FU-09'), F('AK-FU-10')
    assert 'director' in k_m1['words'] and 'Series A' in k_m2['words'] and 'still lists Holden Karnofsky as a director' in k_h3['words']
    assert 'co-CEO until 2023' in k_h1['words'] and 'husband' in k_h2['words'] and 'AI governance' in k_l2['words'] and 'step down' in k_l1['locator']
    assert 'generally has the authority to elect and remove the Class T directors' in k_t['words']
    assert 'majority' in k_t['words'] and 'BRAD CARSON, PRESIDENT' in f_pres['words'] and "Public First Action's own FEC filing lists him as its president" in f_pres['words']
    assert "husband of Anthropic's president Daniela Amodei" in k_h2['words']
    assert 'Chris Stewart' in f_found['words'] and 'sister group' in k_c['words']
    trustee_since = _re(r'served as a trustee since (\w+ \d{4})', k_f['words'])
    karn_join = k_h2['date'] + ('-01' if len(k_h2['date']) == 7 else '')

    # boxes: list of blocks (title, edge label, sub)
    L = dict(op=([('Open Philanthropy', '', 'a grant-maker, renamed Coefficient Giving in %s (this post uses its former name)%s' % (
                      _my(op['date']), '; president: %s' % tuna if tuna else ''))], 'net'),
             cnas=([(CNAS_BOX, e_cnas, '')], 'net'),
             # reader 9 #6 (Nov 30), DESIGN_NOTE round 10: CRI spelled out once, here (ARI is spelled out in the deck, read first)
             ari=([('ARI and its sister group, %s' % C.GLOSS_LONG['cri'], 'received, ARI: %s; CRI: %s' % (e_ari, e_cri), 'ARI’s PAC gave to all three chairmen')], 'net'))
    # reader 8 #8 (Nov 30): the chief executive, who comes back on later cards, from the committee's recap row
    _amo = _cone('testimony', row_id='TS-mast-amodei-roundtable')
    assert 'Anthropic CEO and Co-Founder Dario Amodei' in _amo['quote']
    R = dict(anth=([('Anthropic', '', 'an AI developer; chief executive: Dario Amodei; president: Daniela Amodei')], 'anth'),
             # number reader 15 (round 16): the prospectus says the trust "generally" has that authority; the qualifier kept
             ltbt=([('Its Long-Term Benefit Trust', '', 'generally can elect a majority of Anthropic’s board')], 'anth'),
             pfa=([('Public First Action', e_pfa, 'a nonprofit that does not have to name its donors')], 'anth'))
    rungs = dict(
        # reader 8 #8 (Nov 30): each caption names its organisation (the two captions of a person had both said "its")
        top=[('Dustin Moskovitz', 'Open Philanthropy director', 'invested in Anthropic’s first round, %s' % k_m2['date'][:4]),
             # reader 9 #6 (Nov 30): whose president: Anthropic's (the Fortune row)
             # reader 13 #19 (round 14): "on its 2024 return" read as a return to the post
             # story readers 23 and 24 #11 (round 25, rule 4): the middle captions wrapped into 4 to 8 lines of two words; shorter, every fact kept
             ('Holden Karnofsky', 'an Open Philanthropy director, per its 2024 tax return', 'joined Anthropic %s; married to Daniela Amodei' % _my(karn_join)),   # reader 11 #7: shorter (she is named in Anthropic's box)
             ('Luke Muehlhauser', 'leads Open Philanthropy’s AI governance grants', 'left Anthropic’s board %s' % _my(k_l1['date']))],
        mid=[('Richard Fontaine', 'CNAS’s chief executive', 'a trustee of the trust since %s' % trustee_since)],
        # round 25: his co-founder, former Rep. Chris Stewart, is named on the ads card (its founders tile), which comes before this one
        low=[('Brad Carson', 'president of ARI and of CRI', 'co-founder and president of Public First Action (card %d)' % ctx.get('where', {}).get(('the_ads', 'all'), 5))])

    Wd = CHARTW
    RUNG_FS, RUNG_LH = 9.8, 11.6     # reader 13 #11 (round 14): the role captions were 9.0 px
    LX0, LX1, RX0, RX1, SPL, SPR = 11, 106, 266, 361, 4, 368   # reader 14 #3 (round 15): the people's captions wider (boxes narrower by 11 px)
    MID = (LX1 + RX0) / 2
    IN = LX1 - LX0 - 10
    HW = MID - LX1 - 4

    def lines_of(box):
        blocks, side = box
        out = []
        for bi, (title, edge, sub) in enumerate(blocks):
            out.append(('title', _wrap(title, IN, 10.8, 700), 10.8, 700, ANTH_D if side == 'anth' else NET_D, 12.4, bi))
            if edge:
                out.append(('edge', [w for part in edge.split('\n') for w in _wrap(part, IN, 9.2, 600)], 9.2, 600, INKT, 10.9, bi))
            if sub:
                out.append(('sub', _wrap(sub, IN, 9.2, 400), 9.2, 400, INK2, 10.9, bi))
        return out

    def box_h(box):
        ls = lines_of(box)
        nb = len(box[0])
        return 9 + sum(len(l[1]) * l[5] for l in ls) + 2.5 * (len(ls) - 1) + 12 * (nb - 1) + 5

    def rung_h(r):
        a, b = _wrap(r[1], HW, RUNG_FS), _wrap(r[2], HW, RUNG_FS)
        return 7 + 17 + RUNG_LH * (max(len(a), len(b)) - 1) + 6

    parts, boxes, arrows, y = [], {}, [], 2
    for lk, rk, gk in (('op', 'anth', 'top'), ('cnas', 'ltbt', 'mid'), ('ari', 'pfa', 'low')):
        hr = sum(rung_h(r) for r in rungs[gk])
        H = max(box_h(L[lk]), box_h(R[rk]), hr + 6)
        # reader 6 #19, 7 #6 (Nov 30): each box is as tall as its own text (the Anthropic box had been two-thirds empty)
        boxes[lk] = (LX0, LX1, y, y + box_h(L[lk]), L[lk])
        boxes[rk] = (RX0, RX1, y, y + box_h(R[rk]), R[rk])
        ry = y + (H - hr) / 2
        n_l = n_r = 0   # reader 12 #12 (Nov 30): each rung below a box's foot gets its own riser (two had shared one line)
        for r in rungs[gk]:
            nm, lt, rt = r
            la, ra = _wrap(lt, HW, RUNG_FS), _wrap(rt, HW, RUNG_FS)
            ly = ry + 7.5
            # reader 8 #8 (Nov 30): a rung below a box's foot turns up to meet the box, so no line ends in empty space
            lb, rb = boxes[lk][3], boxes[rk][3]
            if ly > lb - 4:
                parts.append('<path d="M%.1f,%.1f V%.1f H%.1f" fill="none" stroke="%s" stroke-width="1.6"/>' % (LX1 - 12 - 9 * n_l, lb, ly, MID, NET))
                n_l += 1
            else:
                parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.6"/>' % (LX1, ly, MID, ly, NET))
            if ly > rb - 4:
                parts.append('<path d="M%.1f,%.1f V%.1f H%.1f" fill="none" stroke="%s" stroke-width="1.6"/>' % (RX0 + 12 + 9 * n_r, rb, ly, MID, ANTH))
                n_r += 1
            else:
                parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.6"/>' % (MID, ly, RX0, ly, ANTH))
            pw = _tw(nm, 9.2, 700) + 14
            parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="15" rx="7.5" fill="#FFFFFF" stroke="%s" stroke-width="1.1"/>' % (MID - pw / 2, ly - 7.5, pw, INK2))
            parts.append(T(MID, ly + 3.3, nm, 9.2, 700, INKT, 'middle'))
            parts.append(_mt(LX1 + 3, ly + 17, la, RUNG_FS, 400, INK2, 'start', RUNG_LH))
            parts.append(_mt(RX0 - 3, ly + 17, ra, RUNG_FS, 400, INK2, 'end', RUNG_LH))
            ry += rung_h(r)
        y += H + 11
    H_all = y - 11 + 2

    for k, (x0, x1, y0, y1, box) in boxes.items():
        side = box[1]
        fill, stroke = (NET_T, NET) if side == 'net' else (ANTH_T, ANTH)
        parts.insert(0, '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="6" fill="%s" stroke="%s" stroke-width="1.1"/>' % (x0, y0, x1 - x0, y1 - y0, fill, stroke))
        ty, last_b = y0 + 9, 0
        for kind, ls, sz, w, f, lh, bi in lines_of(box):
            if bi != last_b:
                parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.9" stroke-dasharray="3 2"/>' % (x0 + 5, ty + 3, x1 - 5, ty + 3, stroke))
                ty += 12
                last_b = bi
            ty += sz * 0.92
            if kind == 'edge':
                arrows.append((k, side, ty - sz * 0.36))
            parts.append(_mt(x0 + 5, ty, ls, sz, w, f, 'start', lh))
            ty += (len(ls) - 1) * lh + 2.5 + (lh - sz * 0.92)
    # money: the funder's grants (left spine) and Anthropic's gift (right)
    op_y = boxes['op'][2] + 14
    la = [a for a in arrows if a[1] == 'net']
    parts.append('<path d="M%.1f,%.1f H%.1f V%.1f" fill="none" stroke="%s" stroke-width="1.6"/>' % (LX0, op_y, SPL, max(a[2] for a in la), NET))
    for k, side, ay in la:
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.6"/>' % (SPL, ay, LX0 - 1, ay, NET))
        parts.append(_arrow(LX0 + 1.6, ay, 'right', NET, 3.3))
    an_y = boxes['anth'][2] + 14
    pa = [a for a in arrows if a[1] == 'anth'][0][2]
    parts.append('<path d="M%.1f,%.1f H%.1f V%.1f H%.1f" fill="none" stroke="%s" stroke-width="1.6"/>' % (RX1, an_y, SPR, pa, RX1 + 1, ANTH))
    parts.append(_arrow(RX1 - 1.6, pa, 'left', ANTH, 3.3))
    xc = (RX0 + RX1) / 2
    # reader 2 (Nov 30): the trust elects board members; drawn as a dashed line, not as money
    parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.6" stroke-dasharray="3 2.2"/>' % (xc, boxes['ltbt'][2], xc, boxes['anth'][3], ANTH))
    svg = _svg(Wd, H_all, ''.join(parts))

    leg = legend([(_sw(NET_T, NET), 'Open Philanthropy and the policy groups it has funded'),
                  (_sw(ANTH_T, ANTH), 'Anthropic, its trust, and the group it funds'),
                  ('<svg width="18" height="10" style="display:inline-block;vertical-align:-1.5px"><rect x="1" y="1" width="16" height="8" rx="4" fill="#FFF" stroke="%s"/></svg>' % INK2, 'a person with a role or a stake in both circles'),
                  ('<svg width="16" height="10" style="display:inline-block;vertical-align:-1.5px"><line x1="0" y1="5" x2="11" y2="5" stroke="%s" stroke-width="1.6"/>%s</svg>' % (NET, _arrow(15, 5, 'right', NET, 3.2)), 'money given'),
                  ('<svg width="16" height="10" style="display:inline-block;vertical-align:-1.5px"><line x1="0" y1="5" x2="11" y2="5" stroke="%s" stroke-width="1.6"/>%s</svg>' % (ANTH, _arrow(15, 5, 'right', ANTH, 3.2)), 'Anthropic’s money to the group'),
                  ('<svg width="16" height="10" style="display:inline-block;vertical-align:-1.5px"><line x1="0" y1="5" x2="16" y2="5" stroke="%s" stroke-width="1.6" stroke-dasharray="3 2.2"/></svg>' % ANTH, 'the trust’s say over the board')])
    # round 14 (reader 13 #5): the groups list moved to the closing card; here a pointer
    # reader 14 #8 (round 15): the list decides counts on cards 9, 12, 15 and 18, so it is given here, where the groups are introduced
    # (FAI and Horizon spelled out at their first use); card 20 keeps it as the scope of every "none"
    # story readers 25 #13 and 26 #10 (round 27, rule 4): later cards point back to this list; it was in the smallest grey type: body type
    leg += '<div class="note" style="margin:6px 4px 0;font-size:11.4px;color:#141413">%s</div>' % e(FOLLOWED)

    npeople = sum(len(v) for v in rungs.values())
    # reader 3 (Nov 30): the term later cards rest on is defined here at body size, not in small type at the foot
    # reader 12 #12 (Nov 30): two of the five tie a group to Anthropic's trust (Fontaine) or to the group Anthropic funds (Carson), not
    # to Anthropic itself: the headline names all three ends (rungs mid and low, asserted above from the key rows)
    assert [r[0] for r in rungs['mid']] == ['Richard Fontaine'] and [r[0] for r in rungs['low']] == ['Brad Carson']
    # reader 13 #5 (round 14): "the group it funds" was not yet explained: named (its own box on this card says what it is)
    # reader 14 #3 (round 15): the headline had a clause inside a clause; the people are kept (they are the ties that make the groups
    # count as linked to Anthropic, though only Carson and Amodei are named again later)
    # reader 15 #4 (round 16): "the group Anthropic funds" named, and the headline says what the five have in common (roles on both sides)
    assert [r[0] for r in rungs['low']] == ['Brad Carson'] and 'Public First Action' in rungs['low'][0][2]
    # reader 16 #10 (round 17): Moskovitz's tie to Anthropic is an investment, not a role: "a role or a stake"
    assert 'invested in Anthropic' in ''.join(x[2] for x in rungs['top'] if x[0] == 'Dustin Moskovitz') if 'top' in rungs else True
    # story reader 17 #5 (round 18; reader 16 #10 too): card 3's "two sides" are Anthropic and Nvidia, so "both sides" here read as those;
    # the two circles are named instead
    # story reader 18 #6 (round 19; reader 17 #5 raised the headline too): 31 words of nested "or"s; the two circles named as the legend
    # names them (Open Philanthropy and its groups; Anthropic, its trust and the group it funds)
    hl = ('%s people have had a role or a stake in both circles: Open Philanthropy’s and Anthropic’s' % _nw(npeople, True))
    rel = K('AK-KEY-op-related')['words']
    assert 'Open Philanthropy Action Fund' in rel and 'Cari Tuna is president of it and of the Action Fund' in rel
    # reader 9 #6 (Nov 30): the deck opens with why Open Philanthropy belongs here (where its groups come back, computed); ARI is
    # spelled out at its first use, here (DESIGN_NOTE round 10, C.GLOSS_FIRST)
    wh = ctx.get('where', {})
    bl = [wh[('bill_lobbying', k)] for k in D.UNITS if ('bill_lobbying', k) in wh]
    cm = sorted([wh[(c, k)] for (c, k) in wh if c in ('committee', 'people', 'lobby_committee')])
    deck = ''
    back = ''
    if bl and cm and ('meets', 'all') in wh:
        # reader 10 #5 (Nov 30): the deck says why, in two sentences; the card numbers go into one small line under the figure
        # reader 11 #7 (Nov 30): no "Why this card:"; the past tense for roles some have left ("have held"); the card numbers line is cut
        # (the later cards point back here)
        # reader 12 #8 (Nov 30): Open Philanthropy entered cold; its first clause says what it is (the key row: a grant-maker)
        assert 'grant' in op['words'].lower(), op['words'][:120]
        # story readers 19 #5 and 20 #7 (round 21): the card follows the ads; its first sentence bridges from them (Carson leads both)
        deck = ('The group behind the ads shares its president with ARI, one of the policy groups Open Philanthropy, a grant-maker, has funded. '
                'The policy groups it has funded come back later in this post: in the lobbying on the chairmen’s bills, around their committees, and through ARI’s PAC, '
                'which gave to all three. Each line below is a role or a payment on record, not a sign that anyone acted for another.')   # round 16 look: the headline now says "have held roles on both sides"; the deck does not repeat it
        assert any(c.startswith('Muehlhauser') or 'left Anthropic' in c for r_ in rungs.values() for _, _, c in r_)   # a role since left
    else:
        deck = FOLLOWED_SHORT
    # reader 9 #11 (Nov 30): the two action funds whose reports the bill cards count are introduced here, once
    if bl:
        leg += ('<div class="cap" style="margin:5px 4px 0;font-size:10px">Two action funds lobby on the chairmen’s bills (cards %s): %s.</div>'
                % (', '.join(map(str, bl)), C.action_funds_gloss()))
    if back:
        leg += '<div class="cap" style="margin:5px 4px 0;font-size:10px">%s</div>' % e(back)
    src = ('Sources: Open Philanthropy’s grants index; 2024 tax returns; Anthropic’s releases and prospectus; Public First Action’s filings; '
           'Fortune.')
    if u == 'all':
        body = '<div class="box chart">' + svg + leg + '</div>'
        return C.card(ctx, 'Who is who', hl, body, deck, kcls='net', nxt=ctx.get('nxt'), src=src)

    # one chairman's line: where he meets this circle
    items = []
    for r in D.rows('money', 'ari_pac', unit=u, kind='ari_pac_gift', status='found'):
        to = _re(r'to (.+?) on \d{4}', r['words']).title().replace(' For ', ' for ')
        items.append((r['date'], 'net', 'ARI’s PAC reports %s to %s' % (usd(r['usd']), to)))
    for r in _cunit('statements', u, kind='letter_to_chairmen', status='found'):
        q = _re(r'(whether Nvidia took sufficient measures)', r['quote'])
        to = _re(r'wrote on \w+ \d+, \d{4} to (.+?): ', r['words'])
        items.append((r['date'], 'net', 'ARI’s president writes to %s, urging a hearing on chip smuggling and on “%s”' % (to, q)))
    if u == 'mast':
        r = _cone('statements', row_id='ST-mast-overwatch-intro-ari')
        assert 'Americans for Responsible Innovation' in r['quote']
        items.append((r['date'], 'net', 'His committee lists ARI among the supporters of his AI OVERWATCH Act'))
        for w in _crows('witnesses', unit=u, side='network', status='found'):
            if 'Fontaine' in w['quote']:
                items.append((w['date'], 'net', 'CNAS’s chief executive, Richard Fontaine, is listed as a witness at a Foreign Affairs subcommittee hearing'))
    for r in D.rows('ads', 'shared_events', row_id='AK-EV-ad-%s' % u, status='found'):
        items.append((r['date'], 'pfa', 'Public First Action’s ad naming him starts on Google; it runs to %s' % dfmt(r['end_date'])))
    items.sort()
    extra = ''
    if u == 'crawford':
        r = D.one('ads', 'pfa_ads', row_id='AK-ADG-crawford-0')
        assert r['status'] == 'none' and 'Cotton' in r['words']
        tw_ = _cone('testimony', row_id='TS-crawford-network-witnesses')
        assert tw_['status'] == 'none'
        nwit = _re(r'None of the (\d+) witness listings', tw_['words'])
        extra = ('<div class="note" style="margin-top:6px">No ad by Public First Action names him or is aimed at his district (its Arkansas ads name Sen. Tom Cotton), '
                 'and none of his committee’s %s witness listings comes from these groups.</div>') % nwit
    mine = _mini_list('Where %s meets this circle' % W['short'], items, extra)
    body = '<div class="box chart">' + svg + leg + '</div>' + mine
    return C.card(ctx, 'Who is who', hl, body, deck, kcls='net', nxt=ctx.get('nxt'), src=src)


# ================================================================== 2. what came before his committee
IDX_S = '#A8A296'     # other organizations the funder has given to: grey outline (reader 6 #9)


def _waffle(cats, cell=8.4, gap=1.9, rows=6):
    """cats: [(n, fill, stroke, dash)], drawn column by column in order. Returns (svg, width, height)."""
    n = sum(c[0] for c in cats)
    cols = -(-n // rows)
    parts, i = [], 0
    for cnt, fill, stroke, dash in cats:
        for _ in range(cnt):
            cx, cy = (i // rows) * (cell + gap), (i % rows) * (cell + gap)
            st = ' stroke="%s" stroke-width="1.2"%s' % (stroke, ' stroke-dasharray="1.8 1.2"' if dash else '') if stroke else ''
            inset = 0.6 if stroke else 0
            parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.6" fill="%s"%s/>' % (
                cx + inset, cy + inset, cell - 2 * inset, cell - 2 * inset, fill, st))
            i += 1
    w = cols * (cell + gap) - gap
    h = rows * (cell + gap) - gap
    return _svg(w + 1, h + 1, ''.join(parts)), w, h


def _witness_block(u, special=None, compact=False):
    """The unit chart of every witness listing of his committee: groups the series follows, other grantees of the funder, the rest."""
    ws = _crows('witnesses', unit=u, kind='witness', status='found')
    n = len(ws)
    key = [w for w in ws if w['side'] == 'network']
    anth = [w for w in ws if w['side'] == 'anthropic']
    idx = [w for w in ws if w['side'] == 'other' and 'funder\'s grants index' in w['words']]
    sp = [w for w in idx if special and special in w['quote']]
    idx = [w for w in idx if w not in sp]
    rest = n - len(key) - len(anth) - len(idx) - len(sp)
    GRY = '#DDD8CC'
    cats = [(len(anth), ANTH, None, False), (len(sp), '#FFFFFF', ANTH, False), (len(key), NET, None, False),
            (len(idx), '#FFFFFF', IDX_S, False), (rest, GRY, None, False)]
    svg, w, h = _waffle([c for c in cats if c[0]])
    tsn = _cone('testimony', row_id='TS-%s-network-witnesses' % u)
    tsi = _cone('testimony', row_id='TS-%s-index-witnesses' % u)
    assert len(idx) + len(sp) == int(_re(r'Counted more widely, (\d+) witness listings', tsi['words']))
    short = {'Center for a New American Security': 'CNAS', 'Carnegie Endowment for International Peace': 'Carnegie Endowment',
             'Foundation for American Innovation': 'Foundation for American Innovation'}
    keys, zero = [], []
    if anth:
        nm = anth[0]['quote'].split(' | ')[0].replace('Mr. ', '')
        keys.append((_sw(ANTH), '<b>%d</b> from Anthropic: %s' % (len(anth), e(nm))))
    else:
        zero.append('Anthropic')
    if sp:
        nm = sp[0]['quote'].split(' | ')[0].replace('Dr. ', '').replace('Benjamin', 'Ben')
        keys.append((_sw('#FFFFFF', ANTH), '<b>%d</b> who calls himself an adviser to Anthropic: %s, listed with Johns Hopkins' % (len(sp), e(nm))))
    if key:
        assert tsn['status'] == 'found'
        grp = _re(r"groups in the repository's key \((.*?)\) are listed", tsn['words'])
        grp = '; '.join('%s %s' % (short.get(g.rsplit(' ', 1)[0], g.rsplit(' ', 1)[0]), g.rsplit(' ', 1)[1]) for g in grp.split('; '))
        keys.append((_sw(NET), '<b>%d</b> from policy groups Open Philanthropy has funded (%s)' % (len(key), e(grp if not compact else grp.replace('Foundation for American Innovation', 'FAI')))))
    else:
        assert tsn['status'] == 'none'
        zero.append('policy groups Open Philanthropy has funded')
    if idx:
        # reader 3 (Nov 30): one wording for the same class on cards 9 and 12
        # reader 6 #9 (Nov 30): these drew in the funder's colour and read as tied; grey outlines, apart from the rest, counts unchanged
        keys.append((_sw('#FFFFFF', IDX_S), ('<b>%d</b> from other organizations Open Philanthropy has given to, mostly for unrelated work' if compact else
                                        '<b>%d</b>%s from other organizations Open Philanthropy has given to, mostly for unrelated work') % ((len(idx),) if compact else (len(idx), ' more' if sp else ''))))
    keys.append((_sw(GRY), '<b>%d</b> %s' % (rest, 'others')))   # reader 9 #27: one name for the leftover class on every grid
    nv = _cone('testimony', row_id='TS-%s-nvidia-witness' % u)
    assert nv['status'] == 'none'
    zero.insert(len(zero) - (1 if 'policy groups Open Philanthropy has funded' in zero else 0), 'Nvidia')
    zs = zero[0] if len(zero) == 1 else ', '.join(zero[:-1]) + ' or ' + zero[-1]
    keys.append((_sw('#FFFFFF', GREY, dash=True), '<b>0</b> from %s' % zs))
    ev = _cone('testimony', row_id='TS-%s-events' % u)
    nev = int(_re(r'lists (\d+) events', ev['words']))
    nlist = int(_re(r'with (\d+) witness listings', ev['words']))
    extra = n - nlist
    cap = 'Every witness listing at its %d events since Jan. 2025%s' % (nev, (', and %d at a closed roundtable' % extra) if extra else '')
    if compact:
        cap = 'Every witness listing since Jan. 2025'
    if w > 200 and compact:
        inner = svg + '<div style="margin-top:5px">' + legend(keys) + '</div>'
    elif w > 200:
        inner = svg + '<div style="margin-top:5px">' + _keyrows(keys, 10) + '</div>'
    else:
        inner = ('<div style="display:flex;gap:12px;align-items:flex-start"><div style="flex:none;padding-top:4px">%s</div><div>%s</div></div>' % (svg, _keyrows(keys, 10)))
    return '<div class="box"><div class="sec">%s</div>%s</div>' % (e(cap), inner), n, key, anth, sp, idx, rest



def _aide_filings(aide):
    """Number reader 4 and story reader 4 (Nov 30): "all 8 of his firm's reports, Q1 2025 to Q3 2026" spans 7 quarters; the 8 are filings,
    one quarter's report filed twice (number reader 11: the second is a report of the same type, not an amendment). From the reports
    rows of the uuids the people row cites."""
    uu = re.findall(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', aide['locator'])
    reps = [r for r in D.rows('lobbying', 'reports') if r['uuid'] in uu]
    assert len(reps) == len(set(uu)) == int(_re(r"each of the firm's (\d+) reports", aide['words']))
    qs = {(r['year'], r['quarter']) for r in reps}
    # number reader 11 (Nov 30): LB-RP222 and LB-RP223 are both type Q2: the later is a second report for that quarter, not an
    # amendment; the reports rows now say which (from the later filing's own type)
    replaced = [r for r in reps if r['what'].startswith('report (replaced by a later')]
    assert len(reps) - len(qs) == len(replaced) == 1
    return len(reps), len(qs), replaced[0]['what']


def _aide_text(aide, qa, ya, qb, yb):
    nf, nq, what = _aide_filings(aide)
    how = 'one of them filed again as an amendment' if 'amendment' in what else 'one quarter’s report filed twice'
    # number reader 24 (round 25): "all 8 of his firm's filings for it" read as every filing the firm made for the fund (12 in 2024-26);
    # the 8 are those of Q1 2025 to Q3 2026, as the people row says: the period goes before the colon, and every filing counted lies in it
    uu = re.findall(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', aide['locator'])
    span = [(int(r['year']), int(r['quarter'][-1]) if not str(r['quarter']).isdigit() else int(r['quarter'])) for r in D.rows('lobbying', 'reports') if r['uuid'] in uu]
    lo, hi = (int(ya), QN[qa]), (int(yb), QN[qb])
    assert span and all(lo <= x <= hi for x in span) and min(span) == lo and max(span) == hi, (span, lo, hi)
    assert 'from the %s quarter of %s to the %s quarter of %s' % (qa, ya, qb, yb) in aide['words']
    return ('in all %d of his firm’s filings for it from Q%d %s to Q%d %s: %d quarterly reports, %s'
            % (nf, QN[qa], ya, QN[qb], yb, nq, how))

def committee(u, ctx):
    # ARI's letter of Aug. 7, 2025 is set up here, on the cards of the two chairmen it went to, before card 17 sets the ties side by side
    ari_l = _cone('statements', row_id='ST-network-ari-letter-20250807')
    assert 'whether Nvidia took sufficient measures' in ari_l['words'] and 'Mast and Moolenaar' in ari_l['words']
    if u == 'mast':
        rt = _cone('testimony', row_id='TS-mast-amodei-roundtable')
        mt = _cone('testimony', row_id='TS-mast-nvidia-meeting')
        assert 'Dario Amodei' in rt['quote'] and 'closed door' in rt['quote'] and 'second iteration' in rt['quote']
        q_nv = _re(r'(Jensen met with the House Foreign Affairs Committee to discuss the strategic importance of AI as national infrastructure)', mt['words'])
        block, n, key, anth, sp, idx, rest = _witness_block(u, compact=True)
        # reader 16 #21 (round 17): the roundtable was a committee event: the recap's own words
        assert 'full-committee, closed door roundtable' in rt['quote']
        li = ('<li class="anth"><span class="d">%s</span><span class="x"><span class="tg anth">closed</span>Mast hosts a “full-committee, closed door roundtable” with Anthropic’s '
              'chief executive, Dario Amodei, on “DeepSeek, export controls and the AI arms race”. No record of what was said.</span><span></span></li>'
              '<li class="nv"><span class="d">By %s</span><span class="x"><span class="tg nv">closed</span>Nvidia’s Jensen Huang meets the committee '
              '(Fortune; Reuters). No date or record.</span><span></span></li>'
              '<li class="net"><span class="d">%s</span><span class="x"><span class="tg">letter</span>ARI’s president, %s (card %d), writes to him and Moolenaar '
              'urging a hearing on chip smuggling and “whether Nvidia took sufficient measures”.</span><span></span></li>') % (
                  dfmt(rt['date']), dfmt(mt['date']), dfmt(ari_l['date']), _re(r"president, (Brad \w+), wrote", ari_l['words']),
                  ctx.get('where', {}).get(('circle', 'all'), 4))
        assert q_nv
        # the people around his committee (people.tsv), drawn into this card
        aide = _cone('people', row_id='PP-mast-former-aide-lobbyist')
        gom = _cone('people', row_id='PP-mast-horizon-gomez')
        nis = _cone('people', row_id='PP-mast-horizon-nisar')
        nvl = _cone('people', row_id='PP-mast-nvidia-lobbyist-intern')
        hzp = D.one('ads', 'grants', row_id='AK-GR-paid-05')
        assert 'HORIZON' in hzp['locator'] and D.one('ads', 'grants', row_id='AK-GR-horizon-0')['status'] == 'none'
        nrep = int(_re(r"each of the firm's (\d+) reports", aide['words']))
        qa, ya, qb, yb = re.search(r'from the (\w+) quarter of (\d{4}) to the (\w+) quarter of (\d{4})', aide['words']).groups()
        nq, nyr = re.search(r'report for the (\w+) quarter of (\d{4})', nvl['words']).groups()
        assert 'none of its reports for 2023 or 2024' in aide['words'] and 'do not date his time' in aide['words']
        assert 'Legislative Assistant, Rep. Brian Mast' in aide['quote'] and 'Intern, House Foreign Affairs Committee' in nvl['quote']
        assert 'from Jan 2025' in nis['words']
        ppl = _mini_list('Around his committee', [
            (_yy(ya, yb), 'net',
             # reader 11 #16 (Nov 30): 8 filings here against the action funds' 3 reports on card 8: say what each counts
             'A former legislative assistant of Mast’s is listed as a lobbyist for Open Philanthropy’s action fund %s (cards %s count only the '
             'reports that name a chairman’s bill). When he worked for Mast is not dated.'
             % (_aide_text(aide, qa, ya, qb, yb), C_join([ctx.get('where', {}).get(('bill_lobbying', k), 0) for k in D.UNITS]))),   # reader 12 #14: card 15 too
            (_yy(gom['date'], gom['end_date']), 'hatch',
             'A Horizon Institute fellow is placed with the committee (another, %s, before Mast chaired it). Open Philanthropy’s related foundation, Good Ventures, paid Horizon %s in the year to %s.' % (
                 _yy(nis['date'], nis['end_date']), _m(hzp['usd']), _my(hzp['date']))),
            # reader 7 #23 (Nov 30): the quarter read as the internship's date; it is the report's
            ('undated', 'nv', 'Nvidia’s side: one of its lobbyists, in its report for Q%d %s, lists “Intern, House Foreign Affairs Committee” as a '
             'past post, undated.' % (QN[nq], nyr))], dw=56,
            key={'net': 'lobbyist for Open Philanthropy’s action fund', 'hatch': 'Horizon fellow', 'nv': 'Nvidia’s side'})
        # reader 8 #9 (Nov 30): the headline tells what the figure shows: the chiefs met in private, and no witness listing is theirs
        # reader 2 (Nov 30): the closed roundtable counted (Feb. 12, 2025, whose list the committee published) is not Amodei's of Mar. 11
        evw = _cone('testimony', row_id='TS-mast-events')['words']
        nev, nlist = int(_re(r'lists (\d+) events', evw)), int(_re(r'with (\d+) witness listings', evw))
        rt_list = _iso_from_words(_re(r'closed roundtable of (\w+ \d+, \d{4})', evw))
        assert rt_list != rt['date'] and n - nlist == int(_re(r'also holds the (\d+) participants', evw))
        # reader 3 (Nov 30): the first sentence was too tangled; the last lacked its verb
        assert not anth and _cone('testimony', row_id='TS-mast-nvidia-witness')['status'] == 'none'
        # reader 14 #10 (round 15): "a fellow tied to those groups" stretched the record: Horizon is paid by Good Ventures (grants row)
        _hz = D.one('ads', 'grants', row_id='AK-GR-paid-05')
        assert 'Good Ventures' in _hz['words'] and 'Horizon' in _hz['words'], _hz['words'][:160]
        _hz_payer = 'Good Ventures'
        hl = 'Anthropic’s and Nvidia’s chiefs met Mast’s committee only in private: none of its %d witness listings came from either company' % n   # round 15: one finding, its evidence after the colon
        # reader 12 #13 (Nov 30): the roundtable aside interrupted the deck; it goes to a note under the witness grid
        # reader 15 #5 (round 16): the last sentence was one nested clause: short sentences
        # reader 16 #12 (round 17): "policy groups" decides counts here and on cards 12, 15 and 18: defined at first use
        # story readers 17 #12 and 19 #16 (round 20): the deck repeated the box below; one pointer instead (Good Ventures is named in the box)
        deck = ('%s of the %d listings came from policy groups Open Philanthropy has funded (the %s named on card %d; its other grantees, such as '
                'universities, are counted apart). Neither chief’s closed meeting left a witness list. Below, three people around the committee: '
                'a former Mast aide, a Horizon Institute fellow and an Nvidia lobbyist who lists an internship there.') % (
            _nw(len(key), True), n, _nw(N_FOLLOWED), ctx.get('where', {}).get(('circle', 'all'), 5))
        assert _hz_payer in ppl, 'the box names who paid Horizon'
        rt_note = ('<div class="note">The %d listings since Jan. 2025: %d at its %d events and %d at a separate closed roundtable of %s, not the one '
                   'with Amodei.</div>') % (n, nlist, nev, n - nlist, dfmt(rt_list))
        # reader 8 #22 (Nov 30): the feed's dot colours get a key
        body = ('<div class="box"><ul class="feed">%s</ul><div class="cap" style="margin-top:5px">Dot: orange, Anthropic; grey ring, Nvidia; purple, '
                'a policy group Open Philanthropy has funded.</div></div>' % li + block + rt_note + ppl)
    elif u == 'moolenaar':
        h = _cone('testimony', row_id='TS-moolenaar-clark-hearing')
        qn = _cone('testimony', row_id='TS-moolenaar-clark-question')
        qfr = _cone('testimony', row_id='TS-moolenaar-clark-qfr')
        assert 'Moolenaar' in h['quote'] and 'presiding' in h['quote']
        q1, q2 = h['quote'].split(' || ')[1:3]
        recs = h['quote'].split(' || ')[3]          # round 14: "we have a few recommendations": the act the clause belongs to
        assert recs == 'we have a few recommendations' and q1.startswith('the U.S. government should control the proliferation of powerful AI systems')
        # reader 6 #24 (Nov 30): the quoted fragment ("…speak to this need to both control…") had no second half; the row's own words
        need = _re(r'on the "(need to both control the exports of chips)" and promote American AI abroad', qn['words'])
        assert need in qn['quote']
        title = _re(r'hearing "([^"]+)"', h['words'])
        block, n, key, anth, sp, idx, rest = _witness_block(u)
        # DESIGN_NOTE round 14 (reader 13 #3, #17): the whole clause, quoted; "a co-founder" (Anthropic has several)
        assert h['words'].startswith("Jack Clark, then Anthropic's co-founder and head of policy")   # number reader 14 (round 15): "then"
        body = ('<div class="box"><div class="q">“%s”</div><div class="qs"><b>Jack Clark</b>, a co-founder of Anthropic and then its head of policy: '
                'the first of “a few recommendations” in his written statement for the hearing “%s”, %s. It thanks the committee for its “%s”.</div>'
                '<div class="qs" style="margin-top:9px"><b>Moolenaar</b>, presiding, asked Clark about the “%s” and promote American AI abroad '
                '(transcript).</div></div>') % (
            e(q1), e(title), dfmt(h['date']), e(q2), e(need))
        # reader 4 #31: the written answers' date was left dangling; the row holds only their title, so the line is dropped
        assert qfr['quote'] == 'Jack Clark Questions for the Record'
        body += block
        # reader 8 #25 (Nov 30): the headline takes the quotation's own verbs
        assert 'maintaining and strengthening export controls' in q1
        # reader 12 #15 (Nov 30): "urged" rested on a quoted fragment without its verb. Round 14 (reader 13 #3): "the government should
        # control powerful AI" dropped "the proliferation of ... systems". The headline names the act (a recommendation, the statement's own
        # word) and quotes its object whole; the box quotes the whole clause.
        obj = _re(r'by (maintaining and strengthening export controls of advanced semiconductors to China)$', q1)
        # reader 14 #9 (round 15): "to recommend" stated a purpose and the headline repeated the pull quote: it names the act only
        hl = 'Anthropic co-founder Jack Clark testified before Moolenaar’s committee, with Moolenaar presiding'
        # reader 3 (Nov 30): ARI's letter is told in full once, on card 9; here a pointer
        deck = ('He testified on %s. His was %s of the %d witness listings at the committee’s events; '
                'none came from Nvidia or from the policy groups Open Philanthropy has funded. ARI’s letter of %s (card %d) went to %s too.') % (
            dfmt(h['date']), _nw(len(anth)), n, dfmt(ari_l['date']), ctx.get('where', {}).get(('committee', 'mast'), 9), D.WHO[u]['short'])
    else:
        li, block, n = _crawford_committee(u)
        body = '<div class="box"><ul class="feed">%s</ul></div>' % li + block
        hl = 'A witness before Crawford’s committee calls himself an outside adviser to Anthropic'
        deck = ('Ben Buchanan was listed with his university, not with Anthropic, and his statement does not say what the advice is. '
                'None of the committee’s %d witness listings came from Anthropic, Nvidia or the policy groups Open Philanthropy has funded.') % n
    src = (('Sources: House witness lists; the Majority Leader’s weekly recap; Fortune; Reuters; lobbying reports; Horizon’s fellows page; Good Ventures’ return; ' if u == 'mast' else
            'Sources: the House Committee Repository’s event pages and witness lists; hearing transcripts and written statements; ')
           + ('the committee’s releases; ' if u == 'crawford' else 'ARI’s letter of Aug. 7, 2025, as it published it; ') + 'the funder’s grants index.')
    return C.card(ctx, '%s: before his committee' % D.WHO[u]['short'], hl, body, deck, kcls='ink', nxt=ctx.get('nxt'), src=src)


def _crawford_committee(u='crawford', intro_card=None):
    """Crawford's committee, from the committees rows: the feed (briefing, hearing, roundtable) and the witness chart; used by the card
    'Crawford: lobbyists' gifts and his committee' (DESIGN_NOTE round 8)."""
    if True:
        b = _cone('testimony', row_id='TS-crawford-buchanan')
        ib = _cone('testimony', row_id='TS-crawford-industry-briefing')
        rt = _cone('testimony', row_id='TS-crawford-ai-roundtable')
        assert ib['status'] == 'not_decidable' and 'not listed with Anthropic' in b['words']
        ncsis = len(re.findall(r'CSIS', rt['quote']))
        csis_n, csis_y = _re(r'\((\w+) award, (\d{4}),', rt['words'], 1), _re(r'\((\w+) award, (\d{4}),', rt['words'], 2)
        block, n, key, anth, sp, idx, rest = _witness_block(u, special='Buchanan')
        # reader 8 #10 (Nov 30): CSIS spelled out, from the witness rows that give its full name
        assert any('CSIS' in r['quote'] or 'Center for Strategic and International Studies' in r['quote'] for r in _crows('witnesses', status='found'))
        assert any('Center for Strategic and International Studies' in r['words'] for r in _crows('witnesses', status='found'))
        # reader 7 #8, number reader 7 (Nov 30): the affiliation the witness list gives him, from the row
        listed = _re(r'listed as "([^"]+)"', b['words'])
        assert 'Johns Hopkins' in listed
        li = ('<li class="unk"><span class="d">%s</span><span class="x"><span class="tg">briefing</span>A briefing “with industry experts” '
              'on the AI race with China. The release names no company or person: who took part cannot be told.</span><span></span></li>'
              '<li class="anthring"><span class="d">%s</span><span class="x"><span class="tg anth">hearing</span>%s</span><span></span></li>'
              '<li><span class="d">%s</span><span class="x"><span class="tg">roundtable</span>An open roundtable on AI datacenters with %s briefers from '
              'the Center for Strategic and International Studies (CSIS), which Open Philanthropy’s grants index lists with %s award, in %s.</span><span></span></li>') % (
            dfmt(ib['date']), dfmt(b['date']),
            # reader 10 #8 (Nov 30): Buchanan is introduced once, on the gift card; here a pointer and the listing
            ('Ben Buchanan testifies (card %d), listed under his university as “%s”' % (intro_card, e(listed)) if intro_card else
             'Ben Buchanan testifies, listed as “%s”; his written statement calls him “%s”' % (e(listed), e(b['quote']))),
            dfmt(rt['date']), _nw(ncsis), csis_n, csis_y)
        return li, block, n


# ================================================================== 3. people between his committee or office and the groups
def _gantt(rows, a, b, width=BOXW, marks=()):
    """rows: [dict(title, segs=[(iso0, iso1, kind, colour)], points=[(iso, shape, colour)], cap)], kind solid | light | hatch | hatchl | ghost.
    marks: [(iso, label)] dashed guides through every bar lane, labelled at the top."""
    ax = TimeAxis(a, b, 2, width - 2)
    defs = ('<pattern id="tiesHatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<rect width="5" height="5" fill="%s"/><line x1="0" y1="0" x2="0" y2="5" stroke="%s" stroke-width="2.2"/></pattern>'
            '<pattern id="tiesHatchL" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<rect width="5" height="5" fill="#FFFFFF"/><line x1="0" y1="0" x2="0" y2="5" stroke="%s" stroke-width="1.1" stroke-opacity="0.7"/></pattern>') % (NET_T, NET, NET)
    parts, lanes = [], []
    y = 14 if marks else 2
    for iso, lab in marks:
        xx = ax.x(iso)
        parts.append(T(xx + 4, 9, lab, 8.8, 700, INK, 'start' if xx < width * 0.6 else 'end'))
    for r in rows:
        parts.append(T(0, y + 10, r['title'], 10.2, 700, INKT))
        by = y + 16
        lanes.append((by - 3, by + 13))
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.8"/>' % (ax.x0, by + 5, ax.x1, by + 5, RULE))
        for s0, s1, kind, col in r['segs']:
            x0, x1 = ax.x(s0), ax.x(s1)
            wd = max(x1 - x0, 3)
            if kind == 'solid':
                parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="10" rx="2.2" fill="%s"/>' % (x0, by, wd, col))
            elif kind == 'light':
                parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="10" rx="2.2" fill="%s" fill-opacity="0.3" stroke="%s" stroke-width="0.9"/>' % (x0, by, wd, col, col))
            elif kind == 'hatch':
                parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="10" rx="2.2" fill="url(#tiesHatch)" stroke="%s" stroke-width="1"/>' % (x0, by, wd, NET))
            elif kind == 'hatchl':
                parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="10" rx="2.2" fill="url(#tiesHatchL)" stroke="%s" stroke-width="0.8" stroke-dasharray="2 1.5"/>' % (x0, by, wd, NET))
            elif kind == 'ghost':
                parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="10" rx="2.2" fill="#FFFFFF" stroke="%s" stroke-width="1.1" stroke-dasharray="2.5 2"/>' % (x0, by, wd, col))
        for iso, shp, col in r.get('points', ()):
            parts.append(shape(shp, ax.x(iso), by + 5, 5.2, col, '#FFFFFF', 1.3))
        cy = by + 23
        lines = _wrap(r['cap'], width - 2, 9.3)
        parts.append(_mt(0, cy, lines, 9.3, 400, INK2, 'start', 11.4))
        y = cy + 11.4 * (len(lines) - 1) + 9
    bottom = y
    grid = []
    for d in ax.months():
        if d.month in (1, 4, 7, 10):
            xx = ax.x(d.isoformat())
            for l0, l1 in lanes:
                grid.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"/>' % (
                    xx, l0, xx, l1, RULE if d.month == 1 else FAINT, 1 if d.month == 1 else 0.7))
    for iso, lab in marks:
        xx = ax.x(iso)
        grid.append('<line x1="%.1f" y1="12" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.1" stroke-dasharray="3 2.5"/>' % (xx, xx, lanes[0][0], INK))
        for l0, l1 in lanes:
            grid.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.1" stroke-dasharray="3 2.5"/>' % (xx, l0 - 2, xx, l1 + 2, INK))
    ay = bottom + 2
    grid.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (ax.x0, ay, ax.x1, ay, RULE))
    for d in ax.months():
        xx = ax.x(d.isoformat())
        if d.month == 1:
            grid.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (xx, ay, xx, ay + 5, INK2))
        if d.month == 7:
            grid.append(T(xx, ay + 13, str(d.year), 9, 700, INK2, 'middle'))
    return _svg(width, ay + 17, ''.join(grid) + ''.join(parts), defs)


QN = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4}


def _q_dates(q, year):
    m = {1: ('01-01', '03-31'), 2: ('04-01', '06-30'), 3: ('07-01', '09-30'), 4: ('10-01', '12-31')}[QN[q]]
    return '%s-%s' % (year, m[0]), '%s-%s' % (year, m[1])


def people(u, ctx):
    if u == 'moolenaar':
        khan = _cone('people', row_id='PP-moolenaar-khan')
        dor = _cone('people', row_id='PP-moolenaar-dorshow')
        har = _cone('people', row_id='PP-moolenaar-harris')
        hzn = _cone('people', row_id='PP-moolenaar-horizon-gardner')
        web_iso = _iso_from_words(_re(r'webinar of (\w+ \d+, \d{4})', khan['words']))
        assert 'Distinguished Fellow at the Institute for Progress' in khan['quote']
        lk = [l for l in open(os.path.join(D.ROWS_ROOT, os.path.dirname(D.STREAMS['committees']), 'raw', 'links.tsv'), encoding='utf-8')
              if l.startswith('LK-ARI-DORSHOW\t')]
        assert len(lk) == 1 and 'LK-ARI-DORSHOW' in dor['locator'], dor['locator']
        ari_read = lk[0].split('\t')[4][:10]
        assert ari_read == '2026-11-30', ari_read
        im = re.search(r'paid intern of the committee \((\d{4}-\d\d-\d\d) to (\d{4}-\d\d-\d\d), marked (\w+)\)', dor['words'])
        i0, i1, iside = im.groups()
        chair_named = _iso_from_words(_re(r'The Speaker named Moolenaar the committee.s chairman on (\w+ \d+, \d{4})', dor['words']))
        assert i0 < chair_named < dor['date'] and 'to succeed Mike Gallagher' in dor['words'], (i0, chair_named, dor['date'])
        rel = _iso_from_words(_re(r'release of (\w+ \d+, \d{4})', har['words']))
        institute = _re(r'to lead its (Frontier Security Institute)', har['words'])
        ifp, cais, ari = (D.one('ads', 'grants', row_id='AK-GR-%s-total' % k) for k in ('ifp', 'cais', 'ari'))
        hz0, hzp = D.one('ads', 'grants', row_id='AK-GR-horizon-0'), D.one('ads', 'grants', row_id='AK-GR-paid-05')
        assert hz0['status'] == 'none' and 'HORIZON' in hzp['locator']
        rows = [
            dict(title='Saif M. Khan', segs=[(khan['date'], khan['end_date'], 'solid', INK)], points=[(web_iso, 'tick', NET)],
                 cap='Senior Advisor to the committee, %s to %s. An event page for %s calls him a Distinguished Fellow at the Institute for Progress.' % (
                     dfmt(khan['date']), dfmt(khan['end_date']), dfmt(web_iso))),
            # story reader 17 #14 (round 18): a bar from the day his committee post ended read as his start at ARI; the record is only that
            # ARI's team page lists him when it was read (row LK-ARI-DORSHOW, fetched Nov 30, 2026): one open mark on that day
            dict(title=_re(r'a policy analyst, (Aaron \w+),', dor['words']), segs=[(i0, i1, 'light', INK), (dor['date'], dor['end_date'], 'solid', INK)],
                 points=[(ari_read, 'tick_open', NET)],
                 # reader 11 #20 (Nov 30): "minority" read as Moolenaar's own staff: say what the minority side is
                 # reader 16 #5 (round 17): the pay records mark only the internship's side; say so of the later post
                 # story reader 19 #21 (round 20): the internship began before Moolenaar was named chairman (Mar 25, 2024; Speaker's
                 # release, in the row): say so, so the 2024 months are not read as his chairmanship
                 cap='Paid intern of the committee’s %s, %s to %s (Moolenaar was named chairman on %s, succeeding Mike Gallagher); Policy Assistant, %s to %s (the pay records do not mark this post’s side). Now a policy analyst at ARI (its team page, read %s); when he joined is not in the records.' % (
                     ('minority staff (staff of the party that does not hold the chair)' if iside == 'minority' else iside),   # reader 12 #19
                     dfmt(i0, False), dfmt(i1), dfmt(chair_named), dfmt(dor['date']), dfmt(dor['end_date']), dfmt(ari_read))),
            dict(title='Isaac Harris', segs=[(har['date'], har['end_date'], 'solid', INK)], points=[(rel, 'tick', NET)],
                 cap='Committee staff, %s to %s. On %s the Center for AI Safety named him to lead its new %s.' % (
                     dfmt(har['date']), dfmt(har['end_date']), dfmt(rel), institute)),
            dict(title='A fellow placed by Horizon', segs=[('%s-01-01' % hzn['date'], '%s-12-31' % hzn['end_date'], 'hatch', NET)],
                 cap='An AI Fellow placed with the committee for %s by the Horizon Institute for Public Service (years only); the House’s pay records list no pay to the fellow.' % _yy(hzn['date'], hzn['end_date'])),
        ]
        svg = _gantt(rows, '2024-01-01', '2026-12-31')
        fund = ('Open Philanthropy’s grants index lists %s to the Institute for Progress (%s), %s to the Center for AI Safety (%s) and %s to ARI (%s), '
                'and nothing to Horizon, which its related foundation, Good Ventures, paid %s in the year to %s.') % (
            _m(ifp['usd']), _yy(ifp['date'], ifp['end_date']), _m(cais['usd']), _yy(cais['date'], cais['end_date']), _m(ari['usd']), _yy(ari['date'], ari['end_date']),
            _m(hzp['usd']), _my(hzp['date']))
        leg = legend([(_sw(INK), 'paid by the committee (House pay records)'), ('<svg width="10" height="10" style="display:inline-block;vertical-align:-1.5px"><rect x="0.6" y="0.6" width="8.8" height="8.8" rx="1.5" fill="%s" fill-opacity="0.3" stroke="%s" stroke-width="0.9"/></svg>' % (INK, INK), 'as a paid intern'),
                      (legend_icon('tick', NET), 'dated role at a funded group'),
                      (_sw(NET, kind='hatch'), 'Horizon fellow (years only)'), (legend_icon('tick_open', NET), 'listed at a funded group when its page was read; start not dated')])
        # reader 9 #7 (Nov 30): one of the four groups (Horizon) was paid by Good Ventures, not by Open Philanthropy (hz0 is a 'none' row)
        # reader 16 #5 (round 17): "link" read as a channel; the record is posts held at both
        assert dor['words'].count('marked ') == 1 and 'as POLICY ASSISTANT from' in dor['words']
        # story readers 25 #12 and 26 #21 (round 27, rule 4): the longest headline of the post, shorter; card 6 says what Good Ventures is
        assert 'Good Ventures' in FOLLOWED
        hl = ('%s people have held posts both at Moolenaar’s committee and at groups Open Philanthropy or Good Ventures has funded' % _nw(len(rows), True))
        # story reader 17 #14 (round 18): "moved" read as a direct step; Dorshow's start at ARI is not dated
        # story reader 18 #14 (round 19): "later held posts" overstated for Dorshow (only listed at ARI when its page was read): each named
        # with what the record shows (Harris's release dated after his committee post ended; asserted)
        assert har['end_date'] < rel, (har['end_date'], rel)
        _kn = _re(r'describes (Saif M\. Khan) as', khan['words']); assert 'AI Fellow' in hzn['words']
        # story reader 19 #7 (round 20): the two named as the chart names them (the Horizon fellow's row is unnamed there)
        deck = ('Two held both roles at once: ' + _kn + ', an adviser to the committee and a fellow at the Institute for Progress, and a Horizon '
                'fellow placed with it. Isaac Harris joined the Center for AI Safety after his committee post ended; Aaron Dorshow is '
                'listed on ARI’s team page now, and when he joined is not in the records. A job on record is not a record of what anyone did in it.')
        assert 'Aaron Dorshow' in dor['words'] and 'Center for AI Safety' in har['words'], (dor['words'][:120], har['words'][:120])
        body = '<div class="box chart">%s%s</div><div class="note">%s</div>' % (svg, leg, e(fund))
        src = 'Sources: the House’s statements of disbursements; the Speaker’s release of March 25, 2024; a Georgetown University event page (cset.georgetown.edu), ARI’s team page, the Center for AI Safety’s release, Horizon’s fellows page; Open Philanthropy’s grants index; Good Ventures’ tax return.'
    elif u == 'mast':
        aide = _cone('people', row_id='PP-mast-former-aide-lobbyist')
        gom = _cone('people', row_id='PP-mast-horizon-gomez')
        nis = _cone('people', row_id='PP-mast-horizon-nisar')
        nvl = _cone('people', row_id='PP-mast-nvidia-lobbyist-intern')
        nrep = int(_re(r"each of the firm's (\d+) reports", aide['words']))
        qa, ya, qb, yb = re.search(r'from the (\w+) quarter of (\d{4}) to the (\w+) quarter of (\d{4})', aide['words']).groups()
        assert 'none of its reports for 2023 or 2024' in aide['words'] and 'do not date his time' in aide['words']
        assert 'Legislative Assistant, Rep. Brian Mast' in aide['quote'] and 'Intern, House Foreign Affairs Committee' in nvl['quote']
        nq, nyr = re.search(r'report for the (\w+) quarter of (\d{4})', nvl['words']).groups()
        chair_from = '2025-01-01' if 'from Jan 2025' in nis['words'] else None
        rows = [
            dict(title='A former legislative assistant of his', segs=[(_q_dates(qa, ya)[0], _q_dates(qb, yb)[1], 'solid', NET)],
                 cap='Listed as a lobbyist for Open Philanthropy’s action fund %s, and in none for 2023 or 2024. His time in Mast’s office is not dated.' % (
                     _aide_text(aide, qa, ya, qb, yb))),
            dict(title='A fellow placed by Horizon', segs=[('%s-01-01' % gom['date'], '%s-12-31' % gom['end_date'], 'hatch', NET)],
                 cap='A Nuclear Fellow placed with the committee for %s by the Horizon Institute for Public Service (years only); the House’s pay records list no pay to the fellow.' % _yy(gom['date'], gom['end_date'])),
            dict(title='An earlier Horizon fellow', segs=[('%s-01-01' % nis['date'], '%s-12-31' % nis['end_date'], 'hatchl', NET)],
                 cap='A Bio Fellow placed with the committee for %s, before Mast chaired it.' % _yy(nis['date'], nis['end_date'])),
            dict(title='Nvidia’s side: a lobbyist for Nvidia', segs=[(_q_dates(nq, nyr)[0], _q_dates(nq, nyr)[1], 'solid', NV)],
                 cap='Listed for Nvidia in a firm’s report for Q%d %s; he gives “Intern, House Foreign Affairs Committee” as a past post, undated.' % (QN[nq], nyr)),
        ]
        svg = _gantt(rows, '2023-01-01', '2026-12-31', marks=[(chair_from, 'Mast chairs the committee from Jan. 2025')] if chair_from else ())
        leg = legend([(_sw(NET), 'lobbyist for Open Philanthropy’s action fund'), (_sw(NET, kind='hatch'), 'Horizon fellow (years only)'),
                      (_sw(NV), 'lobbyist for Nvidia')])
        hzp = D.one('ads', 'grants', row_id='AK-GR-paid-05')
        assert _cone('people', row_id='PP-anthropic-lobbyists')['status'] == 'none'
        note = ('Horizon is not in the funder’s grants index; Open Philanthropy’s related foundation, Good Ventures, paid it %s in the year to %s. '
                'No lobbyist in Anthropic’s 2025–26 filings lists a post with Mast or his committee.') % (_m(hzp['usd']), _my(hzp['date']))
        hl = 'A former aide of Mast’s has lobbied for Open Philanthropy’s action fund since %s' % ya
        deck = 'Two fellows of Horizon, a group the funder’s foundation pays, were placed with his committee, one before he chaired it. On Nvidia’s side, one of its lobbyists interned there.'
        body = '<div class="box chart">%s%s</div><div class="note">%s</div>' % (svg, leg, e(note))
        src = 'Sources: Senate lobbying reports of 2023–26; Horizon’s fellows page; the House’s statements of disbursements; the funder’s grants index; Good Ventures’ tax return.'
    else:
        hz = _cone('people', row_id='PP-crawford-horizon')
        al = _cone('people', row_id='PP-anthropic-lobbyists')
        nl = _cone('people', row_id='PP-network-lobbyists')
        assert hz['status'] == al['status'] == nl['status'] == 'none'
        nfil = _re(r'In the (\d+) lobbying filings for Anthropic', al['words'])
        groups = _re(r'filings of 2025 and 2026 for (.+?), no lobbyist', nl['words'])
        found = {k: _crows('people', unit=k, status='found') for k in D.UNITS}
        parts, y = [], 4
        for k in D.UNITS:
            parts.append(T(0, y + 12, D.WHO[k]['short'], 10.6, 700 if k == u else 600, INKT if k == u else INK2))
            x = 92
            fs = sorted(found[k], key=lambda r: (r['side'] != 'network', r['date']))
            if not fs:
                parts.append(T(x, y + 12, 'none found', 10, 600, INK2, 'start', italic=True))
            for r in fs:
                before = k == 'mast' and r['end_date'] and r['end_date'] < '2025'
                if r['side'] == 'nvidia':
                    parts.append(shape('square', x + 6, y + 8, 5.4, NV))
                elif before:
                    parts.append('<circle cx="%.1f" cy="%.1f" r="5.2" fill="#FFFFFF" stroke="%s" stroke-width="1.5"/>' % (x + 6, y + 8, NET))
                else:
                    parts.append('<circle cx="%.1f" cy="%.1f" r="5.8" fill="%s"/>' % (x + 6, y + 8, NET))
                x += 17
            parts.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="0.7"/>' % (y + 21, BOXW, y + 21, FAINT))
            y += 26
        svg = _svg(BOXW, y, ''.join(parts))
        leg = legend([('<svg width="11" height="11" style="display:inline-block;vertical-align:-1.5px"><circle cx="5.5" cy="5.5" r="4.6" fill="%s"/></svg>' % NET, 'a person tied to a group Open Philanthropy has funded'),
                      ('<svg width="11" height="11" style="display:inline-block;vertical-align:-1.5px"><circle cx="5.5" cy="5.5" r="4.3" fill="#FFF" stroke="%s" stroke-width="1.3"/></svg>' % NET, 'the same, before Mast chaired'),
                      (legend_icon('square', NV), 'a person tied to Nvidia')])
        checks = [
            ('Horizon’s list of fellows', 'No fellow with the Intelligence Committee or with any of the three chairmen’s own offices. Control: the same page lists fellows with the other two committees.'),
            ('%s lobbying filings for Anthropic, 2025–26' % nfil, 'No lobbyist lists a past post with Crawford, his office or his committee. Control: the same scan finds the former Mast aide in Open Philanthropy’s action-fund filings and a former committee intern in Nvidia’s.'),
            ('The groups’ own lobbying filings, 2025–26', 'None, in the filings for %s.' % groups),
        ]
        ck = ''.join('<div style="margin-top:7px"><div style="font-size:10.6px;font-weight:700;color:#141413">%s</div><div style="font-size:10.3px;line-height:1.42;color:#4A4843;margin-top:1px">%s</div></div>' % (e(a), e(b)) for a, b in checks)
        hl = 'No one was found working both for Crawford and for these groups'
        deck = ('Four such people were found around Moolenaar’s committee and three around Mast. For Crawford, the checks below found none; '
                'two of them find the other chairmen’s ties, so they could have found his.')
        assert len(found['moolenaar']) == 4 and len([r for r in found['mast'] if r['side'] == 'network']) == 3
        body = ('<div class="box chart"><div class="sec" style="margin-left:4px">People found, by chairman</div>%s%s</div>'
                '<div class="box"><div class="sec">Checked for Crawford</div>%s</div>') % (svg, leg, ck)
        src = 'Sources: Horizon’s fellows page (saved Nov. 30, 2026); Senate lobbying filings of 2025–26 for Anthropic and the groups; the people found for the other two chairmen.'
    return C.card(ctx, '%s: his committee’s people' % D.WHO[u]['short'], hl, body, deck, kcls='net', nxt=ctx.get('nxt'), src=src)   # reader 4 #21


# ================================================================== 4. what he said and posted
def _months(a, b):
    y, m = int(a[:4]), int(a[5:7])
    out = []
    while (y, m) <= (int(b[:4]), int(b[5:7])):
        out.append('%d-%02d' % (y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def _month_chart(lanes, a='2025-01', b='2026-11', width=CHARTW, notes=(), unit_max_h=104):
    """lanes: dict(kind='units', title, items=[(iso, style)]) | dict(kind='bars', title, items=[iso], fill, height) |
    dict(kind='marks', title, items=[(iso, shape, fill, label)]). Unit styles: 'nv' INK square, 'chip' light square, 'rt' white circle.
    notes: [(lane index, 'YYYY-MM', text)] labelled above a column with a leader line."""
    ms = _months(a, b)
    x0 = 4
    cw = (width - x0 - 4) / len(ms)
    xm = lambda ym: x0 + cw * ms.index(ym) + cw / 2
    xd = lambda iso: x0 + cw * ms.index(iso[:7]) + cw * (int(iso[8:10]) - 0.5) / 31.0
    parts, y = [], 0
    for li, ln in enumerate(lanes):
        lane_notes = []
        for _, ym, text in [n for n in notes if n[0] == li]:
            xx = xm(ym)
            room_r, room_l = width - 4 - xx, xx - 2
            if _tw(text, 9, 600) <= room_r:
                lane_notes.append((ym, [text], 'start'))
            elif _tw(text, 9, 600) <= room_l:
                lane_notes.append((ym, [text], 'end'))
            else:
                side = 'start' if room_r >= room_l else 'end'
                lane_notes.append((ym, _wrap(text, max(room_r, room_l) - 4, 9, 600), side))
        nh = sum(11 * len(ls) + 3 for _, ls, _ in lane_notes)
        top = y + 16 + nh
        tops = {}
        if ln['kind'] == 'units':
            cnt = collections.Counter(iso[:7] for iso, st in ln['items'])
            hmax = max(cnt.values() or [1])
            s = min(cw - 3.5, 10.5, unit_max_h / max(hmax, 1) - 1.6)
            base = top + hmax * (s + 1.6) + 2
            stack = collections.Counter()
            for iso, st in sorted(ln['items'], key=lambda t: ({'nv': 0, 'chip': 1, 'rt': 2}[t[1]], t[0])):
                ym = iso[:7]
                cx = xm(ym)
                cy = base - (stack[ym] + 0.5) * (s + 1.6)
                stack[ym] += 1
                if st == 'nv':
                    parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.6" fill="%s"/>' % (cx - s / 2, cy - s / 2, s, s, INK))
                elif st == 'chip':
                    parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.6" fill="%s" stroke="%s" stroke-width="1.1"/>' % (cx - s / 2 + .5, cy - s / 2 + .5, s - 1, s - 1, INK_T, INK))
                else:
                    parts.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#FFFFFF" stroke="%s" stroke-width="1.2"/>' % (cx, cy, s / 2 - .6, INK))
            tops = {ym: base - stack[ym] * (s + 1.6) for ym in stack}
        elif ln['kind'] == 'bars':
            cnt = collections.Counter(iso[:7] for iso in ln['items'])
            hmax = max(cnt.values() or [1])
            hh = ln.get('height', 56)
            s = min(cw - 3.5, 10.5)
            base = top + hh
            for ym, c in cnt.items():
                h = hh * c / hmax
                parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.4" fill="%s"/>' % (xm(ym) - s / 2, base - h, s, h, ln.get('fill', INK)))
            ymax = max(cnt, key=lambda k: cnt[k])
            parts.append(T(xm(ymax) - s / 2 - 3, base - hh + 8, str(cnt[ymax]), 9, 700, INK2, 'end'))
            tops = {ym: base - hh * c / hmax for ym, c in cnt.items()}
        else:
            # labels on two alternating rows above the marks, so neighbours never collide
            its = sorted(ln['items'])
            rows_end = [-1e9, -1e9]
            labs = []
            for iso, shp, fill, lab in its:
                xx = xd(iso)
                wdt = _tw(lab, 8.6, 600)
                lx = min(max(xx, wdt / 2 + 1), width - wdt / 2 - 1)
                r = 0 if lx - wdt / 2 > rows_end[0] + 4 else 1
                rows_end[r] = lx + wdt / 2
                labs.append((lx, r, lab, xx))
            nrow = 2 if any(r == 1 for _, r, _, _ in labs) else 1
            base = top + 11 * nrow + 12
            for (lx, r, lab, xx), (iso, shp, fill, _) in zip(labs, its):
                ly = top + 8 + 11 * r
                parts.append(T(lx, ly, lab, 8.6, 600, INK2, 'middle'))
                parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.6"/>' % (xx, ly + 2.5, xx, base - 10, RULE))
                parts.append(shape(shp, xx, base - 5, 4.6, fill))
        parts.append(T(x0, y + 11, ln['title'], 9.4, 700, INK2))
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.9"/>' % (x0, base + 1.5, width - 4, base + 1.5, RULE))
        ny = y + 16
        for ym, ls, anchor in lane_notes:
            xx = xm(ym)
            tx = xx - 3 if anchor == 'start' else xx + 3
            parts.append(_mt(tx, ny + 9, ls, 9, 600, INK, anchor, 11, halo=True))
            parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.8" stroke-dasharray="2 2"/>' % (
                xx, ny + 11 * len(ls) + 1, xx, tops.get(ym, base) - 2, INK))
            ny += 11 * len(ls) + 3
        y = base + 8
    ay = y - 6
    for ym in ms:
        if ym[5:7] in ('01', '04', '07', '10'):
            parts.append(T(xm(ym), ay + 11, MONTHS[int(ym[5:7]) - 1][:3], 8.4, 400, GREY, 'middle'))
        if ym[5:7] == '01':
            parts.append(T(xm(ym), ay + 21, ym[:4], 8.6, 700, INK2, 'middle'))
            parts.insert(0, '<line x1="%.1f" y1="0" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.8"/>' % (xm(ym) - cw / 2, xm(ym) - cw / 2, ay, FAINT))
    return _svg(width, ay + 25, ''.join(parts))


def _summary_numbers(w):
    """The five numbers of a PO-<unit>-nvidia-summary row (committees round 2 shape)."""
    return dict(own_posts=int(_re(r"own accounts \([^)]*\) posted (\d+) times?", w)),
                naming=int(_re(r'\((\d+) naming Nvidia or Huang\)', w)),
                own_reposts=int(_re(r'and reposted (\d+) times?, \d+ of those reposts', w)),
                own_reposts_of_committee=int(_re(r'reposted \d+ times?, (\d+) of those reposts', w)),
                com_posts=int(_re(r"committee's account \([^)]*\) posted (\d+) times?", w)),
                com_reposts=int(_re(r"committee's account \([^)]*\) posted \d+ times? and reposted (\d+) times?", w)))


def _post_counts(u):
    """Posts on Nvidia, Huang or chips from his own accounts (posts.tsv), checked against the stream's summary row."""
    posts = _crows('posts', unit=u, side='nvidia', status='found')
    own = [r for r in posts if r['row_id'].startswith('PO-nvidia-') and r['kind'] in ('post', 'repost') and 'committee' not in r['words'][:60]]
    own_p = [r for r in own if r['kind'] == 'post']
    own_rt = [r for r in own if r['kind'] == 'repost']
    com_p = [r for r in posts if r['kind'] == 'post' and 'committee' in r['words'][:60]]
    nvn = [r for r in own_p if re.search(r'nvidia|huang|jensen', r['quote'], re.I)]
    summ = _cone('posts', row_id='PO-%s-nvidia-summary' % u)
    S = _summary_numbers(summ['words'])
    assert len(own_p) == S['own_posts'] and len(nvn) == S['naming'] and len(own_rt) == S['own_reposts'], (u, S)
    assert len(com_p) == S['com_posts'], (u, len(com_p), S)
    assert _cone('posts', row_id='PO-%s-anthropic-none' % u)['status'] == 'none'
    # his own committee's account only (Crawford also reposted Foreign Affairs twice); @committeeonccp is @ChinaSelect's old handle
    handle = {'mast': 'HouseForeignGOP', 'moolenaar': '(?:committeeonccp|ChinaSelect)', 'crawford': 'HouseIntel'}[u]
    com_rt = [r for r in own_rt if re.search(r'RT @%s\b' % handle, r['quote'] or r['words'])]
    assert len(com_rt) == S['own_reposts_of_committee'], (u, len(com_rt), S)
    return dict(p=own_p, nv=nvn, rt=own_rt, com=com_p, com_rt=com_rt)


def _said_all(ctx):
    U = D.UNITS
    pc = {k: _post_counts(k) for k in U}
    tot, ctl = _search_line()
    # the comparison: one row per chairman, one mark per post or repost from his own accounts
    LW, S, STEP = 92, 9.4, 11.6
    # reader 5 #11 (Nov 30): the squares are his posts on Nvidia, Huang or chips, not all his posts
    parts = [T(LW, 9, 'His posts and reposts', 9.2, 700, INK2), T(LW, 19.5, 'on Nvidia, Huang or chips', 9.2, 700, INK2),
             T(CHARTW - 2, 9, 'Naming Anthropic', 9.2, 700, INK2, 'end')]
    burst = [r for r in pc['mast']['p'] if '2026-01-16' <= r['date'] <= '2026-01-19']
    cr_nv = pc['crawford']['nv']
    notes = {'mast': '%d on %s–%s, 2026, several to Huang and @nvidia' % (
                 len(burst), dfmt(min(r['date'] for r in burst), False), dfmt(max(r['date'] for r in burst), False).split(' ')[-1]),
             'moolenaar': '%d of the %d reposts are of his committee’s posts' % (len(pc['moolenaar']['com_rt']), len(pc['moolenaar']['rt'])),
             'crawford': 'his one post naming Nvidia: %s' % dfmt(cr_nv[0]['date']) if len(cr_nv) == 1 else ''}
    y = 28
    for k in U:
        c = pc[k]
        parts.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="0.8"/>' % (y, CHARTW, y, FAINT))
        parts.append(T(2, y + 15, D.WHO[k]['short'], 11, 700, INKT))
        # reader 2 (Nov 30): the committee account's count needs its unit (posts on the same subjects, posts.tsv side nvidia)
        parts.append(T(2, y + 27, 'committee account’s', 8.2, 500, GREY))
        parts.append(T(2, y + 37, 'posts on Nvidia,', 8.2, 500, GREY))
        parts.append(T(2, y + 47, 'Huang or chips: %d' % len(c['com']), 8.2, 500, GREY))
        x = LW
        seq = [('nv', r) for r in c['nv']] + [('chip', r) for r in c['p'] if r not in c['nv']] + [('rt', r) for r in c['rt']]
        cy = y + 12
        for st, r in seq:
            if st == 'nv':
                parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.6" fill="%s"/>' % (x, cy - S / 2, S, S, INK))
            elif st == 'chip':
                parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.6" fill="%s" stroke="%s" stroke-width="1.1"/>' % (x + .5, cy - S / 2 + .5, S - 1, S - 1, INK_T, INK))
            else:
                parts.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#FFFFFF" stroke="%s" stroke-width="1.2"/>' % (x + S / 2, cy, S / 2 - .5, INK))
            x += STEP
        if not seq:
            parts.append(T(LW, cy + 3.5, 'none', 10, 600, INK2, italic=True))
        pl = lambda n, w: '%d %s%s' % (n, w, '' if n == 1 else 's')
        summ_t = ('%s (%d naming Nvidia or Huang), %s' % (pl(len(c['p']), 'post'), len(c['nv']), pl(len(c['rt']), 'repost'))) if c['p'] else \
                 ('no post of his own, %s' % pl(len(c['rt']), 'repost'))
        parts.append(T(LW, y + 30, summ_t, 9.4, 700, INKT))
        if notes[k]:
            parts.append(T(LW, y + 42, notes[k], 8.8, 400, INK2))
        parts.append(T(CHARTW - 22, y + 18, '0', 17, 700, INKT, 'middle', family='Noto Serif'))
        y += 54
    svg = _svg(CHARTW, y, ''.join(parts))
    leg = legend([(_sw(INK), 'post naming Nvidia or Huang'), (_sw(INK_T, INK), 'on chips, not naming them'), (_sw('#FFFFFF', INK, kind='circle'), 'repost')])

    # what else: Moolenaar's letters and hearing remarks; the bill Sacks called "orchestrated"
    letters = sorted(_crows('statements', unit='moolenaar', kind='letter', side='nvidia', status='found'), key=lambda r: r['date'])
    assert len(letters) == 3
    to = [('Huang' if 'wrote to Huang' in r['words'] else 'Commerce') for r in letters]
    assert to[1] == to[2] == 'Commerce'
    # round 23 (number reader 22): each letter's subject from its row, worded from the letter itself
    subj = [C.letter_subject(r) for r in letters]
    assert 'DeepSeek' in subj[0] and 'H20' in subj[1] and 'technical support to DeepSeek' in subj[2], subj
    # story readers 25 #16a and 26 #19 (round 27, rule 4): the H20 said in the letter's own words (it names "the H20 graphics processing unit
    # (GPU)" and "Nvidia's H20 chips"); DeepSeek is glossed at its first use, card 2
    _l2 = D.saved_text('committees', 'letters/2025-07-18_letter-to-commerce-h20-chip.txt')
    assert 'resume sales of the H20 graphics processing unit (GPU) to China' in _l2 and 'Nvidia’s H20 chips' in _l2
    assert subj[1] == 'Nvidia’s plan to resume H20 sales to China', subj[1]
    subj[1] = 'Nvidia’s plan to resume sales of its H20 chips to China'
    hear = sorted([_cone('statements', row_id='ST-moolenaar-anthropic-opening-20260416'), _cone('statements', row_id='ST-moolenaar-anthropic-hearing-20260625')], key=lambda r: r['date'])
    assert 'distillation' in hear[0]['words'] and 'distillation' in hear[1]['quote']
    # reader 3 (Nov 30): June 25, 2026 was read as the 2025 Clark hearing; say which hearings
    assert all("Select Committee's hearing of" in r['words'] for r in hear) and hear[0]['date'][:4] == hear[1]['date'][:4] == '2026'
    # round 20 (story reader 19 lead): the hearings were not on distillation; each is named by its own title (from the rows, which
    # need() the title in the saved release and transcript); he raised distillation attacks at both
    h_ttl = [_re(r'titled "([^"]+)"', r['words']) for r in hear]
    assert 'distillation' in hear[0]['words'] and 'distillation attack' in hear[1]['quote']
    clark = _cone('testimony', row_id='TS-moolenaar-clark-hearing')
    assert clark['date'] == '2025-06-25'
    # round 26: "a year to the day after" holds only if the second hearing is the same month and day, one year on, at the same committee
    assert hear[1]['date'][5:] == clark['date'][5:] and int(hear[1]['date'][:4]) == int(clark['date'][:4]) + 1 and clark['unit'] == 'moolenaar'
    anth_c = _crows('posts', unit='moolenaar', side='anthropic', kind='post', status='found')
    # reader 10 #12 (Nov 30): "on Anthropic's reports" read as lobbying reports; say what the posts were about, from their words
    _spy = [r for r in anth_c if re.search(r'cyber espionage', r['words'])]
    _cp = [r for r in anth_c if re.search(r'extract|distill', r['words'], re.I)]
    assert len(_spy) == 1 and len(_cp) == len(anth_c) - 1 and not set(x['row_id'] for x in _spy) & set(x['row_id'] for x in _cp)
    anth_about = ('named Anthropic in %d posts, %s to %s: one on a Chinese state-sponsored hacking campaign Anthropic reported, %s on Chinese '
                  'labs copying American AI models' % (len(anth_c), dfmt(min(r['date'] for r in anth_c)), dfmt(max(r['date'] for r in anth_c)),
                                                       _nw(len(_cp))))
    import money_cards as M
    nd = M.days_between(min(r['date'] for r in burst), max(r['date'] for r in burst))
    sk = _cone('posts', row_id='PO-sacks-correct')
    sp = _cone('posts', row_id='PO-sacks-endorsed-post')
    rg = _cone('statements', row_id='ST-mast-register-sacks')
    q_orch = _re(r'(Never Trumpers and Obama/Biden former staffers)', sp['words'])
    q_reg = _re(r'(with financial support from Anthropic CEO Dario Amodei)', rg['quote'])
    assert 'It does not say that Amodei paid for the bill' in sp['words'] and '"Correct"' in sk['words'] and 'the AI Overwatch Act "is being orchestrated' in sp['words']
    q_rows = [r for r in burst if r['quote'].startswith('My bill is simple')]
    assert len(q_rows) == 1
    # number reader 25 (round 26): the quotation stopped mid-sentence ("... commie military" and "codifies guardrails ..."): to the sentence's end
    q_bill = _re(r'(My bill is simple: It keeps America.s advanced AI chips out of the hands of the Chinese commie military and codifies guardrails that '
                 r'President Trump has already put into place)\.', q_rows[0]['quote'])
    from datetime import datetime as _dt
    m_et = re.search(r'at \d{4}-\d\d-\d\d \d\d:\d\d UTC \((\w{3}) (\d+), (\d+:\d\d) ([ap]m) Eastern\)', sk['words'])
    assert m_et, sk['words'][:200]
    et_day = _dt.strptime('%s %s %s' % (m_et.group(1), m_et.group(2), sk['date'][:4]), '%b %d %Y').strftime('%Y-%m-%d')
    assert et_day < sk['date']
    et_sk = 'the evening of %s, %s %s' % (dfmt(et_day, False), m_et.group(3), m_et.group(4).replace('pm', 'p.m.').replace('am', 'a.m.'))
    items = [('%s–%s' % (letters[0]['date'][:4], letters[-1]['date'][2:4]), 'letter',
              'Letters Moolenaar signed on Nvidia: to %s, %s (%s); to %s, %s (%s) and %s (%s).'
              % (to[0], dfmt(letters[0]['date']), subj[0], to[1], dfmt(letters[1]['date']), subj[1], dfmt(letters[2]['date']), subj[2])),
             # reader 4 #10: the same day and month a year apart in one sentence; markers that meant other things on other cards
             ('%s' % hear[0]['date'][:4], 'bullet', 'Moolenaar named Anthropic aloud at two %s hearings of his committee, both times speaking of Chinese labs copying '
              'American AI models (“distillation attacks”): %s (“%s”) and %s (“%s”), a year to the day after a co-founder of Anthropic, Jack Clark, '
              'testified there (card %d). His committee’s account %s.' % (
                  hear[0]['date'][:4], dfmt(hear[0]['date']), h_ttl[0], dfmt(hear[1]['date']), h_ttl[1],   # reader 8 #26: years on every date
                  ctx.get('where', {}).get(('committee', 'moolenaar'), 12), anth_about)),
             # reader 5 #12 (Nov 30): say what Mast's posts said; number reader 5: X's dates are UTC, Sacks's post was the evening before in Eastern time
             # reader 6 #11 (Nov 30): the Sacks and Register item is about what others said, not the three: one line, Mast's own posts
             # reader 6 #28 (Nov 30): the ten posts are counted once, in the chart's row; the bullet keeps his own words
             # number reader 7 (Nov 30): the label is the quoted post's own date (X's date, UTC), not the first of the run
             (q_rows[0]['date'], 'bullet', 'One of Mast’s posts of %s to %s: “%s.”' % (
                  dfmt(min(r['date'] for r in burst), False), dfmt(max(r['date'] for r in burst), False), q_bill))]
    assert min(r['date'] for r in burst) == sk['date']
    # reader 9 #28 (Nov 30): the panel in date order: the letters (from 2025), Mast's post (Jan. 2026), then Moolenaar's 2026 hearings
    assert letters[0]['date'] < q_rows[0]['date'] < hear[0]['date']
    items = [items[0], items[2], items[1]]
    fl = [_cone('statements', row_id='CR-%s-%s-none' % (k, s)) for k in U for s in ('anthropic', 'nvidia')]
    assert all(r['status'] == 'none' for r in fl)
    nsec = _re(r'In the (\d+) Congressional Record sections', fl[0]['words'])
    # story readers 20 #12 and 21 #20 (round 22): the deck carried three checks; the ARI search moves to the box below, beside the other
    # searches' results (the deck keeps the scope, the control and the counterweight)
    ari_note = ('The same accounts named neither ARI, by full name, short name or handle, nor its president, Brad Carson; the same words find '
                'the one ARI repost, by Moolenaar’s committee account (card %d).' % ctx['where'][('bill_lobbying', 'moolenaar')])
    lst = _mini_list('', items, extra='<div class="note" style="margin-top:7px">%s</div>' % e(
        'No floor passage of the three in the Congressional Record names Anthropic or Nvidia (%s sections searched; a control search finds another member’s). '
        % nsec + ari_note), dw=56,
        key={'letter': 'letters', 'bullet': 'posts and remarks'})   # story reader 18 #15 (round 19): the list's marks keyed
    # reader 3 (Nov 30): one finding in the headline; Mast's count goes to the deck
    # reader 14 #14 (round 15): "of his own" was trivially true for a chairman who posts little; the accounts and the count named
    # story readers 17 #20 and 18 #15 (round 19): the headline was clumsy ("chairmen's own five")
    # readers 18 #15 and 19 #2 (round 20): the scope in the headline's first words (their own accounts; the committee accounts and the
    # hearings are in the deck), one plain finding
    # after reader 21 (its missed plant stretched this period to "never"): the period comes from the search rows' own start date
    _starts = {_cone('posts', row_id='PO-%s-anthropic-none' % k)['date'] for k in ('mast', 'moolenaar', 'crawford')}
    assert len(_starts) == 1, _starts
    _s = next(iter(_starts))
    _since = '%s %s' % (['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.'][int(_s[5:7]) - 1], _s[:4])
    hl = 'On their own five X accounts, the three chairmen never named Anthropic in %s posts and reposts since %s' % (tot, _since)
    assert hl.endswith(' since ' + _since) and ' ever' not in hl and 'any post' not in hl, hl
    r_an = _cone('posts', row_id='PO-mast-anthropic-none')
    assert 'Americans for Responsible Innovation' in r_an['words'] and '@RepBrianMast or @BrianMastFL' in r_an['words']
    # reader 13 #9 (round 14): whether reposts were counted and searched, from the row (neither query filters them out)
    assert 'reposts included; the search reads reposts too' in r_an['words']
    # reader 15 #6 (round 16): card 11 tells that Moolenaar's committee account reposted ARI; the scope here is the five own accounts
    ari_rp = [r for r in D.rows('committees', 'posts', row_id='PO-moolenaar-reposts-ari') if r['status'] == 'found']
    assert len(ari_rp) == 1 and "his committee's account, @ChinaSelect, reposted" in ari_rp[0]['words']
    # reader 16 #3 (round 17): the five handles named, from the search rows; the committee accounts are counted apart
    hand = {}
    for k in U:
        rr = _cone('posts', row_id='PO-%s-anthropic-none' % k)
        hand[k] = re.findall(r'@\w+', _re(r'finds no post from (.+?) since Jan 1, 2025', rr['words']))
    assert [len(hand[k]) for k in U] == [2, 2, 1], hand
    acc = '; '.join('%s’s %s' % (D.WHO[k]['short'], ' and '.join(hand[k])) for k in U)
    # number reader 16 (round 17): the first query looked for ARI's full name and its president, not the short name or its handle (the form
    # of the committee account's one ARI repost). Gap fill (Nov 30, 2026): a second search for those, with that repost as its control
    # (rows PO-*-ari-none); the card states the result from the rows.
    _q = open(os.path.join(D.ROWS_ROOT, os.path.dirname(D.STREAMS['committees']), 'raw', 'xapi', 'members_anthropic.q'), encoding='utf-8').read()
    assert '"Americans for Responsible Innovation"' in _q and '"Brad Carson"' in _q
    for k in U:
        ra = _cone('posts', row_id='PO-%s-ari-none' % k)
        assert ra['status'] == 'none' and 'finds no post or repost from %s since Jan 1, 2025' % ' or '.join(hand[k]) in ra['words'], ra['words']
        assert "the same words on the three committees' accounts return one post, @ChinaSelect's repost of @americans4ri" in ra['words']
    deck = ('The five accounts: ' + acc + '. Their committees’ accounts are counted apart (grey, left). As a control, the same search '
            'finds %s posts naming Anthropic by three other members. '
            'Moolenaar did name Anthropic aloud at two %s hearings, and his committee’s account named Anthropic '
            'in %d posts (below).') % (ctl, hear[0]['date'][:4], len(anth_c))   # round 17: Mast's 14 posts are in the chart; the UTC note in the sources
    body = '<div class="box chart">%s%s</div>%s' % (svg, leg, lst)
    src = ('Sources: X’s full-archive search (its own API), Nov. 30, 2026 (post dates are X’s own, in UTC); the committees’ releases and '
           'letters; hearing transcripts; the Congressional Record.')
    return C.card(ctx, 'What they said', hl, body, deck, kcls='ink', nxt=ctx.get('nxt'), src=src)


def said(u, ctx):
    if u == 'all':
        return _said_all(ctx)
    posts = _crows('posts', unit=u, side='nvidia', status='found')
    own = [r for r in posts if r['row_id'].startswith('PO-nvidia-') and r['kind'] in ('post', 'repost') and 'committee' not in r['words'][:60]]
    own_p = [r for r in own if r['kind'] == 'post']
    own_rt = [r for r in own if r['kind'] == 'repost']
    com_p = [r for r in posts if r['kind'] == 'post' and 'committee' in r['words'][:60]]
    names_nv = lambda r: bool(re.search(r'nvidia|huang|jensen', r['quote'], re.I))
    summ = _cone('posts', row_id='PO-%s-nvidia-summary' % u)
    S = _summary_numbers(summ['words'])
    assert len(own_p) == S['own_posts'] and sum(1 for r in own_p if names_nv(r)) == S['naming'] and len(own_rt) == S['own_reposts'], (u, S)
    assert len(com_p) == S['com_posts'], (u, len(com_p), S)
    assert _cone('posts', row_id='PO-%s-anthropic-none' % u)['status'] == 'none'
    tot, ctl = _search_line()
    floor = _floor_note(u)
    QS = 'font-size:13.6px;line-height:1.4'
    letters_huang = sorted(_crows('summons', row_id=('SU-20261105-letter', 'SU-20261112-second')), key=lambda r: r['date'])
    lh_lab = '%s & %s' % (dfmt(letters_huang[0]['date'], False), dfmt(letters_huang[1]['date'], False).split(' ')[-1])
    src = 'Sources: X’s full-archive search through its own API, run Nov. 30, 2026; the committees’ releases and letters; hearing transcripts; the Congressional Record (govinfo).'
    search = ('A word search of all %s posts by the three chairmen’s five accounts, reposts included, finds none naming Anthropic or the groups; it finds %s by three other members.') % (tot, ctl)
    if u == 'mast':
        items = [(r['date'], 'nv' if names_nv(r) else 'chip') for r in own_p] + [(r['date'], 'rt') for r in own_rt]
        burst = [r for r in own_p if '2026-01-16' <= r['date'] <= '2026-01-19']
        nov = [r for r in own_p if r['date'] >= '2026-11-01']
        intro = _cone('statements', row_id='ST-mast-overwatch-intro-ari')
        adv = _cone('statements', row_id='ST-mast-overwatch-advances')
        marks = [(intro['date'], 'up', INK, dfmt(intro['date'], False)), (adv['date'], 'down', INK, dfmt(adv['date'], False)),
                 (letters_huang[0]['date'], 'letter', INK, lh_lab)]
        chart = _month_chart([dict(kind='units', title='His two accounts’ posts on Nvidia, Huang or chips', items=items),
                              dict(kind='marks', title='His bill, its committee vote, the letters to Huang', items=marks)],
                             notes=[(0, '2026-01', '%d posts on %s–%s, several addressed to Huang and @nvidia' % (
                                 len(burst), dfmt(min(r['date'] for r in burst), False), dfmt(max(r['date'] for r in burst), False).split(' ')[-1])),
                                    (0, '2026-11', '%d after the summons' % len(nov))])
        leg = legend([(_sw(INK), 'post naming Nvidia or Huang'), (_sw(INK_T, INK), 'on chips, not naming them'), (_sw('#FFFFFF', INK, kind='circle'), 'repost'),
                      (legend_icon('up'), 'he introduces the AI OVERWATCH Act'), (legend_icon('down'), 'his committee approves it'), (legend_icon('letter'), 'letters to Huang')])
        sk = _cone('posts', row_id='PO-sacks-correct')
        sp = _cone('posts', row_id='PO-sacks-endorsed-post')
        rg = _cone('statements', row_id='ST-mast-register-sacks')
        q_orch = _re(r'(Never Trumpers and Obama/Biden former staffers)', sp['words'])
        q_reg = _re(r'(with financial support from Anthropic CEO Dario Amodei)', rg['quote'])
        assert 'It does not say that Amodei paid for the bill' in sp['words'] and '"Correct"' in sk['words'] and 'the AI Overwatch Act "is being orchestrated' in sp['words']
        body = ('<div class="box chart">%s%s</div>'
                '<div class="box"><div class="q ink" style="%s">“%s”</div><div class="qs"><b>Mast</b>, in his committee’s release of %s, the day it approved his bill.</div></div>'
                '<div class="note"><b>Said about his bill.</b> On %s the White House AI adviser, David Sacks, answered “Correct” to a post calling it '
                '“orchestrated by … %s”. The Register reported the post as saying the bill had “%s”; the post does not say that.</div>') % (
            chart, leg, QS, e(adv['quote']), dfmt(adv['date']), dfmt(sk['date']), e(q_orch), e(q_reg))
        hl = 'Mast named Nvidia or Huang in %d posts, and Anthropic in none' % sum(1 for r in own_p if names_nv(r))
        deck = 'His posts since Jan. 2025, by month. ' + search
    elif u == 'moolenaar':
        letters = sorted(_crows('statements', unit=u, kind='letter', side='nvidia', status='found'), key=lambda r: r['date'])
        hear = sorted([_cone('statements', row_id='ST-moolenaar-anthropic-opening-20260416'), _cone('statements', row_id='ST-moolenaar-anthropic-hearing-20260625')], key=lambda r: r['date'])
        res = _cone('statements', row_id='ST-moolenaar-resignation')
        com_rt = sum(1 for r in own_rt if re.search(r'RT @(committeeonccp|ChinaSelect)', r['quote']))
        anth_c = _crows('posts', unit=u, side='anthropic', kind='post', status='found')
        marks = [(r['date'], 'letter', INK, dfmt(r['date'], False)) for r in letters] + [(r['date'], 'star', ANTH, dfmt(r['date'], False)) for r in hear] + \
                [(res['date'], 'diamond', INK, dfmt(res['date'], False))]
        CB = '#8C96A5'
        chart = _month_chart([dict(kind='bars', title='His committee’s account: posts on Nvidia, Huang or chips', items=[r['date'] for r in com_p], fill=CB, height=46),
                              dict(kind='units', title='His own accounts: %d posts, %d reposts' % (len(own_p), len(own_rt)), items=[(r['date'], 'rt') for r in own_rt]),
                              dict(kind='marks', title='His letters, hearing remarks and statement', items=marks)], unit_max_h=60)
        leg = legend([(_sw(CB), 'committee account post'), (_sw('#FFFFFF', INK, kind='circle'), 'his repost'), (legend_icon('letter'), 'his letter on Nvidia'),
                      (legend_icon('star', ANTH), 'hearing remarks naming Anthropic'), (legend_icon('diamond'), 'statement on Huang’s departure')])
        body = ('<div class="box chart">%s%s</div>'
                '<div class="box"><div class="q ink" style="%s">“%s”</div><div class="qs"><b>Moolenaar</b>, on Huang’s departure from Nvidia, %s.</div></div>'
                '<div class="note">At both hearings where he named Anthropic he spoke of Chinese labs copying American AI models: “%s” His committee’s account posted %d times on '
                'reports by Anthropic; his own accounts never named it. %s</div>') % (
            chart, leg, QS, e(res['quote']), dfmt(res['date']), e(hear[0]['quote']), len(anth_c), e(floor))
        floor = ''
        hl = 'Moolenaar posted nothing of his own on Nvidia; his committee’s account posted %d times' % len(com_p)
        deck = ('His official account reposted the committee %d times. ' % com_rt) + search
    else:
        st = _cone('statements', row_id='ST-crawford-ai-race-20250729')
        nvp = [r for r in own_p if names_nv(r)]
        items = [(r['date'], 'nv' if names_nv(r) else 'chip') for r in own_p] + [(r['date'], 'rt') for r in own_rt]
        marks = [(st['date'], 'diamond', INK, dfmt(st['date'], False)), (letters_huang[0]['date'], 'letter', INK, lh_lab)]
        chart = _month_chart([dict(kind='units', title='His own account on Nvidia, Huang or chips', items=items),
                              dict(kind='units', title='His committee’s account', items=[(r['date'], 'nv' if names_nv(r) else 'chip') for r in com_p]),
                              dict(kind='marks', title='His statement on export controls; the letters to Huang', items=marks)])
        leg = legend([(_sw(INK), 'post naming Nvidia or Huang'), (_sw(INK_T, INK), 'on chips, not naming them'), (_sw('#FFFFFF', INK, kind='circle'), 'repost'),
                      (legend_icon('diamond'), 'statement'), (legend_icon('letter'), 'letters to Huang')])
        qn = _re(r'(The potential security breach with Nvidia[^.]*\.)', nvp[0]['quote'])
        body = ('<div class="box chart">%s%s</div>'
                '<div class="box"><div class="q ink" style="%s">“…%s”</div><div class="qs"><b>Crawford</b>, after his committee’s briefing on the AI race with China, %s.</div>'
                '<div class="q ink" style="%s;margin-top:9px">“%s”</div><div class="qs"><b>Crawford</b>, his one post naming Nvidia, %s.</div></div>') % (
            chart, leg, QS, e(st['quote']), dfmt(st['date']), QS, e(qn), dfmt(nvp[0]['date']))
        hl = 'Crawford posted %s times on chips or Nvidia; %s post named Nvidia' % (_nw(len(own_p)), _nw(len(nvp)))
        deck = ('Since Jan. 2025, beside %s reposts and his committee’s %s posts. ' % (_nw(len(own_rt)), _nw(len(com_p)))) + search
    if floor:
        body += '<div class="note">%s</div>' % e(floor)
    return C.card(ctx, 'What he said', hl, body, deck, kcls='ink', nxt=ctx.get('nxt'), src=src)


CARDS = [('circle', circle), ('committee', committee), ('people', people), ('said', said)]
POST = [('all', 'circle', circle), ('mast', 'committee', committee), ('moolenaar', 'committee', committee),
        ('moolenaar', 'people', people), ('all', 'said', said)]


# ================================================================== side by side: where each chairman meets Anthropic and the groups
def meets(u, ctx):
    """The ties other than the employees' gifts, one row per kind, the same check for each chairman (reader 1, Nov 30: card 4's table
    was too dense to read on a phone; it gets its own card here, with two more ties checked for all three)."""
    svg, cells = _circle_matrix(extra=True, title='THE SAME CHECKS FOR EACH', people_card=ctx.get('where', {}).get(('people', 'moolenaar'), 13))
    U = D.UNITS
    has = {lab: [k for k in U if row[k][0] not in ('none', 'nd')] for lab, row in cells.items()}
    allk = [lab for lab, ks in has.items() if len(ks) == 3]
    before = [lab for lab in allk if lab.startswith('Someone tied to Anthropic')]
    pac = [lab for lab in allk if lab.startswith('ARI’s PAC gave')]
    assert before and pac, allk
    lob3 = [k for k in U if D.rows('lobbying', 'reports_naming_bills', unit=k, side='anthropic', status='found')]
    assert lob3 == list(U) and all(D.num(D.total(k)['usd']) > 0 for k in U)
    # reader 4 #19: four lines; "more" carries what "beyond the gifts and the lobbying" said (reader 3: not against the lead)
    # reader 6 #12 (Nov 30): "someone tied to Anthropic" put three different people in one class: name them, in the cells' order
    bc = cells['Someone tied to Anthropic at his committee: a closed meeting or a hearing']
    assert [bc[k][1] for k in U] == ['CEO', 'co-founder', 'an adviser'] and bc['crawford'][2].startswith('self-described'), bc
    # reader 7 #27 (Nov 30): one finding, shorter; the deck names the three people (reader 6 #12)
    # reader 8 #11 (Nov 30): name the people, and no "reach" (it suggests influence)
    # round 9 look: five lines, "co-founder" broken; shorter
    # reader 9 #13 (Nov 30): the card's point is the split; one finding: which kinds of tie involve all three (the deck names the people
    # and the ties that involve only Mast and Moolenaar); the gift cards' legend wording for the appearance
    # reader 10 #4 (Nov 30): "all three chairmen ... before his committee" did not agree; each one named
    # reader 11 #9 (Nov 30): one finding in the headline (the three ties named, the adviser as self-described); ARI's PAC to the deck
    # reader 13 #17 (round 14): "its co-founder" read as the only one (the chief executive is a co-founder too)
    # reader 14 #5 (round 15): the adviser was set level with the chief executive and a co-founder; one finding, the difference kept
    # story reader 18 #3 (round 19): "each heard from someone tied to Anthropic" set three ties of different strength level and read against
    # card 15 (no listing at Crawford's committee came from Anthropic): each tie named at its own strength, one sentence (no semicolon)
    assert [bc[k][0] for k in U] == ['anth', 'anth', 'anth_self'], [bc[k][0] for k in U]
    # story readers 24 #19 and 25 #10 (round 26, rule 4): the headline listed what cards 9, 12 and 14 had given; it states what the table
    # shows, counted from its cells (rows that hold for all three; rows that hold for Mast and Moolenaar only); the three people go to the deck
    # story readers 25 #10 and 26 #4 (round 27, rule 4): round 26's headline counted rows; it says in words what the table shows, each
    # kind of tie named from the table's own rows (no "reach", reader 8 #11; the three people at their own strength stay in the deck,
    # story reader 18 #3); the Mast-and-Moolenaar rows first, the all-three rows after (lobbying reports, ARI's PAC)
    hl = ('The ads, ARI’s letter and people tied to the groups involve only Mast and Moolenaar, while lobbying reports and ARI’s PAC involve all three')
    assert len(allk) == 3 and len([lab for lab, ks in has.items() if ks == ['mast', 'moolenaar']]) == 3, (allk, has)
    assert len([lab for lab in allk if not lab.startswith('Lobbying reports')]) == 2, allk   # the lobbying row is "beyond" by the headline
    two = [lab for lab, ks in has.items() if ks == ['mast', 'moolenaar']]
    assert any(l.startswith('ARI’s president wrote') for l in two) and any(l.startswith('Named in a Public First Action ad') for l in two)
    assert has['People who have worked both on his committee or staff and at or for these groups'] == ['mast', 'moolenaar']
    # round 27: the headline's two lists are the table's rows (the Mast-and-Moolenaar three, exactly; two of the three all-three rows)
    assert len(two) == 3 and any(l.startswith('People who have worked both') for l in two), two
    assert any(l.startswith('Lobbying reports') for l in allk) and any(l.startswith('ARI’s PAC gave') for l in allk), allk
    # reader 8 #11 (Nov 30): the deck no longer repeats the headline, and no "reach"
    _bb = _cone('testimony', row_id='TS-crawford-buchanan')
    assert 'an outside advisor to AI and cybersecurity companies, such as Anthropic' in _bb['words']   # round 15: his words, whole
    # round 26: the three people, each at his own strength (story reader 18 #3), move here from the headline
    deck = ('All three: lobbying reports naming their bills, ARI’s PAC, and someone tied to Anthropic at their committees: its chief executive '
            'met Mast’s, a co-founder, Jack Clark, testified at Moolenaar’s, and Ben Buchanan testified at Crawford’s; he calls himself “an outside '
            'advisor to AI and cybersecurity companies, such as Anthropic” (card %d), and no witness listing there came from Anthropic (card %d).'   # story reader 17 #22 (round 18): the dash and "?" are keyed once, under the table
            % (ctx.get('where', {}).get(('in_order', 'crawford'), 14), ctx.get('where', {}).get(('bill_lobbying', 'crawford'), 15)))
    # reader 7 #12 (Nov 30): the lobbying row's counts overlap; do not let a reader add them
    S = {}
    for k in U:
        rs_ = [r for r in D.rows('lobbying', 'reports_naming_bills', unit=k, status='found') if r['year'] >= '2025']
        for sd in ('anthropic', 'nvidia'):
            S[(k, sd)] = {r['uuid'] for r in rs_ if r['side'] == sd}
    big = max(U, key=lambda k: len(S[(k, 'anthropic')]))
    assert all(S[(k, sd)] <= S[(big, sd)] for k in U for sd in ('anthropic', 'nvidia')), 'the counts no longer nest: reword'
    lob_note = ('The lobbying counts overlap: every report counted for %s is among the %d Anthropic and %d Nvidia reports counted for %s, so the three '
                'together come to %d and %d.' % (' and '.join(D.WHO[k]['short'] for k in U if k != big), len(S[(big, 'anthropic')]),
                                                 len(S[(big, 'nvidia')]), D.WHO[big]['short'], len(S[(big, 'anthropic')]), len(S[(big, 'nvidia')])))
    dor = _cone('people', row_id='PP-moolenaar-dorshow')
    assert 'marked minority' in dor['words']
    # reader 8 #11 (Nov 30): the paragraph repeated cards 9, 12, 13 and 16; it keeps the overlap and what the question mark means
    # reader 10 #4 (Nov 30): what each mark of the Nvidia row rests on
    notes = ('Nvidia’s chief: Mast’s committee met him behind closed doors (card %d), which no witness listing shows. No listing of the '
             'other two committees names Nvidia, but a closed meeting would leave none, and an industry briefing of Crawford’s names no '
             'company (card %d): so for Moolenaar and Crawford the record cannot tell (?). %s'
             % (ctx.get('where', {}).get(('committee', 'mast'), 9), ctx.get('where', {}).get(('bill_lobbying', 'crawford'), 15), lob_note))   # round 13: his committee is on his bills card
    import cards_money2 as M2
    pc = M2._three_cells()['people'][2]
    assert pc['mast'][2] == 'fellow, ex-aide' and pc['moolenaar'][2] == 'fellow, adviser, 2 ex-staff', pc
    # reader 12 #21 (Nov 30): the values' colours had no key on this card (the colours _circle_matrix gives each kind)
    # story reader 25 #11 (round 26) kept, story reader 26 #16 (round 27): the qualification is the starred note, on the card, from the row
    _dor = _cone('people', row_id='PP-moolenaar-dorshow')
    assert 'marked minority' in _dor['words']
    key18 = ('<div class="cap" style="margin-top:5px">*One of Moolenaar’s two ex-staff began as an intern of the minority staff; the pay records do '
             'not mark which side his later post served (card %d). Orange: Anthropic or the group it funds; lighter orange: a tie only in the person’s own '
             'description; purple: Open Philanthropy and the groups it has funded; dark grey: Nvidia. A pale “–”: checked, none found; “?”: the '
             'record cannot tell.</div>' % ctx.get('where', {}).get(('people', 'moolenaar'), 13))
    body = ('<div class="box" style="padding:9px 12px 7px">%s%s</div>' % (svg, key18) + '<div class="note">%s</div>' % e(notes))
    src = ('Sources: FEC reports to Oct. 14, 2026; House witness lists, transcripts and the Majority Leader’s recap; Fortune; ARI’s letter of Aug. 7, '
           '2025; Google’s ads report and the stations’ files; House pay records; lobbying reports.')
    # story readers 19 #29 and 20 #28 (round 21): purple is Open Philanthropy's colour; the side-by-side card is a records card (slate)
    return C.card(ctx, 'Side by side', hl, body, deck, kcls='ink', nxt=ctx.get('nxt'), src=src)
