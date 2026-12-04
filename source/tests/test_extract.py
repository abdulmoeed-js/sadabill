import io
import json
from types import SimpleNamespace

import pytest
from PIL import Image

from sadabill import extract as extract_mod
from sadabill.config import get_settings
from sadabill.imaging import ImageError, prepare_image
from tests.test_schema import _raw


def _png(w=800, h=1100):
    buf = io.BytesIO()
    Image.new("RGB", (w, h), "white").save(buf, format="PNG")
    return buf.getvalue()


def _fake_response(payload):
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=json.dumps(payload))], stop_reason="end_turn"
    )


@pytest.fixture
def settings(tmp_path, monkeypatch):
    monkeypatch.setenv("SADABILL_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("SADABILL_LOG_DIR", str(tmp_path / "logs"))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    return get_settings()


def test_prepare_image_rejects_garbage():
    with pytest.raises(ImageError):
        prepare_image(b"not an image")
    with pytest.raises(ImageError):
        prepare_image(_png(100, 120))


def test_prepare_image_upscales_small():
    img = prepare_image(_png(800, 1100))
    assert max(img.width, img.height) == 1400


def test_extract_uses_cache(settings, monkeypatch):
    calls = []

    def fake_call(**kwargs):
        calls.append(kwargs)
        return _fake_response(_raw())

    monkeypatch.setattr(extract_mod, "call_model", fake_call)
    image = prepare_image(_png())
    first = extract_mod.extract_bill(image, settings=settings)
    n_calls = len(calls)
    second = extract_mod.extract_bill(image, settings=settings)
    assert first.level1 == second.level1
    assert second.from_cache
    assert len(calls) == n_calls  # second run served from cache
    assert calls[0]["output_schema"] is extract_mod.EXTRACTION_SCHEMA


def test_not_a_bill(settings, monkeypatch):
    monkeypatch.setattr(extract_mod, "call_model", lambda **k: _fake_response(_raw(is_electricity_bill=False)))
    with pytest.raises(extract_mod.NotABillError):
        extract_mod.extract_bill(prepare_image(_png()), settings=settings)
