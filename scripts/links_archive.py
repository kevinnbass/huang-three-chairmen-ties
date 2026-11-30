"""Internet Archive addresses for the pages a stream links to but does not keep whole (raw/links.tsv).

    python3 scripts/links_archive.py <out dir> <raw dir>...          write <out>/links_archive.tsv from the saved answers
    python3 scripts/links_archive.py --check <out dir> <raw dir>...  exit 1 if it differs from what the saved answers give
    python3 scripts/links_archive.py --fetch <out dir> <raw dir>...  first ask the Internet Archive's capture index (CDX),
                                        through the host's queue (wayback-get), for each address that has no saved answer yet,
                                        then write as above (needs the queue; not part of a rebuild)
In the repository: python3 scripts/links_archive.py --check data/links_archive data/*/raw

For each web address in links.tsv (the first word of its url cell, http or https only; a local file or a note is never sent
anywhere and is listed as not a web address), once, in the order it first appears, the capture index is asked for the capture closest to the time
the page was read (column fetched_utc), whatever its status (a redirect is listed with its code). Its answer is saved whole as <out>/answers/<key>.json, and
<out>/links_archive.tsv gives, for each stream (the raw dir's parent folder) and address, the capture's address and time. A capture is the Archive's copy at its own time: it is not compared
with the copy read for these records, and a page may have changed between the two times. An address with no capture says so, and that is written only when
the control address (CONTROL, a page known to be captured) was asked the same way and came back with a capture.
Standard library only; the rebuild and --check read only the saved answers.
"""
import csv, hashlib, json, os, subprocess, sys, time, urllib.parse
from pathlib import Path

CONTROL = 'https://publicfirstaction.us/news/public-first-action-launches-15-million-conservative-ai-consensus-project'
COLS = ['stream', 'url', 'asked_timestamp', 'archive_url', 'capture_utc', 'capture_status', 'answer_file']


def web(cell):
    """The web address a url cell gives: its first word, if it is an http(s) address; else '' (a local file or a note)."""
    w = (cell.split() or [''])[0]
    return w if w.startswith(('http://', 'https://')) else ''


def key(url):
    return hashlib.sha256(url.encode('utf-8')).hexdigest()[:20]


def links(raw):
    rows = list(csv.DictReader(open(raw / 'links.tsv', newline='', encoding='utf-8'), delimiter='\t'))
    seen, out = set(), []
    for r in rows:
        u = (r.get('url') or '').strip()
        if not u or u in seen:
            continue
        seen.add(u)
        ts = ''.join(ch for ch in (r.get('fetched_utc') or '') if ch.isdigit())[:14]
        out.append((u, ts))
    return out


def ask(out, cell, ts):
    url = web(cell)
    if not url:
        return 'not web'
    if url.startswith('https://web.archive.org/web/'):
        return 'is a capture'
    f = out / 'answers' / (key(url) + '.json')
    if f.exists():
        return 'held'
    f.parent.mkdir(exist_ok=True)
    q = ('https://web.archive.org/cdx/search/cdx?url=' + urllib.parse.quote(url, safe='') + '&output=json'
         '&fl=timestamp,original,statuscode,mimetype&closest=' + (ts or '20261130000000') + '&sort=closest&limit=1')
    tmp = f.with_suffix('.part')
    p = subprocess.run(['wayback-get', q, '-o', str(tmp), '--max-wait', '3600'], capture_output=True, text=True)
    if p.returncode == 22:  # the index answered with a 4xx: record the refusal, so the address is not asked again
        code = (p.stderr.strip().splitlines() or ['?'])[-1].split()[0]
        if tmp.exists():
            tmp.unlink()
        body = {'rows': [], 'refused': code, '_asked': {'service': 'https://web.archive.org/cdx/search/cdx', 'url': url, 'timestamp': ts,
                'query': q, 'asked_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}}
        f.write_text(json.dumps(body, indent=1, sort_keys=True) + '\n', encoding='utf-8')
        return 'asked'
    if p.returncode != 0:
        if tmp.exists():
            tmp.unlink()
        return 'failed %d %s' % (p.returncode, p.stderr.strip()[-200:])
    try:
        rows = json.loads(tmp.read_text(encoding='utf-8') or '[]')
    except ValueError:
        tmp.unlink(); return 'failed: the index did not answer with JSON'
    body = {'rows': rows, '_asked': {'service': 'https://web.archive.org/cdx/search/cdx', 'url': url, 'timestamp': ts,
                                     'query': q, 'asked_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}}
    tmp.write_text(json.dumps(body, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    os.replace(tmp, f)
    return 'asked'


def table(out, dirs):
    lines = ['\t'.join(COLS)]
    for raw, url, ts in [(raw, u, t) for raw in dirs for u, t in links(raw)]:
        st = raw.resolve().parent.name
        if not web(url):
            lines.append('\t'.join([st, url, ts, '', '', 'not a web address', '']))
            continue
        if web(url).startswith('https://web.archive.org/web/'):
            t = web(url).split('/')[4][:14]
            lines.append('\t'.join([st, url, ts, web(url), '%s-%s-%sT%s:%s:%sZ' % (t[:4], t[4:6], t[6:8], t[8:10], t[10:12], t[12:14]), 'the address is a capture', '']))
            continue
        f = out / 'answers' / (key(web(url)) + '.json')
        if not f.exists():
            lines.append('\t'.join([st, url, ts, '', '', 'not asked', '']))
            continue
        b = json.loads(f.read_text(encoding='utf-8'))
        assert b['_asked']['url'] == web(url), (f, url)
        rows = b['rows']
        if b.get('refused'):
            lines.append('\t'.join([st, url, ts, '', '', 'the index refused the query (HTTP %s)' % b['refused'], 'answers/' + f.name]))
        elif len(rows) > 1:
            c = dict(zip(rows[0], rows[1])); t = c['timestamp']
            cap = '%s-%s-%sT%s:%s:%sZ' % (t[:4], t[4:6], t[6:8], t[8:10], t[10:12], t[12:14])
            lines.append('\t'.join([st, url, ts, 'https://web.archive.org/web/%s/%s' % (t, c['original']), cap, c['statuscode'], 'answers/' + f.name]))
        else:
            lines.append('\t'.join([st, url, ts, '', '', 'no capture', 'answers/' + f.name]))
    return '\n'.join(lines) + '\n'


def main(argv):
    check, fetch = '--check' in argv, '--fetch' in argv
    args = [Path(a) for a in argv if not a.startswith('--')]
    if len(args) < 2:
        print(__doc__); return 2
    out, dirs = args[0], args[1:]
    if fetch:
        out.mkdir(parents=True, exist_ok=True)
        print('control:', ask(out, CONTROL, '20261130000000'), flush=True)
        for raw in dirs:
            res = [ask(out, u, ts) for u, ts in links(raw)]
            print('%s: %d addresses; asked %d, held %d, not web %d, failed %d' % (raw, len(res), res.count('asked'), res.count('held'), res.count('not web'),
                                                                     sum(r.startswith('failed') for r in res)), flush=True)
            for r in res:
                if r.startswith('failed'):
                    print('  ' + r, flush=True)
    cf = out / 'answers' / (key(CONTROL) + '.json')
    if '\tno capture\t' in table(out, dirs) and not (cf.exists() and len(json.loads(cf.read_text(encoding='utf-8'))['rows']) > 1):
        print('links_archive: the control address has no saved answer with a capture; a "no capture" row cannot be written'); return 1
    text = table(out, dirs); p = out / 'links_archive.tsv'
    if check:
        same = p.exists() and p.read_text(encoding='utf-8') == text
        print('links_archive --check: %s %s' % (p, 'equals the table rebuilt from the saved answers' if same else 'DIFFERS from the saved answers'))
        return 0 if same else 1
    out.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding='utf-8')
    body = text.splitlines()[1:]
    print('links_archive: %s: %d rows, %d with a capture, %d without, %d not asked' % (
        p, len(body), sum(1 for l in body if l.split('\t')[3]), text.count('\tno capture\t'), text.count('\tnot asked\t'))
        + ', %d not a web address' % text.count('\tnot a web address\t'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
