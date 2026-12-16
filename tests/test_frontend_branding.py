"""Unit and HTTP integration tests verifying Film-Hub frontend branding assets and templates."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.unit
def test_filmhub_svg_branding_assets_exist_and_are_valid():
    logo_path = ROOT / "app" / "static" / "img" / "logos" / "filmhub-logo-dark.svg"
    favicon_path = ROOT / "app" / "static" / "img" / "icons" / "filmhub-favicon.svg"

    assert logo_path.is_file()
    assert favicon_path.is_file()

    logo_svg = logo_path.read_text(encoding="utf-8")
    favicon_svg = favicon_path.read_text(encoding="utf-8")

    assert "<svg" in logo_svg and "</svg>" in logo_svg
    assert "Film" in logo_svg and "-Hub" in logo_svg
    assert "<svg" in favicon_svg and "</svg>" in favicon_svg


@pytest.mark.integration
def test_landing_page_renders_filmhub_branding_without_uvlhub_links(test_client):
    response = test_client.get("/")
    assert response.status_code == 200

    html = response.get_data(as_text=True)
    assert "filmhub-brand-logo" in html
    assert "fh-brand-grad-inline" in html
    assert "filmhub-favicon.svg" in html
    assert "filmhub-hero" in html
    assert "Explore Movie Catalog" in html
    assert "What is <b>Film-Hub</b>?" in html
    assert "https://github.com/Egc-FilmHub/Film-Hub" in html
    assert "feather feather-home" in html
    assert "Hub statistics" in html
    assert "Explore more datasets" in html
    assert "Let's get started!" in html

    assert "https://www.uvlhub.io" not in html
    assert "https://github.com/diverso-lab/uvlhub" not in html
    assert "img/logos/logo-dark.svg" not in html

    app_css_pos = html.index("css/app.css")
    own_css_pos = html.index("css/own.css")
    dropzone_pos = html.index("dropzone.min.js")
    assert app_css_pos < own_css_pos < dropzone_pos
