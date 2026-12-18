import os

import pytest

from sadabill import deploy
from sadabill.config import REPO_DIR, ConfigError


def _theme(path):
    return [line for line in path.read_text().splitlines() if not line.startswith("#")]


def test_root_and_source_streamlit_config_match():
    assert _theme(REPO_DIR / ".streamlit" / "config.toml") == _theme(REPO_DIR / "source" / ".streamlit" / "config.toml")


def test_secrets_copied_without_overriding(monkeypatch):
    monkeypatch.setenv("ANSWER_MODEL", "already-set")
    monkeypatch.delenv("SADABILL_PUBLIC", raising=False)
    deploy.load_secrets_into_env({"ANSWER_MODEL": "from-secrets", "SADABILL_PUBLIC": "1", "UNRELATED": "x"})
    assert os.environ["ANSWER_MODEL"] == "already-set"
    assert deploy.public_mode() is True
    assert "UNRELATED" not in os.environ


def test_no_passcode_gate():
    from pathlib import Path
    app = (Path(__file__).resolve().parents[1] / "app.py").read_text()
    assert "passcode" not in app.lower() and not hasattr(deploy, "passcode_ok")


def test_budget_only_in_public_mode(monkeypatch):
    state = {}
    monkeypatch.delenv("SADABILL_PUBLIC", raising=False)
    for _ in range(50):
        deploy.check_budget(state, "reads")
    assert state == {}
    monkeypatch.setenv("SADABILL_PUBLIC", "1")
    monkeypatch.setenv("SADABILL_MAX_READS", "2")
    deploy.check_budget(state, "reads")
    deploy.check_budget(state, "reads")
    with pytest.raises(ConfigError, match="2 bill readings per visit"):
        deploy.check_budget(state, "reads")
