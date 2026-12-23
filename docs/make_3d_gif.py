"""Record docs/images/pitch_3d.gif from the page examples/pitch_3d.py writes.

Run by hand (not in CI), needs pillow, Node and Playwright's Chromium:
    python examples/pitch_3d.py 2025-06-10 "Waldron, Matt" -o /tmp/pitch_3d.html
    python docs/make_3d_gif.py /tmp/pitch_3d.html
"""

import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

OUT = Path(__file__).parent / "images" / "pitch_3d.gif"
FRAMES, SHOT_MS, HOLD_MS = 44, 80, 2500

JS = """
const {chromium} = require('playwright');
const [url, dir, n] = process.argv.slice(1);
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 800, height: 540}});
  await p.goto(url);
  await p.addStyleTag({content: '#views,#note,.row:first-child{display:none!important}'});
  await p.waitForTimeout(300);
  for (let i = 0; i < n; i++) {
    const s = i/(n-1);
    await p.evaluate(s => pitch3d.set({view: 'Stands', yaw: -.75 + .45*s, t: pitch3d.TMAX*s}), s);
    await p.screenshot({path: `${dir}/${String(i).padStart(3, '0')}.png`});
  }
  await b.close();
})();
"""

with tempfile.TemporaryDirectory() as d:
    subprocess.run(["node", "-e", JS, Path(sys.argv[1]).resolve().as_uri(), d, str(FRAMES)], check=True)
    shots = [Image.open(f).convert("RGB") for f in sorted(Path(d).glob("*.png"))]
    pal = shots[-1].quantize(128, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
    shots = [s.quantize(palette=pal, dither=Image.Dither.NONE) for s in shots]
    shots[0].save(OUT, save_all=True, append_images=shots[1:], loop=0, optimize=True,
                  duration=[SHOT_MS] * (FRAMES - 1) + [HOLD_MS])
print("wrote", OUT, OUT.stat().st_size // 1024, "KB")
