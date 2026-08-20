"""Loader for governance policy profiles and model registry (section 9 / section 7)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

_DIR = Path(__file__).resolve().parent


@lru_cache
def load_policy_profiles() -> dict:
    with open(_DIR / "policy_profiles.yaml") as f:
        return yaml.safe_load(f)["profiles"]


@lru_cache
def load_model_registry() -> dict:
    with open(_DIR / "model_registry.yaml") as f:
        return yaml.safe_load(f)["roles"]


def profile_exists(profile_key: str) -> bool:
    return profile_key in load_policy_profiles()
