"""List each station's 2026 non-candidate issue-ad folder in the FCC's public inspection files, find the folders of
Public First Action (and of Anthropic, Nvidia, Americans for Responsible Innovation and Public First, as controls and
the other side), list them to the end and save every document in them.

Run: python3 -I work/fcc_crawl.py work/fcc_stations.tsv   (from the stream folder; one request at a time)
Saves raw/fcc/api/<facility>_<n>.json (every API answer, whole) and raw/fcc/pdf/<file_manager_id>.pdf, appends to
raw/fetch_log.tsv, and writes work/fcc_folders.tsv (every subfolder seen) and work/fcc_files.tsv (every file found in a
matching folder). Rerunnable: an answer or PDF already saved is read from disk.
"""
import csv, hashlib, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw')
API = 'https://publicfiles.fcc.gov/api/manager/folder/'
UA = 'research-fetch/1.0 (automated client)'
MATCH = re.compile(r'public\s*first|\bpfa\b|anthropic|nvidia|responsible\s*innovation|\bari\b', re.I)
PAUSE = 2.0
last = [0.0]


def get(url, rel):
    out = os.path.join(RAW, rel)
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return open(out, 'rb').read()
    w = PAUSE - (time.time() - last[0])
    if w > 0:
        time.sleep(w)
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            status, body = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, body = e.code, e.read()
    except Exception as e:  # network error: record and go on
        status, body = 0, repr(e).encode()
    last[0] = time.time()
    utc = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    if status == 200:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out + '.part', 'wb').write(body)
        os.replace(out + '.part', out)
    with open(os.path.join(RAW, 'fetch_log.tsv'), 'a', encoding='utf-8') as f:
        f.write('\t'.join([rel, url, str(status), str(len(body)), hashlib.sha256(body).hexdigest(), utc]) + '\n')
    return body if status == 200 else None


def jget(url, rel):
    b = get(url, rel)
    try:
        return json.loads(b) if b else None
    except ValueError:
        return None


def main(stations):
    folders = open(os.path.join(ROOT, 'work', 'fcc_folders.tsv'), 'w', encoding='utf-8')
    folders.write('callsign\tfacility_id\tdistrict\tfolder_path\tfolder_id\tmatch\tfiles\tsubfolders\n')
    files = open(os.path.join(ROOT, 'work', 'fcc_files.tsv'), 'w', encoding='utf-8')
    files.write('callsign\tfacility_id\tdistrict\tfolder_path\tfile_name\tfile_manager_id\tcreate_ts\tsaved\n')
    for s in csv.DictReader(open(stations, encoding='utf-8'), delimiter='\t'):
        cs, fid, dist = s['callsign'], s['facility_id'], s['district']
        q = urllib.parse.urlencode({'entityId': fid, 'sourceService': 'tv',
                                    'folderPath': 'Political Files/2026/Non-Candidate Issue Ads'})
        d = jget(API + 'path.json?' + q, f'fcc/api/{fid}_{cs}_issue_path.json')
        if not d or not d.get('folder'):
            folders.write('\t'.join([cs, fid, dist, 'Political Files/2026/Non-Candidate Issue Ads', '', 'NO_FOLDER', '', '']) + '\n')
            continue
        top = d['folder'][0]['entity_folder_id']
        todo = [(top, 'Political Files/2026/Non-Candidate Issue Ads', False)]
        n = 0
        while todo:
            fol, path, matched = todo.pop(0)
            n += 1
            q = urllib.parse.urlencode({'entityId': fid, 'sourceService': 'tv'})
            L = jget(API + f'id/{fol}.json?' + q, f'fcc/api/{fid}_{cs}_folder_{fol}.json')
            body = (L or {}).get('folder') or {}
            subs = body.get('subfolders') or []
            fl = body.get('files') or []
            folders.write('\t'.join([cs, fid, dist, path, fol, 'yes' if matched else '', str(len(fl)), str(len(subs))]) + '\n')
            if matched:
                for f in fl:
                    mid = f.get('file_manager_id') or ''
                    rel = f'fcc/pdf/{mid}.pdf'
                    ok = get(f'https://files.fcc.gov/download/{mid}.pdf', rel) is not None if mid else False
                    files.write('\t'.join([cs, fid, dist, path, f.get('file_name', ''), mid, f.get('create_ts', ''),
                                           rel if ok else 'NOT_SAVED']) + '\n')
            for sf in subs:
                name = sf.get('folder_name', '')
                m = matched or bool(MATCH.search(name))
                # below the issue folder, open every matching folder and everything inside it
                if m:
                    todo.append((sf['entity_folder_id'], path + '/' + name, True))
                else:
                    folders.write('\t'.join([cs, fid, dist, path + '/' + name, sf['entity_folder_id'], '', '', '']) + '\n')
        folders.flush(); files.flush()
        print(cs, 'folders opened', n, flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
