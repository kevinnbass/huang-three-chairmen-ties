"""Rebuild everything in this repository from the primary records in data/, and check it.

Run from the repository's folder:
    python3 scripts/build_all.py           rebuilds research/ and the figure (PNG and JPG too), then checks them
    python3 scripts/build_all.py --check   rebuilds every table and the figure's HTML in memory or in a temporary folder and
                                           exits 1 if any differs from the committed files; writes nothing

Steps, in order (any failure stops the run with a non-zero exit):
  1. data/money, data/lobbying, data/ads_key, data/committees: each stream's builder, `build_<stream>.py --check`, rebuilds its
     rows/ from its raw/ (and re-hashes raw/ against raw/MANIFEST.sha256) and compares them byte for byte.
  2. scripts/links_archive.py: data/links_archive/links_archive.tsv, the Internet Archive captures of the pages each stream's
     raw/links.tsv links to, from the saved answers in data/links_archive/answers/ (--check: compare).
  3. scripts/derive_research.py: the tables in research/ from data/*/rows/ (--check: compare, write nothing).
  4. scripts/build_nv13.py: the figure from research/ (--check: its HTML only, compared with figures/; the full build needs playwright).
  5. scripts/build_readme.py: README.md from docs/README.template.md and research/ (--check: compare).
  6. scripts/verify_nv13.py: the figure against the tables, and the tables against the primary records, recounted a second way.
  7. cards/build_cards.py --final --check, if the cards/ folder exists: the 20 cards rebuilt in a temporary folder must equal
     cards/html_sha256.tsv and cards/story_post.tsv (embedded frame images set aside).
Needs Python 3.10 or later and pillow (pip install pillow); the full build also needs playwright (pip install playwright;
playwright install chromium). The stream builders need only the standard library."""
import subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STREAMS = [('money', 'build_money.py'), ('lobbying', 'build_lobbying.py'), ('ads_key', 'build_ads_key.py'), ('committees', 'build_committees.py')]


def run(label, args, cwd):
    t = time.time()
    r = subprocess.run([sys.executable] + args, cwd=cwd, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip().splitlines()
    print(f'{"ok  " if r.returncode == 0 else "FAIL"} {label} ({time.time() - t:.0f} s): {out[-1] if out else ""}', flush=True)
    if r.returncode != 0:
        print('\n'.join(out[-25:]))
    return r.returncode


def main():
    check = '--check' in sys.argv[1:]
    steps = [(f'data/{s}: {b} --check', ['-I', b, '--check'], ROOT / 'data' / s) for s, b in STREAMS]
    la = ['data/links_archive'] + [f'data/{s}/raw' for s, _ in STREAMS]
    steps += [('scripts/links_archive.py' + (' --check' if check else ''), ['-I', 'scripts/links_archive.py'] + (['--check'] if check else []) + la, ROOT)]
    steps += [('scripts/derive_research.py' + (' --check' if check else ''), ['-I', 'scripts/derive_research.py'] + (['--check'] if check else []), ROOT),
              ('scripts/build_nv13.py' + (' --check' if check else ''), ['scripts/build_nv13.py'] + (['--check'] if check else []), ROOT),
              ('scripts/build_readme.py' + (' --check' if check else ''), ['-I', 'scripts/build_readme.py'] + (['--check'] if check else []), ROOT),
              ('scripts/verify_nv13.py', ['-I', 'scripts/verify_nv13.py'], ROOT)]
    if (ROOT / 'cards' / 'build_cards.py').exists():
        steps.append(('cards/build_cards.py --final --check', ['cards/build_cards.py', '--final', '--check'], ROOT))
    for label, args, cwd in steps:
        if run(label, args, cwd) != 0:
            print(f'build_all{" --check" if check else ""}: FAILED at {label}')
            return 1
    print(f'build_all{" --check" if check else ""}: all {len(steps)} steps passed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
