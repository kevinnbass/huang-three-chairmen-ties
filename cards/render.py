"""Render card pages to PNG at 3x (430 CSS px -> 1290 px), full height.

    python3 render.py <out_dir> <card.html> [...]      writes <out_dir>/<name>.png for each page and prints its pixel size
Needs playwright with chromium (pip install playwright && playwright install chromium).
"""
import sys, os
from playwright.sync_api import sync_playwright


def render(out_dir, pages):
    os.makedirs(out_dir, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport={'width': 430, 'height': 538}, device_scale_factor=3)
        pg = ctx.new_page()
        for f in pages:
            pg.set_viewport_size({'width': 430, 'height': 538})
            pg.goto('file://' + os.path.abspath(f))
            pg.wait_for_timeout(250)
            pg.evaluate('document.fonts.ready')
            h = pg.evaluate('Math.ceil(document.documentElement.scrollHeight)')
            pg.set_viewport_size({'width': 430, 'height': h})
            out = os.path.join(out_dir, os.path.splitext(os.path.basename(f))[0] + '.png')
            pg.screenshot(path=out, full_page=True)
            print('%s\t%dx%d' % (out, 1290, h * 3))
        br.close()


if __name__ == '__main__':
    render(sys.argv[1], sys.argv[2:])
