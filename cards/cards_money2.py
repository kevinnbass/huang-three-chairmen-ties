"""Six narrative cards for the nv13 v4 card posts (helper "money2"): where the gifts went, money from every side, the people
who gave to more than one chairman, the three side by side, what the records do not show, the sources.

Every number is computed here from the rows tables (cards/data.py); a row that changes shape makes an assert fail rather than
a card print a stale number. Local helpers (text width, wrapping, the Sankey, the waffles, the network) live in this file:
kit.py is not changed.
"""
import os, re, csv, math, collections
import data as D
import cards_core as C
import money_cards as M
from kit import *

UNITS = D.UNITS
SHORT = {k: D.WHO[k]['short'] for k in UNITS}
GREY_L = '#CFC8B8'       # inactive lines and empty cells
GREY_T = '#F1EEE7'

MONEY_SRC = 'Sources: the committees’ own FEC reports through Oct. 14, 2026 (each gift line; each campaign’s total receipts).'   # reader 8 #21


# ------------------------------------------------------------------ small helpers
def tw(s, size, bold=False):
    """Approximate rendered width of Inter text (px)."""
    w = 0.0
    for ch in s:
        if ch.isupper():
            w += 0.66
        elif ch.isdigit():
            w += 0.60
        elif ch == ' ':
            w += 0.27
        elif ch in '.,:;’\'!|()[]':
            w += 0.28
        elif ch in '$%–—-/':
            w += 0.58
        else:
            w += 0.53
    return w * size * (1.06 if bold else 1.0)


def wrap(s, size, maxw, bold=False):
    out, cur = [], ''
    for word in s.split():
        t = (cur + ' ' + word).strip()
        if cur and tw(t, size, bold) > maxw:
            out.append(cur)
            cur = word
        else:
            cur = t
    if cur:
        out.append(cur)
    return out


def cname(c):
    """'MAST FOR CONGRESS' -> 'Mast for Congress'."""
    out = []
    for w in c.split():
        if w in ('PAC', 'NRCC', 'AKA'):
            out.append(w)
        elif w in ('FOR', 'OF', 'AND', 'THE'):
            out.append(w.lower())
        else:
            out.append(w.capitalize())
    return ' '.join(out)


def money(s):
    return float(s.replace('$', '').replace(',', ''))


def pct2(v):
    return '%.2f%%' % float(v)


def svg(w, h, inner, defs=''):
    return '<svg width="%d" height="%d" viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">%s%s</svg>' % (
        w, math.ceil(h), w, math.ceil(h), ('<defs>%s</defs>' % defs) if defs else '', inner)


def plural(n, word):
    n = int(float(n or 0))
    return '%d %s%s' % (n, word, '' if n == 1 else 's')


def month_span(dates):
    """['2026-04-15', '2026-04-30'] -> 'April 2026'; across months 'April–May 2026'; across years 'Oct. 2025–May 2026'."""
    ds = sorted(dates)
    a, b = ds[0], ds[-1]
    ma, mb = MONTHS[int(a[5:7]) - 1], MONTHS[int(b[5:7]) - 1]
    if a[:7] == b[:7]:
        return '%s %s' % (ma, a[:4])
    if a[:4] == b[:4]:
        return '%s–%s %s' % (ma, mb, a[:4])
    return '%s %s–%s %s' % (ma, a[:4], mb, b[:4])


def keys_committees():
    """The money build's committee keys (which committees are his own and of what kind); empty if not shipped."""
    p = os.path.join(D.ROWS_ROOT, 'money', 'raw', 'keys', 'committees.tsv')
    if not os.path.exists(p):
        return {}
    with open(p, newline='') as f:
        return {r['committee']: r for r in csv.DictReader(f, delimiter='\t')}


STYLE = """<style>
.m2g{display:grid;grid-template-columns:112px repeat(3,1fr);font-size:10px;line-height:1.22;margin:0 -2px}
.m2g>div{padding:3.6px 3px 3.6px 4px;border-bottom:1px solid #EEEBE2}
.m2g .h{font-size:10.2px;font-weight:600;color:#4A4843;text-align:center;border-bottom:1.5px solid #E1DCD0;padding-top:2px}
.m2g .h.f{color:#141413;font-weight:700}
.m2g .h small{display:block;font-size:8.4px;font-weight:500;color:#77736A;letter-spacing:0.2px}
.m2g .g{grid-column:1/-1;font-size:8.2px;letter-spacing:0.8px;font-weight:700;text-transform:uppercase;padding:7px 2px 2px;border-bottom:0;display:flex;align-items:center;gap:5px}
.m2g .l{color:#141413;font-weight:500;font-size:9.6px;padding-left:2px}
.m2g .c{text-align:center;font-weight:700;color:#141413;font-size:10.2px}
.m2g .c small{display:block;font-weight:500;font-size:8.4px;color:#4A4843;margin-top:1px}
.m2g .c.no{color:#A8A296;font-weight:500}
.m2g .f{background:#F8ECE6}
.m2g .h.f{background:#F8ECE6;border-radius:6px 6px 0 0}
.m2s{list-style:none}
.m2s li{display:grid;grid-template-columns:36px 1fr auto;gap:0 8px;align-items:baseline;padding:4.6px 0;border-bottom:1px solid #EEEBE2}
.m2s li:last-child{border-bottom:0}
.m2s .t{font-size:7.6px;font-weight:700;letter-spacing:0.5px;text-align:center;border-radius:3px;padding:2px 0;background:#EEF1F4;color:#3B4A5E}
.m2s .w{font-size:10.4px;line-height:1.3;color:#141413}
.m2s .w b{font-weight:600}
.m2s .w span{display:block;font-size:9px;color:#77736A;margin-top:1px}
.m2s .n{font-size:8.8px;color:#77736A;white-space:nowrap;text-align:right}
.m2repo{background:#141413;color:#FAF9F5;border-radius:9px;padding:11px 13px 11px;margin-top:10px}
.m2repo .k{font-size:8.6px;letter-spacing:1.1px;text-transform:uppercase;font-weight:700;color:#D9C2B6}
.m2repo .u{font-size:12.4px;font-weight:600;margin-top:4px}
.m2repo code{display:block;font-family:'Noto Sans Mono','DejaVu Sans Mono',monospace;font-size:11.4px;background:#2B2A27;border-radius:5px;padding:6px 8px;margin-top:7px;color:#F8ECE6}
.m2repo .s{font-size:9.6px;color:#C9C3B6;margin-top:6px;line-height:1.4}
.m2ns{list-style:none}
.m2ns li{position:relative;padding:5px 0 5px 17px;font-size:10.6px;line-height:1.34;border-bottom:1px solid #EEEBE2}
.m2ns li:last-child{border-bottom:0}
.m2ns li:before{content:"?";position:absolute;left:0;top:5.5px;width:11px;height:11px;border-radius:50%;border:1.2px solid #77736A;color:#77736A;font-size:8px;font-weight:700;line-height:10px;text-align:center}
.m2ns li span{display:block;font-size:8.8px;color:#77736A;margin-top:1px}
@font-face{font-family:'Noto Sans Mono';font-weight:400;src:url('file://{FONT_DIR}/truetype/noto/NotoSansMono-Regular.ttf');}
</style>""".replace('{FONT_DIR}', FONT_DIR)


# ================================================================== 1. where it went
def _where(u):
    """Flows of the employees' gifts: committee given to -> where the dollars show on his committees' reports."""
    gifts = D.rows('money', 'employee_gifts', unit=u, kind='employee_gift', side='anthropic', status='found')
    tot = D.total(u)
    total = sum(D.num(r['usd']) for r in gifts)
    assert abs(total - D.num(tot['usd'])) < 0.01, 'employee gifts do not sum to the total row'
    by = collections.OrderedDict()
    for r in sorted(gifts, key=lambda r: (r['committee_kind'] != 'campaign committee', r['date'])):
        b = by.setdefault(r['committee'], dict(kind=r['committee_kind'], usd=0.0, people=set(), gifts=0, dates=[], ids=[]))
        b['usd'] += D.num(r['usd'])
        b['people'].add(r['person_id'])
        b['gifts'] += 1
        b['dates'].append(r['date'])
        b['ids'].append(r['row_id'])
    campaign = [c for c, b in by.items() if b['kind'] == 'campaign committee']
    camp_name = campaign[0] if campaign else None
    right = collections.OrderedDict()      # key -> dict(v, kind, label)
    flows = []                             # (left committee, right key, usd)
    if camp_name:
        right['campaign'] = dict(v=0.0, kind='own')
        flows.append((camp_name, 'campaign', by[camp_name]['usd']))
        right['campaign']['v'] += by[camp_name]['usd']
    reach_ids, held_date, public = [], None, None
    for w in D.rows('money', 'where_it_went', unit=u, kind='jfc_reach'):
        if w['status'] == 'none':
            continue
        jfc = re.search(r'given to ([A-Z][A-Z ,.\'-]+?) by ', w['words']).group(1)
        assert jfc in by, 'joint committee in where_it_went not among the gifts: %s' % jfc
        reach_ids.append(w['row_id'])
        if w['status'] == 'found':
            got = 0.0
            for amt, cm in re.findall(r'\$([\d,]+(?:\.\d\d)?) to ([A-Z][A-Z ]+?) \(file', w['words'].split(' on his own committees')[0]):
                key = 'campaign' if cm == camp_name else cm
                right.setdefault(key, dict(v=0.0, kind='own'))
                right[key]['v'] += money(amt)
                flows.append((jfc, key, money(amt)))
                got += money(amt)
            assert abs(got - D.num(w['reached_own_committees_usd'])) < 0.01
            m = re.search(r"\$([\d,]+) is on none of his committees' reports", w['words'])
            if m:
                right.setdefault('none', dict(v=0.0, kind='none'))
                right['none']['v'] += money(m.group(1))
                flows.append((jfc, 'none', money(m.group(1))))
                got += money(m.group(1))
            assert abs(got - D.num(w['usd'])) < 0.01, 'where_it_went %s does not add up' % w['row_id']
        elif w['status'].startswith('not_public_until:'):
            assert D.num(w['reached_own_committees_usd']) == 0
            right.setdefault('held', dict(v=0.0, kind='held'))
            right['held']['v'] += D.num(w['usd'])
            flows.append((jfc, 'held', D.num(w['usd'])))
            held_date = re.search(r'reports through (\d{4}-\d\d-\d\d)', w['words']).group(1)
            public = w['status'].split(':', 1)[1]
    # merge parallel flows
    agg = collections.OrderedDict()
    for a, b, v in flows:
        agg[(a, b)] = agg.get((a, b), 0.0) + v
    in_receipts = right['campaign']['v'] if 'campaign' in right else 0.0
    assert abs(in_receipts - D.num(tot['in_campaign_receipts_usd'])) < 0.01, 'campaign part differs from employee_totals'
    reached = sum(v for (a, b), v in agg.items() if a != camp_name and b not in ('none', 'held'))
    assert abs(reached - D.num(tot['jfc_reached_own_committees_usd'])) < 0.01
    zero_jfc = [w for w in D.rows('money', 'where_it_went', unit=u, kind='jfc_reach', status='none')]
    shared_none = [w for w in D.rows('money', 'where_it_went', unit=u, kind='shared_jfc', status='none')]
    return dict(by=by, right=right, flows=agg, camp=camp_name, total=total, tot=tot, held_date=held_date, public=public,
                zero_jfc=zero_jfc, shared_none=shared_none, reach_ids=reach_ids)


def _ribbon(x1, a1, b1, x2, a2, b2, fill, op, extra=''):
    xm = (x1 + x2) / 2
    return ('<path d="M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f L%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f Z" fill="%s" fill-opacity="%.2f"%s/>' %
            (x1, a1, xm, a1, xm, a2, x2, a2, x2, b2, xm, b2, xm, b1, x1, b1, fill, op, extra))


def _place(blocks, top):
    """blocks: [(centre_y, height)] in order -> label tops with no overlap."""
    out, y = [], top
    for c, h in blocks:
        t = max(c - h / 2, y)
        out.append(t)
        y = t + h + 6
    return out


def _label_block(x, y, lines, anchor='start'):
    """lines: [(text, size, weight, fill, family)] stacked from y (top)."""
    parts, yy = [], y
    for text, size, wgt, fill, fam in lines:
        yy += size * 1.12
        parts.append(T(x, yy, text, size, wgt, fill, anchor, family=fam))
        yy += 1.6
    return ''.join(parts), yy - y


def where_svg(u, W, width=372):
    LW, BW = 126, 9                       # left label column, bar width
    RX = 234                              # right bars' x
    by, right, flows = W['by'], W['right'], W['flows']
    top = 30
    k = 136.0 / max(D.num(D.total(x)['usd']) for x in UNITS)     # one scale for the three posts
    keys_c = keys_committees()
    parts = []
    parts.append(T(0, 9, 'WHERE THE GIVERS SENT IT', 8.2, 700, GREY))
    parts.append(T(width, 9, 'WHERE IT SHOWS ON HIS', 8.2, 700, GREY, 'end'))
    parts.append(T(width, 19, 'COMMITTEES’ OWN REPORTS', 8.2, 700, GREY, 'end'))
    # left nodes
    lnodes, y = [], top
    for c, b in by.items():
        h = max(b['usd'] * k, 3)
        lnodes.append(dict(key=c, y=y, h=h, v=b['usd'], b=b))
        y += h + 34
    for z in W['zero_jfc']:
        nm = re.match(r'([A-Z][A-Z ]+?) reports no gift', z['words']).group(1)
        lnodes.append(dict(key=nm, y=y, h=0, v=0, b=None, zero=z))
        y += 30
    # right nodes
    order = ['campaign'] + [k_ for k_ in right if k_ not in ('campaign', 'none', 'held')] + [k_ for k_ in ('none', 'held') if k_ in right]
    rnodes, y = [], top
    for key in order:
        r = right[key]
        h = max(r['v'] * k, 3)
        rnodes.append(dict(key=key, y=y, h=h, v=r['v'], kind=r['kind']))
        y += h + 34
    # ribbons
    lpos = {n['key']: n['y'] for n in lnodes}
    rpos = {n['key']: n['y'] for n in rnodes}
    rorder = {n['key']: i for i, n in enumerate(rnodes)}
    lorder = {n['key']: i for i, n in enumerate(lnodes)}
    defs = ('<pattern id="m2hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<rect width="5" height="5" fill="%s"/><line x1="0" y1="0" x2="0" y2="5" stroke="%s" stroke-width="2"/></pattern>') % (ANTH_T, ANTH)
    for (a, b), v in sorted(flows.items(), key=lambda kv: (lorder[kv[0][0]], rorder[kv[0][1]])):
        h = v * k
        a1, a2 = lpos[a], rpos[b]
        lpos[a] += h
        rpos[b] += h
        kind = right[b]['kind']
        fill, op = (GREY, 0.22) if kind == 'none' else (ANTH, 0.16 if kind == 'held' else 0.30)
        extra = ' stroke="%s" stroke-width="0.8" stroke-dasharray="2.5 2"' % ANTH if kind == 'held' else ''
        parts.append(_ribbon(LW + 4 + BW, a1, a1 + h, RX, a2, a2 + h, fill, op, extra))
    # left bars and labels
    blocks = []
    for n in lnodes:
        if n.get('zero') is not None:
            parts.append('<rect x="%.1f" y="%.1f" width="%d" height="8" rx="1.5" fill="#FFFFFF" stroke="%s" stroke-width="1" stroke-dasharray="2 1.6"/>' % (LW + 4, n['y'], BW, GREY))
            nm = cname(n['key'])
            lines = [('none', 10.4, 700, GREY, 'Inter')] + [(l, 9, 600, INK2, 'Inter') for l in wrap(nm, 9, LW - 4, True)] + \
                    [('joint fundraising committee', 8.4, 400, GREY, 'Inter')]
            n['lines'] = lines
            blocks.append((n['y'] + 4, sum(s * 1.12 + 1.6 for _, s, *_ in lines)))
            continue
        parts.append('<rect x="%.1f" y="%.1f" width="%d" height="%.1f" rx="1.5" fill="%s"/>' % (LW + 4, n['y'], BW, n['h'], ANTH))
        b = n['b']
        kind = 'his campaign committee' if b['kind'] == 'campaign committee' else ('joint fundraising committee' if 'joint' in b['kind'] else b['kind'])
        ppl = len(b['people'])
        sub = '%d %s, %d gift%s' % (ppl, 'person' if ppl == 1 else 'people', b['gifts'], '' if b['gifts'] == 1 else 's')
        when = dfmt(b['dates'][0]) if min(b['dates']) == max(b['dates']) else month_span(b['dates'])
        lines = [(usd(n['v']), 11, 700, INKT, 'Noto Serif')] + [(l, 9, 600, INKT, 'Inter') for l in wrap(cname(n['key']), 9, LW - 4, True)] + \
                [(l, 8.4, 400, INK2, 'Inter') for l in wrap(kind, 8.4, LW - 4)] + [(sub, 8.4, 400, GREY, 'Inter'), (when, 8.4, 400, GREY, 'Inter')]
        n['lines'] = lines
        blocks.append((n['y'] + n['h'] / 2, sum(s * 1.12 + 1.6 for _, s, *_ in lines)))
    tops = _place(blocks, top - 4)
    bottom = 0
    for n, t, (c, h) in zip(lnodes, tops, blocks):
        txt, hh = _label_block(LW - 2, t, n['lines'], 'end')
        parts.append(txt)
        bottom = max(bottom, t + hh, n['y'] + n['h'])
    # right bars and labels
    blocks = []
    RW = width - RX - BW - 6
    for n in rnodes:
        if n['kind'] == 'held':
            parts.append('<rect x="%.1f" y="%.1f" width="%d" height="%.1f" rx="1.5" fill="url(#m2hatch)" stroke="%s" stroke-width="1"/>' % (RX, n['y'], BW, n['h'], ANTH_D))
        else:
            parts.append('<rect x="%.1f" y="%.1f" width="%d" height="%.1f" rx="1.5" fill="%s"/>' % (RX, n['y'], BW, n['h'], ANTH_D if n['kind'] == 'own' else GREY))
        if n['key'] == 'campaign':
            nm, sub = 'In his campaign’s own receipts', '%s' % cname(W['camp'])
        elif n['kind'] == 'none':
            nm, sub = 'On none of his committees’ reports', 'the joint committee also paid the NRCC, whose reports are not read here' \
                if 'NRCC' in ' '.join(w['words'] for w in D.rows('money', 'where_it_went', unit=u, kind='jfc_reach')) else ''
        elif n['kind'] == 'held':
            nm, sub = 'Still held by the joint committee on %s' % dfmt(W['held_date']), 'where it goes: public %s' % dfmt(W['public'])
        else:
            kc = keys_c.get(n['key'], {}).get('kind', '')
            nm, sub = cname(n['key']), ('his %s' % kc) if kc else 'a committee of his own'
        lines = [(usd(n['v']), 11, 700, INKT if n['kind'] != 'none' else INK2, 'Noto Serif')] + \
                [(l, 9, 600, INKT, 'Inter') for l in wrap(nm, 9, RW, True)] + [(l, 8.4, 400, GREY, 'Inter') for l in wrap(sub, 8.4, RW)]
        n['lines'] = lines
        blocks.append((n['y'] + n['h'] / 2, sum(s * 1.12 + 1.6 for _, s, *_ in lines)))
    tops = _place(blocks, top - 4)
    for n, t, (c, h) in zip(rnodes, tops, blocks):
        txt, hh = _label_block(RX + BW + 6, t, n['lines'])
        parts.append(txt)
        if t + 4 > n['y'] + n['h']:          # label pushed below its bar: a short elbow back to it
            parts.append('<path d="M%.1f,%.1f h3 V%.1f h2" stroke="%s" stroke-width="0.8" fill="none"/>' % (RX + BW + 0.5, c, t + 8, GREY))
        bottom = max(bottom, t + hh, n['y'] + n['h'])
    return svg(width, bottom + 4, ''.join(parts), defs)


def waffles(u, width=372):
    """The part in each campaign's own receipts, as cells of 100: one waffle per chairman, his highlighted."""
    cs, gap, n = 4.0, 1.2, 10
    wf = n * cs + (n - 1) * gap
    centres = [width * (i + 0.5) / 3 for i in range(3)]
    parts = []
    H = wf + 12
    for c, k in zip(centres, UNITS):
        t = D.total(k)
        share = float(t['share_in_receipts_pct'])
        if k == u:
            parts.append('<rect x="%.1f" y="0" width="%.1f" height="%.1f" rx="7" fill="%s"/>' % (c - 61, 122, H, ANTH_T))
        x0, y0 = c - 56, 6
        full, frac = int(share), share - int(share)
        for i in range(n * n):
            x, y = x0 + (i % n) * (cs + gap), y0 + (i // n) * (cs + gap)
            parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1" fill="%s"/>' % (x, y, cs, cs, '#E6E1D6' if k == u else '#EEEBE2'))
            if i < full:
                parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1" fill="%s"/>' % (x, y, cs, cs, ANTH))
            elif i == full and frac > 0:
                parts.append('<rect x="%.1f" y="%.1f" width="%.2f" height="%.1f" rx="1" fill="%s"/>' % (x, y, cs * frac, cs, ANTH))
        tx = x0 + wf + 6
        parts.append(T(tx, y0 + 8, SHORT[k], 9.4, 700 if k == u else 600, INKT if k == u else INK2))
        parts.append(T(tx, y0 + 25, pct2(share), 14, 700, ANTH_D if k == u else INK2, family='Noto Serif'))
        parts.append(T(tx, y0 + 37, '%s of' % usd(t['in_campaign_receipts_usd']), 8.2, 400, GREY))
        parts.append(T(tx, y0 + 47, usd(t['campaign_receipts_usd'], cents=True), 8.2, 400, GREY))
    return svg(width, H, ''.join(parts))


def where_it_went(u, ctx):
    W = _where(u)
    sh = SHORT[u]
    tot = W['tot']
    total, inr = W['total'], D.num(tot['in_campaign_receipts_usd'])
    share = pct2(tot['share_in_receipts_pct'])
    held = W['right'].get('held', {}).get('v', 0)
    if held:
        hl = 'Of %s’s %s, %s was still held by a joint committee on %s' % (sh, usd(total), usd(held), dfmt(W['held_date']))
    elif len(W['by']) == 1 and abs(inr - total) < 0.01:
        hl = 'All %s went straight to %s’s campaign: %s of its receipts' % (usd(total), sh, share)
    else:
        hl = '%s of the %s reached %s’s campaign: %s of its receipts' % (usd(inr), usd(total), sh, share)
    jfcs = [c for c, b in W['by'].items() if 'joint' in b['kind']]
    deck = 'Gifts from people who gave Anthropic as employer: the committee each went to, and where the dollars show on his own committees’ reports.'
    if jfcs:
        deck += ' A joint fundraising committee collects for several committees and passes the money on.'
    if held:
        deck += ' <b>Where the %s goes shows in reports public %s.</b>' % (usd(held), dfmt(W['public']))
    body = '<div class="box chart">' + where_svg(u, W) + '</div>'
    t = {k: D.total(k) for k in UNITS}
    pa, pb = tot['receipts_period'].split('..')
    assert all(t[k]['receipts_period'] == tot['receipts_period'] for k in UNITS)
    note = ('<b>For scale:</b> the part in each campaign’s own receipts, %s to %s; one cell is 1%%. '
            'All counted gifts set against the same receipts, joint committees’ included: %s.') % (dfmt(pa), dfmt(pb), ', '.join(
        '%s %s' % (SHORT[k], pct2(t[k]['share_all_counted_pct'])) for k in UNITS))
    if W['shared_none']:
        nm = re.match(r'([A-Z][A-Z ,]+?), shared', W['shared_none'][0]['words'])
        if nm:
            note += ' A joint committee he shares with other members, %s, shows none.' % cname(nm.group(1).split(' AKA ')[-1] if ' AKA ' in nm.group(1) else nm.group(1))
    body += '<div class="box chart" style="padding:8px 8px 6px">' + waffles(u) + '<div class="note" style="margin:6px 4px 1px;font-size:10px">%s</div></div>' % note
    return C.card(ctx, 'Where it went', hl, body, deck, nxt=ctx.get('nxt'), src=MONEY_SRC)


# ================================================================== 2. every side
def _side_rows(u):
    emp = D.total(u)
    ap = D.rows('money', 'anthropac', unit=u, kind='anthropac_gift', status='found')
    lob = {s: D.one('money', 'lobbyist_gifts', unit=u, kind='lobbyist_total', side=s) for s in ('anthropic', 'network', 'nvidia')}
    ari = D.rows('money', 'ari_pac', unit=u, kind='ari_pac_gift', status='found')
    nv_emp = D.one('money', 'employee_gifts', unit=u, kind='employee_gift', side='nvidia')
    nvpac = D.one('money', 'anthropac', unit=u, kind='company_pac:nvidia')
    trade_lists = {r['kind'].split(':')[1]: r for r in D.rows('money', 'trade_pacs', kind=lambda k: k.startswith('member_list:'))}
    nv_only = [g for g, r in trade_lists.items() if r['lists_nvidia'] == 'yes' and r['lists_anthropic'] == 'no']
    both = [g for g, r in trade_lists.items() if r['lists_nvidia'] == 'yes' and r['lists_anthropic'] == 'yes']
    trade = [r for r in D.rows('money', 'trade_pacs', unit=u, status='found') if r['kind'].startswith('trade_pac_gift:') and r['kind'].split(':')[1] in nv_only]
    assert all(r['side'] == 'nvidia' for r in trade)
    assert nv_emp['status'] == 'none' and nvpac['status'] == 'none'
    assert '0 to sitting members' in nvpac['words']
    rows = [
        ('anthropic', 'Its employees', '%s people, %s gifts' % (emp['people'], emp['gifts']), D.num(emp['usd']), None, [emp['row_id']]),
        ('anthropic', 'AnthroPAC, its own PAC', '', sum(D.num(r['usd']) for r in ap), None,
         [r['row_id'] for r in ap] or [r['row_id'] for r in D.rows('money', 'anthropac', unit=u, kind='anthropac_gift', status='none')]),
        ('anthropic', 'Lobbyists at its firms', plural(lob['anthropic']['items'], 'gift') if D.num(lob['anthropic']['usd']) else '',
         D.num(lob['anthropic']['usd']), D.num(lob['anthropic']['usd_rule_listed']), [lob['anthropic']['row_id']]),
        ('network', 'ARI’s PAC', 'Americans for Responsible Innovation', sum(D.num(r['usd']) for r in ari), None, [r['row_id'] for r in ari]),
        ('network', 'Lobbyists at their firms', plural(lob['network']['items'], 'gift') if D.num(lob['network']['usd']) else '',
         D.num(lob['network']['usd']), D.num(lob['network']['usd_rule_listed']), [lob['network']['row_id']]),
        ('nvidia', 'Its employees', '', 0.0, None, [nv_emp['row_id']]),
        ('nvidia', 'Its PAC', 'gave to no sitting member', 0.0, None, [nvpac['row_id']]),
        ('nvidia', 'Lobbyists at its firms', plural(lob['nvidia']['items'], 'gift') if D.num(lob['nvidia']['usd']) else '',
         D.num(lob['nvidia']['usd']), D.num(lob['nvidia']['usd_rule_listed']), [lob['nvidia']['row_id']]),
        ('nvidia', 'Trade groups’ PACs', '%s: list Nvidia, not Anthropic' % ' and '.join(g.upper() for g in nv_only),
         sum(D.num(r['usd']) for r in trade), None, [r['row_id'] for r in trade] + [trade_lists[g]['row_id'] for g in nv_only]),
    ]
    return rows, lob, both, trade_lists


def side_totals():
    """Card 19's like-for-like totals (DESIGN_NOTE round 12): Anthropic's side (its employees, AnthroPAC, lobbyists at its firms) and
    Nvidia's side (lobbyists at its firms, trade groups' PACs), summed over the three chairmen. Card 1 and the build's comparison check
    use these, so a card can never print one side without the other counted the same way."""
    per = {k: _side_rows(k)[0] for k in UNITS}
    rows0 = per[UNITS[0]]
    tot = lambda side: sum(per[k][i][3] for k in UNITS for i, r in enumerate(rows0) if r[0] == side)
    return tot('anthropic'), tot('nvidia')


def named_lobby():
    """Story reader 18 #5 (round 19): "lobbyists at firms it hired" counts colleagues the firm did not name on its filings for that client.
    Per side, summed over the three chairmen from the rows card 19 draws (_side_rows): (all lobbyists' money, the part from lobbyists the
    firm named for that client: usd_rule_listed). Cards 1 and 19 print both sides' named parts in one sentence (build check)."""
    out = {}
    for side in ('anthropic', 'nvidia'):
        tot = named = 0.0
        for k in UNITS:
            r = [x for x in _side_rows(k)[0] if x[0] == side and x[1] == 'Lobbyists at its firms']
            assert len(r) == 1 and r[0][4] is not None, (k, side)
            tot += r[0][3]; named += r[0][4]
        out[side] = (tot, named)
    assert out['anthropic'][0] > out['anthropic'][1] > 0 and out['nvidia'][0] > out['nvidia'][1] > 0, out
    return out


def named_sentence():
    """Story reader 18 #5 (round 19): one sentence, both sides in the same form (cards 1 and 19 print it word for word)."""
    nl = named_lobby()
    # number reader 21 (round 22): the sums include gifts from the firms' own PACs (filer type "organization"; rule RUL005): said, per side
    fp = firm_pacs()
    return ('Of the money from firms each company hired, lobbyists the firm named for that company gave %s of Anthropic’s %s and %s of '
            'Nvidia’s %s; firms’ own PACs gave %s of Anthropic’s and %s of Nvidia’s.'
            % (usd(nl['anthropic'][1]), usd(nl['anthropic'][0]), usd(nl['nvidia'][1]), usd(nl['nvidia'][0]),
               usd(fp['anthropic']) if fp['anthropic'] else 'none', usd(fp['nvidia']) if fp['nvidia'] else 'none'))


def firm_pacs():
    """Number reader 21 (round 22): per side, the part of "lobbyists at firms it hired" given by the firms' own PACs (rows with filer type
    "organization", counted by rule RUL005), summed over the three chairmen."""
    out = {}
    for side in ('anthropic', 'nvidia', 'network'):
        out[side] = sum(D.num(r['usd']) for k in UNITS for r in D.rows('money', 'lobbyist_gifts', unit=k, kind='lobbyist_gift', side=side, status='found')
                        if r['rule_firm'] == 'counted' and r['filer_type'] == 'organization')
    assert out['anthropic'] == 0 and out['nvidia'] > 0 and out['network'] > 0, out
    return out


def firm_pac_amounts():
    """Round 23 (story reader 22 #8, number reader 22): every sum of "lobbyists ... at firms" a card can print (per chairman and side, and
    per side over the three) that includes a gift from a firm's own PAC (filer type "organization", counted by rule RUL005), with the
    words that tie a sentence to that side. build_cards.firm_pac_hold refuses such a sum credited to "lobbyists at firms" alone."""
    side_re = {'nvidia': r'Nvidia', 'network': r'group|Future of Life|Open Philanthropy|ARI\b|action fund'}
    out = []
    for side in ('nvidia', 'network'):
        tot, has = 0.0, False
        for k in UNITS:
            rs = [r for r in D.rows('money', 'lobbyist_gifts', unit=k, kind='lobbyist_gift', side=side, status='found') if r['rule_firm'] == 'counted']
            v = sum(D.num(r['usd']) for r in rs); tot += v
            if any(r['filer_type'] == 'organization' for r in rs):
                has = True
                out.append((usd(v), side_re[side]))
        if has:
            out.append((usd(tot), side_re[side]))
    assert out, 'no firm PAC in the counted rows: the check would pass vacuously'
    return out


def side_for(u):
    """DESIGN_NOTE round 16 (reader 15 #7): one chairman's sides, counted as card 19 counts them (the rows of _side_rows): Anthropic's
    side (employees, AnthroPAC, lobbyists at its firms) and Nvidia's side (lobbyists at its firms, trade groups' PACs), with Nvidia's parts."""
    rows, lob, both, trade_lists = _side_rows(u)
    ant = sum(r[3] for r in rows if r[0] == 'anthropic')
    nv = {r[1]: r[3] for r in rows if r[0] == 'nvidia'}
    assert nv['Its employees'] == 0 and nv['Its PAC'] == 0
    return dict(ant=ant, nv=sum(nv.values()), nv_lob=nv['Lobbyists at its firms'], nv_trade=nv['Trade groups’ PACs'],
                nv_lob_items=int(D.num(lob['nvidia']['items'] or 0)) if lob['nvidia'].get('items') else 0,
                nv_trade_groups=len({r['kind'].split(':')[1] for r in D.rows('money', 'trade_pacs', unit=u, status='found')
                                     if r['kind'].startswith('trade_pac_gift:') and r['side'] == 'nvidia'}))


SIDE = {'anthropic': ('Anthropic’s side', ANTH, ANTH_D, 'circle'),
        'network': ('The groups’ side: Open Philanthropy, the policy groups it has funded, their action funds', NET, NET_D, 'square'),   # reader 6 #4: name the funder
        'nvidia': ('Nvidia’s side', NV, INK2, 'diamond')}   # reader 4 #29: the triangle means "a bill he backs" on the gift timelines


def sides_svg(rows, width=372, mark=None):
    """mark: (row index, text) to shade one row and tag it."""
    LW = 120
    BX = LW + 8
    VW = 52
    bw = width - BX - VW
    mx = max(r[3] for r in rows) or 1
    parts, y, last = [], 0, None
    for i, (side, lab, sub, v, listed, ids) in enumerate(rows):
        name, col, dcol, shp = SIDE[side]
        if side != last:
            y += 8 if last else 0
            parts.append(shape(shp, 5, y + 7.5, 3.8, col))
            parts.append(T(13, y + 11, name.upper(), 8.2, 700, dcol))
            parts.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="0.8"/>' % (y + 16, width, y + 16, RULE))
            y += 22
            last = side
        y0 = y
        if mark and mark[0] == i:
            parts.append('<rect x="-5" y="%.1f" width="%d" height="{HL}" rx="5" fill="%s"/>' % (y - 4, width + 10, ANTH_T))
        parts.append(T(0, y + 9.5, lab, 9.8, 600, INKT))
        rh = 13 + (11 if sub else 0)
        if sub:
            for j, l in enumerate(wrap(sub, 8.4, LW)):
                parts.append(T(0, y + 20.5 + j * 10, l, 8.4, 400, GREY))
                rh = 13 + 11 + j * 10
        if v > 0:
            w = max(bw * v / mx, 2.5)
            parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="9" rx="2" fill="%s" fill-opacity="%s"/>' % (BX, y + 2, w, col, '0.45' if listed is not None else '1'))
            if listed:
                wl = max(bw * listed / mx, 2)
                parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="9" rx="2" fill="%s"/>' % (BX, y + 2, wl, dcol))
            parts.append(T(BX + w + 5, y + 10, usd(v), 10, 700, INKT))
            if listed is not None:
                parts.append(T(BX, y + 22, ('%s by lobbyists named for the client' % usd(listed)) if listed else 'none by lobbyists named for the client', 8.2, 500, dcol if listed else GREY))
                rh = max(rh, 26)
        else:
            parts.append('<circle cx="%.1f" cy="%.1f" r="3" fill="#FFFFFF" stroke="%s" stroke-width="1.1"/>' % (BX + 3, y + 6.5, GREY))
            parts.append(T(BX + 10, y + 10, '$0 · none', 9.4, 500, GREY))
        if mark and mark[0] == i:
            parts.append(T(width, y + 10, mark[1], 8.4, 700, ANTH_D, 'end'))
            parts = [p_.replace('{HL}', '%.1f' % (rh + 6)) for p_ in parts]
        y += rh + 6
    return svg(width, y, ''.join(parts))


def every_side(u, ctx):
    if u == 'all':
        return every_side_three(u, ctx)
    sh = SHORT[u]
    rows, lob, both, lists = _side_rows(u)
    anth_lob = {k: D.num(D.one('money', 'lobbyist_gifts', unit=k, kind='lobbyist_total', side='anthropic')['usd']) for k in UNITS}
    paid = [k for k in UNITS if anth_lob[k] > 0]
    emp = rows[0][3]
    if paid == [u]:
        items = D.rows('money', 'lobbyist_gifts', unit=u, kind='lobbyist_gift', side='anthropic', status='found')
        assert abs(sum(D.num(r['usd']) for r in items) - anth_lob[u]) < 0.01
        hl = '%s is the only one of the three who got money from lobbyists at firms Anthropic hired: %s in %d gifts, %s' % (
            sh, usd(anth_lob[u]), len(items), month_span([r['date'] for r in items]))
    else:
        nv = rows[5:9]                     # Nvidia: employees, PAC, lobbyists at its firms, trade groups' PACs
        assert all(r[0] == 'nvidia' for r in nv) and nv[0][3] == 0 and nv[1][3] == 0
        nvt = sum(r[3] for r in nv)
        got = tuple(r[3] > 0 for r in nv[2:])
        how = {(True, False): 'all from lobbyists at its firms', (True, True): 'all from lobbyists and trade groups',
               (False, True): 'all from trade groups'}.get(got, 'none from its employees or PAC')
        hl = '%s got %s from Anthropic’s employees; Nvidia’s side gave %s, %s' % (sh, usd(emp), usd(nvt), how)
    deck = ('What reached him from each side, by the same tests: the employer on each gift; the company’s PAC; lobbyists at firms '
            'registered for the client (darker: only those the firm named for that client); PACs of trade groups that list the company.')
    mark = (2, 'only %s of the three' % sh) if paid == [u] else None
    body = '<div class="box chart" style="padding:10px 10px 6px">' + sides_svg(rows, mark=mark)
    tn = ' and '.join(g.upper() if g != 'technet' else 'TechNet' for g in both)
    ld = D.one('money', 'lobbyist_gifts', unit=u, kind='lobbyist_total', side='other')
    pub = ld['status'].split(':', 1)[1]
    note = ('Committees’ reports through Oct. 14, 2026. Lobbyists’ contribution reports (LD-203), Jan. 2024 to June 2026; those for '
            'July to Dec. 2026 are not public until %s. %s, which lists both companies, gave him none.') % (dfmt(pub), tn)
    body += '<div class="note" style="margin:2px 2px 2px">%s</div></div>' % note
    # story reader 21 #3 (round 22): "same rules" said more than the card: the last column counts Anthropic's employees across Congress, not
    # Nvidia's (footnote †); the money for the three is what is counted alike
    return C.card(ctx, 'Every side, counted alike for the three', hl, body, deck, nxt=ctx.get('nxt'),
                  src='Sources: FEC reports through Oct. 14, 2026; Senate LD-203 reports, Jan. 2024 to June 2026; the trade groups’ member lists, read Nov. 30, 2026.')


# ================================================================== 2b. every side, the three side by side, with base rates
def _base_rates():
    """{row index in _side_rows: (text, fraction or None, row ids)} for 'how common across Congress'."""
    emp = D.one('money', 'base_rates', kind='employee_base_rate_counted')
    ap = D.one('money', 'base_rates', kind='anthropac_base_rate')
    ari = D.one('money', 'base_rates', kind='ari_pac_base_rate')
    serving = int(emp['serving'])
    m = re.search(r'committees of (\d+) of the (\d+) serving members', ap['words'])
    assert m and int(m.group(1)) == int(ap['members']) and int(m.group(2)) == serving
    nvp = D.rows('money', 'anthropac', kind='company_pac:nvidia', status='none')
    assert nvp and all('0 to sitting members' in r['words'] and 'its reports hold 0 contribution lines in all' in r['words'] for r in nvp)
    assert not D.rows('money', 'base_rates', kind='employee_base_rate_nvidia')
    tr = {r['kind'].split(':')[1]: r for r in D.rows('money', 'trade_pacs', kind=lambda k: k.startswith('trade_pac_base_rate:'))}
    lists = {r['kind'].split(':')[1]: r for r in D.rows('money', 'trade_pacs', kind=lambda k: k.startswith('member_list:'))}
    nv_only = [g for g, r in lists.items() if r['lists_nvidia'] == 'yes' and r['lists_anthropic'] == 'no']
    return {
        0: ('%s of %d members' % (emp['members'], serving), int(emp['members']) / serving, [emp['row_id']]),
        1: ('%s of %d members' % (ap['members'], serving), int(ap['members']) / serving, [ap['row_id']]),
        3: ('%s candidates, members or not' % ari['candidates'], None, [ari['row_id']]),
        # reader 4 #12: Nvidia's employees were not counted across Congress (say so); its PAC gave to no one at all (rows ANT007-009)
        # reader 6 #16 (Nov 30): say why: the ledger of every member's lines was built for Anthropic's employees only
        # reader 8 #12 (Nov 30): plain words for the ledger note
        # reader 16 #13 (round 17): the narrow column wrapped this to six lines; the reason goes to the footnote (†)
        5: ('not counted†', None, []),
        6: ('0 of %d: its reports list no contribution at all' % serving, 0.0, [r['row_id'] for r in nvp]),
        8: (', '.join('%s %s' % (g.upper(), tr[g]['candidates']) for g in nv_only) + ' candidates, members or not', None, [tr[g]['row_id'] for g in nv_only]),
    }


def every_side_three(u, ctx):
    per = {k: _side_rows(k)[0] for k in UNITS}
    base = _base_rates()
    rows0 = per[UNITS[0]]
    three = D.one('money', 'employee_totals', kind='employee_total_three')
    assert abs(sum(per[k][0][3] for k in UNITS) - D.num(three['usd'])) < 0.01
    nv_rows = [i for i, r in enumerate(rows0) if r[0] == 'nvidia']
    assert all(per[k][i][3] == 0 for k in UNITS for i in nv_rows[:2])
    nvt = sum(per[k][i][3] for k in UNITS for i in nv_rows)
    an_rows = [i for i, r in enumerate(rows0) if r[0] == 'anthropic']
    ant = sum(per[k][i][3] for k in UNITS for i in an_rows)
    # reader 6 #3 (Nov 30): part of this went to joint fundraising committees and was not on the chairmen's own reports: not "reached"
    # reader 8 #12 (Nov 30): name the parts, not "money tied to": the post holds that a person's gift is that person's own money
    an_parts = [rows0[i][1] for i in an_rows if sum(per[k][i][3] for k in UNITS) > 0.005]
    nv_parts = [rows0[i][1] for i in nv_rows if sum(per[k][i][3] for k in UNITS) > 0.005]
    assert an_parts == ['Its employees', 'AnthroPAC, its own PAC', 'Lobbyists at its firms'], an_parts
    assert nv_parts == ['Lobbyists at its firms', 'Trade groups’ PACs'], nv_parts
    # round 9 look: five lines; the deck says what Nvidia's side is (lobbyists at its firms and two trade groups' PACs)
    # DESIGN_NOTE round 10 (reader 9 #5): the headline keeps the employees' own money apart, and names the joint-committee route
    emp_i = [i for i in an_rows if rows0[i][1] == 'Its employees']
    assert len(emp_i) == 1
    emp = sum(per[k][emp_i[0]][3] for k in UNITS)
    assert abs(emp - D.num(D.one('money', 'employee_totals', kind='employee_total_three')['usd'])) < 0.005
    # reader 10 #10 (Nov 30): the headline shorter; the employees' share opens the deck (the route stays in the headline: DESIGN_NOTE 10)
    # reader 11 #10, DESIGN_NOTE round 12: the headline names the parts, not "Anthropic's side gave" (employees' gifts are their own money)
    assert (ant, nvt) == side_totals()
    # reader 12 #11 (Nov 30): five lines, and near card 1's sentence word for word: shorter, the parts still named, the route kept
    # reader 13 #7 (round 14): "lobbyists at firms it hired" on both sides (some are not on the firm's filings for the company)
    hl = ('%s from Anthropic’s employees, PAC and lobbyists at firms it hired, to the three and their fundraising committees; %s from Nvidia’s side'
          % (usd(ant), usd(nvt)))
    jn = M.jfc_not_on_own()
    jn_t = sum(v[1] for v in jn.values())
    jn_who = [k for k in UNITS if jn[k][1] > 0.005]
    jn_ref = ', '.join(str(ctx.get('where', {}).get(('in_order', k), 0)) for k in jn_who)
    cols = ' '.join(['98px'] + ['58px'] * 3 + ['1fr'])
    # reader 13 #11 (round 14): the table's small lines up from 8.2-8.6 px to 9.2-9.4 px (about 28 px at 3x), as far as the columns hold
    css = ('<style>.m2t{display:grid;grid-template-columns:%s;align-items:stretch;font-size:10px;line-height:1.2;margin:0 -1px}'
           '.m2t>div{padding:4px 3px 4px 2px;border-bottom:1px solid #EEEBE2}'
           '.m2t .h{font-size:9.6px;font-weight:700;color:#141413;text-align:center;border-bottom:1.5px solid #E1DCD0;padding-bottom:4px}'
           '.m2t .h.b{text-align:left;color:#4A4843;font-weight:600;font-size:9.4px;line-height:1.2}'
           '.m2t .g{grid-column:1/-1;font-size:8.2px;letter-spacing:0.8px;font-weight:700;text-transform:uppercase;padding:7px 2px 2px;border-bottom:0;display:flex;align-items:center;gap:5px}'
           '.m2t .l{font-weight:600;font-size:9.6px;color:#141413}'
           '.m2t .l small{display:block;font-weight:400;font-size:9.2px;color:#77736A;margin-top:1px}'
           '.m2t .c{text-align:center;font-weight:700;color:#141413}'
           '.m2t .c.no{color:#A8A296;font-weight:500}'
           '.m2t .c small{display:block;font-size:9.2px;font-weight:600;margin-top:1px}'
           '.m2t .bar{height:4px;border-radius:2px;margin:3px auto 0;background:#EEEBE2;width:50px;position:relative;overflow:hidden}'
           '.m2t .bar i{position:absolute;left:0;top:0;bottom:0;border-radius:2px}'
           '.m2t .r{font-size:9.4px;color:#4A4843;line-height:1.25}'
           '.m2t .r .bar{margin:3px 0 0;width:72px}</style>') % cols
    h = [css, '<div class="m2t"><div class="h" style="border-bottom:1.5px solid #E1DCD0"></div>']
    for k in UNITS:
        h.append('<div class="h">%s</div>' % SHORT[k])
    # reader 3 (Nov 30): card 1 counts the House alone; say so beside this column of both chambers
    _hb = D.one('money', 'base_rates', kind='employee_base_rate_house')
    # reader 4 #12: one base in the column (members of both chambers); counts by candidate go to the note
    # reader 11 #23 (Nov 30): say both chambers in the header, where a reader first meets 533 (card 1 counts 433 House members)
    # reader 14 #18 (round 15): the header shorter
    h.append('<div class="h b">Members of both chambers who got it (of %d)</div>' % int(D.one('money', 'base_rates', kind='employee_base_rate_counted')['serving']))
    cand_notes = []
    last = None
    for i, r0 in enumerate(rows0):
        side, lab, sub = r0[0], r0[1], r0[2]
        name, col, dcol, shp = SIDE[side]
        if side != last:
            # reader 6 #27 (Nov 30): a side's heading carries a colour bar, not a data mark (the diamond means a lobbyist's gift elsewhere)
            ic = '<svg width="12" height="6" style="flex:none"><rect width="12" height="4" y="1" rx="1.5" fill="%s"/></svg>' % col
            h.append('<div class="g" style="color:%s">%s%s</div>' % (dcol, ic, e(name)))
            last = side
        # reader 8 #12 (Nov 30): "SIA, ITI: Nvidia only" was cryptic
        fixed = {'AnthroPAC, its own PAC': ('AnthroPAC', ''), 'Trade groups’ PACs': ('Trade PACs', 'groups that list Nvidia, not Anthropic'),
                 # round 14 (reader 13 #7): "at firms it hired": a lobbyist at such a firm need not be on its filings for the company
                 # number reader 21 (round 22): the sums include gifts from the firms' own PACs (rule RUL005)
                 'Lobbyists at its firms': ('Lobbyists, firm PACs', 'of firms it hired, 2024 on'), 'Lobbyists at their firms': ('Lobbyists, firm PACs', 'of firms they hired, 2024 on')}
        lab_s, sub_l = fixed.get(lab, (lab, ''))
        h.append('<div class="l">%s%s</div>' % (e(lab_s), '<small>%s</small>' % e(sub_l) if sub_l else ''))
        mx = max(per[k][i][3] for k in UNITS) or 1
        for k in UNITS:
            v, listed = per[k][i][3], per[k][i][4]
            if v > 0:
                bar = '<div class="bar"><i style="width:%.1f%%;background:%s;opacity:%s"></i>%s</div>' % (
                    100 * v / mx, col, '0.5' if listed is not None else '1',
                    ('<i style="width:%.1f%%;background:%s"></i>' % (100 * listed / mx, dcol)) if listed else '')
                # reader 6 #16 (Nov 30): a zero named share is printed too, so a reader can tell it from a missing one
                extra = ('<small style="color:%s">(%s)</small>' % (dcol, usd(listed))) if listed is not None else ''
                h.append('<div class="c">%s%s%s</div>' % (usd(v), bar, extra))
            else:
                h.append('<div class="c no">none<div class="bar"></div></div>')
        b = base.get(i)
        if b and 'candidates, members or not' in b[0]:
            cand_notes.append('%s, %s' % (lab_s, b[0].replace(' candidates, members or not', ' candidates')))
            b = ('counted by candidate*', None, b[2])
        if b:
            txt, frac, ids = b
            bar = ('<div class="bar"><i style="width:%.1f%%;background:%s"></i></div>' % (100 * frac, col)) if frac is not None else ''
            h.append('<div class="r">%s%s</div>' % (e(txt), bar))
        else:
            h.append('<div class="r"></div>')
    h.append('</div>')
    # reader 3 (Nov 30): the reading key goes out of the deck into a small key above the table
    # reader 5 #27 (Nov 30): the groups' money is not in the headline's first figure; say so, with its parts
    ari_t = sum(D.num(r['usd']) for r in D.rows('money', 'ari_pac', kind='ari_pac_gift', status='found'))
    net_l = sum(D.num(D.one('money', 'lobbyist_gifts', unit=k, kind='lobbyist_total', side='network')['usd']) for k in UNITS)
    # reader 7 #3, number reader 7 (Nov 30): the joint-committee amount and the part not passed on, always together
    jg_t = sum(v[0] for v in jn.values())
    jg_who = [k for k in UNITS if jn[k][0] > 0.005]
    assert jg_who == jn_who, (jg_who, jn_who)
    # round 10 look: the headline now carries the employees' share; the deck does not repeat it
    assert abs(D.num(three['usd']) - emp) < 0.005
    # DESIGN_NOTE round 11 (reader 10 #11): the joint-committee $52,000 is labelled with its parts, so it is not read as card 7's sum
    jparts = ', '.join('%s’s %s' % (D.WHO[k]['short'], usd(jn[k][0])) for k in jg_who)
    # reader 13 #7 (round 14): the trade groups read, from their member-list rows: which list Nvidia only, and that none lists Anthropic only
    tl_all = {r['kind'].split(':')[1]: r for r in D.rows('money', 'trade_pacs', kind=lambda k: k.startswith('member_list:'))}
    nv_only_g = [g for g, r in tl_all.items() if r['lists_nvidia'] == 'yes' and r['lists_anthropic'] == 'no']
    an_only_g = [g for g, r in tl_all.items() if r['lists_anthropic'] == 'yes' and r['lists_nvidia'] == 'no']
    assert not an_only_g and len(nv_only_g) == 2 and len(tl_all) == 3, (nv_only_g, an_only_g, list(tl_all))
    # reader 14 #11 (round 15): "was on none of the chairmen's own reports" and "none lists Anthropic and not Nvidia" were jargon
    # reader 15 #9 (round 16): no double negative; the trade groups named from their member-list rows, and the one that lists both
    # (TechNet) said to have given the three nothing, from its gift rows
    GN = {'sia': 'SIA', 'iti': 'ITI', 'technet': 'TechNet'}
    both_g = [g for g, r in tl_all.items() if r['lists_nvidia'] == 'yes' and r['lists_anthropic'] == 'yes']
    assert len(both_g) == 1
    bg = [r for r in D.rows('money', 'trade_pacs', kind='trade_pac_gift:' + both_g[0])]
    assert len(bg) == 3 and all(r['status'] == 'none' for r in bg), [r['row_id'] for r in bg]
    # reader 16 #13 (round 17): SIA and ITI spelled out at first use (the deck), from the trade groups' rows
    FULLG = {'sia': 'the Semiconductor Industry Association (SIA)', 'iti': 'the Information Technology Industry Council (ITI)'}
    _tw_ = ' '.join(r['words'] for r in D.rows('money', 'trade_pacs'))
    assert all(FULLG[g].split(' (')[0].replace('the ', '', 1) in _tw_ for g in nv_only_g)
    # story readers 19 #14 and 20 #6 (round 21): by its parts only (its sum equals card 7's window sum; build check one_meaning_hold)
    jparts = C.and_list(['%s’s %s' % (D.WHO[k]['short'], usd(jn[k][0])) for k in jg_who])
    deck = ('%s of it is the employees’ own money. Of that, %s went to joint fundraising committees, and %s of those sums was not on '
            'the chairmen’s campaign or PAC reports by Oct. 14 (card%s %s). Nvidia’s side is the lobbyists and PACs of firms it hired, and the PACs of '
            '%s, %s trade groups that list Nvidia but not Anthropic; its employees and PAC gave nothing. '
            'The groups’ %s (ARI’s PAC %s; lobbyists and PACs of firms they hired %s) is counted apart.'
            % (usd(emp), jparts, usd(jn_t), 's' if len(jn_who) > 1 else '', jn_ref.replace(', ', ' and '),
               ' and '.join(FULLG[g] for g in nv_only_g), C.word_n(len(nv_only_g)), usd(ari_t + net_l), usd(ari_t), usd(net_l)))
    # round 16 look: the footnote already says that TechNet, which lists both, gave nothing (asserted above); told once
    # story reader 18 #5 (round 19): the named parts summed for both sides, in the one sentence card 1 also carries (named_sentence)
    # story reader 21 #2 (round 22): the table's bars compare the three chairmen within a row, so Nvidia's $13,625 bar was as long as the
    # employees' $57,000: each side's total first, on one scale, so the figure carries the headline's contrast
    gt = ari_t + net_l
    assert abs(ant - sum(per[k][i][3] for k in UNITS for i in an_rows)) < 0.005
    tot_rows = [('anthropic', ant), ('network', gt), ('nvidia', nvt)]
    tmx = max(v for _, v in tot_rows)
    tb = ''.join('<div style="display:grid;grid-template-columns:150px 1fr 62px;align-items:center;gap:6px;margin:2px 0">'
                 '<div style="font-size:9.6px;font-weight:600;color:%s">%s</div><div style="height:9px;background:#EEEBE2;border-radius:2px">'
                 '<div style="height:9px;width:%.1f%%;background:%s;border-radius:2px"></div></div>'
                 '<div style="font-size:10px;font-weight:700;color:#141413;text-align:right">%s</div></div>'
                 % (SIDE[sd][2], e(SIDE[sd][0].split(':')[0]), max(100 * v / tmx, 1.2), SIDE[sd][1], usd(v)) for sd, v in tot_rows)
    tot_block = ('<div class="sec" style="margin:0 0 3px">Each side, to the three and their fundraising committees, on one scale</div>%s' % tb)
    # story reader 23 #12 (round 24): the note in plain words, at the deck's grey size
    key18 = ('<div class="cap" style="margin:8px 0 6px;font-size:10.4px">In the table, each row\u2019s bars compare the three chairmen. The darker '
             'part of a bar, and the amount in brackets: gifts from lobbyists the firm listed on its filings for that company. %s</div>' % named_sentence())
    ld = D.rows('money', 'lobbyist_gifts', kind='lobbyist_total', side='other')
    pub = {r['status'] for r in ld}
    assert len(pub) == 1
    lists = {r['kind'].split(':')[1]: r for r in D.rows('money', 'trade_pacs', kind=lambda k: k.startswith('member_list:'))}
    both = [g for g, r in lists.items() if r['lists_nvidia'] == 'yes' and r['lists_anthropic'] == 'yes']
    pre = D.rows('money', 'employee_gifts', kind='employee_gift_before_2025', status='none')
    assert len(pre) == len(UNITS)
    # reader 2 (Nov 30): spell out SIA and ITI, from the trade groups' rows
    tw = ' '.join(r['words'] for r in D.rows('money', 'trade_pacs'))
    assert 'Semiconductor Industry Association' in tw and 'Information Technology Industry Council' in tw
    # number reader 8 (Nov 30): Nvidia's PAC rows run to an earlier date than the others: give each its own
    nvp_end = {r['end_date'] for r in D.rows('money', 'anthropac', kind='company_pac:nvidia')}
    assert len(nvp_end) == 1, nvp_end
    note = ('*Counted by candidate, members of Congress or not: %s. The last column counts both chambers; card %d counts the %d House members '
            'alone. FEC reports through Oct. 14, 2026 (no employee gift to the three before 2025), Nvidia’s PAC’s through ' + dfmt(nvp_end.pop()) +
            '. Lobbyists’ reports Jan. 2024 to June 2026; '
            'the rest public %s. %s, which lists '
            'both companies, gave nothing. Not counted: Public First Action’s ads (card %d), which are not gifts to the chairmen. †Nvidia’s '
            'employees were not counted across Congress: only Anthropic’s employees were counted member by member.') % (
        '; '.join(cand_notes), ctx.get('where', {}).get(('lead_three', 'all'), 1), int(_hb['serving']),
        dfmt(pub.pop().split(':', 1)[1]), ' and '.join('TechNet' if g == 'technet' else g.upper() for g in both),
        ctx.get('where', {}).get(('the_ads', 'all'), 6))
    body = '<div class="box" style="padding:8px 10px 6px">' + tot_block + key18 + ''.join(h) + '<div class="note" style="margin:6px 2px 0">%s</div></div>' % note
    # story reader 21 #3 (round 22): "same rules" said more than the card: the last column counts Anthropic's employees across Congress, not
    # Nvidia's (footnote †); the money for the three is what is counted alike
    return C.card(ctx, 'Every side, counted alike for the three', hl, body, deck, nxt=ctx.get('nxt'),
                  src='Sources: FEC reports through Oct. 14, 2026; Senate LD-203 reports, Jan. 2024 to June 2026; the trade groups’ member lists, read Nov. 30, 2026.')


# ================================================================== 3. the givers
def _givers():
    ppl = {}
    for r in D.rows('money', 'employee_people', kind='employee_person_across', status='found'):
        ppl[r['person_id']] = dict(total=D.num(r['usd']), n=int(r['chairmen']), row=r['row_id'], evidence=r['identity_evidence'], to={})
    for r in D.rows('money', 'employee_people', kind='employee_person', status='found'):
        ppl[r['person_id']]['to'][r['unit']] = D.num(r['usd'])
        assert set(r['chairmen_given'].replace(' ', '').split(',')) == set(k for k in UNITS if k in r['chairmen_given'])
    for p, d in ppl.items():
        assert abs(sum(d['to'].values()) - d['total']) < 0.01 and len(d['to']) == d['n'], p
    three = D.one('money', 'employee_totals', kind='employee_total_three')
    assert int(three['people']) == len(ppl)
    assert abs(sum(d['total'] for d in ppl.values()) - D.num(three['usd'])) < 0.01
    return ppl, three


def givers_svg(u, ppl, width=362):
    BOXW, BOXH = 104, 36
    node = {'mast': (58, 24), 'moolenaar': (width - 58, 24), 'crawford': (width / 2, 236)}
    multi3 = sorted([p for p, d in ppl.items() if d['n'] == 3], key=lambda p: -ppl[p]['total'])
    multi2 = [p for p, d in ppl.items() if d['n'] == 2]
    single = {k: sorted([p for p, d in ppl.items() if d['n'] == 1 and k in d['to']], key=lambda p: -ppl[p]['total']) for k in UNITS}
    pos = {}
    cx = width / 2
    for i, p in enumerate(multi3):
        pos[p] = (cx - 26 + 52 * i, 118)
    for i, p in enumerate(multi2):
        a, b = [k for k in UNITS if k in ppl[p]['to']]
        pos[p] = ((node[a][0] + node[b][0]) / 2, 24 + 30 * i)
    # leaves sit far enough in that their amount labels stay inside the panel (look, Nov 30: "$15,000" crossed its border)
    slots = {'mast': [(50, 92), (76, 116), (50, 140), (84, 162), (54, 186)],
             'moolenaar': [(width - 50, 92), (width - 76, 116), (width - 50, 140), (width - 84, 162)],
             'crawford': [(80, 234), (56, 210), (100, 206)]}
    for k in UNITS:
        for i, p in enumerate(single[k]):
            pos[p] = slots[k][i]
    mxv = max(v for d in ppl.values() for v in d['to'].values())
    mxt = max(d['total'] for d in ppl.values())
    lines, dots, labs = [], [], []
    # draw others' lines first, his on top
    for hi in (False, True):
        for p, d in ppl.items():
            for k, v in d['to'].items():
                if (u == 'all' or k == u) != hi:
                    continue
                x1, y1 = pos[p]
                x2, y2 = node[k]
                w = max(1.1, 8.5 * v / mxv)
                col, op = (ANTH, 0.62 if u == 'all' else 0.9) if hi else (GREY_L, 0.9)
                mx_, my_ = (x1 + x2) / 2, (y1 + y2) / 2
                lines.append('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" stroke-opacity="%.2f" stroke-width="%.1f" stroke-linecap="round"/>' % (
                    x1, y1, mx_ + (cx - mx_) * 0.12, my_ + (150 - my_) * 0.12, x2, y2, col, op, w))
    for p, d in ppl.items():
        x, y = pos[p]
        r = 3.4 + 6.2 * math.sqrt(d['total'] / mxt)
        mine = u == 'all' or u in d['to']
        dots.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="%.1f"/>' % (
            x, y, r, ANTH if mine else '#FFFFFF', '#FFFFFF' if mine else GREY, 1.4 if mine else 1.2))
        if d['n'] == 1:
            dx = -r - 3 if x < cx else r + 3
            labs.append(T(x + dx, y + 3.2, usd(d['total']), 8.4, 600 if mine else 400, INKT if mine else GREY, 'end' if x < cx else 'start', halo=True))
    # call-outs for the people who gave to more than one
    for i, p in enumerate(multi3):
        x, y = pos[p]
        anchor = 'end' if i == 0 else 'start'
        dx = -14 if i == 0 else 14
        labs.append(T(x + dx, y + 20, usd(ppl[p]['total']), 11, 700, INKT, anchor, halo=True, family='Noto Serif'))
        labs.append(T(x + dx, y + 31, 'to all three', 8.6, 600, INK2, anchor, halo=True))
    for p in multi2:
        x, y = pos[p]
        a, b = [SHORT[k] for k in UNITS if k in ppl[p]['to']]
        labs.append(T(x, y + 22, usd(ppl[p]['total']), 11, 700, INKT, 'middle', halo=True, family='Noto Serif'))
        labs.append(T(x, y + 33, 'to %s and %s' % (a, b), 8.6, 600, INK2, 'middle', halo=True))
    boxes = []
    for k in UNITS:
        x, y = node[k]
        tk = D.total(k)
        me = k == u or u == 'all'
        boxes.append('<rect x="%.1f" y="%.1f" width="%d" height="%d" rx="7" fill="%s" stroke="%s" stroke-width="1.2"/>' % (
            x - BOXW / 2, y - BOXH / 2, BOXW, BOXH, INK if me else '#FFFFFF', INK if me else GREY_L))
        boxes.append(T(x, y - 3, SHORT[k], 11, 700, '#FFFFFF' if me else INKT, 'middle', family='Noto Serif'))
        boxes.append(T(x, y + 10.5, '%s · %s people' % (usd(tk['usd']), tk['people']), 8.6, 500, '#E8ECF1' if me else INK2, 'middle'))
    return svg(width, node['crawford'][1] + BOXH / 2 + 2, ''.join(lines) + ''.join(dots) + ''.join(boxes) + ''.join(labs))


def givers(u, ctx):
    ppl, three = _givers()
    m3 = sorted([ppl[p]['total'] for p in ppl if ppl[p]['n'] == 3], reverse=True)
    m2 = [p for p in ppl if ppl[p]['n'] == 2]
    NUM = {1: 'One', 2: 'Two', 3: 'Three', 4: 'Four'}
    if u == 'all':
        sh = 'each chairman'
        pair = [SHORT[k] for k in UNITS if k in ppl[m2[0]]['to']] if m2 else []
        # DESIGN_NOTE round 15: one finding (the givers overlap), no second clause after a semicolon
        # story readers 18 #12 and 19 #24 (round 20): the third giver's amount too
        # story readers 21 #15 and 22 #14 (round 23, rule 4): four lines and three amounts: the headline keeps the two who gave to all three;
        # the third giver's amount goes to the deck
        hl = '%s people gave to all three chairmen: %s' % (NUM[len(m3)], ' and '.join(usd(v) for v in m3))
    else:
        sh = SHORT[u]
        mine = [p for p, d in ppl.items() if u in d['to']]
        also = [p for p in mine if ppl[p]['n'] > 1]
        assert len(mine) == int(D.total(u)['people'])
        tail = 'also gave to both other chairmen' if all(ppl[p]['n'] == 3 for p in also) else 'also gave to another of the three chairmen'
        hl = '%d of the %d Anthropic employees who gave to %s %s' % (len(also), len(mine), sh, tail)
    win = re.search(r'dated (\w+ \d+) to (\w+ \d+), (\d{4}) \((\d+) people\)', three['words'])
    assert win
    wa = dfmt('%s-%02d-%02d' % (win.group(3), [m[:3] for m in MONTHS].index(win.group(1)[:3]) + 1, int(win.group(1).split()[1])), False)
    wb = dfmt('%s-%02d-%02d' % (win.group(3), [m[:3] for m in MONTHS].index(win.group(2)[:3]) + 1, int(win.group(2).split()[1])))
    if u == 'all':
        # reader 2 (Nov 30): split the window's sum so it meets the amounts of cards 7 and 10 (sums of the gift rows in the window)
        w0, w1 = '%s-%02d-%02d' % (win.group(3), [m[:3] for m in MONTHS].index(win.group(1)[:3]) + 1, int(win.group(1).split()[1])), \
                 '%s-%02d-%02d' % (win.group(3), [m[:3] for m in MONTHS].index(win.group(2)[:3]) + 1, int(win.group(2).split()[1]))
        split = [(SHORT[k], sum(v for d, v, *_ in D.gifts(k) if w0 <= d <= w1)) for k in UNITS]
        split = [(k, nm, v) for k, (nm, v) in zip(UNITS, split) if v] if len(split) == len(UNITS) else None
        assert split is not None
        split = [(k, nm, v) for k, nm, v in split if v]
        assert abs(sum(v for _, _, v in split) - D.num(three['window_usd'])) < 0.01
        # reader 3 (Nov 30): Moolenaar's $24,000 here sat beside card 10's $21,000 of May 16-20 unexplained: give the part of his own window
        # reader 4 (Nov 30): give each chairman's own window as his gift card gives it, and the rest of his part by date
        def part(k, nm, v):
            a, b, s, _n = M.densest_window(D.gifts(k))
            if w0 <= a and b <= w1:
                if abs(s - v) < 0.005:
                    return '%s %s on %s' % (nm, usd(v), M.span_text(a, b))
                rest = sorted({d for d, val, *_ in D.gifts(k) if w0 <= d <= w1 and not (a <= d <= b)})
                assert rest and abs(sum(val for d, val, *_ in D.gifts(k) if d in rest) - (v - s)) < 0.005
                return '%s %s on %s and %s on %s' % (nm, usd(s), M.span_text(a, b), usd(v - s), ', '.join(dfmt(d, False) for d in rest))
            return '%s %s' % (nm, usd(v))
        # reader 5 #10 (Nov 30): this card is about the people; the windows stay on the chairmen's gift cards
        n1 = len([p for p in ppl if ppl[p]['n'] == 1])
        assert len(m3) + len(m2) + n1 == int(three['people'])
        # reader 6 #3 (Nov 30): the $35,000 line to Crawford is one person's gift to his joint fundraising committee, still held
        jn = M.jfc_not_on_own()
        held_k = [k for k in UNITS if jn[k][2] > 0.005]
        assert held_k == ['crawford'], held_k
        big = max(ppl[p]['to'].get('crawford', 0) for p in ppl)
        assert abs(big - jn['crawford'][2]) < 0.005, (big, jn['crawford'])
        # reader 7 #4 (Nov 30): the term is glossed where a reader first needs it; reader 11 #5, DESIGN_NOTE round 12: that is now the
        # lead (cards_core.GLOSS_FIRST['jfc']), so the gloss is not repeated here
        deck = ('<b>%s from %s people</b> who listed Anthropic as employer or occupation went to the three chairmen or their joint fundraising '   # round 15: the rows' rule (number reader 14)
                'committees. %s gave to all three and %s, %s, to %s; the other %s gave to one chairman each. The thick line to %s, %s, went to his joint '
                'fundraising committee, which still held it on Oct. 14 (card %d).') % (
            usd(three['usd']), three['people'], NUM[len(m3)], {1: 'one', 2: 'two'}[len(m2)], ' and '.join(usd(ppl[p]['total']) for p in m2), ' and '.join(pair),
            {7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}.get(n1, C.word_n(n1)), SHORT['crawford'], usd(big),
            ctx.get('where', {}).get(('in_order', 'crawford'), 0))
    else:
        deck = ('The three chairmen together: <b>%s from %s people</b>, %s of it dated %s to %s. %s gave to all three (%s); %s to %s and %s (%s).') % (
            usd(three['usd']), three['people'], usd(three['window_usd']), wa, wb,
            NUM[len(m3)], ' and '.join(usd(v) for v in m3), {1: 'one', 2: 'two'}[len(m2)],
            SHORT[[k for k in UNITS if k in ppl[m2[0]]['to']][0]], SHORT[[k for k in UNITS if k in ppl[m2[0]]['to']][1]], usd(ppl[m2[0]]['total']))
    dot = ('<svg width="12" height="12"><circle cx="6" cy="6" r="5" fill="%s"/></svg>' % ANTH, 'one person, no name; dot size: that person’s total to the three')   # reader 8 #21: the line had wrapped one word
    if u == 'all':
        leg = legend([dot, ('<svg width="16" height="10"><line x1="1" y1="5" x2="15" y2="5" stroke="%s" stroke-opacity="0.62" stroke-width="3" stroke-linecap="round"/></svg>' % ANTH,
                            'gifts to a chairman, width by amount')])
    else:
        leg = legend([dot,
                      ('<svg width="16" height="10"><line x1="1" y1="5" x2="15" y2="5" stroke="%s" stroke-width="3" stroke-linecap="round"/></svg>' % ANTH, 'gifts to %s, width by amount' % sh),
                      ('<svg width="16" height="10"><line x1="1" y1="5" x2="15" y2="5" stroke="%s" stroke-width="3" stroke-linecap="round"/></svg>' % GREY_L, 'to the other two'),
                      ('<svg width="12" height="12"><circle cx="6" cy="6" r="4.6" fill="#FFFFFF" stroke="%s" stroke-width="1.2"/></svg>' % GREY, 'gave to the others, not to %s' % sh)])
    ev = [ppl[p]['evidence'] for p in ppl]
    zip_n = sum(1 for x in ev if x.startswith('same name and ZIP code'))
    agg = [x for x in ev if 'aggregate' in x]
    note = ('Gifts are joined to one person only on the same name and ZIP code (%d of the %d people)%s.' % (
        zip_n, len(ppl), '; one giver’s gifts at two addresses are counted as one person because the receiving committee reported one running total for both' if agg else ''))
    body = ('<div class="box" style="padding:10px 10px 8px">' + givers_svg(u, ppl) + leg +
            '<div class="note" style="margin:6px 4px 0">%s</div></div>' % note)
    return C.card(ctx, 'The same people', hl, body, deck, nxt=ctx.get('nxt'), src=MONEY_SRC)


# ================================================================== 4. the three side by side
def _reports_since_2025(u, side):
    return len({r['uuid'] for r in D.rows('lobbying', 'reports_naming_bills', unit=u, side=side, status='found') if r['year'] >= '2025'})


def _three_cells():
    """{kind: (group, label, {unit: (has, value, sub)})}, in display order."""
    out = collections.OrderedDict()

    def put(key, grp, lab, fn):
        out[key] = (grp, lab, {k: fn(k) for k in UNITS})

    def emp(k):
        t = D.total(k)
        return (True, usd(t['usd']), '#%s of %s' % (t['rank_house'], t['house_members']))
    put('emp', 'anthropic', 'Its employees’ gifts, House rank', emp)

    def ap(k):
        r = D.rows('money', 'anthropac', unit=k, kind='anthropac_gift', status='found')
        return (True, usd(sum(D.num(x['usd']) for x in r)), dfmt(r[0]['date'], False) + ', ' + r[0]['date'][:4]) if r else (False, 'none', '')
    put('anthropac', 'anthropic', 'AnthroPAC, its PAC', ap)

    def lob(k):
        r = D.one('money', 'lobbyist_gifts', unit=k, kind='lobbyist_total', side='anthropic')
        return (True, usd(r['usd']), '%s gifts' % r['items']) if D.num(r['usd']) else (False, 'none', '')
    put('lob_a', 'anthropic', 'Lobbyists at its firms', lob)

    def before(k):
        rt = D.rows('committees', 'testimony', unit=k, kind='roundtable', side='anthropic', status='found')
        if rt:
            return (True, 'Its CEO', 'closed roundtable, %s' % dfmt(rt[0]['date']))
        ts = D.rows('committees', 'testimony', unit=k, kind='testimony', side='anthropic', status='found')
        if ts:
            first = sorted(ts, key=lambda r: r['date'])[0]
            if 'co-founder' in first['words'].lower():
                return (True, 'Co-founder', 'testified %s' % dfmt(first['date']))
            if 'outside advisor' in first['words']:
                return (True, 'Outside adviser', 'his words; testified %s' % dfmt(first['date']))
            return (True, 'Testimony', dfmt(first['date']))
        return (False, 'none', '')
    put('before', 'anthropic', 'Before his committee', before)

    def ad(k):
        g = D.rows('ads', 'pfa_ads', unit=k, kind='google_ad', status='found')
        tv = D.rows('ads', 'pfa_ads', unit=k, kind='tv_buy', status='found')
        if not g and not tv:
            return (False, 'none', '')
        r = g[0] if g else tv[0]
        what = ' and '.join(x for x, y in (('Google', g), ('TV', tv)) if y)
        return (True, what, M.span_text(r['date'], r['end_date']).replace(', 2026', ''))
    put('ad', 'pfa', 'Its ad naming him', ad)

    def ari(k):
        r = D.rows('money', 'ari_pac', unit=k, kind='ari_pac_gift', status='found')
        return (True, usd(sum(D.num(x['usd']) for x in r)), dfmt(r[0]['date'], False) + ', ' + r[0]['date'][:4]) if r else (False, 'none', '')
    put('ari', 'network', 'ARI’s PAC', ari)

    def people(k):
        rs = [r for r in D.rows('committees', 'people', unit=k, side='network', status='found') if (r['end_date'] or r['date'])[:4] >= '2025']
        if not rs:
            return (False, 'none', '')
        kinds = collections.Counter({'fellow': 'fellow', 'adviser': 'adviser', 'left_for_network': 'ex-staff', 'former_aide_lobbyist': 'ex-aide'}.get(r['kind'], r['kind']) for r in rs)
        return (True, '%d %s' % (len(rs), 'person' if len(rs) == 1 else 'people'), ', '.join(('%d %s' % (n, w)) if n > 1 else w for w, n in kinds.items()))
    put('people', 'network', 'People tied to them on his staff or committee', people)

    def lob_n(k):
        r = D.one('money', 'lobbyist_gifts', unit=k, kind='lobbyist_total', side='network')
        return (True, usd(r['usd']), '%s gifts' % r['items']) if D.num(r['usd']) else (False, 'none', '')
    # the groups' firms' lobbyists are drawn on the every-side card; left out here to keep the grid to one screen

    def bills(k):
        a, n = _reports_since_2025(k, 'anthropic'), _reports_since_2025(k, 'nvidia')
        return (True, 'Anthropic %d' % a, 'Nvidia %d' % n)
    put('bills', 'both', 'Reports naming his bills, 2025 on', bills)

    def nv_emp(k):
        a = D.one('money', 'employee_gifts', unit=k, kind='employee_gift', side='nvidia')
        b = D.one('money', 'anthropac', unit=k, kind='company_pac:nvidia')
        assert a['status'] == 'none' and b['status'] == 'none'
        return (False, 'none', '')
    put('nv_emp', 'nvidia', 'Its employees and PAC', nv_emp)

    def nv_lob(k):
        r = D.one('money', 'lobbyist_gifts', unit=k, kind='lobbyist_total', side='nvidia')
        return (True, usd(r['usd']), '%s gift%s' % (r['items'], '' if r['items'] == '1' else 's')) if D.num(r['usd']) else (False, 'none', '')
    put('nv_lob', 'nvidia', 'Lobbyists at its firms', nv_lob)
    return out


GROUPS = {'anthropic': ('Anthropic', ANTH, ANTH_D, 'circle'), 'pfa': ('The group Anthropic gave $40 million', ANTH_D, ANTH_D, 'diamond'),
          'network': ('Groups Open Philanthropy has funded', NET, NET_D, 'square'), 'both': ('Both companies', INK, INK, 'doc'),
          'nvidia': ('Nvidia', NV, INK2, 'up')}


def three(u, ctx):
    sh = SHORT[u]
    cells = _three_cells()
    # the group Anthropic funds: its total from the rows
    fu = D.rows('ads', 'pfa_funding', kind='pfa_donor', side='anthropic', status='found')
    fund = sum(D.num(r['usd']) for r in fu)
    GROUPS['pfa'] = ('Public First Action, which Anthropic gave %s' % ('$%d million' % round(fund / 1e6)), ANTH_D, ANTH_D, 'diamond')
    allk = [k for k, (g, l, c) in cells.items() if all(c[x][0] for x in UNITS)]
    nonek = [k for k, (g, l, c) in cells.items() if not any(c[x][0] for x in UNITS)]
    only_has = [k for k, (g, l, c) in cells.items() if c[u][0] and not any(c[x][0] for x in UNITS if x != u)]
    only_lacks = [k for k, (g, l, c) in cells.items() if not c[u][0] and all(c[x][0] for x in UNITS if x != u)]
    words = {'emp': 'Anthropic’s employees', 'ari': 'ARI’s PAC'}
    paid_all = [words[k] for k in allk if k in words]
    assert 'nv_emp' in nonek and paid_all
    with_ad = [x for x in UNITS if cells['ad'][2][x][0]]
    if 'lob_a' in only_has:
        diff = 'only %s got gifts from Anthropic’s firms’ lobbyists' % sh
    elif 'anthropac' in only_lacks:
        diff = 'only %s got nothing from AnthroPAC' % sh
    elif u in with_ad and len(with_ad) < 3:
        diff = 'only %s were named in an ad' % ' and '.join(SHORT[x] for x in with_ad)
    else:
        diff = ''
    hl = '%s gave to all three' % ' and '.join(paid_all) + ('; ' + diff if diff else '')
    # grid
    h = ['<div class="m2g"><div class="h" style="text-align:left;padding-left:2px"></div>']
    for k in UNITS:
        h.append('<div class="h%s">%s<small>%s</small></div>' % (' f' if k == u else '', SHORT[k], D.WHO[k]['chair_short'].replace('the China committee', 'China committee')))
    last = None
    for key, (grp, lab, c) in cells.items():
        if grp != last:
            name, col, dcol, shp = GROUPS[grp]
            # reader 6 #27 (Nov 30): a side's heading carries a colour bar, not a data mark (the diamond means a lobbyist's gift elsewhere)
            ic = '<svg width="12" height="6" style="flex:none"><rect width="12" height="4" y="1" rx="1.5" fill="%s"/></svg>' % col
            h.append('<div class="g" style="color:%s">%s%s</div>' % (dcol, ic, e(name)))
            last = grp
        h.append('<div class="l">%s</div>' % e(lab))
        for k in UNITS:
            has, v, sub = c[k]
            cls = 'c' + ('' if has else ' no') + (' f' if k == u else '')
            h.append('<div class="%s">%s%s</div>' % (cls, e(v), '<small>%s</small>' % e(sub) if sub else ''))
    h.append('</div>')
    deck = ('Each kind of tie in the records.%s “None”: a search with a control found nothing.') % (
        ' Lobbyists at Nvidia’s firms gave to all three too; Nvidia’s employees and PAC to none.' if 'nv_lob' in allk else '')
    body = STYLE + '<div class="box" style="padding:7px 9px 4px">' + ''.join(h) + '</div>'
    return C.card(ctx, 'The three side by side', hl, body, deck, nxt=ctx.get('nxt'),
                  src='Sources: FEC reports to Oct. 14, 2026; Senate lobbying filings to Sept. 2026; House records; Google’s ads report; FCC station files.')


# ================================================================== 5. what the records do not show
def _next_dates(u):
    """Dated items still to come, from the rows: (date, title, what it will show, row ids)."""
    out = []
    ag = D.one('committees', 'summons', row_id='SU-20261117-agree')
    m = re.search(r'Huang on Dec (\d+), the general counsel on Dec (\d+)', ag['words'])
    assert m
    rein = D.one('committees', 'summons', row_id='SU-20261123-reinstated')
    out.append(('2026-12-%02d' % int(m.group(1)), 'Interviews of Huang and Nvidia’s general counsel',
                'closed-door; still to learn whether they take place', [ag['row_id'], rein['row_id']], 'Dec. %s–%s' % (m.group(1), m.group(2))))
    fec = D.one('money', 'not_public', kind='fec_post_general')
    held = [w for w in D.rows('money', 'where_it_went', unit=(UNITS if u == 'all' else u), kind='jfc_reach') if w['status'] == fec['status']]
    what = 'every committee here, %s to %s' % (dfmt(fec['date'], False), dfmt(fec['end_date'], False))
    if held:
        jfcs = sorted({re.search(r'given to ([A-Z][A-Z ]+?) by ', w['words']).group(1) for w in held})
        who = 'the joint committee’s' if u != 'all' else '%s’s' % ' and '.join(cname(j) for j in jfcs)
        what = 'from every committee; they will show where %s %s went' % (who, usd(sum(D.num(w['usd']) for w in held)))
    # reader 9 #16 (Nov 30): "the weeks after the general election" read wrongly, and the period also covers weeks before it: the period
    # as the row gives it, in the label
    out.append((fec['status'].split(':', 1)[1], 'FEC reports, %s–%s' % (dfmt(fec['date'], False).replace(' ', '\u00a0'), dfmt(fec['end_date'], False).replace(' ', '\u00a0')), what,
                [fec['row_id']] + [w['row_id'] for w in held], None))
    lb = D.rows('lobbying', 'none', kind='not_yet_public')
    st = {r['status'] for r in lb}
    assert len(st) == 1
    out.append((st.pop().split(':', 1)[1], 'Lobbying reports, Oct. to Dec. 2026', 'which bills they name', [r['row_id'] for r in lb], None))
    ld = D.one('money', 'not_public', kind='ld203_h2_2026')
    out.append((ld['status'].split(':', 1)[1], 'Lobbyists’ gift reports (LD-203)', 'their gifts, %s to %s' % (month_span([ld['date']]).split()[0], month_span([ld['end_date']])), [ld['row_id']], None))
    return sorted(out)


def _unshown(u):
    """What no record shows, for this chairman: (text, sub, row ids)."""
    out = [('Why anyone gave, or what was asked in return', 'A record shows a date and an amount, not a motive.', ['FAIR'])]
    rt = D.rows('committees', 'testimony', unit=u, kind='roundtable', side='anthropic', status='found')
    for r in rt:
        if 'no record of what was said' in r['words']:
            out.append(('What was said at the closed roundtable %s hosted with Anthropic’s chief executive, Dario Amodei, on %s' % (SHORT[u], dfmt(r['date'])),
                        'The House holds no record of it.', [r['row_id']]))
    for r in D.rows('committees', 'testimony', unit=u, kind='briefing', status='not_decidable'):
        out.append(('Who briefed his committee on the AI race with China on %s' % dfmt(r['date']), 'Its release names no company or person.', [r['row_id']]))
    for r in D.rows('committees', 'testimony', unit=u, kind='testimony', side='anthropic', status='found'):
        if 'does not say what the advice is' in r['words']:
            out.append(('What a witness at his committee’s hearing advises Anthropic on; he calls himself “an outside advisor to AI and cybersecurity companies, such as Anthropic”',
                        'His statement of %s does not say.' % dfmt(r['date']), [r['row_id']]))
    for r in D.rows('committees', 'people', unit=u, kind='former_aide_lobbyist', status='found'):
        if 'do not date' in r['words']:
            out.append(('When his former aide, now a lobbyist for Open Philanthropy’s action fund, worked in his office', 'The lobbying reports do not date it.', [r['row_id']]))
    fel = [r for r in D.rows('committees', 'people', unit=u, kind='fellow', status='found') if 'does not say who pays' in r['words'] and (r['end_date'] or '')[:4] >= '2025']
    if fel:
        out.append(('Who pays the Horizon fellow placed with his committee', 'The fellowship page does not say; the House pay records list no pay.', [r['row_id'] for r in fel]))
    if D.rows('ads', 'pfa_ads', unit=u, kind='google_ad', status='found'):
        f8 = D.one('ads', 'pfa_funding', row_id='AK-FU-08')
        assert f8['status'] == 'none'
        out.append(('Who else paid for the ad naming him', 'No record names a donor of Public First Action other than Anthropic.', [f8['row_id']]))
    st = D.one('ads', 'stakes', row_id='AK-ST-CS10')
    q = re.search(r'"([^"]+)"', st['words'].replace('""', '"')).group(1)
    last = ('Whether, as Anthropic said when it announced its first gift to Public First Action, the policies it backs are not “%s”' % q.replace('Nor are they ', ''),
            'The company’s statement; no record here tests it.', [st['row_id']])
    return out[:3] + [last]


def timeline_svg(items, read, width=362):
    """Dated items on one axis, call-outs alternating above and below it."""
    a, b = read, '2027-02-10'
    ax = TimeAxis(a, b, 8, width - 8)
    blocks = []
    for i, (d, title, what, ids, lab) in enumerate(items):
        x = ax.x(d)
        start = width - x >= 96
        mw = min(width - x - 4, 150) if start else 132
        lines = [(lab or (dfmt(d, False) if d[:4] == '2026' else dfmt(d)), 9.4, 700, ANTH_D, 'Inter')]
        lines += [(l, 9, 600, INKT, 'Inter') for l in wrap(title, 9, mw, True)]
        lines += [(l, 8.4, 400, INK2, 'Inter') for l in wrap(what, 8.4, mw)]
        h = sum(sz * 1.12 + 1.6 for _, sz, *_ in lines)
        blocks.append(dict(x=x, start=start, lines=lines, h=h, up=(i % 2 == 0)))
    top_h = max([bk['h'] for bk in blocks if bk['up']] + [0])
    base = top_h + 12
    low_y = base + 22
    parts = ['<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.4"/>' % (ax.x0, base, ax.x1, base, RULE)]
    for d in ax.months():
        # reader 6 #29 (Nov 30): an unlabelled month tick read as a stray mark, and labelled ones ran into the call-outs (round 7 look):
        # one tick, at the new year; each call-out carries its own date
        if d.month != 1:
            continue
        x = ax.x(d.isoformat())
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.8"/>' % (x, base - 3, x, base + 3, GREY))
        parts.append(T(x + 3, base + 12, '%s %d' % (MONTHS[0], d.year), 8.2, 400, GREY))
    bottom = base + 14
    for bk in blocks:
        x = bk['x']
        tx = x + 4 if bk['start'] else x - 4
        anchor = 'start' if bk['start'] else 'end'
        if bk['up']:
            y = base - 6 - bk['h']
            parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.8"/>' % (x, y + 2, x, base, GREY))
        else:
            y = low_y
            parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.8"/>' % (x, base, x, y + bk['h'] - 2, GREY))
            bottom = max(bottom, y + bk['h'])
        txt, hh = _label_block(tx, y, bk['lines'], anchor)
        parts.append(txt)
        parts.append(shape('diamond', x, base, 4.4, ANTH_D, '#FFFFFF', 1))
    return svg(width, bottom + 2, ''.join(parts))


def not_shown(u, ctx):
    sh = SHORT[u]
    items = _next_dates(u)
    uns = _unshown(u)
    read = '2026-11-30'
    assert 'Nov 30, 2026' in D.rows('lobbying', 'none', kind='not_yet_public')[0]['words']
    held = [w for w in D.rows('money', 'where_it_went', unit=u, kind='jfc_reach') if w['status'].startswith('not_public_until:')]
    rt = [x for x in uns if 'closed roundtable' in x[0]]
    if held:
        jfc = re.search(r'given to ([A-Z][A-Z ]+?) by ', held[0]['words']).group(1)
        hl = 'Where %s’s %s went will not be public until %s' % (cname(jfc), usd(sum(D.num(w['usd']) for w in held)), dfmt(held[0]['status'].split(':', 1)[1]))
    elif rt:
        hl = 'No record shows what was said when %s hosted Anthropic’s chief executive behind closed doors' % sh
    else:
        hl = 'The records give dates and amounts, not motives; %d more sets of filings are due by %s' % (
            len([i for i in items if 'report' in i[1].lower()]), dfmt(items[-1][0]))
    deck = 'What the records cannot answer, and what is still to come: each could add to, or change, what these cards show.'
    lis = ''.join('<li>%s<span>%s</span></li>' % (e(t), e(s)) for t, s, ids in uns)
    body = (STYLE + '<div class="box" style="padding:9px 12px 4px"><div class="sec" style="margin-bottom:2px">Not shown by any record</div><ul class="m2ns">%s</ul></div>' % lis +
            '<div class="box" style="padding:9px 10px 8px"><div class="sec" style="margin-left:2px">Not yet public when the records were read, %s</div>' % dfmt(read) +
            timeline_svg(items, read) + '</div>')
    return C.card(ctx, 'What the records do not show', hl, body, deck, nxt=ctx.get('nxt'),
                  src='Sources: FEC and lobbying-disclosure deadlines; the committees’ releases; House Committee Repository; the groups’ own pages.')


# ================================================================== 6. sources
_PRESS = ('nytimes.com', 'techspot.com', 'fortune.com', 'nbcnews.com', 'reuters.com', 'axios.com', 'abcnews', 'missionlocal', 'theregister',
          'datacenterdynamics.com', 'cnbc.com', 'apnews.com', 'semafor.com', 'politico.com', 'bloomberg.com', 'wsj.com', 'washingtonpost.com',
          # number reader 17 (round 18): sites that carry a news agency's or outlet's report (Axios on Yahoo Finance, AP on Global News,
          # Reuters on innoparkit and financetime); the rows read them for the report, so they count as news reports
          'finance.yahoo.com', 'globalnews.ca', 'innoparkit.com', 'financetime.org',
          'srnnews.com')   # round 24: SRN News carries Reuters' report of Aug 27, 2026 with its dateline (AK-FU-05)
RELAY_ROWS = ('AK-FU-05', 'ST-anthropic-iti-20260908', 'SU-20261117-ap', 'SU-202611-mast-spokesperson')
_ORGS = ('anthropic.com', 'publicfirstaction.us', 'horizonpublicservice.org', 'ari.us', 'cset.georgetown.edu', 'safe.ai', 'ifp.org',
         'cnas.org', 'majorityleader.gov')
SOURCES = [
    # (tag, title, what, matcher on a row's src + locator, period)
    ('FEC', 'FEC committee reports', 'each gift, PAC payment and campaign’s receipts', lambda s: 'raw/fec' in s or 'fec.gov' in s, 'to Oct. 14, 2026'),
    ('LDA', 'Senate lobbying filings (LD-2, LD-203)', 'bills each report names; lobbyists’ gifts', lambda s: 'raw/lda' in s or 'lda.gov' in s, 'to Sept. 2026'),
    ('BILL', 'Congress.gov bill records', 'sponsors, cosponsors, actions, votes', lambda s: 'billstatus' in s or 'raw/crec' in s or 'congrec' in s or 'raw/house/' in s, ''),
    ('HOUSE', 'House Committee Repository and pay records', 'hearings, witnesses, letters, staff pay', lambda s: 'house_docs' in s or 'raw/releases' in s or 'raw/sod' in s or 'raw/letters' in s or 'raw/official' in s or 'house.gov' in s, ''),
    ('FCC', 'FCC station political files', 'TV ad orders, invoices, disclosure forms', lambda s: 'fcc.gov' in s, ''),
    ('ADS', 'Google’s political-ads report', 'online ads: dates, spending, places', lambda s: 'raw/google' in s, ''),
    ('IRS', 'IRS returns (Form 990)', 'the groups’ officers and related bodies', lambda s: 'raw/irs' in s, ''),
    ('GRANT', 'Open Philanthropy’s grants index', 'its grants to the groups', lambda s: 'coefficientgiving.org' in s or 'grants_index' in s, ''),
    ('SEC', 'Company filings and prospectus', 'Nvidia’s 8-K and 10-Q; Anthropic’s prospectus', lambda s: 'raw/sec' in s, ''),
    ('X', 'X’s API', 'the chairmen’s and committees’ posts', lambda s: 'xapi' in s or 'x.com' in s, ''),
    ('PRESS', 'News reports', 'what reporters were told or found', lambda s: 'raw/news' in s or any(d in s for d in _PRESS), ''),
    ('ORGS', 'The organizations’ own pages', 'releases, team and fellows pages', lambda s: any(d in s for d in _ORGS), ''),
]


def _all_rows():
    out = []
    for st in ('money', 'lobbying', 'ads', 'committees'):
        d = os.path.join(D.ROWS_ROOT, D.STREAMS[st])
        for f in sorted(os.listdir(d)):
            if f.endswith('.tsv'):
                out += D.table(st, f[:-4])
    return out


def sources(u, ctx):
    allr = _all_rows()
    n = len(allr)
    counts = []
    for tag, title, what, fn, thr in SOURCES:
        c = sum(1 for r in allr if fn((r.get('src') or '') + ' ' + (r.get('locator') or '')))
        assert c > 0, 'no row rests on %s' % title
        counts.append(c)
    hl = 'Every number in these cards comes from one of %s rows, and each row names its source' % '{:,}'.format(n)
    deck = 'The records behind the cards and how many rows rest on each (a row can rest on more than one). The saved copies and the code are public.'
    lis = []
    for (tag, title, what, fn, thr), c in zip(SOURCES, counts):
        lis.append('<li><span class="t">%s</span><span class="w"><b>%s</b>%s<span>%s</span></span><span class="n">%s rows</span></li>' % (
            e(tag), e(title), (' <span style="display:inline;color:#77736A;font-size:9.4px">%s</span>' % e(thr)) if thr else '', e(what), '{:,}'.format(c)))
    body = (STYLE + '<div class="box" style="padding:6px 12px 4px"><ul class="m2s">%s</ul></div>' % ''.join(lis) +
            '<div class="m2repo"><div class="k">Data and code</div><div class="u">github.com/kevinnbass/huang-three-chairmen-ties</div>'
            '<code>python3 scripts/build_all.py</code><div class="s">One command rebuilds every row, number and card from the saved records.</div></div>')
    return C.card(ctx, 'Sources', hl, body, deck, nxt=ctx.get('nxt'),
                  src='Where a card quotes a news report, it says so and names it.')



# ================================================================== 7. closing: not shown, still to come, sources
def _followed():
    import cards_ties as CT          # round 14: the scope list of the policy groups, moved here from card 5
    return CT.FOLLOWED


def _n_followed():
    import cards_ties as CT
    w = CT._nw(CT.N_FOLLOWED)
    assert CT.FOLLOWED.startswith('The %s policy groups' % w), CT.FOLLOWED[:40]
    return w


def closing(u, ctx):
    items = _next_dates('all')
    read = '2026-11-30'
    assert 'Nov 30, 2026' in D.rows('lobbying', 'none', kind='not_yet_public')[0]['words']
    uns = []
    for k in UNITS:
        for r in D.rows('committees', 'testimony', unit=k, kind='roundtable', side='anthropic', status='found'):
            if 'no record of what was said' in r['words']:
                uns.append(('What was said at the closed roundtable %s hosted with Anthropic’s chief executive, Dario Amodei, on %s' % (SHORT[k], dfmt(r['date'])),
                            'the House holds no record of it.'))
    # reader 5 #14 (Nov 30): Nvidia's side and Crawford's briefing belong on this list too
    hm = D.one('committees', 'testimony', row_id='TS-mast-nvidia-meeting')
    assert 'The House Committee Repository has no event for it; its exact date is not in the saved records' in hm['words'] and hm['date'] == '2025-05-02'
    # reader 6 #22 (Nov 30): the meeting's row rests on Fortune and Reuters; cite both, as card 10 does
    assert 'Fortune reported' in hm['words'] and 'Reuters' in hm['words']
    uns.append(('What Huang told Mast’s committee at the closed meeting Fortune and Reuters reported (Fortune, %s)' % dfmt(hm['date']),
                'the House holds no record of it, and its exact date is not in the records.'))
    for k in UNITS:
        for r in D.rows('committees', 'testimony', unit=k, kind='briefing', status='not_decidable'):
            assert 'names no company or person' in r['words']
            uns.append(('Who briefed %s’s committee on the AI race with China on %s' % (SHORT[k], dfmt(r['date'])), 'its release names no company or person.'))
    st = D.one('ads', 'stakes', row_id='AK-ST-CS10')
    q = re.search(r'"([^"]+)"', st['words'].replace('""', '"')).group(1)
    # story readers 19 #26 and 22 #17 (round 23): the statement is quoted on the ads card beside Anthropic's other statement on these gifts;
    # here a pointer to it
    assert q.startswith('Nor are they ') and 'for the benefit of Anthropic as an AI developer' in q, q
    uns.append(('Anthropic’s statement, on its first gift to Public First Action, that the policies it backs are not for its own benefit as an AI developer (card %d)'
                % ctx.get('where', {}).get(('the_ads', 'all'), 5), 'no record here tests that.'))
    # story reader 23 #15 (round 24): the ads card ends on an open question that this list left out
    uns.append(('Whose money paid for Public First Action’s ads naming Mast and Moolenaar (card %d)' % ctx.get('where', {}).get(('the_ads', 'all'), 5),
                'the group need not name its donors, and Anthropic is the only donor any record names.'))
    filings = [i for i in items if 'report' in i[1].lower()]
    NW = {2: 'two', 3: 'three', 4: 'four', 5: 'five'}
    # reader 11 #26 (Nov 30): one finding in the headline; "dates and amounts, not motives" opens the deck
    # reader 16 #20 (round 17): the strip has the interviews too (not filings): the headline counts both, from the items
    iv = [i for i in items if i[1].startswith('Interviews')]
    assert len(iv) == 1 and len(items) == len(filings) + 1 and iv[0][4]
    hl = 'The %s interviews and %s sets of filings due by %s could change what these cards show' % (
        iv[0][4], NW.get(len(filings), len(filings)), dfmt(filings[-1][0]))
    # reader 6 #29 (Nov 30): the closing line floated between two boxes: it is the deck's first sentence
    # reader 7 #29 (Nov 30): "these" was unclear
    deck = ('The records give dates and amounts, not motives: who gave, who lobbied and who ran ads, and when. Below, what no record shows, '
            'and the filings still to come.')
    lis = ''.join('<li>%s: <span style="display:inline;font-size:10.2px">%s</span></li>' % (e(t), e(s_)) for t, s_ in uns)
    SHORTSRC = {'FEC': 'committee reports', 'LDA': 'LD-2, LD-203 filings', 'BILL': 'Congress.gov bills', 'HOUSE': 'committee records, pay',
                'FCC': 'station files', 'ADS': 'Google’s ads report', 'IRS': 'Form 990s', 'GRANT': 'Open Philanthropy’s grants',
                'SEC': 'filings, prospectus', 'X': 'posts and searches', 'PRESS': 'news reports', 'ORGS': 'the groups’ own pages'}
    allr = _all_rows()
    _press = [x for x in SOURCES if x[0] == 'PRESS'][0][3]
    _rel = [r for r in allr if r['row_id'] in RELAY_ROWS]
    assert len(_rel) == len(RELAY_ROWS) and all(_press((r.get('src') or '') + ' ' + (r.get('locator') or '')) for r in _rel), [r['row_id'] for r in _rel]
    chips = []
    # reader 7 #29 (Nov 30): the chips did not add up to the heading's count; say how many rows rest on none of the listed groups (other
    # rows, filing deadlines, saved readings, other pages: checked, not all are other rows)
    sl = lambda r: (r.get('src') or '') + ' ' + (r.get('locator') or '')
    n_other = sum(1 for r in allr if not any(fn(sl(r)) for _t, _ti, _w, fn, _th in SOURCES))
    assert 0 < n_other < len(allr)
    for tag, title, what, fn, thr in SOURCES:
        c = sum(1 for r in allr if fn((r.get('src') or '') + ' ' + (r.get('locator') or '')))
        assert c > 0, title
        chips.append('<span class="ch"><b>%s</b>%s<em>%s</em></span>' % (e(tag), e(SHORTSRC[tag]), '{:,}'.format(c)))
    css = ('<style>.m2ch{display:flex;flex-wrap:wrap;gap:4px 4px}'
           '.m2ch .ch{display:inline-flex;align-items:baseline;gap:3px;border:1px solid #E1DCD0;border-radius:5px;padding:1.5px 4px;font-size:8.6px;color:#141413;background:#FFFFFF}'
           '.m2ch .ch b{font-size:7.4px;letter-spacing:0.5px;color:#3B4A5E;background:#EEF1F4;border-radius:2px;padding:0.5px 3px}'
           '.m2ch .ch em{font-style:normal;font-size:8.2px;color:#77736A}</style>')
    body = (STYLE + css +
            '<div class="box" style="padding:8px 12px 2px"><div class="sec" style="margin-bottom:0">Not shown by any record</div><ul class="m2ns" style="font-size:10.2px">%s</ul></div>' % lis +
            '<div class="box" style="padding:8px 10px 6px"><div class="sec" style="margin-left:2px">Not yet public when the records were read, %s</div>' % dfmt(read) +
            timeline_svg(items, read) + '</div>' +
            ('<div class="box" style="padding:8px 10px 9px"><div class="sec" style="margin-bottom:5px">The %s records behind these cards (gifts, filings, posts, listings), by source</div><div class="cap" style="margin:-2px 0 5px">A record can cite several sources; %s rest on other records or on sources outside these %s groups (deadlines, saved readings, other pages).</div><div class="m2ch">%s</div>'
             '<div class="cap" style="margin:7px 2px 0;font-size:10.6px">%s</div>'
             '<div class="m2repo" style="margin-top:8px;padding:7px 11px 8px"><div class="k" style="font-size:8px">Data, code and the one command that rebuilds it all</div>'
             '<div class="u" style="margin-top:3px;font-size:11.2px">github.com/kevinnbass/huang-three-chairmen-ties</div>'
             '<code style="margin-top:5px;font-size:10.6px;padding:4px 8px">python3 scripts/build_all.py</code></div></div>') % ('{:,}'.format(len(allr)), '{:,}'.format(n_other), C.word_n(len(SOURCES)), ''.join(chips),
                 # readers 16 #20 and 17 #9 (round 18): the list is card 5's; here a pointer, with the number card 5 prints
                 e('The policy groups this post follows are the %s named on card %d, each funded by Open Philanthropy or its related '
                   'foundation, Good Ventures.' % (_n_followed(), ctx.get('where', {}).get(('circle', 'all'), 5)))))
    return C.card(ctx, 'Not shown, still to come, sources', hl, body, deck, nxt=ctx.get('nxt'),
                  src='Sources: the records listed; FEC and lobbying-disclosure deadlines.')

CARDS = [('where', where_it_went), ('sides', every_side), ('givers', givers), ('three', three), ('notshown', not_shown), ('sources', sources)]
# the single post: the forms build_cards.py uses
POST = [('sides-crawford', every_side, 'crawford'), ('sides-all', every_side_three, 'all'), ('givers-all', givers, 'all'), ('closing-all', closing, 'all')]
