"""Write raw/links.tsv: the organisations' pages, news and congress-pack files this stream cites (not public records,
so not copied into raw/), each with the passage relied on, checked here against the saved copy on this machine."""
import csv, json, os, re, html, sys
P = '~/nvidia/research/primary'
SW = '/mnt/data/projects/anthropic/congress/research/money-trace-20261126'
L = []
def pg(id, passage, use):
    m = json.load(open(f'{P}/{id}/meta.json'))
    L.append([m['url'], f'research/primary/{id}', passage, m.get('fetched_utc') or m.get('saved_utc', ''), use])
def pack(path, passage, use, url=''):
    L.append([url or 'file:' + path, path, passage, '', use])
exec(open(sys.argv[1]).read())
norm = lambda s: re.sub(r'\s+', ' ', html.unescape(s).replace('’', "'").replace('‘', "'")).strip().lower()
bad = 0
for u, path, ps, f, use in L:
    if not ps: continue
    full = path if path.startswith('/') else '~/nvidia/' + path
    if os.path.isdir(full):
        t = ' '.join(open(os.path.join(full, x), errors='replace').read() for x in os.listdir(full) if x.startswith(('text', 'body')))
    else:
        t = open(full, errors='replace').read()
    if norm(ps) not in norm(t): print('MISSING', path, ps[:80]); bad += 1
w = csv.writer(open('raw/links.tsv', 'w', newline=''), delimiter='\t', lineterminator='\n')
w.writerow(['url', 'saved_copy', 'passage', 'fetched_utc', 'used_for']); w.writerows(L)
print(len(L), 'bad', bad)
sys.exit(1 if bad else 0)
