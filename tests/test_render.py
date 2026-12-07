"""Fast checks that need no browser: content validation, markup helpers, themes and the music composer."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import render  # noqa: E402

EXAMPLES = sorted((ROOT / "examples").glob("*.json"))
THEMES = sorted((ROOT / "themes").glob("*.json")) + sorted((ROOT / "brands").glob("*/theme.json"))


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_match_the_schema(path):
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads((ROOT / "schema" / "content.schema.json").read_text())
    jsonschema.validate(json.loads(path.read_text()), schema)


@pytest.mark.parametrize("path", THEMES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_themes_have_every_required_field(path):
    th = json.loads(path.read_text())
    if th.get("engine") == "ascii":
        for key in ("bg", "ink", "dim", "dim2", "accent", "accent2", "field", "field2", "paper", "paper_ink"):
            assert key in th["colors"], f"colors.{key} missing"
        assert th["fonts"]["mono"]["files"], "the ascii engine needs a monospace font"
        return
    for mode in ("dark", "light"):
        for key in ("bg", "ink", "muted", "accent", "pill_bg", "pill_ink", "glow", "dots", "line", "tile", "tile_ink", "stack"):
            assert key in th["modes"][mode], f"{mode}.{key} missing"
    for key in ("bg", "ink", "muted", "line", "chip", "chip_ink", "brand", "brand_soft", "bar", "bar2", "mint"):
        assert key in th["card"], f"card.{key} missing"


@pytest.mark.parametrize("theme", ["paper", "ink", "terminal"])
def test_html_only_is_self_contained(tmp_path, theme):
    out = tmp_path / theme
    subprocess.run([sys.executable, str(ROOT / "scripts" / "render.py"), str(ROOT / "examples" / "sample.json"), str(out),
                    "--html-only", "--theme", theme], check=True, capture_output=True)
    html = (out / "motion.html").read_text()
    assert "window.SCENES" in html
    assert "file://" not in html, "motion.html must embed its fonts and images"
    assert (out / "card.html").exists()


def test_helpers():
    assert render.initials("Sam Rivera") == "SR"
    assert render.initials("Nicola, on Slack, Mar. 26") == "N"
    assert 'data-n="1.2"' in render.count("$1.2M", 0)
    assert 'data-suf="%"' in render.count("46%", 0)
    assert "<em>better</em>" in render.words("fewer screens, *better* journeys", 0)


def test_music_composer_is_optional_and_well_formed():
    np = pytest.importorskip("numpy")
    import music
    for style in ("afrobeats", "afro-house", "afro-lofi"):
        x = music.compose(4, style, seed=1)
        assert x.shape == (4 * music.SR, 2)
        assert np.max(np.abs(x)) <= 1.0
        assert np.sqrt(np.mean(x ** 2)) > 0.01, f"{style} is silent"


@pytest.mark.parametrize("path", sorted((ROOT / "themes").glob("*.json")), ids=lambda p: p.stem)
def test_every_style_is_offered(path):
    """Claude offers styles from references/styles.md, so every built-in theme must be listed there with a description."""
    assert f"`{path.stem}`" in (ROOT / "references" / "styles.md").read_text(), f"add {path.stem} to references/styles.md"
    assert json.loads(path.read_text()).get("description"), f"{path.stem} needs a description"


def test_quantize_lands_cuts_on_bars_and_credits_on_the_outro():
    import render
    grid = {"bar": 2.0, "beat": 0.5, "outro": 40.0}
    meta = [{"dur": 5.1}, {"dur": 7.9}, {"dur": 6.0}, {"dur": 8.0}]
    out = render.quantize(meta, grid, last_is_credits=True)
    assert all(abs(m["dur"] / 2.0 - round(m["dur"] / 2.0)) < 1e-9 for m in out)
    odd = render.quantize([{"dur": 5.0}] * 40, {"bar": 2.0021, "beat": 0.500525})
    assert abs(sum(m["dur"] for m in odd) - 120 * 2.0021) < 1 / render.FPS   # no drift from rounding
    assert all(o["dur"] >= m["dur"] - 0.25 for o, m in zip(out, meta))
    assert sum(m["dur"] for m in out[:-1]) == 40.0
