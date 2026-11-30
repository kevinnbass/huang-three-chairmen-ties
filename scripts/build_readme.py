"""Write README.md from docs/README.template.md, filling every number, table and quoted line from the tables in research/.

Run: python3 scripts/build_readme.py           writes README.md
     python3 scripts/build_readme.py --check   exit 1 if README.md differs from what the template and the tables give
Standard library only. To change the README's prose, edit docs/README.template.md and run this script; never edit README.md itself.

Placeholders in the template:
  {{N:key}}  a value of research/nv13_numbers.csv as it stands       {{M:key}}  the same as money, $57,000 or $7.1M
  {{U:key}}  the same as exact dollars, $5,097,731.89                  {{W:key}}  the same as a word (one ... twelve)
  {{C:key}}  the same as a whole number with commas, 1,316            {{D:key}}  a date of the table as Jul 7, 2026
  {{TIE:CT01}}, {{KEY:ifp}}, {{STAKE:CS09}}  the words of a row of nv13_ties.csv, nv13_key.csv or nv13_stake.csv
  {{TABLE:short}}, {{TABLE:employees}}, {{TABLE:lobbyists}}, {{TABLE:stake}}, {{TABLE:key}}  tables built from those files
  {{TABLE:cards}}  the post's cards, from cards/story_post.tsv
  {{CARDS:images}}  the same cards as images in the post's order, each linked to its PNG in cards/png/"""
import csv, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; R = ROOT / 'research'
csv.field_size_limit(10**9)
THREE = ['mast', 'moolenaar', 'crawford']
WORD = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten', 11: 'eleven', 12: 'twelve'}
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def table(name):
    return list(csv.DictReader(open(R / name, newline='', encoding='utf-8')))


def money(v):
    v = float(v)
    if v >= 1e6: return f'${v / 1e6:,.1f}M' if v < 100e6 else f'${v / 1e6:,.0f}M'
    return f'${v:,.0f}'


def usd(v):
    v = float(v)
    return f'${v:,.2f}' if round(v * 100) % 100 else f'${v:,.0f}'


def day(d):
    return f'{MON[int(d[5:7]) - 1]} {int(d[8:10])}, {d[:4]}'


def cell(s):
    return s.replace('|', '\\|')


def build():
    N = {r['key']: r['value'] for r in table('nv13_numbers.csv')}
    ties = {r['row_id']: r for r in table('nv13_ties.csv')}; key = table('nv13_key.csv'); stake = table('nv13_stake.csv'); glance = table('nv13_glance.csv')
    who = {r['key']: r for r in table('nv13_members.csv')}; lg = table('lobbyist_gifts.csv'); gifts = table('employee_gifts.csv')
    names = ' | '.join(who[m]['name'] for m in THREE)
    T = {}
    grp = {'anthropic': 'Anthropic', 'pfa': 'Public First Action (funded by Anthropic)', 'network': 'Groups Open Philanthropy has funded', 'nvidia': 'Nvidia'}
    T['short'] = (f'| Whose | Record | {names} |\n|---|---|---|---|---|\n'
                  + ''.join(f'| {grp[r["group"]]} | {cell(r["label"])} | ' + ' | '.join(cell(r[m]) for m in THREE) + ' |\n' for r in glance if r['group'] != 'nvidia'))
    T['nvidia'] = (f'| Record | {names} |\n|---|---|---|---|\n' + ''.join(f'| {cell(r["label"])} | ' + ' | '.join(cell(r[m]) for m in THREE) + ' |\n' for r in glance if r['group'] == 'nvidia'))
    rows = []
    for m in THREE:
        gs = [g for g in gifts if g['member'] == m]; ordn = N[f'rank:{m}'] + ('th' if N[f'rank:{m}'][-2:] in ('11', '12', '13') else {'1': 'st', '2': 'nd', '3': 'rd'}.get(N[f'rank:{m}'][-1], 'th'))
        rows.append(f'| {who[m]["name"]} | {money(N[f"emp:anthropic:{m}"])} | {N[f"emp_people:anthropic:{m}"]} | {N[f"emp_lines:anthropic:{m}"]} | {day(min(g["date"] for g in gs))} to {day(max(g["date"] for g in gs))} '
                    f'| {money(N[f"in_campaign:{m}"])}, {N[f"share:{m}"]}% of {usd(N[f"receipts:{m}"])} | {ordn} of {N["house_members"]} |')
    T['employees'] = ('| Chairman | From people who gave Anthropic as employer or occupation | People | Lines | Dates | The part his campaign committee itself reported, as a share of its receipts (Jan 1, 2025 to Oct 14, 2026) | Rank in the House by these dollars |\n'
                      '|---|---|---|---|---|---|---|\n' + '\n'.join(rows) + '\n')
    side_name = {'anthropic': 'Anthropic', 'network': 'groups Open Philanthropy has funded', 'nvidia': 'Nvidia'}
    T['lobbyists'] = (f'| Firms then registered to lobby for | {names} | All three |\n|---|---|---|---|---|\n'
                      + ''.join(f'| {side_name[s]} | ' + ' | '.join(f'{money(N[f"lob:{s}:{m}:total"])} ({money(N[f"lob:{s}:{m}:listed"])})' for m in THREE) + f' | {money(N[f"lob:{s}:three"])} |\n'
                                for s in ('anthropic', 'network')))
    cards = {'nvidia': 'Nvidia', 'anthropic': 'Anthropic', 'clash': 'Both'}
    T['stake'] = '| | | |\n|---|---|---|\n' + ''.join(f'| {cards[r["card"]] if i == 0 or stake[i - 1]["card"] != r["card"] else "&nbsp;"} | {cell(r["label"]) or "&nbsp;"} | {cell(r["words"])} |\n' for i, r in enumerate(stake))
    T['key'] = '| | |\n|---|---|\n' + ''.join(f'| {cell(r["label"]) or "&nbsp;"} | {cell(r["words"])} |\n' for r in key if r['card'] != 'context')
    # the post of cards: its order and headlines as cards/build_cards.py --final --check compares them (cards/story_post.tsv)
    post = list(csv.DictReader(open(ROOT / 'cards' / 'story_post.tsv', newline='', encoding='utf-8'), delimiter='\t'))
    sec = {'all': 'All three', **{m: who[m]['name'].split()[-1] for m in THREE}}
    T['cards'] = ('| Card | Whose | Headline |\n|---|---|---|\n'
                  + ''.join(f'| [{int(r["n"])}](cards/png/{int(r["n"]):02d}-{r["card"]}-{r["unit"]}.png) | {sec[r["unit"]]} | {cell(r["headline"])} |\n' for r in post))
    # the same cards as images, in the post's order, each linked to its full-size PNG
    pngs = [f'cards/png/{int(r["n"]):02d}-{r["card"]}-{r["unit"]}.png' for r in post]
    missing = [f for f in pngs if not (ROOT / f).exists()]
    assert not missing and [int(r['n']) for r in post] == list(range(1, len(post) + 1)), ('cards/png does not match cards/story_post.tsv', missing)
    alt = lambda h: re.sub(r'[\[\]]', '', h).replace('\n', ' ')
    T['card_images'] = '\n\n'.join(f'[![Card {int(r["n"])} of {len(post)}: {alt(r["headline"])}]({f})]({f})' for r, f in zip(post, pngs))
    tpl = (ROOT / 'docs' / 'README.template.md').read_text(encoding='utf-8')

    def sub(m_):
        kind, arg = m_.group(1), m_.group(2)
        if kind == 'N': return N[arg]
        if kind == 'M': return money(N[arg])
        if kind == 'U': return usd(N[arg])
        if kind == 'W': return WORD[int(N[arg])]
        if kind == 'C': return f'{int(N[arg]):,}'
        if kind == 'D': return day(N[arg])
        if kind == 'TIE': return ties[arg]['words']
        if kind == 'KEY': return next(r['words'] for r in key if r['id'] == arg)
        if kind == 'STAKE': return next(r['words'] for r in stake if r['row_id'] == arg)
        if kind == 'TABLE': return T[arg].rstrip('\n')
        if kind == 'CARDS' and arg == 'images': return T['card_images']
        raise KeyError(m_.group(0))
    out = re.sub(r'\{\{(N|M|U|W|C|D|TIE|KEY|STAKE|TABLE|CARDS):([^}]+)\}\}', sub, tpl)
    assert '{{' not in out, 'a placeholder was not filled'
    return out


def main():
    out = build().encode('utf-8'); p = ROOT / 'README.md'
    if '--check' in sys.argv[1:]:
        same = p.exists() and p.read_bytes() == out
        print('build_readme --check: README.md ' + ('equals the template filled from research/' if same else 'DIFFERS from the template filled from research/'))
        return 0 if same else 1
    p.write_bytes(out); print('build_readme: wrote README.md')
    return 0


if __name__ == '__main__':
    sys.exit(main())
