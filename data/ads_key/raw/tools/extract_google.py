"""Stream Google's political-ads bundle once and keep, whole, the rows of the advertisers this stream reads.
Run: python3 -I extract_google.py <bundle.zip> <out_dir>
Keeps from google-political-ads-creative-stats.csv every row whose Advertiser_ID is in KEEP, and every row whose
Advertiser_Name matches NVIDIA or ANTHROPIC (a control: such rows would be kept if any existed); from
advertiser-stats, advertiser-declared-stats, advertiser-weekly-spend and advertiser-geo-spend the rows of the same
advertisers, plus the header and the README and updated-time files whole."""
import csv, io, re, sys, zipfile
KEEP = {
 'AR09462075813676449793': 'Public First Action Inc',
 'AR13274170519386587137': 'Public First',
 'AR01731235561068298241': 'AMERICANS FOR RESPONSIBLE INNOVATION LTD.',
 'AR09684974239697862657': 'JOBS AND DEMOCRACY PAC (FEC)',
 'AR05748421895829585921': 'Jobs and Democracy PAC (EIN)',
 'AR08899055903827820545': 'DEFENDING OUR VALUES PAC (FEC)',
 'AR02404235289716326401': 'Defending Our Values PAC (EIN)',
 'AR02830410051091431425': 'ABUNDANT FUTURE',
 'AR03950432724686209025': 'Commonwealth Together PAC',
 'AR09593142607639216129': 'LATINO VICTORY FUND',
}
NAME = re.compile(r'nvidia|anthropic', re.I)
zpath, out = sys.argv[1], sys.argv[2]
csv.field_size_limit(10**9)
z = zipfile.ZipFile(zpath)
for name in ['README.txt', 'google-political-ads-updated.csv']:
    open(f'{out}/{name}', 'wb').write(z.read(name))
for name in ['google-political-ads-creative-stats.csv', 'google-political-ads-advertiser-stats.csv',
             'google-political-ads-advertiser-declared-stats.csv', 'google-political-ads-advertiser-weekly-spend.csv',
             'google-political-ads-advertiser-geo-spend.csv']:
    n = kept = 0
    with z.open(name) as fh, open(f'{out}/{name}', 'w', newline='', encoding='utf-8') as fo:
        r = csv.reader(io.TextIOWrapper(fh, encoding='utf-8', newline=''))
        w = csv.writer(fo, lineterminator='\n')
        head = next(r); w.writerow(head)
        ia = head.index('Advertiser_ID') if 'Advertiser_ID' in head else None
        inm = head.index('Advertiser_Name') if 'Advertiser_Name' in head else None
        for row in r:
            n += 1
            if (ia is not None and row[ia] in KEEP) or (inm is not None and NAME.search(row[inm] or '')):
                w.writerow(row); kept += 1
    print(name, 'rows read', n, 'kept', kept, flush=True)
