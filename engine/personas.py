"""Demo personas: used by the tests, the app's demo buttons and the live check."""
from pathlib import Path

import yaml

from config import DATA_DIR
from engine.profile import Profile, apply_updates


def load_personas(path: Path = DATA_DIR / "demo/personas.yaml") -> dict[str, dict]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _as_text(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def persona_profile(pid: str) -> Profile:
    persona = load_personas()[pid]
    updates = [{"field": k, "value": _as_text(v)} for k, v in persona["profile"].items()]
    profile, errors = apply_updates(Profile(), updates)
    if errors:
        raise ValueError(f"{pid}: {errors}")
    return profile
