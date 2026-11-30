"""Render the three-chairmen figure (figures/nv13-three-chairmen.html, .png, .jpg) from the tables in research/.
Run: python3 scripts/build_nv13.py            writes the three files
     python3 scripts/build_nv13.py --check    writes the HTML only, to a temporary folder, and compares it with figures/nv13-three-chairmen.html
                                              (exit 1 if they differ). The ad frames are embedded as JPEG data, whose bytes depend on the
                                              version of pillow that encodes them, so the comparison sets each embedded image aside and
                                              compares their number; the PNG and JPG are not compared (rasterising differs between machines).
Needs Python 3.10 or later and pillow; the full build also needs playwright with its chromium browser (pip install playwright pillow;
playwright install chromium). Everything the figure draws is in research/: nv13_ties.csv, nv13_key.csv, nv13_stake.csv, nv13_events.csv,
nv13_numbers.csv, nv13_glance.csv, lobbyist_gifts.csv, employee_gifts.csv, trade_pac_gifts.csv, nv13_members.csv and the four frames in nv13_frames/."""
import re, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fig_common, fig_ties, nv13_status

STEM = 'nv13-three-chairmen'


def strip_images(s):
    return re.sub(r'data:image/jpeg;base64,[A-Za-z0-9+/=]+', 'data:image/jpeg;base64,(image)', s)


if __name__ == '__main__':
    if '--check' in sys.argv[1:]:
        committed = fig_common.FIGURES / (STEM + '.html')
        with tempfile.TemporaryDirectory(prefix='nv13_check_') as td:
            fig_common.FIGURES = Path(td); fig_common.HTML_ONLY = True
            fig_ties.fig_ties(nv13_status.KICKER, nv13_status.PUBLISHED_STATUS, scope=nv13_status.SCOPE, stem=STEM)
            new = (Path(td) / (STEM + '.html')).read_text(encoding='utf-8')
        old = committed.read_text(encoding='utf-8') if committed.exists() else ''
        same = strip_images(new) == strip_images(old) and new.count('data:image/jpeg') == old.count('data:image/jpeg') == 4
        print(f'build_nv13 --check: figures/{STEM}.html ' + ('equals the rebuilt page (embedded images set aside)' if same else 'DIFFERS from the rebuilt page'))
        sys.exit(0 if same else 1)
    fig_ties.fig_ties(nv13_status.KICKER, nv13_status.PUBLISHED_STATUS, scope=nv13_status.SCOPE, stem=STEM)
