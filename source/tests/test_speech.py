"""Urdu voice features: S1 ask by voice, S2 answer in the language asked, L1 server voice switch,
L2 bill story, L3 listen on each charge, and the reusable speech package behind them."""

import json
import sys
import types
from pathlib import Path

import pytest

from sadabill import a11y, ui_theme
from sadabill.config import load_prompt
from sadabill.explain import SHORT, row_speech
from sadabill.speech import html as sh
from sadabill.speech import providers
from sadabill.speech.urdu_text import is_urdu_script, speakable_ur
from sadabill.urdu import LABEL_DUE, LABEL_WITHIN, bill_story_ur

SOURCE = Path(__file__).resolve().parents[1]

L1 = {"payable_within_due_date": 3430.24, "due_date": "2026-07-13", "payable_after_due_date": 3773,
      "units_consumed": 151, "current_bill": 3430.24, "total_taxes": 569.62, "arrears": 0,
      "charges": [{"type": "energy", "amount": 2500}, {"type": "fixed", "amount": 360.62}],
      "taxes": [{"type": "gst", "amount": 520.21}, {"type": "electricity_duty", "amount": 49.41}]}
HISTORY = [{"month": "2026-05", "units": 140}, {"month": "2026-04", "units": 100}]


# ---------- Urdu text ----------

def test_speakable_words_every_number():
    out = speakable_ur("آپ کا بل PKR 3,430.24 ہے، یعنی 16.6% ٹیکس۔ 151 یونٹ، 2,500 روپے")
    assert not any(c.isdigit() for c in out)
    assert "تین ہزار چار سو تیس روپے" in out  # rupees said whole, as on the widgets
    assert "سولہ اعشاریہ چھ فیصد" in out and "ایک سو اکیاون یونٹ" in out and "دو ہزار پانچ سو روپے" in out


def test_speakable_reads_urdu_digits_and_long_ids_digit_by_digit():
    assert speakable_ur("۱۲") == "بارہ"
    assert speakable_ur("12345678901") == "ایک دو تین چار پانچ چھ سات آٹھ نو صفر ایک"


def test_is_urdu_script():
    assert is_urdu_script("میرا بل اتنا زیادہ کیوں ہے؟ PKR 200")
    assert not is_urdu_script("mera bill itna zyada kyun hai") and not is_urdu_script("Why is my bill high?")
    assert not is_urdu_script("") and not is_urdu_script("1234")


# ---------- L2: bill story ----------

def test_story_order_and_facts():
    story = bill_story_ur(L1, HISTORY)
    assert story.index(LABEL_WITHIN) < story.index(LABEL_DUE)
    assert "ایک سو اکیاون یونٹ" in story and "چھبیس فیصد زیادہ" in story  # 151 vs average 120 = 25.8%, as the widget rounds it
    assert "سب سے بڑا حصہ توانائی چارجز کا ہے: دو ہزار پانچ سو روپے" in story
    assert "ٹیکس اور ڈیوٹیاں پانچ سو ستر روپے ہیں" in story and "سترہ فیصد" in story
    assert "پچھلے واجبات" not in story
    assert not any(c.isdigit() for c in story)


def test_story_skips_what_is_missing_and_says_arrears():
    story = bill_story_ur({"payable_within_due_date": 100, "arrears": 250})
    assert "یونٹ" not in story and "سب سے بڑا حصہ" not in story
    assert "پچھلے واجبات دو سو پچاس روپے" in story
    credit = bill_story_ur({"arrears": -40})
    assert "چالیس روپے اس بل سے کم" in credit


# ---------- L1: provider switch ----------

class FakeVoice:
    name, voice_id = "fake", "v1"

    def __init__(self):
        self.calls = 0

    def synthesize(self, text, lang):
        self.calls += 1
        return b"ID3" + text.encode()

    def transcribe(self, audio, lang):
        return " سلام "


@pytest.fixture
def fake_voice(tmp_path, monkeypatch):
    pkg = types.ModuleType("fakeplugins")
    pkg.__path__ = []
    mod = types.ModuleType("fakeplugins.fake")
    inst = FakeVoice()
    mod.provider = lambda: inst
    monkeypatch.setitem(sys.modules, "fakeplugins", pkg)
    monkeypatch.setitem(sys.modules, "fakeplugins.fake", mod)
    monkeypatch.setenv("VOICE_PROVIDER", "fake")
    providers.configure(cache_dir=tmp_path, clips_dir=tmp_path / "clips", plugin_package="fakeplugins")
    yield inst
    providers.configure(cache_dir=None, plugin_package="sadabill.speech.plugins",
                        clips_dir=Path(providers.__file__).parent / "clips")
    providers._cache_dir = None


def test_browser_voice_by_default(monkeypatch):
    monkeypatch.delenv("VOICE_PROVIDER", raising=False)
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    assert providers.get_provider() is None and not providers.server_voice_on()
    assert providers.speak("سلام") is None and providers.transcribe(b"x") is None


def test_missing_plugin_falls_back_to_browser(monkeypatch):
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    monkeypatch.setenv("VOICE_PROVIDER", "no_such_voice")
    assert providers.get_provider() is None and providers.speak("سلام") is None


def test_server_voice_is_cached(fake_voice):
    clip = providers.speak("سلام", "ur-PK")
    assert clip.data.startswith(b"ID3") and clip.data_url.startswith("data:audio/mpeg;base64,")
    assert providers.speak("سلام", "ur-PK").data == clip.data and fake_voice.calls == 1
    assert providers.can_transcribe() and providers.transcribe(b"wav") == "سلام"


def test_failing_voice_returns_none(fake_voice, monkeypatch):
    monkeypatch.setattr(fake_voice, "synthesize", lambda t, l: (_ for _ in ()).throw(RuntimeError("quota")))
    assert providers.speak("نیا متن") is None


def test_clips_by_key(fake_voice, tmp_path):
    (tmp_path / "clips").mkdir()
    (tmp_path / "clips" / providers.clip_name("fpa", "ur-PK", credit=True)).write_bytes(b"ID3x")
    assert providers.clip_url("fpa", "ur-PK", credit=True).startswith("data:audio/mpeg;base64,")
    assert providers.clip_url("fpa", "ur-PK") is None


# ---------- reusable HTML ----------

def test_listen_buttons_escape_and_fallbacks():
    page = sh.listen_buttons([sh.Listen('</script><b>"x"</b>', "en-PK", "Read <aloud>", fallback="disable"),
                              sh.Listen("سلام", "ur-PK", "سنیں", src="data:audio/mpeg;base64,AA", solid=True)])
    assert page.count("</script>") == 1 and "Read &lt;aloud&gt;" in page
    assert '"fallback": "disable"' in page and '"fallback": "text"' in page
    assert "data:audio/mpeg;base64,AA" in page and "class=solid" in page and "Noto+Nastaliq+Urdu" in page


def test_theme_is_overridable():
    assert "#123456" in sh.listen_buttons([sh.Listen("hi", "en-PK")], theme={"fg": "#123456"})


def test_say_button_and_script():
    b = sh.say_button('a "quote" <b>', "ur-PK", "سنیں", src="data:x", css_class="sb-mr-ur")
    assert 'data-text="a &quot;quote&quot; &lt;b&gt;"' in b and 'data-src="data:x"' in b and "sb-say-none" in b
    assert 'aria-label="سنیں (Listen in Urdu)"' in b
    assert "sb-say-none" not in sh.say_button("hi", "en-PK", "Listen")
    s = sh.say_script()
    assert "window.__sbSay" in s and "button.sb-say" in s


def test_a11y_wrappers_keep_working():
    story = a11y.listen_buttons_html("Amount due.", "سلام", ur_audio="data:audio/mpeg;base64,AA")
    assert a11y.URDU_STORY_LABEL in story and "data:audio/mpeg;base64,AA" in story
    ans = a11y.read_aloud_html("جواب", "ur-PK", "جواب سنیں", speak_text="بولو")
    assert '"fallback": "note"' in ans and json.dumps("بولو")[1:-1] in ans


# ---------- L3: rows ----------

def test_row_speech_has_no_numbers_so_one_clip_serves_every_bill():
    for t in SHORT:
        for lang in ("ur-PK", "en-PK"):
            for credit in (False, True):
                assert not any(c.isdigit() for c in row_speech(t, lang, credit))
    assert row_speech("gst", "en-PK", label="Sales tax (GST)").startswith("Sales tax (GST). ")
    assert row_speech("meter_rent", "en-PK").startswith("Meter rent. ")
    assert row_speech("fpa", "ur-PK", True).startswith("فیول پرائس ایڈجسٹمنٹ۔ کٹوتی")


def test_meter_rows_carry_listen_buttons():
    html = ui_theme.meter_rows([{"icon": "bolt", "label": "Energy", "amount": 10, "amount_text": "PKR 10",
                                 "en": "e", "ur": "u", "say_html": sh.say_button("x", "ur-PK")}], 10)
    assert 'class="sb-mr-say"' in html and "button" in html and html.index("sb-mr-ur") < html.index("sb-mr-say")
    assert "sb-mr-say" not in ui_theme.meter_rows([{"icon": "bolt", "label": "E", "amount": 1, "amount_text": "1",
                                                    "en": "e", "ur": "u"}], 1)
    assert ".sb-mr-say .sb-mr-ur { display: none; direction: rtl; }" in ui_theme.css()


# ---------- S1 + S2 wiring ----------

def test_answer_prompt_mirrors_the_question_language():
    prompt = load_prompt("answer_system.md")
    assert "Answer in English, even if" not in prompt
    assert "Roman Urdu" in prompt and "Urdu script" in prompt and "speech-to-text" in prompt


def test_mic_component_sends_words_heard():
    page = (SOURCE / "sadabill" / "speech" / "mic_component" / "index.html").read_text()
    assert "webkitSpeechRecognition" in page and 'rec.lang = lang' in page and "ur-PK" in page
    assert "streamlit:setComponentValue" in page and "unsupported: true" in page and 'aria-pressed' in page


def test_app_and_host_wiring():
    app = (SOURCE / "app.py").read_text()
    assert "speech_ui.mic_input(" in app and app.index("speech_ui.mic_input(") < app.index('st.text_input("Your question"')
    assert "bill_story_ur(l1, ext.history)" in app and "speech_ui.enable_say_buttons()" in app
    assert "is_urdu_script(result[\"answer\"])" in app
    index = (SOURCE.parent / "index.py").read_text()
    assert 'Route("/sb-mic/index.html", mic_page)' in index and "SADABILL_MIC_URL" in index


# ---------- ElevenLabs plugin ----------

def test_elevenlabs_needs_a_key(monkeypatch):
    from sadabill.speech.plugins import elevenlabs
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    with pytest.raises(elevenlabs.ElevenLabsError):
        elevenlabs.provider()


def test_elevenlabs_requests(monkeypatch):
    from sadabill.speech.plugins import elevenlabs
    monkeypatch.setenv("ELEVENLABS_API_KEY", "k")
    monkeypatch.delenv("ELEVENLABS_VOICE_ID", raising=False)
    sent = []

    class Resp:
        def __init__(self, data): self.data = data
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return self.data

    def fake_urlopen(req, timeout):
        sent.append(req)
        return Resp(b'{"text": " \\u0633\\u0644\\u0627\\u0645 "}' if req.full_url.endswith("speech-to-text") else b"ID3")

    monkeypatch.setattr(elevenlabs.urllib.request, "urlopen", fake_urlopen)
    p = elevenlabs.provider()
    assert p.synthesize("سلام", "ur-PK") == b"ID3"
    req = sent[-1]
    assert req.full_url == ("https://api.elevenlabs.io/v1/text-to-speech/vH5LP38dcYJ3CIbC2rKX"
                            "?output_format=mp3_44100_64")
    assert req.get_header("Xi-api-key") == "k"
    body = json.loads(req.data)
    assert body["model_id"] == "eleven_v3" and body["language_code"] == "ur" and body["text"] == "سلام"
    assert p.transcribe(b"RIFF", "ur-PK") == "سلام"
    assert b'name="model_id"\r\n\r\nscribe_v2' in sent[-1].data and b"RIFF" in sent[-1].data
    assert "vH5LP38dcYJ3CIbC2rKX" in p.voice_id


def test_elevenlabs_retries_without_language_code(monkeypatch):
    from sadabill.speech.plugins import elevenlabs
    monkeypatch.setenv("ELEVENLABS_API_KEY", "k")
    bodies = []

    def fake_tts(self, body):
        bodies.append(dict(body))
        if "language_code" in body:
            raise elevenlabs.ElevenLabsError("ElevenLabs 422: bad", 422)
        return b"ID3"

    monkeypatch.setattr(elevenlabs.ElevenLabs, "_tts", fake_tts)
    assert elevenlabs.provider().synthesize("hi", "en-PK") == b"ID3"
    assert "language_code" in bodies[0] and "language_code" not in bodies[1]


def test_elevenlabs_turns_on_with_its_key(monkeypatch):
    monkeypatch.delenv("VOICE_PROVIDER", raising=False)
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    assert providers.provider_name() == "browser"
    monkeypatch.setenv("ELEVENLABS_API_KEY", "k")
    assert providers.provider_name() == "elevenlabs"
    assert providers.get_provider().name == "elevenlabs"
    monkeypatch.setenv("VOICE_PROVIDER", "browser")
    assert providers.provider_name() == "browser" and providers.get_provider() is None


def test_hosted_clips_are_links_not_inline(monkeypatch, tmp_path):
    monkeypatch.setattr(providers, "CLIPS_DIR", tmp_path)
    (tmp_path / "fpa-ur.mp3").write_bytes(b"ID3")
    monkeypatch.setenv("SADABILL_CLIPS_URL", "/sb-clips")
    assert providers.clip_url("fpa", "ur-PK") == "/sb-clips/fpa-ur.mp3"
    monkeypatch.delenv("SADABILL_CLIPS_URL")
    assert providers.clip_url("fpa", "ur-PK").startswith("data:audio/mpeg")


def test_shipped_clips_cover_every_explanation():
    names = {p.name for p in (Path(providers.__file__).parent / "clips").glob("*.mp3")}
    for t in SHORT:
        for lang in ("ur", "en"):
            assert f"{t}-{lang}.mp3" in names and f"{t}-credit-{lang}.mp3" in names
