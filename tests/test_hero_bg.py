"""Hero band background image: embedded once, scoped to the hero only. No real API call."""

from __future__ import annotations

import base64
import re
from pathlib import Path

from src import ui_style
from src.ui_style import HERO_BG_PATH, base_css, hero_bg_css

ROOT = Path(__file__).resolve().parent.parent


def test_image_lives_in_assets():
    assert HERO_BG_PATH == ROOT / "assets" / "hero_bg.jpg"
    assert HERO_BG_PATH.read_bytes()[:3] == b"\xff\xd8\xff"  # JPEG
    assert not (ROOT / "hero_bg.jpg").exists()


def test_image_is_embedded_as_data_uri_on_the_hero_only():
    css = base_css()
    uris = re.findall(r'url\("data:image/jpeg;base64,([A-Za-z0-9+/=]+)"\)', css)
    assert len(uris) == 1
    assert base64.b64decode(uris[0]) == HERO_BG_PATH.read_bytes()
    rule = hero_bg_css()
    assert rule.startswith(".st-key-hero {") and "var(--rc-hero-shade)" in rule
    # Nothing else in the page gets a background image.
    assert css.count("url(") == 1


def test_shade_is_darkest_on_the_left_and_image_covers():
    css = base_css()
    assert "--rc-hero-shade" in css and "background-size: cover" in css
    assert "rgba(17,26,58,.86)" in css and "rgba(17,26,58,.38)" in css


def test_missing_image_keeps_the_plain_gradient(monkeypatch, tmp_path):
    monkeypatch.setattr(ui_style, "HERO_BG_PATH", tmp_path / "nope.jpg")
    hero_bg_css.cache_clear()
    try:
        css = base_css()
        assert "data:image" not in css
        assert "linear-gradient(120deg, var(--rc-hero-a) 0%, var(--rc-hero-b) 100%)" in css
    finally:
        hero_bg_css.cache_clear()


def test_embedded_image_stays_small():
    # The CSS block is resent on every rerun: keep the hero image pre-cropped and light.
    assert HERO_BG_PATH.stat().st_size < 80_000
    assert len(hero_bg_css()) < 110_000
