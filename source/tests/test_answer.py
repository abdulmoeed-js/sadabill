from types import SimpleNamespace

from sadabill import answer as answer_mod
from sadabill.extract import Extraction
from tests.test_extract import settings  # noqa: F401  (fixture)
from tests.test_facts import HISTORY, LEVEL1


def _extraction():
    return Extraction(level1=LEVEL1, history=HISTORY, other_facts=[], notes="", image_quality="good", raw={})


def test_tool_loop_and_cache(settings, monkeypatch):  # noqa: F811
    tool_block = SimpleNamespace(type="tool_use", id="t1", name="calculate",
                                 input={"expression": "round(569.62/3430.24*100, 2)", "purpose": "tax share"})
    responses = [
        SimpleNamespace(content=[tool_block], stop_reason="tool_use"),
        SimpleNamespace(content=[SimpleNamespace(type="text", text="Taxes are PKR 569.62, about 16.61%.")],
                        stop_reason="end_turn"),
    ]
    sent = []

    def fake_call(**kwargs):
        sent.append(kwargs["messages"])
        return responses.pop(0)

    monkeypatch.setattr(answer_mod, "call_model", fake_call)
    out = answer_mod.answer_question(_extraction(), "How much of my bill is taxes?", settings=settings)
    assert out["answer"].startswith("Taxes are PKR 569.62")
    assert '"result": 16.61' in out["calculations"][0]["result"]
    assert sent[1][-1]["content"][0]["type"] == "tool_result"

    again = answer_mod.answer_question(_extraction(), "How much of my bill is taxes?", settings=settings)
    assert again["from_cache"] and len(sent) == 2
