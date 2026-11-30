"""Save public records whole into raw/, one request at a time.

Run: python3 -I work/fetch_raw.py <list.tsv>   (from the stream folder)
<list.tsv>: lines `relpath<TAB>url` (blank lines and # comments ignored). Each body is written to raw/<relpath>
(atomically, only on HTTP 200) and one line is appended to raw/fetch_log.tsv:
relpath, url, http status, bytes, sha256, fetched UTC. A relpath already saved is skipped, so a rerun fetches only what
is missing. A pause of PAUSE seconds separates requests to the same host.
"""
import hashlib, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw')
LOG = os.path.join(RAW, 'fetch_log.tsv')
PAUSE = 3.0
UA = 'research-fetch/1.0 (automated client)'
last = {}


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def main(path):
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('#'):
            continue
        rel, url = line.split('\t')[:2]
        out = os.path.join(RAW, rel)
        if os.path.exists(out) and os.path.getsize(out) > 0:
            print('skip', rel); continue
        host = urlparse(url).netloc
        wait = PAUSE - (time.time() - last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        status, body = fetch(url)
        last[host] = time.time()
        utc = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        sha = hashlib.sha256(body).hexdigest()
        if status == 200:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            tmp = out + '.part'
            open(tmp, 'wb').write(body)
            os.replace(tmp, out)
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write('\t'.join([rel, url, str(status), str(len(body)), sha, utc]) + '\n')
        print(status, len(body), rel, flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
