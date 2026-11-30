"""Card kit for the three-chairmen card sets: one page per card, 430 CSS px wide, rendered at 3x (1290 px).

Type, palette and furniture follow the congress card sets (figures-alt/cards, Warner v14): Inter for text, Noto Serif for
names, headlines and big numbers, the warm paper ground. Every component returns an HTML string; figures are inline SVG so a
card is one self-contained file (fonts load from FONT_DIR).

Colours (validated with the dataviz skill's validate_palette.js, light mode, on #FFFFFF and #FAF9F5):
  ANTH  #C96442  Anthropic's side (its employees, its PAC, its lobbyists, Public First Action)
  NET   #7A5BA6  groups Open Philanthropy or its related foundation funded, and their firms
  INK   #3B4A5E  the member's own actions (bills, votes, letters, statements): a neutral ink, told apart by shape, never colour alone
Nvidia is drawn in grey (#77736A) where it appears beside Anthropic: a comparison, labelled in words.
"""
import html, math, os, re, base64
from datetime import date

FONT_DIR = os.environ.get('CARD_FONT_DIR', '/usr/share/fonts')
FONTS = {
    ('Inter', 400): 'opentype/inter/Inter-Regular.otf', ('Inter', 500): 'opentype/inter/Inter-Medium.otf',
    ('Inter', 600): 'opentype/inter/Inter-SemiBold.otf', ('Inter', 700): 'opentype/inter/Inter-Bold.otf',
    ('Noto Serif', 400): 'truetype/noto/NotoSerif-Regular.ttf', ('Noto Serif', 700): 'truetype/noto/NotoSerif-Bold.ttf',
}
PAPER, WHITE, INKT, INK2, GREY, RULE, FAINT = '#FAF9F5', '#FFFFFF', '#141413', '#4A4843', '#77736A', '#E1DCD0', '#EEEBE2'
ANTH, ANTH_D, ANTH_T = '#C96442', '#9A3E20', '#F8ECE6'
NET, NET_D, NET_T = '#7A5BA6', '#5B4182', '#EFEAF6'
INK, INK_T = '#3B4A5E', '#EEF1F4'
NV = '#77736A'
TV_BAND = '#E9BBA6'   # TV spots ordered, on the ads card and the gift timelines alike (reader 11 #11: one key across cards 6, 7, 10)
BOXW, CHARTW = 362, 372      # inner widths of .box (13 px padding) and .box.chart (8 px padding) on a 430 px card

e = html.escape


def font_css():
    out = []
    for (fam, w), rel in FONTS.items():
        out.append("@font-face{font-family:'%s';font-weight:%d;font-style:normal;src:url('file://%s/%s');}" % (fam, w, FONT_DIR, rel))
    return ''.join(out)


CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:430px;background:#FAF9F5;color:#141413;font-family:'Inter',system-ui,sans-serif;-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision}
body{padding:17px 20px 15px;display:flex;flex-direction:column;min-height:538px}
body.lead{height:538px}
svg{display:block;overflow:visible}
b{font-weight:700}
.mast{display:flex;justify-content:space-between;align-items:baseline;font-size:8.8px;letter-spacing:1.5px;font-weight:700;color:#77736A;text-transform:uppercase;padding-bottom:9px;border-bottom:1px solid #E1DCD0}
.mast .pg{letter-spacing:0.6px;color:#4A4843}
.who{margin-top:15px}
.name{font-family:'Noto Serif',Georgia,serif;font-weight:700;font-size:28px;letter-spacing:-0.5px;line-height:1.1}
.role{font-size:11.5px;color:#4A4843;margin-top:6px;line-height:1.35;font-weight:500}
.hero{margin-top:20px;padding-left:13px;border-left:3px solid #C96442}
.hero .n{font-family:'Noto Serif',Georgia,serif;font-weight:700;font-size:62px;letter-spacing:-2px;line-height:0.98}
.hero .l{font-size:15.5px;font-weight:600;margin-top:8px;line-height:1.28}
.hero .l em{font-style:normal;color:#9A3E20}
.hero .s{font-size:11px;color:#4A4843;margin-top:6px;line-height:1.4}
.pts{list-style:none;margin-top:16px;border-top:1px solid #E1DCD0;padding-top:2px}
.pts li{position:relative;padding:8px 0 8px 15px;font-size:12.6px;line-height:1.42;color:#141413;border-bottom:1px solid #EEEBE2}
.pts li:last-child{border-bottom:0}
.pts li:before{content:"";position:absolute;left:0;top:14px;width:5.5px;height:5.5px;background:#C96442;border-radius:1px}
.pts li.net:before{background:#7A5BA6}
.pts li.ink:before{background:#3B4A5E}
.ph{margin-top:12px}
.ph .k{font-size:9.2px;letter-spacing:1.2px;text-transform:uppercase;font-weight:700;color:#9A3E20}
.ph .k.net{color:#5B4182} .ph .k.ink{color:#3B4A5E}
.ph h2{font-family:'Noto Serif',Georgia,serif;font-weight:700;font-size:20.5px;line-height:1.18;letter-spacing:-0.3px;margin-top:5px}
.ph .dk{font-size:12.2px;line-height:1.45;color:#4A4843;margin-top:7px}
.ph .dk b{color:#141413}
.box{background:#FFFFFF;border:1px solid #E1DCD0;border-radius:9px;padding:12px 13px 10px;margin-top:11px}
.box.chart{padding:10px 8px 6px}
.box.flush{padding:0;overflow:hidden}
.sec{font-size:9.2px;letter-spacing:1.1px;text-transform:uppercase;font-weight:700;color:#77736A;margin-bottom:7px}
.note{font-size:10.6px;line-height:1.46;color:#4A4843;margin-top:8px}
.note b{color:#141413}
.foot{margin-top:auto;padding-top:9px;border-top:1px solid #E1DCD0;font-size:9.2px;line-height:1.45;color:#77736A}
.foot b{color:#4A4843;font-weight:600}
.next{display:flex;justify-content:space-between;gap:10px;align-items:baseline;margin-top:5px;font-size:9.4px;color:#4A4843;font-weight:600}
.next .nx{color:#9A3E20;text-align:right}
.gap{flex:1 1 auto;min-height:10px}
.feed{list-style:none;position:relative;margin-left:4px}
.feed:before{content:"";position:absolute;left:3.5px;top:8px;bottom:10px;width:1.2px;background:#E1DCD0}
.feed li{position:relative;padding:0 0 8px 17px;display:grid;grid-template-columns:88px 1fr auto;gap:0 7px;align-items:baseline}
.feed li:last-child{padding-bottom:0}
.feed li:before{content:"";position:absolute;left:0;top:3px;width:8px;height:8px;border-radius:50%;background:#FFFFFF;border:1.8px solid #3B4A5E}
.feed li.anth:before{background:#C96442;border-color:#C96442}
.feed li.anthring:before{background:#FFFFFF;border-color:#C96442}
.feed li.net:before{background:#7A5BA6;border-color:#7A5BA6}
.feed li.pfa:before{border-color:#9A3E20;background:#F8ECE6;border-radius:2px}
.feed li.nv:before{border-color:#77736A;background:#EEEBE2}
.feed li.unk:before{background:#FFFFFF;border:1.8px dashed #8A857A}
.feed .d{font-size:10.2px;font-weight:700;color:#4A4843;line-height:1.4}
.feed .x{font-size:11.4px;line-height:1.38}
.feed .v{font-size:11.4px;font-weight:700;white-space:nowrap;text-align:right;color:#9A3E20}
.feed .v.net{color:#5B4182}
.feed .v small{display:block;font-size:8.6px;font-weight:500;color:#77736A}
.tg{display:inline-block;font-size:7.4px;letter-spacing:0.6px;font-weight:700;padding:1.2px 4px;border-radius:3px;margin-right:5px;vertical-align:1.2px;background:#EEF1F4;color:#3B4A5E;text-transform:uppercase}
.tg.anth{background:#F8ECE6;color:#9A3E20} .tg.net{background:#EFEAF6;color:#5B4182} .tg.nv{background:#EEEBE2;color:#4A4843}
.q{font-family:'Noto Serif',Georgia,serif;font-size:15px;line-height:1.42;color:#141413;padding-left:12px;border-left:3px solid #C96442}
.q.ink{border-left-color:#3B4A5E} .q.net{border-left-color:#7A5BA6} .q.nv{border-left-color:#77736A}
.qs{font-size:10.2px;color:#4A4843;margin-top:5px;padding-left:15px;line-height:1.4}
.qs b{color:#141413}
.two{display:grid;grid-template-columns:1fr 1fr;gap:9px}
.tile{background:#FFFFFF;border:1px solid #E1DCD0;border-radius:8px;padding:9px 10px}
.tile .tn{font-family:'Noto Serif',Georgia,serif;font-weight:700;font-size:24px;letter-spacing:-0.6px;line-height:1.05}
.tile .tn.anth{color:#9A3E20} .tile .tn.net{color:#5B4182}
.tile .tl{font-size:10.4px;line-height:1.38;color:#4A4843;margin-top:4px}
.frames{display:grid;grid-template-columns:1fr 1fr;gap:5px}
.frames img{width:100%;display:block;border-radius:4px;border:1px solid #E1DCD0}
.cap{font-size:9.4px;color:#77736A;line-height:1.35;margin-top:4px}
.kv{display:grid;grid-template-columns:auto 1fr;gap:3px 10px;font-size:11.2px;line-height:1.35;align-items:baseline}
.kv dt{color:#77736A;font-size:9.4px;letter-spacing:0.6px;text-transform:uppercase;font-weight:700}
.kv dd{color:#141413}
.hl{background:linear-gradient(transparent 58%,#F8ECE6 58%)}
.feed .d,.feed .v,.tile .tn{font-variant-numeric:tabular-nums}   /* Inter's tabular figures also space out the hyphen: only number columns get them */
"""


def page(body, cls='card', title='card'):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>%s</title><style>%s%s</style></head>'
            '<body class="%s">%s</body></html>') % (e(title), font_css(), CSS, cls, body)


def mast(left, n, total):
    return '<div class="mast"><span>%s</span><span class="pg">%d / %d</span></div>' % (left, n, total)


def head(kicker, headline, deck='', kcls=''):
    out = '<div class="ph"><div class="k %s">%s</div><h2>%s</h2>' % (kcls, kicker, headline)
    if deck:
        out += '<div class="dk">%s</div>' % deck
    return out + '</div>'


def foot(sources, nxt=None, nxt_label='Next'):
    out = '<div class="gap"></div><div class="foot">%s' % sources
    if nxt:
        out += '<div class="next"><span></span><span class="nx">%s → %s</span></div>' % (nxt_label, nxt)
    return out + '</div>'


def usd(v, cents=False):
    v = float(v)
    if cents and abs(v - round(v)) > 0.004:
        return '${:,.2f}'.format(v)
    return '${:,.0f}'.format(v)


MONTHS = ['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.']


def dfmt(iso, year=True):
    y, m, d = (int(x) for x in iso[:10].split('-'))
    s = '%s %d' % (MONTHS[m - 1], d)
    return s + (', %d' % y if year else '')


def d2(iso):
    y, m, d = (int(x) for x in iso[:10].split('-'))
    return date(y, m, d)


# ---------------------------------------------------------------- SVG helpers
def T(x, y, s, size=9, w=400, fill=INK2, anchor='start', halo=False, family='Inter', italic=False):
    st = ' paint-order="stroke" stroke="#FFFFFF" stroke-width="3.2" stroke-linejoin="round"' if halo else ''
    it = ' font-style="italic"' if italic else ''
    return ('<text x="%.1f" y="%.1f" font-family="\'%s\',sans-serif" font-size="%.1f" font-weight="%d" fill="%s" '
            'text-anchor="%s"%s%s>%s</text>') % (x, y, family, size, w, fill, anchor, st, it, e(s))


def shape(kind, x, y, s=4.2, fill=INK, stroke=None, sw=1.2):
    st = ' stroke="%s" stroke-width="%.1f"' % (stroke, sw) if stroke else ''
    if kind == 'tick':
        # a dated event, nothing more (story reader 6 #27: card 2 and the people card borrowed marks that mean other things elsewhere)
        return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="0.9" fill="%s"%s/>' % (x - s * .42, y - s, s * .84, s * 2, fill, st)
    if kind == 'tick_open':
        return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="0.9" fill="#FFFFFF" stroke="%s" stroke-width="1.1" '
                'stroke-dasharray="1.6 1.1"/>') % (x - s * .42, y - s, s * .84, s * 2, fill)
    if kind == 'up':
        return '<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="%s"%s/>' % (x, y - s, x + s, y + s * .8, x - s, y + s * .8, fill, st)
    if kind == 'down':
        return '<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="%s"%s/>' % (x, y + s, x + s, y - s * .8, x - s, y - s * .8, fill, st)
    if kind == 'diamond':
        return '<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="%s"%s/>' % (x, y - s, x + s, y, x, y + s, x - s, y, fill, st)
    if kind == 'square':
        return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"%s/>' % (x - s * .85, y - s * .85, s * 1.7, s * 1.7, fill, st)
    if kind == 'star':
        pts = []
        for i in range(10):
            r = s * 1.15 if i % 2 == 0 else s * 0.5
            a = -math.pi / 2 + i * math.pi / 5
            pts.append('%.1f,%.1f' % (x + r * math.cos(a), y + r * math.sin(a)))
        return '<polygon points="%s" fill="%s"%s/>' % (' '.join(pts), fill, st)
    if kind == 'cross':
        a, b = s * 1.0, s * 0.36
        d = ('M%.1f,%.1f h%.1f v%.1f h%.1f v%.1f h%.1f v%.1f h%.1f v%.1f h%.1f v%.1f Z' %
             (x - b, y - a, 2 * b, a - b, a - b, 2 * b, -(a - b), a - b, -2 * b, -(a - b), -(a - b), -2 * b))
        return '<path d="%s" fill="%s"%s/>' % (d, fill, st)
    if kind == 'letter':
        w, h = s * 1.0, s * 0.72
        return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="0.8" fill="%s"/>'
                '<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f" fill="none" stroke="#FFFFFF" stroke-width="0.9"/>') % (
            x - w, y - h, 2 * w, 2 * h, fill, x - w + 0.6, y - h + 0.6, x, y + 0.2, x + w - 0.6, y - h + 0.6)
    if kind == 'doc':
        return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1" fill="#FFFFFF" stroke="%s" stroke-width="1.1"/>'
                '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.9"/>'
                '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.9"/>') % (
            x - s * .8, y - s, s * 1.6, s * 2, fill, x - s * .45, y - s * .3, x + s * .45, y - s * .3, fill,
            x - s * .45, y + s * .35, x + s * .45, y + s * .35, fill)
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"%s/>' % (x, y, s, fill, st)


def legend_icon(kind, fill=INK):
    return '<svg width="11" height="11" viewBox="-5.5 -5.5 11 11" style="display:inline-block;vertical-align:-1.5px">%s</svg>' % shape(kind, 0, 0, 3.6, fill)


_MFC = {}


def measure(s, size, w=600):
    """Width of s in Inter at size px (PIL, the same font files the pages use); 0.6 em a character if a font is missing.
    Round 14 (story reader 13 #15): the timeline label boxes were sized at 0.6 em a character, narrower than wide text, so the event
    lines showed through the labels."""
    key = w if ('Inter', w) in FONTS else 400
    if key not in _MFC:
        try:
            from PIL import ImageFont
            _MFC[key] = ImageFont.truetype(os.path.join(FONT_DIR, FONTS[('Inter', key)]), 100)
        except Exception:
            _MFC[key] = None
    if _MFC[key] is not None:
        return _MFC[key].getlength(s) * size / 100.0
    return len(s) * size * 0.6


def legend(items, size=9.4):
    """items: [(svg_icon_html, label)]; size: the label size in px (round 14: the gift timelines' legends at 10.6)"""
    return ('<div style="display:flex;flex-wrap:wrap;gap:3px 11px;font-size:%spx;line-height:1.3;color:#4A4843;margin:2px 4px 0">' % size +
            ''.join('<span style="display:inline-flex;align-items:center;gap:4px">%s<span>%s</span></span>' % (ic, lb) for ic, lb in items) +
            '</div>')


class TimeAxis:
    def __init__(self, a, b, x0, x1):
        self.a, self.b, self.x0, self.x1 = d2(a), d2(b), x0, x1
        self.span = (self.b - self.a).days

    def x(self, iso):
        return self.x0 + (self.x1 - self.x0) * (d2(iso) - self.a).days / self.span

    def months(self):
        y, m = self.a.year, self.a.month
        while True:
            d = date(y, m, 1)
            if d > self.b:
                break
            if d >= self.a:
                yield d
            m += 1
            if m == 13:
                y, m = y + 1, 1


def _plate(x, y, text, size=9.4, w=600, fill=INK2, maxx=None):
    """A lane title on a paper box, so guide lines that cross it do not run through the words (the box stops at maxx, the chart's edge)."""
    tw = len(text) * size * 0.6
    bw = tw + 6 if maxx is None else min(tw + 6, maxx - (x - 3))
    return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#FFFFFF"/>' % (x - 3, y - size - 0.5, bw, size + 3.5)
            + T(x, y, text, size, w, fill))


def dot_timeline(lanes, a, b, width=372, label_months=True, window=None, events_top=(), money_lane=None, every=None):
    """The set's dot timeline.

    money_lane: dict(title, gifts=[(iso, usd, kind)], kinds: 'emp' dot, 'jfc' ring, 'pac' square, 'lob' diamond, 'net' purple dot)
                plus running=True for the running-total step line.
    lanes: [(title, [(iso, kind, fill, label_or_None, iso_end_or_None)])] — the member's and the others' dated actions.
    events_top: [(iso, text, colour)] labelled with leader lines above the plot.
    window: (iso_a, iso_b, label) shaded across the whole plot.
    """
    ax = TimeAxis(a, b, 40, width - 10)
    if every is None:
        every = 1 if ax.span <= 430 else 2
    parts, y = [], 0
    # labelled events above
    FS = 9.8                                          # story reader 6 #14 (Nov 30): a step up from 9.4
    maxc = int((width - 6) / (FS * 0.6))

    def _split(t):
        # story reader 8 #16 (Nov 30): a note too long for one line wraps to a second at the same size (it had been set smaller)
        t = re.sub(r'\b(H\.R\.|S\.) (\d)', '\\1\u00a0\\2', t)      # a bill number is not broken across lines (round 9 look)
        if len(t) <= maxc:
            return [t]
        words, l1 = t.split(' '), ''
        for i_, w_ in enumerate(words):
            if len((l1 + ' ' + w_).strip()) > maxc:
                return [l1.strip(), '   ' + ' '.join(words[i_:])]
            l1 += ' ' + w_
        return [t]
    # story reader 6 #14: each note and its dashed line carry the same number, so a reader need not match dates by eye
    lab_lines = [_split('%d  %s' % (i + 1, text)) for i, (iso, text, col) in enumerate(events_top)]
    top_h = 14 * sum(len(ls) for ls in lab_lines) + (6 if events_top else 0)
    y = top_h
    ev_lines = []
    row = 0
    for i, (iso, text, col) in enumerate(events_top):
        ls = lab_lines[i]
        ty = 11 + 14 * row
        row += len(ls)
        x = ax.x(iso)
        fs = min(FS, (width - 6) / (max(len(l) for l in ls) * 0.6))    # only a single word too long for the width is set smaller
        tw = max(measure(l, fs, 600) for l in ls) * 1.03 + 1   # round 14 (reader 13 #15): measured; the estimate left text outside its box
        anchor = 'end' if x > width * 0.5 else 'start'
        if anchor == 'start' and x + 3 + tw > width:
            anchor = 'end'
        if anchor == 'end' and x - 3 - tw < 0:
            anchor = 'start'
        tx = x + (3 if anchor == 'start' else -3)
        if anchor == 'start' and tx + tw > width:          # fits on neither side: pull it inside the chart, the leader stays at x
            tx = max(width - tw, 0)
        elif anchor == 'end' and tx - tw < 0:
            tx = min(tw, width)
        bx = tx if anchor == 'start' else tx - tw
        rx0, rx1 = max(bx - 3, 0), min(bx + tw + 3, width)       # the paper box stays inside the chart
        # story reader 18 #11 (round 19): boxes 13 px high on a 14 px pitch left 1 px gaps where the dashed leaders of the labels above
        # showed against this label's text; the boxes now meet, so a leader passes behind every label below its own
        parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" fill="#FFFFFF"/>' % (rx0, ty - 10.5, rx1 - rx0, 14 * len(ls)))
        for j, l in enumerate(ls):
            parts.append(T(tx, ty + 14 * j, l, fs, 600, col, anchor, halo=True))
        ev_lines.append((x, ty + 14 * (len(ls) - 1) + 3, col, i + 1))
    plot_top = y + 4
    body = []
    # money lane
    if money_lane:
        g = money_lane['gifts']
        mx = max(v for _, v, _ in g) if g else 1
        h = money_lane.get('height', 150)
        body.append(('title', money_lane['title']))
        lane_y0 = plot_top + 14
        if money_lane.get('running'):
            tot = sum(v for _, v, k in g if k in ('emp', 'jfc'))
            run, pts = 0, [(ax.x(a), lane_y0 + 52)]
            for iso, v, k in sorted(g):
                if k not in ('emp', 'jfc'):
                    continue
                xx = ax.x(iso)
                pts.append((xx, lane_y0 + 52 - 48 * run / tot))
                run += v
                pts.append((xx, lane_y0 + 52 - 48 * run / tot))
            pts.append((ax.x(money_lane.get('run_end', b)), pts[-1][1]))
            d = 'M' + ' L'.join('%.1f,%.1f' % p for p in pts)
            parts.append('<path d="%s L%.1f,%.1f L%.1f,%.1f Z" fill="%s" fill-opacity="0.10"/>' % (d, pts[-1][0], lane_y0 + 52, pts[0][0], lane_y0 + 52, ANTH))
            parts.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.8"/>' % (d, ANTH))
            parts.append(_plate(ax.x0, lane_y0 - 3, money_lane.get('run_label', 'Running total'), maxx=ax.x1))
            parts.append(T(pts[-1][0], pts[-1][1] - 5, usd(tot), 10.5, 700, ANTH_D, 'end', halo=True, family='Noto Serif'))
            dots_y = lane_y0 + 68
        else:
            dots_y = lane_y0 + 10
        # dots: stack same-day gifts vertically
        parts.append(_plate(ax.x0, dots_y - 2, money_lane.get('dot_label', 'Each gift, sized by amount'), maxx=ax.x1))
        cy0 = dots_y + 16
        placed = []                 # beeswarm: each dot drops to the first height where it touches no earlier dot
        dated = []                  # (x, y, r, iso) of every placed dot, to label a dot that dropped under gifts of other days
        for iso, v, k in sorted(g, key=lambda t: (-t[1], t[0])):
            r = max(2.6 + 7.5 * math.sqrt(v / mx), 4.2 if k in ('pac', 'lob', 'netpac') else 0)
            xx = ax.x(iso)
            cy = cy0 + r
            while any((xx - px) ** 2 + (cy - py) ** 2 < (r + pr + 1.6) ** 2 for px, py, pr in placed):
                cy += 1.0
            placed.append((xx, cy, r))
            # story reader 19 #12 (round 20): a gift of Apr. 29 dropped under the three of May 16-20 and read as a fourth gift of that
            # window. An employee's gift outside the drawn window that dropped under dots inside it carries its own date beside it.
            above = [(px, py, pr, pi) for px, py, pr, pi in dated if abs(px - xx) < r + pr + 1.6 and py < cy]
            if k in ('emp', 'jfc') and window and above and not (window[0] <= iso[:10] <= window[1]) and any(window[0] <= pi[:10] <= window[1] for _px, _py, _pr, pi in above):
                lab = dfmt(iso, False)
                left = xx - r - 2.5 > ax.x0 + 6 * len(lab)
                parts.append(T(xx - r - 2.5 if left else xx + r + 2.5, cy + 3, lab, 8.2, 600, INK2, 'end' if left else 'start', halo=True))
                money_lane.setdefault('dated', []).append(iso[:10])   # round 21: the card's legend says what a dated dot is
            dated.append((xx, cy, r, iso))
            if k in ('emp', 'jfc', 'net'):
                col = NET if k == 'net' else ANTH
                parts.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="#FFFFFF" stroke-width="1"/>' % (xx, cy, r, col))
                if k == 'jfc':
                    parts.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="1"/>' % (xx, cy, max(r - 2.6, 1.2), '#FFFFFF'))
            elif k == 'pac':
                # story reader 23 #7 (round 24): AnthroPAC was dark ink, the colour the post uses for Nvidia: Anthropic's orange, as on card 19
                parts.append(shape('square', xx, cy, r * 0.9, ANTH_D))
            elif k == 'lob':
                parts.append(shape('diamond', xx, cy, r * 1.1, ANTH_D))
            elif k == 'netpac':
                parts.append(shape('square', xx, cy, r * 0.9, NET))
        stack = {0: max([py + pr for px, py, pr in placed] + [cy0]) - cy0}
        hmax = max(stack.values()) if stack else 20
        y = cy0 + max(hmax, 24) + 8
    else:
        y = plot_top
    # lanes
    for title, items in lanes:
        parts.append(_plate(ax.x0, y + 10, title, maxx=ax.x1))
        ly = y + 24
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.8"/>' % (ax.x0, ly, ax.x1, ly, FAINT))
        rows = {0: 0}
        placed = []                 # (x0, x1, off): a mark drops a row when it would touch one already drawn (reader 2: two July marks touched)
        for it in items:
            iso, kind, fill = it[0], it[1], it[2]
            end = it[4] if len(it) > 4 else None
            xx = ax.x(iso)
            x0, x1 = (xx, max(ax.x(end), xx + 3)) if end else (xx - 5, xx + 5)
            off = 0
            while any(o == off and x0 < b1 and a1 < x1 for a1, b1, o in placed):
                off += 11
            placed.append((x0, x1, off))
            rows[off] = off + 11
            if end:
                x2 = ax.x(end)
                parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="7" rx="2" fill="%s" fill-opacity="0.85"/>' % (xx, ly - 3.5 + off, max(x2 - xx, 3), fill))
            else:
                parts.append(shape(kind, xx, ly + off, 4.0, fill))
        y = ly + max(rows.values() or [0]) + 8
    plot_bottom = y
    # window shading behind everything
    if window:
        wa, wb, wl = window
        xa, xb = ax.x(wa), ax.x(wb)
        # story reader 23 #5 (round 24): a window of a few days drew 2-3 px at 7% and could not be seen: at least 7 px, darker when narrow
        _w = max(xb - xa, 7); _x = (xa + xb) / 2 - _w / 2 if xb - xa < 7 else xa
        parts.insert(0, '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity="%s"/>' % (_x, plot_top, _w, plot_bottom - plot_top, ANTH, '0.16' if xb - xa < 12 else '0.07'))
        if wl:
            parts.append(T(min(max((xa + xb) / 2, 60), width - 60), plot_top + 8, wl, 8.8, 700, ANTH_D, 'middle', halo=True))
    # guide lines for top events
    # round 13 (story reader 12 #9): a badge that moved sideways (16 or 32 px) sat on another month, and a phone reader misdated it.
    # Lines whose feet would touch now share one badge, centred on them and listing their numbers ("1·2·3"), so every badge stays on
    # its dates; a shared badge pushed by its neighbour moves only as far as it must.
    groups = []
    for x, ty, col, num in sorted(ev_lines, key=lambda r: (r[0], r[3])):
        if groups and x - groups[-1][-1][0] < 14:
            groups[-1].append((x, ty, col, num))
        else:
            groups.append([(x, ty, col, num)])
    by, last_r = plot_bottom - 1, -1e9
    for grp in groups:
        for x, ty, col, num in grp:
            parts.insert(0, '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.9" stroke-dasharray="2 2.6" stroke-opacity="0.75"/>' % (x, ty, x, plot_bottom, col))
        lab = '\u00b7'.join(str(n) for *_, n in sorted(grp, key=lambda r: r[3]))
        w_ = 10.8 if len(grp) == 1 else 4.6 * sum(c.isdigit() for c in lab) + 2.6 * lab.count('\u00b7') + 7
        cx = sum(x for x, *_ in grp) / len(grp)
        cx = max(cx, last_r + w_ / 2 + 2)
        col = grp[0][2] if len({c for _, _, c, _ in grp}) == 1 else INK
        if len(grp) == 1:
            parts.append('<circle cx="%.1f" cy="%.1f" r="5.4" fill="%s"/>' % (cx, by, col))
        else:
            parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="10.8" rx="5.4" fill="%s"/>' % (cx - w_ / 2, by - 5.4, w_, col))
        parts.append(T(cx, by + 3.2, lab, 7.6, 700, '#FFFFFF', 'middle'))
        last_r = cx + w_ / 2
    # grid + axis
    grid = []
    for d in ax.months():
        xx = ax.x(d.isoformat())
        grid.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"/>' % (xx, plot_top, xx, plot_bottom, RULE if d.month == 1 else FAINT, 0.9 if d.month == 1 else 0.6))
    axis_y = plot_bottom + 4
    grid.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (ax.x0, axis_y, ax.x1, axis_y, RULE))
    for i, d in enumerate(ax.months()):
        xx = ax.x(d.isoformat()) + (ax.x1 - ax.x0) * 15 / ax.span
        if i % every == 0 and xx < ax.x1:
            grid.append(T(xx, axis_y + 11, MONTHS[d.month - 1][:3], 8.8, 400, GREY, 'middle'))
        if d.month == 1 or i == 0:
            grid.append(T(xx, axis_y + 21.5, str(d.year), 8.8, 700, INK2, 'middle'))
    total_h = axis_y + 26
    return '<svg width="%d" height="%d" viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">%s%s</svg>' % (
        width, total_h, width, total_h, ''.join(grid), ''.join(parts))


def hbars(rows, width=362, label_w=150, val_w=62, bar_h=9, gap=9, colour=ANTH):
    """rows: [(label, value, value_text, colour or None, sublabel)]"""
    mx = max(r[1] for r in rows) or 1
    y, parts = 4, []
    bw = width - label_w - val_w - 8
    for lab, v, vt, col, sub in rows:
        col = col or colour
        parts.append(T(0, y + 9, lab, 10.6, 600, INKT))
        if sub:
            parts.append(T(0, y + 21, sub, 9, 400, GREY))
        w = max(bw * v / mx, 2)
        parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" rx="2" fill="%s"/>' % (label_w, y + 2, w, bar_h, col))
        parts.append(T(label_w + w + 5, y + 10, vt, 10.4, 700, INKT))
        y += (bar_h + gap + (11 if sub else 4))
    return '<svg width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>' % (width, y, width, y, ''.join(parts))


def img_data(path):
    b = open(path, 'rb').read()
    ext = os.path.splitext(path)[1].lower().strip('.')
    mime = {'png': 'image/png', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'webp': 'image/webp'}[ext]
    return 'data:%s;base64,%s' % (mime, base64.b64encode(b).decode())


def rank_strip(values, highlight, width=372, height=120, label_fmt=None, colour=ANTH, chamber='House', left_label=None, label_top=11, label_step=13):
    """values: list of (key, amount) for EVERY member of the chamber (zeros included), any order.
    highlight: {key: label}. Bars sorted high to low; zero members drawn as a flat grey baseline run."""
    vs = sorted(values, key=lambda kv: -kv[1])
    n = len(vs)
    mx = vs[0][1] or 1
    x0, x1, base = 4, width - 4, height - 18
    bw = (x1 - x0) / n
    parts = []
    nz = sum(1 for _, v in vs if v > 0)
    for i, (k, v) in enumerate(vs):
        x = x0 + i * bw
        if v > 0:
            h = max((base - 16) * math.sqrt(v / mx), 1.2)
            col = colour if k in highlight else '#D9D3C6'
            parts.append('<rect x="%.2f" y="%.1f" width="%.2f" height="%.1f" fill="%s"/>' % (x, base - h, max(bw - 0.25, 0.5), h, col))
    parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (x0, base, x1, base, RULE))
    zx = x0 + nz * bw
    parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.4"/>' % (zx, base, x1, base, '#CFC8B8'))
    # reader 10 #15 (Nov 30): "received something" was vague; the section title above says gifts from whom
    parts.append(T((zx + x1) / 2, base + 12, '%d got none' % (n - nz), 8.6, 600, GREY, 'middle'))
    if left_label:
        # reader 15 #12 (round 16): what the ranks on the lead rank, on the strip itself (left-aligned: it is longer than its bar run)
        parts.append(T(x0, base + 12, left_label % nz, 8.6, 600, GREY, 'start'))
    else:
        parts.append(T((x0 + zx) / 2, base + 12, '%d House members got gifts' % nz, 8.6, 600, GREY, 'middle'))   # round 14: the caption's 'House members' moved here
    j = 0
    for i, (k, v) in enumerate(vs):
        if k in highlight:
            x = x0 + i * bw + bw / 2
            h = max((base - 16) * math.sqrt(v / mx), 1.2)
            ly = label_top + label_step * j
            j += 1
            # story reader 18 #17 (round 19): the leader in the bar's own colour; in the darker ink a short bar's marker (Moolenaar's) read
            # as a different colour from the tall ones
            parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.9"/>' % (x, base - h - 2, x, ly + 2, colour))
            parts.append(T(x + 4, ly, highlight[k], 9.2, 700, ANTH_D, 'start', halo=True))
    return '<svg width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>' % (width, height, width, height, ''.join(parts))


def quarter_grid(rows, quarters, width=362, cell=26):
    """rows: [(label, sublabel, {quarter: [kinds...]}, colour)]; kinds 'in' (in-house, filled) or 'firm' (outlined).
    One square per report, stacked inside its quarter's column."""
    lw = 118
    cw = (width - lw) / len(quarters)
    parts, y = [], 16
    for i, q in enumerate(quarters):
        parts.append(T(lw + cw * i + cw / 2, 10, q, 8.6, 700, INK2, 'middle'))
    for lab, sub, by_q, col in rows:
        hmax = max([len(v) for v in by_q.values()] + [1])
        rh = max(30, 10 * hmax + 12)
        parts.append(T(0, y + 13, lab, 10.6, 700, INKT))
        if sub:
            parts.append(T(0, y + 25, sub, 9, 400, GREY))
        for i, q in enumerate(quarters):
            ks = by_q.get(q, [])
            cx = lw + cw * i + cw / 2
            for j, k in enumerate(ks):
                yy = y + 4 + j * 10
                if k == 'in':
                    parts.append('<rect x="%.1f" y="%.1f" width="16" height="8" rx="1.5" fill="%s"/>' % (cx - 8, yy, col))
                else:
                    parts.append('<rect x="%.1f" y="%.1f" width="16" height="8" rx="1.5" fill="#FFFFFF" stroke="%s" stroke-width="1.2"/>' % (cx - 8, yy, col))
            if not ks:
                parts.append(T(cx, y + 12, '–', 9, 400, '#B8B2A6', 'middle'))
        parts.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="0.8"/>' % (y + rh, width, y + rh, FAINT))
        y += rh + 6
    return '<svg width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>' % (width, y, width, y, ''.join(parts))


def vote_bar(yes, no, label, width=362, colour=INK):
    tot = yes + no
    w = width - 4
    parts = ['<rect x="2" y="14" width="%.1f" height="14" rx="3" fill="%s"/>' % (w * yes / tot, colour),
             '<rect x="%.1f" y="14" width="%.1f" height="14" rx="3" fill="#D9D3C6"/>' % (2 + w * yes / tot + 1.5, max(w * no / tot - 1.5, 2))]
    parts.append(T(2, 10, label, 9.4, 700, INK2))
    parts.append(T(6, 25, '%d yes' % yes, 9.4, 700, '#FFFFFF'))
    parts.append(T(width - 4, 10, '%d no' % no, 9.4, 700, GREY, 'end'))
    return '<svg width="%d" height="32" viewBox="0 0 %d 32">%s</svg>' % (width, width, ''.join(parts))


def matrix_grid(rows, units, focus, width=388):
    """rows: [(group, label, {unit: (mark, text)})], mark in 'a' (Anthropic side), 'w' (network), '' (none).
    units: [(key, short name)]; focus: the unit whose column is emphasised."""
    lw = 160
    cw = (width - lw) / len(units)
    parts, y = [], 0
    for i, (k, nm) in enumerate(units):
        cx = lw + cw * i + cw / 2
        if k == focus:
            parts.append('<rect x="%.1f" y="0" width="%.1f" height="{H}" rx="6" fill="%s" fill-opacity="0.07"/>' % (lw + cw * i + 2, cw - 4, ANTH))
        parts.append(T(cx, 13, nm, 10, 700 if k == focus else 600, INKT if k == focus else INK2, 'middle'))
    y = 22
    last = None
    for grp, lab, cells in rows:
        if grp != last:
            y += 6
            col = {'anthropic': ANTH_D, 'pfa': ANTH_D, 'network': NET_D}.get(grp.split(':')[0], GREY)
            parts.append(T(0, y + 8, grp.split(':', 1)[-1].upper(), 7.8, 700, col))
            y += 12
            last = grp
        parts.append(T(0, y + 10, lab, 9.8, 500, INKT))
        for i, (k, nm) in enumerate(units):
            cx = lw + cw * i + cw / 2
            mark, txt = cells.get(k, ('', ''))
            if mark:
                parts.append('<circle cx="%.1f" cy="%.1f" r="4.6" fill="%s"/>' % (cx - (0 if not txt else 0), y + 6.5, ANTH if mark == 'a' else NET))
                if txt:
                    parts.append(T(cx, y + 20, txt, 8.2, 600, INK2, 'middle'))
            else:
                parts.append(T(cx, y + 10, '–', 10, 400, '#B8B2A6', 'middle'))
        y += 26 if any(c[1] for c in cells.values()) else 18
    svg = ''.join(parts).replace('{H}', '%.1f' % (y + 2))
    return '<svg width="%d" height="%.0f" viewBox="0 0 %d %.0f">%s</svg>' % (width, y + 4, width, y + 4, svg)
