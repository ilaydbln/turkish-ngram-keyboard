"""Builds the single-file keyboard demo.

demo/sablon.html (template) + demo/vendor/fflate.min.js (gzip decoder, MIT)
+ demo/modeller.json.gz.b64 (model counts, produced by demo_disa_aktar.py)
→ demo/klavye_demo.html (double-click to open, works offline)
→ docs/index.html       (published with GitHub Pages)
"""
from pathlib import Path

KOK = Path(__file__).parent
sablon = (KOK / "demo/sablon.html").read_text(encoding="utf-8")
fflate = (KOK / "demo/vendor/fflate.min.js").read_text(encoding="utf-8")
veri = (KOK / "demo/modeller.json.gz.b64").read_text().strip()

html = sablon.replace("__FFLATE__", fflate).replace("__VERI__", veri)
for hedef in ("demo/klavye_demo.html", "docs/index.html"):
    (KOK / hedef).write_text(html, encoding="utf-8")
    print(f"{hedef}: {len(html) / 1e6:.1f} MB")
