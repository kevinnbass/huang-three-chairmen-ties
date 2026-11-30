"""Build the post's cards (one post of at most 20, all three chairmen) from the rows, then render them.

    python3 build_cards.py [--only fn1,fn2 or NN-fn-unit] [--no-render] [--final] [--out DIR] [--check | --write-manifest]

Writes <out>/post/NN-<card>-<unit>.html, <out>/post/png/*.png and <out>/story_post.tsv (n, card, unit, kicker, headline).
--units is kept for the matrix gate only (the chairmen whose rows the post shows).
--final refuses a card function that is missing or an event marked interim, and runs `gap-matrix gate` first (a chairman whose
completeness matrix has an unchecked row is refused).
"""
import argparse, csv, glob, importlib, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data as D

MODULES = ['cards_core', 'cards_story', 'cards_ties', 'cards_money2']

# One post of at most 20 cards: (card function, unit, teaser on the card BEFORE it, i.e. what this card is).
POST = [
    ('lead_three', 'all', None),
    ('summons', 'all', 'What the chairmen asked of Huang'),
    ('rivals', 'all', 'The two companies in this story'),
    # the givers who gave to more than one chairman, right after the rivals: it answers the lead at once and needs nothing from
    # card 4 (readers 4, 5, 6 each asked for it earlier; DESIGN_NOTE round 7)
    ('givers', 'all', 'Two people gave to all three'),
    # DESIGN_NOTE round 8: who paid folds into the ads card as a panel, so Crawford can have two cards and the post stays at 20
    # story readers 19 #5 and 20 #7 (round 21): the ads before the who-is-who: the ads' payer and ARI share a president, which gives the
    # reader the reason Open Philanthropy's circle belongs in the story; the circle card opens with that bridge
    ('the_ads', 'all', 'The ads, and who paid for them'),
    ('circle', 'all', 'Who is who: Open Philanthropy’s groups, and five people in both circles'),   # reader 15 #19 (round 16): follows card 5's headline   # reader 14 #4 (round 15): matches card 5's headline   # reader 10 #14; reader 12 #8: introduce Open Philanthropy
    # each chairman in the same order (reader 1, Nov 30): his gifts in order, his bills and the lobbying, his committee, its people
    ('in_order', 'mast', 'Mast: the gifts in order'),
    ('bill_lobbying', 'mast', 'Mast: his bills and the lobbying'),
    ('committee', 'mast', 'Mast: before his committee'),   # reader 4 #21: teaser = the card's own label
    ('in_order', 'moolenaar', 'Moolenaar: the gifts in order'),
    ('bill_lobbying', 'moolenaar', 'Moolenaar: his bills and the lobbying'),
    ('committee', 'moolenaar', 'Moolenaar: before his committee'),
    ('people', 'moolenaar', 'Moolenaar: his committee’s people'),
    ('in_order', 'crawford', 'Crawford: the gifts in order'),
    # story readers 19 #8 and 20 #9 (round 21): his lobbyists' gifts directly after his employees' gifts, so his money is together
    ('lobby_committee', 'crawford', 'Crawford: lobbyists’ gifts'),
    # reader 12 #6, DESIGN_NOTE round 13: his committee joins his bills card (as Mast's and Moolenaar's have one)
    ('bill_lobbying', 'crawford', 'Crawford: his bills and his committee'),
    ('said', 'all', 'What the three said'),
    ('meets', 'all', 'The three side by side'),
    ('every_side_three', 'all', 'Every side’s money, counted alike for the three'),   # round 22 (story reader 21 #3)
    ('closing', 'all', 'What the records do not show, and the sources'),
]
assert len(POST) <= 20
# the fairness line ("A person's gift is that person's own money. A record shows a date, not a motive.") on the lead, the two cards
# that set the money side by side, and the three timing charts, where a reader is most likely to read cause (reader 2, Nov 30: seven
# times was a refrain; reader 4, Nov 30: the timing charts need it; DESIGN_NOTE 5); closing: its headline says it.
# Reader 6 #28 (Nov 30): still a refrain on six cards: keep it on the lead and the three timing charts (and card 20's headline)
MONEY_CARDS = {'lead_three', 'in_order', 'every_side_three'}   # reader 10 #10: the same-rules money card carries the motive line too


def functions():
    fns = {}
    for m in MODULES:
        try:
            mod = importlib.import_module(m)
        except ModuleNotFoundError:
            continue
        for k, v in vars(mod).items():
            if callable(v) and getattr(v, '__module__', '') == m:
                fns.setdefault(k, v)
    return fns


def placeholder(u, ctx, name):
    import cards_core as C
    return C.card(ctx, 'Pending', 'Card “%s” is not built yet' % name, '', '', nxt=ctx.get('nxt'))


def build(only, out, final):
    fns = functions()
    if final:
        missing = sorted({f for f, _, _ in POST if f not in fns})
        if missing:
            sys.exit('refused: no card function for %s' % ', '.join(missing))
    N = len(POST)
    os.makedirs(os.path.join(out, 'post'), exist_ok=True)
    made, lines, heads = [], ['n\tcard\tunit\tkicker\theadline'], {}
    for i, (name, u, _) in enumerate(POST):
        nxt = POST[i + 1][2] if i + 1 < N else None
        tag = '%02d-%s-%s' % (i + 1, name, u)
        if only and name not in only and tag not in only:
            continue
        ctx = dict(unit=u, n=i + 1, N=N, nxt=nxt, fair=name in MONEY_CARDS or (name, u) in MONEY_CARDS,
                   where={(nm, un): j + 1 for j, (nm, un, _) in enumerate(POST)})   # a card that points to another gives its number
        res = fns[name](u, ctx) if name in fns else placeholder(u, ctx, name)
        f = os.path.join(out, 'post', tag + '.html')
        with open(f, 'w') as fh:
            fh.write(res['html'])
        made.append(f)
        heads[tag] = (name, res.get('headline', ''))
        lines.append('%d\t%s\t%s\t%s\t%s' % (i + 1, name, u, res.get('kicker', ''), res.get('headline', '')))
    if not only:
        with open(os.path.join(out, 'story_post.tsv'), 'w') as fh:
            fh.write('\n'.join(lines) + '\n')
        check_glosses(made)
        check_rules(made)
        check_quotes(made)
        check_round22(made)
        check_round23(made)
        check_headlines(made, heads)
    return made


def visible_text(path):
    import html as H, re
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'data:image/[^"]+', '', s)
    s = re.sub(r'<style.*?</style>', '', s, flags=re.S)
    return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', s)))


def check_glosses(made):
    """DESIGN_NOTE round 10: each term is spelled out once, on its first card (cards_core.GLOSS_FIRST), and no earlier card uses it."""
    import re
    import cards_core as C
    order = {(nm, un): j for j, (nm, un, _) in enumerate(POST)}
    by_tag = {os.path.basename(f)[:-5]: visible_text(f) for f in made}
    texts = [(j, by_tag['%02d-%s-%s' % (j + 1, nm, un)]) for (nm, un), j in sorted(order.items(), key=lambda kv: kv[1])]
    for term, first in C.GLOSS_FIRST.items():
        jf = order[first]
        longs = [j for j, t in texts if C.GLOSS_LONG[term].replace('’', "'") in t.replace('’', "'")]
        assert longs == [jf], 'gloss %s: its long form is on cards %s, not only on card %d' % (term, [j + 1 for j in longs], jf + 1)
        early = [j for j, t in texts if j < jf and re.search(C.GLOSS_TERM[term], t)]
        assert not early, 'gloss %s: cards %s use the term before card %d explains it' % (term, [j + 1 for j in early], jf + 1)


# DESIGN_NOTE round 12: the post's own rules as build checks, each with a control that must fail. A rule written only as a reminder
# was broken again by the next round's fix (round 11's "Nvidia's side, same count" put unlike sums side by side; card 19 kept
# "Anthropic's side gave" for employees' own money).
BANNED = [(r'Anthropic’s side gave|Anthropic gave', 'counts employees’ own money as the company’s: name the parts (card 19)'),
          (r'\bpressed\b|\bpushed for\b|\blobbied (?:for|against)\b', 'a lobbying report names a bill, not the side the lobbyist took')]


def _sentences(text):
    """Split on a sentence end (a stop, then a capital); "Nov. 22", "U.S. officials" and "$1.0 billion" stay whole."""
    import re
    return re.split(r'(?<=[.!?])\s+(?=[A-Z“])', text)


def named_hold(s, nl):
    """Story reader 18 #5 (round 19): the part of one side's lobbyists' money from lobbyists named for that company is printed only beside
    the other side's (each as "<named> of <total>", the total within 40 characters)."""
    import re
    from kit import usd
    # round 21: "<part> of <total>" (AnthroPAC's $3,500 equals Anthropic's named part, and "($3,500), and lobbyists ... ($6,000)" is no share)
    pat = lambda side: re.escape(usd(nl[side][1])) + r'\s+of\b[^.;]{0,40}?' + re.escape(usd(nl[side][0])) + r'\b'
    a, n = re.search(pat('anthropic'), s), re.search(pat('nvidia'), s)
    assert bool(a) == bool(n), 'named part of one side without the other in one sentence: "%s"' % s[:160]


def rules_hold(texts, ant, nvt, per=None, nl=None):
    """texts: {card tag: visible text}; per: {chairman: (Anthropic's side, Nvidia's side)} (DESIGN_NOTE round 16), checked on that
    chairman's own cards (tag ending -<chairman>; card 19's table prints both sides in every row). Raises AssertionError on the
    first broken rule."""
    import re
    from kit import usd
    for tag, txt in texts.items():
        for pat, why in BANNED:
            m = re.search(pat, txt)
            assert not m, '%s: "%s" (%s)' % (tag, m.group(0), why)
        for s in _sentences(txt):
            if nl:
                named_hold(s, nl)
            # like for like: Nvidia's side counted the same way is never printed without Anthropic's side counted the same way
            assert usd(nvt) not in s or usd(ant) in s, '%s: %s printed without %s in the same sentence: "%s"' % (tag, usd(nvt), usd(ant), s[:160])
            # the same for one chairman's figures, on his own cards, in a sentence that names Nvidia's side (small sums recur elsewhere)
            u = tag.rsplit('-', 1)[-1]
            if per and u in per and 'Nvidia’s side' in s:
                a_u, n_u = per[u]
                assert usd(n_u) not in s or usd(a_u) in s, '%s: %s printed without %s in the same sentence: "%s"' % (tag, usd(n_u), usd(a_u), s[:160])


# DESIGN_NOTE round 18 rule 1 (story reader 17 #3): "his own bill" beside a lobbying report only where a report named his bill by its
# own number in a quarter ending on or after he introduced it. Crawford's one report named the Senate's bill (S. 4615) for a quarter that
# ended before his House bill (H.R. 9624, Jul 9, 2026); the card had called it "Crawford's own bill".
OWN_BILL = r'(?<!counterpart of )\b(his|Mast’s|Moolenaar’s|Crawford’s) own bill\b'


def own_bill_units():
    import data as D
    ok = set()
    for r in D.rows('lobbying', 'reports_naming_bills', status='found'):
        pe = r['period'].split(' to ')[-1]
        if r['role'] == 'sponsor' and r['how_named'] == 'own number' and pe >= r['role_date']:
            ok.add(r['unit'])
    return ok


def own_bill_hold(texts, ok):
    import re
    names = {'Mast’s': 'mast', 'Moolenaar’s': 'moolenaar', 'Crawford’s': 'crawford'}
    for tag, txt in texts.items():
        for s in _sentences(txt):
            # a report and "his own bill" in one clause, the report naming it (a chart legend listing both is not a claim)
            for m in re.finditer(r'\breports?\b[^.;:]{0,80}\b(?:names?|named|naming)\b[^.;:]{0,60}?' + OWN_BILL + '|' + OWN_BILL.replace('(his|', '(?P<w2>his|')
                                 + r'[^.;:]{0,40}\b(?:named|cited)\b[^.;:]{0,40}\breports?\b', s, re.I):
                who = m.group(1) or m.group('w2')
                # round 23 (readers 20 #9, 22 #9: card 16's headline states that no report names his own bill): a negated claim ("No
                # lobbying report names ...", "... is named in no report") ties no report to the bill; the controls below keep both forms
                if re.search(r'\b(?:no|none of the|not one)\s+(?:\w+\s+){0,2}$', s[max(0, m.start() - 30):m.start()], re.I) or re.search(r'\bin no\b', m.group(0)):
                    continue
                u = names.get(who) or tag.rsplit('-', 1)[-1]
                assert u in ok, '%s: "%s" ties a report to %s own bill; no report names it by its own number in a quarter after he introduced it: "%s"' % (
                    tag, m.group(0)[:120], u, s[:160])


# Round 25 (number reader 24; story reader 24 #6): round 24's card 16 headline "No lobbying report named Crawford's own bill" said none
# while row LB-BL529 counts one Anthropic report (named_how "companion number": S. 4615, the Senate bill of the same title), the rule
# the cards use for every bill. A sentence denying that any report named a chairman's own bill is refused where his sponsor row counts
# a report, unless it says "by its (own) number" (true: none named H.R. 9624 by its number).
def own_bill_counted():
    import data as D
    n = {}
    for r in D.rows('lobbying', 'bills', kind='bill_role'):
        if r['role'] == 'sponsor':
            n[r['unit']] = n.get(r['unit'], 0) + sum(int(r[k] or 0) for k in ('reports_anthropic', 'reports_nvidia', 'reports_network'))
    return {u for u, v in n.items() if v > 0}


def own_bill_count_hold(texts, counted):
    import re
    names = {'Mast’s': 'mast', 'Moolenaar’s': 'moolenaar', 'Crawford’s': 'crawford'}
    neg = (r'\b(?:no|not one|none of the)\s+(?:[\w’]+\s+){0,4}reports?\b[^.;:]{0,60}?\b(?:names?|named|naming)\b[^.;:]{0,40}?'
           + OWN_BILL + r'(?P<rest>[^.;:]{0,80})')
    neg2 = OWN_BILL.replace('(his|', '(?P<w2>his|') + r'(?P<rest2>[^.;:]{0,40}\bin no\b[^.;:]{0,80})'
    for tag, txt in texts.items():
        for s in _sentences(txt):
            for m in list(re.finditer(neg, s, re.I)) + list(re.finditer(neg2, s, re.I)):
                d = m.groupdict()
                who = d.get('w2') or m.group(1)
                u = names.get(who) or tag.rsplit('-', 1)[-1]
                rest = d.get('rest') or d.get('rest2') or ''
                assert u not in counted or re.search(r'\bby its (?:own )?number\b', rest), (
                    '%s: "%s" says no report named %s own bill; the rows count %s (companion numbers included): say "by its number"'
                    % (tag, m.group(0)[:120], u, 'a report'))


def bill_rule_hold():
    """Story reader 25 #3 (round 26; DESIGN_NOTE round 26): the bills drawn on the three gift timelines follow one rule
    (events.timeline_bills: every bill of his that a lobbying report read here names), and cards_core.in_order asserts on every card
    that the bills drawn equal the bills those reports name. Control: the rule before round 26 ("a report for Anthropic or Nvidia
    names") must be refused, since it left Mast's H.R. 5300 off his timeline."""
    import csv as _csv
    import events as E, money_cards as M, cards_core as C, data as D
    where = {(r['card'], r['unit']): int(r['n']) for r in _csv.DictReader(open(os.path.join(HERE, 'story_post.tsv'), encoding='utf-8'), delimiter='\t')}
    cx = lambda u: {'where': where, 'unit': u, 'n': where[('in_order', u)], 'N': len({v for v in where.values()})}
    for u in D.UNITS:
        C.in_order(u, cx(u))
    orig = E.timeline_bills
    E.timeline_bills = lambda unit: M.chip_bills(unit)
    try:
        C.in_order('mast', cx('mast'))
    except AssertionError:
        pass
    else:
        raise AssertionError('bill_rule_hold: the control (the old rule) was not refused: the check proves nothing')
    finally:
        E.timeline_bills = orig


def earlier_bills_hold(texts):
    """Number reader 26 #3, #4 (round 27): one rule for the three bills cards and the three gift cards. Each bills card says, in the words of
    events.earlier_bills_sentence, every bill of its chairman that only reports before 2025 name (Mast's and Moolenaar's H.R. 8315; Crawford
    none); each gift card states its bill rule with its period, "of 2025-26". Controls: card 11 without its sentence, and a gift-card note
    without the period, must be refused."""
    import re, events as E, data as D
    texts = {k: re.sub(r'\s+', ' ', v) for k, v in texts.items()}
    for u in D.UNITS:
        sent = E.earlier_bills_sentence(u)
        bills = [t for tag, t in texts.items() if tag.startswith(tuple('%02d-bill_lobbying-%s' % (i, u) for i in range(1, 21)))]
        assert len(bills) == 1, (u, list(texts)[:3])
        if sent:
            assert re.sub(r'\s+', ' ', sent) in bills[0], '%s: the bills card leaves out its earlier bill: "%s"' % (u, sent)
        gifts = [t for tag, t in texts.items() if tag.startswith(tuple('%02d-in_order-%s' % (i, u) for i in range(1, 21)))]
        assert len(gifts) == 1 and 'every bill of his that a lobbying report of 2025–26 names' in gifts[0], '%s: the gift card states its bill rule without its period' % u


def one_meaning_hold(texts, amt):
    """Story readers 19 #14 and 20 #6 (round 21): the joint-committee money summed to the same amount as card 7's window, and readers merged
    the two. The joint-committee money is printed by its parts only; its sum may appear only on Mast's gift card, as that window's sum."""
    for tag, txt in texts.items():
        if amt in txt and not tag.endswith('in_order-mast'):
            raise AssertionError('%s prints %s, the joint-committee sum, which is also Mast\'s window sum: give its parts' % (tag, amt))


def check_rules(made):
    import cards_money2 as M2
    from kit import usd
    ant, nvt = M2.side_totals()
    per = {k: (M2.side_for(k)['ant'], M2.side_for(k)['nv']) for k in M2.UNITS}
    assert abs(sum(x for x, _ in per.values()) - ant) < 0.005 and abs(sum(y for _, y in per.values()) - nvt) < 0.005
    # controls first: each planted fault must be refused, or the check proves nothing
    planted = {'comparison': 'Gifts: $134,250. Nvidia’s side, same count: %s (card 19).' % usd(nvt),
               'one chairman-mast': 'Employees gave him $57,000. Nvidia’s side, to %s (lobbyists at firms it hired).' % usd(per['mast'][1]),
               'side gave': 'Counted the same way, Anthropic’s side gave %s; Nvidia’s side, %s' % (usd(ant), usd(nvt)),
               'pressed': 'Anthropic supports it and Nvidia opposes it, and their lobbyists pressed those positions.'}
    for name, txt in planted.items():
        try:
            rules_hold({'control ' + name: txt}, ant, nvt, per)
        except AssertionError:
            continue
        sys.exit('check_rules: the control "%s" was not refused' % name)
    rules_hold({'control clean': 'With AnthroPAC: %s; Nvidia’s side, counted the same way: %s (card 19).' % (usd(ant), usd(nvt))}, ant, nvt, per)
    rules_hold({'control clean one-mast': 'Anthropic’s side comes to %s for him; Nvidia’s side, to %s.' % (usd(per['mast'][0]), usd(per['mast'][1]))}, ant, nvt, per)
    nl = M2.named_lobby()
    try:
        rules_hold({'control named': 'Lobbyists named for Anthropic gave %s of its %s.' % (usd(nl['anthropic'][1]), usd(nl['anthropic'][0]))}, ant, nvt, per, nl)
    except AssertionError:
        pass
    else:
        sys.exit('check_rules: the control "named" was not refused')
    rules_hold({'control clean named': M2.named_sentence()}, ant, nvt, per, nl)
    rules_hold({os.path.basename(f)[:-5]: visible_text(f) for f in made}, ant, nvt, per, nl)
    ok = own_bill_units()
    assert ok == {'mast', 'moolenaar'}, ok
    try:
        own_bill_hold({'control-crawford': 'One Anthropic lobbying report named Crawford’s own bill, and no witness came from either company.'}, ok)
    except AssertionError:
        pass
    else:
        sys.exit('check_rules: the control "own bill" (Crawford) was not refused')
    for name, txt in (('crawford-b', 'Crawford’s own bill was named in one Anthropic report.'),):
        try:
            own_bill_hold({'control-' + name: txt}, ok)
        except AssertionError:
            continue
        sys.exit('check_rules: the control "own bill" (%s) was not refused' % name)
    own_bill_hold({'control-negated': 'No lobbying report names Crawford’s own bill, the yearly intelligence authorization, by its own number.'}, ok)
    own_bill_hold({'control-mast': 'Anthropic’s reports named his own bill in 14 quarters.',
                   'control-crawford3': 'vote in his own committee for his own bill; Anthropic lobbying reports naming his bills',
                   'control-crawford2': 'Senate counterpart of his own bill: S. 4615 (one report).'}, ok)
    own_bill_hold({os.path.basename(f)[:-5]: visible_text(f) for f in made}, ok)
    cnt = own_bill_counted()
    assert 'crawford' in cnt, cnt
    for name, txt in (('r24-headline', 'No lobbying report named Crawford’s own bill, the yearly intelligence authorization'),
                      ('in-no', 'Crawford’s own bill was named in no lobbying report.')):
        try:
            own_bill_count_hold({'control-' + name: txt}, cnt)
        except AssertionError:
            continue
        sys.exit('check_rules: the control "own bill count" (%s) was not refused' % name)
    own_bill_count_hold({'control-by-number': 'No report for Anthropic or Nvidia named Crawford’s own bill by its number; one Anthropic report named its Senate counterpart.'}, cnt)
    own_bill_count_hold({os.path.basename(f)[:-5]: visible_text(f) for f in made}, cnt)
    bill_rule_hold()
    _tx = {os.path.basename(f)[:-5]: visible_text(f) for f in made}
    if len([t for t in _tx if '-bill_lobbying-' in t or '-in_order-' in t]) == 6:
        earlier_bills_hold(_tx)
        for name, bad in (('card 11 without its 2024 bill', {k: (v.replace('In 2024 he was an original cosponsor', 'In 2024 he') if '-bill_lobbying-moolenaar' in k else v) for k, v in _tx.items()}),
                          ('a gift card without the period', {k: (v.replace(' of 2025–26 names', ' names') if '-in_order-mast' in k else v) for k, v in _tx.items()})):
            try:
                earlier_bills_hold(bad)
            except AssertionError:
                continue
            sys.exit('check_rules: the control "earlier bills" (%s) was not refused' % name)
    import money_cards as M
    jg = usd(sum(v[0] for v in M.jfc_not_on_own().values()))
    try:
        one_meaning_hold({'control-01-lead_three-all': '%s came through joint fundraising committees.' % jg}, jg)
    except AssertionError:
        pass
    else:
        sys.exit('check_rules: the control "one meaning" was not refused')
    one_meaning_hold({'control-07-in_order-mast': '%s of the $57,000 came in 13 days.' % jg}, jg)
    one_meaning_hold({os.path.basename(f)[:-5]: visible_text(f) for f in made}, jg)


# DESIGN_NOTE round 14: a statement is printed in its speaker's words. Every span a card prints inside curly quotation marks must be
# found verbatim in a row: its quote column (parts split on " || "), a "passage:" in its locator, a span quoted inside its words, or one of
# the verbatim title columns the bill rows copy from the bill status files (title, official_title, senate_companions). An ellipsis or
# a bracketed insertion splits a span into parts, each checked; parts under 3 characters are not checked. Story reader 13 found card
# 12's "the government should control powerful AI" where Clark wrote "control the proliferation of powerful AI systems".
QUOTE_TITLE_COLS = ('title', 'official_title', 'senate_companions')


def _qnorm(s):
    import re
    s = s.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"').replace('\u00a0', ' ')
    return re.sub(r'\s+', ' ', s).strip()


def quote_haystack():
    import re
    import data as D
    hay = []
    for stream, sub in D.STREAMS.items():
        for p in sorted(glob.glob(os.path.join(D.ROWS_ROOT, sub, '*.tsv'))):
            with open(p, encoding='utf-8', newline='') as fh:
                for r in csv.DictReader(fh, delimiter='\t'):
                    hay += [_qnorm(x) for x in (r.get('quote') or '').split('||') if x.strip()]
                    hay += [_qnorm(m.group(1)) for m in re.finditer(r'passage:\s*(.+?)(?=\s*;\s*passage:|$)', r.get('locator') or '')]
                    hay += [_qnorm(m.group(1) or m.group(2)) for m in re.finditer(r'"([^"]{3,})"|“([^”]{3,})”', r.get('words') or '')]
                    hay += [_qnorm(r[c]) for c in QUOTE_TITLE_COLS if r.get(c)]
    return '\n'.join(hay)


def quotes_hold(texts, hay):
    """texts: {card tag: visible text}. Raises AssertionError on the first quoted part no row holds verbatim."""
    import re
    for tag, txt in texts.items():
        for m in re.finditer(r'“([^”]+)”', txt):
            for part in re.split(r'…|\.\.\.|\[[^\]]*\]', m.group(1)):
                pn = _qnorm(part).strip(' ,;:')
                if len(pn.rstrip('.')) < 3:
                    continue
                assert pn.rstrip('.') in hay, '%s: quoted “%s” is in no row (quote, passage, quoted words or title)' % (tag, pn[:120])
            # DESIGN_NOTE round 22 rule 3 (story reader 20 #5): one speaker's words inside the marks; a reporter's participle clause after
            # them ("..., declining to disclose ...") is the reporter's, never inside a speaker's quotation
            rc = re.search(r',\s*(declining|adding|saying|noting|citing|according)\b', m.group(1))
            assert not rc, '%s: quoted “%s” holds a reporter’s clause (“%s”): quote only the speaker’s words' % (tag, m.group(1)[:100], rc.group(0))


def check_quotes(made):
    hay = quote_haystack()
    # control first: Clark's clause as round 13 paraphrased it must be refused, the clause as he wrote it must pass
    try:
        quotes_hold({'control altered': 'Clark told the committee “the government should control powerful AI by maintaining and '
                                        'strengthening export controls”.'}, hay)
    except AssertionError:
        pass
    else:
        sys.exit('check_quotes: the control (an altered quotation) was not refused')
    quotes_hold({'control clean': 'He wrote “the U.S. government should control the proliferation of powerful AI systems by maintaining '
                                  'and strengthening export controls of advanced semiconductors to China”.'}, hay)
    # round 22 control: card 5's Reuters sentence as it stood before round 21 (the reporter's clause inside the spokesperson's quotation)
    try:
        quotes_hold({'control reporter clause': 'Reuters wrote that a spokesperson said its money “comes from a broad coalition of donors, '
                                                'declining to disclose the rest of them”.'}, hay)
    except AssertionError:
        pass
    else:
        sys.exit('check_quotes: the control (a reporter’s clause inside a quotation) was not refused')
    quotes_hold({os.path.basename(f)[:-5]: visible_text(f) for f in made}, hay)


# DESIGN_NOTE round 22 (readers 17-21): three kinds of wording came back after each fix: a source described by a subject it does not give,
# two words for one thing (or one for two), and a reporter's words inside a speaker's quotation (in quotes_hold). Rule 1: one printed
# term per concept; the variants below are refused outside quotation marks (card 18's narrow table cell keeps "CEO").
TERM_VARIANTS = [(r'\bemployer or job\b', 'employer or occupation'), (r'\bspokesman\b', 'spokesperson'), (r'\bFunds\*', 'Funds²'),
                 (r'\bjoint fund\b', 'joint fundraising committee (a table cell: joint committee)'),
                 (r'\b(?:came|went) through (?:his |the )?joint\b', 'went to joint fundraising committees'),
                 (r'\bappearing before\b', 'testified (a hearing), or a closed meeting or roundtable'),
                 (r'\bCEO\b', 'chief executive'),
                 # round 28 (number reader 27): some of the funder's awards ended long ago (FLI's last in 2020; CAIS's an exit grant in
                 # 2023), so its funding of the policy groups is told in the perfect tense; Anthropic's of its one group stays present
                 (r'\b(?:Open Philanthropy|Good Ventures)(?:, a grant-maker,)? funds\b', 'has funded'),
                 (r'\b[Gg]roups it funds\b', 'the policy groups it has funded')]
TERM_OK = {r'\bCEO\b': {'18-meets-all'}}
# Rule 2: a hearing is described by its own title (in quotation marks, which quotes_hold ties to a row), never by a typed subject
# ("two 2026 hearings of his committee on Chinese labs ..." called both hearings by a subject neither had: round 20)
DESCRIBE = r'\bhearings?\s+(?:of\s+(?:his|its|the)\s+committee\s+)?(?:on|about)\b'


def _unquoted(t):
    import re
    return re.sub(r'“[^”]*”', '“”', t)


def terms_hold(texts):
    import re
    for tag, txt in texts.items():
        u = _unquoted(txt)
        for pat, want in TERM_VARIANTS:
            m = re.search(pat, u)
            assert not m or tag in TERM_OK.get(pat, ()), '%s: "%s" (the post prints: %s)' % (tag, m.group(0), want)
        for m in re.finditer(DESCRIBE, u):
            # a hearing someone asked for (a letter "urging a hearing on ...") is the letter's request, not a held hearing's subject
            if re.search(r'\b(urg\w*|ask\w*|call\w* for|convene|request\w*)\s+(?:\w+\s+){0,3}$', u[max(0, m.start() - 40):m.start()]):
                continue
            raise AssertionError('%s: "%s" describes a hearing by a subject; give its title from the row' % (tag, u[max(0, m.start() - 40):m.end() + 40]))


# Rule 2b (story reader 21 #16): every "card N" a card prints is computed from POST. A typed number went stale when round 21 reordered
# cards. The builders' string literals are scanned (docstrings and assert statements aside): none may hold "card <digit>".
BUILDERS = ('cards_core.py', 'cards_story.py', 'cards_ties.py', 'cards_money2.py', 'kit.py', 'events.py', 'money_cards.py', 'data.py')
TYPED_REF = r'\bcards?(?:\s|&nbsp;|\u00a0)+\d'


def typed_refs(sources):
    """sources: {name: python source}. Returns [(name, line, text)] of string literals holding a typed card number."""
    import ast, re
    out = []
    for name, src in sources.items():
        tree = ast.parse(src)
        skip = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body and isinstance(node.body[0], ast.Expr) \
                    and isinstance(node.body[0].value, ast.Constant):
                skip.add(id(node.body[0].value))
            if isinstance(node, ast.Assert):
                skip.update(id(x) for x in ast.walk(node))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip and re.search(TYPED_REF, node.value):
                out.append((name, node.lineno, node.value[:80]))
    return out


# Round 23 (story reader 22 #8): round 22 named the firms' own PACs on cards 1, 7 and 19, but card 15 still credited Mast's $13,625
# (which holds $3,500 from Brownstein's PAC) to "lobbyists at firms Nvidia hired". A sentence that prints such a sum and calls its givers
# "lobbyists at firms" (or "a lobbyist at a firm") without the PACs is refused.
def firm_pac_hold(texts, amounts):
    import re
    for tag, txt in texts.items():
        for sent in re.split(r'(?<=[.;])\s+', _unquoted(txt)):
            if not re.search(r'\blobbyists? at (?:a |the )?firms?\b', sent, re.I) or re.search(r'PACs? of (?:the )?firms|firm PACs|lobbyists and PACs', sent, re.I):
                continue
            for amt, side_re in amounts:
                assert not (re.search(re.escape(amt) + r'(?![\d,])', sent) and re.search(side_re, sent)), \
                    '%s: "%s" counts a firm PAC\'s gift as a lobbyist\'s: "%s" (the post prints: lobbyists and PACs of firms)' % (tag, amt, sent[:160])


def check_round23(made):
    import cards_money2 as M2
    amounts = M2.firm_pac_amounts()
    try:
        firm_pac_hold({'control card 15 r22': 'Lobbyists at firms Nvidia hired gave him $1,000, Mast $13,625 and Moolenaar $2,875 (card 19).'}, amounts)
    except AssertionError:
        pass
    else:
        sys.exit('check_round23: the control (card 15\'s round-22 sentence) was not refused')
    firm_pac_hold({'control clean': 'Lobbyists and PACs of firms Nvidia hired gave him $1,000, Mast $13,625 and Moolenaar $2,875 (card 19).'}, amounts)
    firm_pac_hold({os.path.basename(f)[:-5]: visible_text(f) for f in made}, amounts)


def check_round22(made):
    texts = {os.path.basename(f)[:-5]: visible_text(f) for f in made}
    for name, txt in (('employer or job', 'Givers listing Anthropic as employer or job.'), ('CEO', 'Anthropic’s CEO met his committee.'),
                      ('describe', 'He named Anthropic at two 2026 hearings of his committee on Chinese labs copying models.'),
                      ('came through', 'Mast’s $17,000 came through joint fundraising committees.'),
                      ('present tense', 'ARI, a policy group Open Philanthropy funds, wrote to him.'),
                      ('groups it funds', 'purple: Open Philanthropy and the groups it funds.')):
        try:
            terms_hold({'control-' + name: txt})
        except AssertionError:
            continue
        sys.exit('check_round22: the control "%s" was not refused' % name)
    terms_hold({'control-clean': 'Anthropic’s chief executive met it; Buchanan, who called it “the CEO of risk”, testified at a hearing titled “X”; '
                                 'a letter urging a hearing on chip smuggling; Anthropic, and the group it funds; ARI, a policy group Open '
                                 'Philanthropy has funded; the action funds.',
                '18-meets-all': 'CEO, Mar. 2025'})
    terms_hold(texts)
    if not typed_refs({'control.py': 'x = 1\ny = "see card 5 for the rest"\n'}):
        sys.exit('check_round22: the control (a typed card number) was not refused')
    bad = typed_refs({n: open(os.path.join(HERE, n), encoding='utf-8').read() for n in BUILDERS if os.path.exists(os.path.join(HERE, n))})
    assert not bad, 'typed card numbers in builder strings (compute them from POST): %s' % bad[:6]


# DESIGN_NOTE round 15 (readers 11-14): a headline states one finding. A second clause after a semicolon is allowed only where it is the
# other side of the same comparison (card 19); a headline does not repeat the card's pull quote (six words in a row); its line count at
# 3x is reported by render.py (at most 4). Each text rule has a control that must be refused.
SEMI_OK = {'every_side_three'}


def headlines_hold(heads, pulls):
    """heads: {tag: (card function, headline)}; pulls: {tag: pull-quote text}. Raises AssertionError on the first broken rule."""
    import re
    for tag, (name, hl) in heads.items():
        # the other side of the same comparison: card 19, or a second clause that opens with the other company (card 8: "...; Nvidia's ...")
        other = all(re.match(r'(Nvidia|Anthropic)’s\b', c.strip()) for c in hl.split(';')[1:])
        assert ';' not in hl or name in SEMI_OK or other, '%s: headline has a second clause after a semicolon: "%s"' % (tag, hl[:120])
        w = re.findall(r"[\w’'-]+", _qnorm(hl).lower())
        q = ' %s ' % ' '.join(re.findall(r"[\w’'-]+", _qnorm(pulls.get(tag, '')).lower()))
        for i in range(len(w) - 5):
            assert ' %s ' % ' '.join(w[i:i + 6]) not in q, '%s: headline repeats the pull quote: "%s"' % (tag, ' '.join(w[i:i + 6]))


def check_headlines(made, heads):
    import re, html as H
    pulls = {}
    for f in made:
        s = open(f, encoding='utf-8').read()
        pulls[os.path.basename(f)[:-5]] = ' '.join(H.unescape(re.sub(r'<[^>]+>', ' ', m)) for m in re.findall(r'<div class="q[^"]*"[^>]*>(.*?)</div>', s, re.S))
    planted = {'semicolon': ({'c': ('circle', 'Open Philanthropy funds the groups; five people have roles on both sides')}, {}),
               'pull quote': ({'c': ('committee', 'Clark came to recommend “maintaining and strengthening export controls of advanced semiconductors”')},
                              {'c': 'by maintaining and strengthening export controls of advanced semiconductors to China'})}
    for nm, (h, p) in planted.items():
        try:
            headlines_hold(h, p)
        except AssertionError:
            continue
        sys.exit('check_headlines: the control "%s" was not refused' % nm)
    headlines_hold({'c': ('every_side_three', '$1 from one side; $2 from the other'),
                    'd': ('bill_lobbying', 'Anthropic’s lobbyists named it in 8 reports; Nvidia’s named it in 6')}, {})
    headlines_hold(heads, pulls)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--units', default='mast,moolenaar,crawford')
    ap.add_argument('--only', default='')
    ap.add_argument('--no-render', action='store_true')
    ap.add_argument('--final', action='store_true')
    ap.add_argument('--out', default=os.path.join(HERE, 'out'))
    ap.add_argument('--check', action='store_true', help='rebuild in a temporary folder; exit 1 unless every card equals html_sha256.tsv')
    ap.add_argument('--write-manifest', action='store_true', help='write html_sha256.tsv and story_post.tsv from a fresh build')
    a = ap.parse_args()
    units = [x for x in a.units.split(',') if x]
    if a.final:
        proj = os.path.dirname(HERE)
        if shutil.which('gap-matrix') and os.path.exists(os.path.join(proj, '.gap-matrix.toml')):
            r = subprocess.run(['gap-matrix', 'gate', '--project', proj] + sum([['--unit', u] for u in units], []))
            if r.returncode:
                sys.exit('refused: gap-matrix gate exit %d' % r.returncode)
        else:
            # the published repository: the completeness matrix as built (matrix/gap_matrix.tsv) must have no unchecked row
            mp = os.path.join(proj, 'matrix', 'gap_matrix.tsv')
            if not os.path.exists(mp):
                sys.exit('refused: no completeness matrix at %s' % mp)
            with open(mp, newline='') as f:
                bad = [r for r in csv.DictReader(f, delimiter='\t') if r['status'] == 'unchecked' and r['key'] in units]
            if bad:
                sys.exit('refused: %d unchecked rows in %s' % (len(bad), mp))
    only = set(x for x in a.only.split(',') if x)
    if a.check or a.write_manifest:
        # build into a temporary folder and compare with the shipped list of cards and the shipped fingerprints of their pages
        # (embedded frame images set aside: their bytes change with the pillow version)
        import hashlib, re, tempfile
        with tempfile.TemporaryDirectory(prefix='nv13cards-') as tmp:
            return check_or_write(a, tmp, hashlib, re)
    made = build(only, a.out, a.final)
    print('built %d cards' % len(made))
    if not a.no_render and made:
        from render import render
        render(os.path.join(a.out, 'post', 'png'), sorted(made))


def check_or_write(a, tmp, hashlib, re):
    if True:
        made = build(set(), tmp, a.final)
        fp = {os.path.basename(f): hashlib.sha256(re.sub(r'data:image/png;base64,[A-Za-z0-9+/=]+', 'data:image/png;base64,',
                                                         open(f).read()).encode()).hexdigest() for f in made}
        man, st = os.path.join(HERE, 'html_sha256.tsv'), os.path.join(HERE, 'story_post.tsv')
        if a.write_manifest:
            with open(man, 'w') as fh:
                fh.write(''.join('%s\t%s\n' % (h, n) for n, h in sorted(fp.items())))
            import shutil as _sh
            _sh.copyfile(os.path.join(tmp, 'story_post.tsv'), st)
            print('wrote %s and %s (%d cards)' % (man, st, len(fp)))
            return
        want = dict(l.rstrip('\n').split('\t')[::-1] for l in open(man))
        bad = sorted(n for n in set(want) | set(fp) if want.get(n) != fp.get(n))
        same_story = open(os.path.join(tmp, 'story_post.tsv')).read() == open(st).read()
        if bad or not same_story:
            sys.exit('check: %d cards differ (%s); story list %s' % (len(bad), ', '.join(bad[:5]), 'same' if same_story else 'differs'))
        print('check: %d cards rebuilt equal the shipped fingerprints; story list equal' % len(fp))


if __name__ == '__main__':
    main()
