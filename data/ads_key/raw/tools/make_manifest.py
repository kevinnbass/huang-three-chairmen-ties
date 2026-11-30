"""Write raw/MANIFEST.sha256: sha256, bytes, path, source, fetched UTC for every file under raw/."""
import csv, hashlib, json, os
RAW = 'raw'
src = {}
for row in csv.reader(open('raw/fetch_log.tsv'), delimiter='\t'):
    if row and row[2] == '200':
        src[row[0]] = (row[1], row[5])
for row in csv.reader(open('raw/fec/fetch_log.tsv'), delimiter='\t'):
    if row and row[2] == '0':
        src['fec/' + row[0] + '.json'] = (row[1], row[4])
src['fec/1952561.fec'] = ('https://docquery.fec.gov/dcdev/posted/1952561.fec', '2026-11-30')
b = list(csv.DictReader(open('raw/google/BUNDLE.tsv'), delimiter='\t'))[0]
for f in os.listdir('raw/google'):
    if f.endswith(('.csv', '.txt')) and f != 'BUNDLE.tsv':
        src['google/' + f] = (f"{b['url']} (file {f.replace('-ALL','')} of the bundle, sha256 {b['sha256']}; rows of the advertisers read, or whole where -ALL)", b['fetched_utc'])
src['google/earlier/google-political-ads-pfa-20260916.csv'] = ('https://storage.googleapis.com/political-csv/google-political-ads-transparency-bundle.zip (rows of PFA and Public First as saved Sep 16, 2026; copied from the published repo sources/)', '2026-09-16T17:15:46Z')
for y in range(2012, 2027):
    m = json.load(open(f'~/nvidia/research/primary/ea-ag-outlets-cg-year-{y}/meta.json'))
    src[f'grants_index/as_read_20261124/coefficient_grants_{y}.json'] = (m['url'], m['fetched_utc'])
src['house/hearing-20250625-clark-written-statement.txt'] = ('https://www.congress.gov/119/meeting/house/118428/witnesses/HHRG-119-ZS00-Wstate-ClarkJ-20250625.pdf (text as copied in the published repo sources/)', '2026-11-13T23:18:38Z')
out = []
for d, _, fs in os.walk(RAW):
    for f in fs:
        p = os.path.join(d, f); rel = os.path.relpath(p, RAW)
        if rel == 'MANIFEST.sha256':
            continue
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if rel in src:
            s, t = src[rel]
        elif rel.startswith('fcc/txt/'):
            s, t = ('pdftotext -layout (poppler 26.01.0) of raw/fcc/pdf/' + f[:-4] + '.pdf', '2026-11-30')
        elif rel.startswith('fcc/api/') or rel.startswith('fcc/pdf/'):
            s, t = src.get(rel, ('https://publicfiles.fcc.gov/api/manager/ (see fetch_log.tsv)', ''))
        elif rel.startswith('readings/') or rel in ('links.tsv', 'fetch_log.tsv') or rel.endswith(('.py', '.sh')) or rel in ('google/BUNDLE.tsv', 'fec/fetch_log.tsv'):
            s, t = ('made by this stream (see the file and REPORT.md)', '2026-11-30')
        elif rel.endswith('.stderr') or rel == 'fec/PULL_DONE':
            s, t = ('log of the FEC queue client', '2026-11-30')
        else:
            s, t = ('?', '')
        out.append((rel, h, os.path.getsize(p), s, t))
with open('raw/MANIFEST.sha256', 'w') as f:
    f.write('# sha256  bytes  path(relative to raw/)  source  fetched_utc\n')
    for rel, h, n, s, t in sorted(out):
        f.write(f'{h}  {n}  {rel}  {s}  {t}\n')
print(len(out), 'files;', sum(1 for o in out if o[3] == '?'), 'without a source')
