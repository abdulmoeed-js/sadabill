"""The Vercel entrypoint (index.py at the repo root) builds an ASGI app around source/app.py."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_index_builds_asgi_app(monkeypatch):
    monkeypatch.delenv("SADABILL_CACHE_DIR", raising=False)
    monkeypatch.delenv("SADABILL_LOG_DIR", raising=False)
    spec = importlib.util.spec_from_file_location("vercel_index", ROOT / "index.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert callable(module.app)
    import os
    assert os.environ["SADABILL_CACHE_DIR"].startswith("/tmp/")
    assert os.environ["SADABILL_LOG_DIR"].startswith("/tmp/")


def test_vercel_config_points_at_index():
    config = json.loads((ROOT / "vercel.json").read_text())
    assert "index.py" in config["functions"]


def test_root_requirements_match_source_pins():
    def pins(path):
        return {line.strip() for line in path.read_text().splitlines()
                if line.strip() and not line.startswith("#") and not line.startswith("pytest")}
    assert pins(ROOT / "requirements.txt") == pins(ROOT / "source" / "requirements.txt")


def _index(monkeypatch):
    spec = importlib.util.spec_from_file_location("vercel_index", ROOT / "index.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_home_page_carries_install_tags(monkeypatch):
    import asyncio
    module = _index(monkeypatch)
    resp = asyncio.run(module.home(None))
    body = resp.body.decode()
    assert 'rel="manifest"' in body and "/sw.js" in body and "<div id=\"root\"" in body
    assert resp.headers["cache-control"] == "no-cache"


def test_share_target_fallback_redirects_home(monkeypatch):
    import asyncio
    module = _index(monkeypatch)
    resp = asyncio.run(module.share_target(None))
    assert resp.status_code == 303 and resp.headers["location"] == "/"


def test_routes_registered(monkeypatch):
    module = _index(monkeypatch)
    src = (ROOT / "index.py").read_text()
    for path in ('"/"', '"/sw.js"', '"/sb-pwa/{name}"', '"/share-target"'):
        assert f"Route({path}" in src
