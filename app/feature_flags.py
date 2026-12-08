"""Lightweight environment-driven feature flags for separating deploy from rollout."""

import os

_TRUTHY = {"1", "true", "yes", "on"}
_FALSY = {"0", "false", "no", "off"}

FEATURE_FLAGS: dict[str, dict[str, object]] = {
    "FEATURE_FILM_CATALOG_ENABLED": {
        "default": True,
        "description": "Enable Film-Hub cinema catalog routes.",
    },
    "FEATURE_EMBED_BADGE_ENABLED": {
        "default": True,
        "description": "Enable dynamic SVG dataset embed badges.",
    },
    "FEATURE_MAINTENANCE_BANNER_ENABLED": {
        "default": False,
        "description": "Show maintenance banner without redeploying.",
    },
}


def is_feature_enabled(flag_name: str, default: bool | None = None) -> bool:
    """Return whether a feature flag is enabled via its environment variable.

    Unrecognized or empty values fall back safely to the flag default without raising.
    """
    if default is not None:
        fallback = bool(default)
    elif flag_name in FEATURE_FLAGS:
        fallback = bool(FEATURE_FLAGS[flag_name]["default"])
    else:
        fallback = False

    raw = os.getenv(flag_name)
    if raw is None or not raw.strip():
        return fallback

    normalized = raw.strip().lower()
    if normalized in _TRUTHY:
        return True
    if normalized in _FALSY:
        return False
    return fallback


def get_all_feature_flags() -> dict[str, bool]:
    """Return the resolved boolean state for every registered feature flag."""
    return {name: is_feature_enabled(name) for name in FEATURE_FLAGS}
