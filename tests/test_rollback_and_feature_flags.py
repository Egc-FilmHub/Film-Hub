"""Unit and integration tests for lightweight feature flags and Render rollback contract."""

from pathlib import Path

import pytest
import yaml

from app.feature_flags import FEATURE_FLAGS, get_all_feature_flags, is_feature_enabled

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.unit
def test_feature_flags_default_values_match_registry(monkeypatch):
    for flag_name in FEATURE_FLAGS:
        monkeypatch.delenv(flag_name, raising=False)

    resolved = get_all_feature_flags()
    assert resolved == {
        "FEATURE_FILM_CATALOG_ENABLED": True,
        "FEATURE_EMBED_BADGE_ENABLED": True,
        "FEATURE_MAINTENANCE_BANNER_ENABLED": False,
    }


@pytest.mark.unit
@pytest.mark.parametrize("raw_value", ["1", "true", "TRUE", "yes", " on "])
def test_is_feature_enabled_accepts_truthy_env_values(monkeypatch, raw_value):
    monkeypatch.setenv("FEATURE_MAINTENANCE_BANNER_ENABLED", raw_value)
    assert is_feature_enabled("FEATURE_MAINTENANCE_BANNER_ENABLED") is True


@pytest.mark.unit
@pytest.mark.parametrize("raw_value", ["0", "false", "FALSE", "no", "off"])
def test_is_feature_enabled_accepts_falsy_env_values(monkeypatch, raw_value):
    monkeypatch.setenv("FEATURE_EMBED_BADGE_ENABLED", raw_value)
    assert is_feature_enabled("FEATURE_EMBED_BADGE_ENABLED") is False


@pytest.mark.unit
@pytest.mark.parametrize("raw_value", ["maybe", "   ", ""])
def test_is_feature_enabled_falls_back_safely_on_invalid_or_empty_values(monkeypatch, raw_value):
    monkeypatch.setenv("FEATURE_EMBED_BADGE_ENABLED", raw_value)
    monkeypatch.setenv("FEATURE_MAINTENANCE_BANNER_ENABLED", raw_value)

    assert is_feature_enabled("FEATURE_EMBED_BADGE_ENABLED") is True
    assert is_feature_enabled("FEATURE_MAINTENANCE_BANNER_ENABLED") is False


@pytest.mark.unit
def test_is_feature_enabled_handles_unknown_flag_with_and_without_default(monkeypatch):
    monkeypatch.delenv("FEATURE_UNKNOWN_TEST", raising=False)
    assert is_feature_enabled("FEATURE_UNKNOWN_TEST") is False
    assert is_feature_enabled("FEATURE_UNKNOWN_TEST", default=True) is True


@pytest.mark.unit
def test_cd_render_workflow_exposes_immutable_tag_rollback_contract():
    workflow_path = ROOT / ".github" / "workflows" / "CD_render.yml"
    workflow_text = workflow_path.read_text(encoding="utf-8")
    workflow = yaml.safe_load(workflow_text)

    # PyYAML parses top-level `on` as boolean True unless quoted.
    triggers = workflow.get("on") or workflow.get(True)
    assert isinstance(triggers, dict)
    assert "workflow_dispatch" in triggers
    assert "image_tag" in triggers["workflow_dispatch"]["inputs"]

    deploy_job = workflow["jobs"]["deploy-render"]
    assert deploy_job["environment"]["name"] == "production"

    step_runs = "\n".join(step.get("run", "") for step in deploy_job["steps"])
    assert "CUSTOM_IMAGE_TAG" in workflow_text
    assert "?imgURL=" in step_runs
    assert "status') == 'ok'" in step_runs
    assert "database') == 'ok'" in step_runs


@pytest.mark.integration
def test_feature_flags_endpoint_and_jinja_global_reflect_environment(test_app, test_client, monkeypatch):
    monkeypatch.delenv("FEATURE_MAINTENANCE_BANNER_ENABLED", raising=False)
    response = test_client.get("/feature-flags")
    assert response.status_code == 200
    assert response.get_json() == {
        "flags": {
            "FEATURE_FILM_CATALOG_ENABLED": True,
            "FEATURE_EMBED_BADGE_ENABLED": True,
            "FEATURE_MAINTENANCE_BANNER_ENABLED": False,
        }
    }

    monkeypatch.setenv("FEATURE_MAINTENANCE_BANNER_ENABLED", "true")
    updated = test_client.get("/feature-flags")
    assert updated.status_code == 200
    assert updated.get_json()["flags"]["FEATURE_MAINTENANCE_BANNER_ENABLED"] is True
    assert test_app.jinja_env.globals["is_feature_enabled"] is is_feature_enabled


@pytest.mark.integration
def test_embed_badge_endpoint_respects_feature_flag(test_client, monkeypatch):
    monkeypatch.setenv("FEATURE_EMBED_BADGE_ENABLED", "false")
    disabled_resp = test_client.get("/doi/10.1234/any/badge.svg")
    assert disabled_resp.status_code == 503
    assert disabled_resp.get_json() == {"error": "Embeddable dataset badges are temporarily disabled"}

    monkeypatch.setenv("FEATURE_EMBED_BADGE_ENABLED", "true")
    enabled_resp = test_client.get("/doi/10.1234/any/badge.svg")
    assert enabled_resp.status_code == 404
    assert "image/svg+xml" in enabled_resp.content_type
