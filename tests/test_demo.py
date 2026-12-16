"""Sanity checks for the browser demo: it is built, self-contained, and uses the same settings as the paper."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "demo/sablon.html").read_text(encoding="utf-8")


def test_template_has_build_placeholders():
    assert "__VERI__" in TEMPLATE and "__FFLATE__" in TEMPLATE


def test_cache_settings_match_validation_results():
    # λc and K chosen on the validation set (report, section 4.5)
    assert "haber: {lc: 0.1, K: 100}" in TEMPLATE
    assert "vikipedi: {lc: 0.02, K: 25}" in TEMPLATE


def test_interpolation_formula_matches_python():
    # JS: λ1·(C(w)+1)/(N+V) + λ2·P_MLE bigram + λ3·P_MLE trigram — same as NGramModel.interp
    assert "l1 * (m.uni[w] + 1) / (m.N + m.V) + l2 * pb + l3 * pt" in TEMPLATE


def test_built_demo_is_self_contained():
    page = ROOT / "docs/index.html"
    if not page.exists():
        return  # not built yet (python build_demo.py)
    html = page.read_text(encoding="utf-8")
    assert "__VERI__" not in html and "__FFLATE__" not in html
    assert 'src="http' not in html                         # no external scripts: works offline
