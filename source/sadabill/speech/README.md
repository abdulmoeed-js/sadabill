# sadabill/speech: reusable Urdu speech

Everything SadaBill does with voice lives here, in layers you can use on their own. Nothing below knows about
bills except the SadaBill wrappers in `a11y.py`, `urdu.py` and `app.py`.

| Layer | File | Use it for |
| --- | --- | --- |
| Urdu wording | `urdu_text.py` | `number_words(45570)`, `rupees(3430.24)`, `date_words("2026-07-13")`, `speakable_ur(text)` (words every number so a voice never reads digits), `is_urdu_script(text)` |
| Server voice switch | `providers.py` | `speak(text, lang) -> Clip or None`, `transcribe(audio, lang)`, `clip_url(key, lang)` for ready-made clips. `VOICE_PROVIDER` unset = the phone's own voice |
| HTML (no Streamlit) | `html.py` | `listen_buttons([Listen(...), ...])` for an iframe; `say_button(...)` + `say_script()` for inline buttons on content already on the page |
| Streamlit | `st_widgets.py` | `mic_input(key)` (speak a question), `listen([...])`, `enable_say_buttons()` |
| Speech-in page | `mic_component/index.html` | The mic button. Browser speech recognition, Urdu or English, sends `{text, lang, nonce}` |

## Examples

```python
from sadabill.speech import st_widgets as sw
from sadabill.speech.html import Listen, say_button
from sadabill.speech.urdu_text import speakable_ur
from sadabill.speech import providers

# Speak in: a mic anywhere, Urdu by default, with an English switch
heard = sw.mic_input("complaint_mic")            # Heard(text, lang) once per new utterance
if heard:
    st.session_state["complaint"] = heard.text

# Listen: any Urdu text, server voice if set up, else the phone's, else shown as text
text = speakable_ur("آپ کا بل PKR 3,430 ہے")
clip = providers.speak(text, "ur-PK")
sw.listen([Listen(text, "ur-PK", "سنیں", src=clip.data_url if clip else None, solid=True)])

# Inline: a small button inside your own HTML (rows, cards)
sw.enable_say_buttons()
st.markdown(f"<p>Meter rent</p>{say_button('میٹر کا کرایہ', 'ur-PK', 'سنیں')}", unsafe_allow_html=True)
```

`Listen.fallback` decides what happens when nothing can speak: `"text"` shows the words in large type,
`"note"` shows one line (the words are already on screen), `"disable"` greys the button out.
`listen_buttons(..., theme={...})` takes other colours. `providers.configure(cache_dir=..., clips_dir=...,
plugin_package=...)` points the package at another app's folders.

## ElevenLabs (built in)

`plugins/elevenlabs.py`. Set `ELEVENLABS_API_KEY` (that alone turns it on; `VOICE_PROVIDER=browser` turns it off). Defaults: voice
`vH5LP38dcYJ3CIbC2rKX`, model `eleven_v3` (Urdu is in its language list), speech to text `scribe_v2`, mp3 at 64 kbps.
Change them with `ELEVENLABS_VOICE_ID`, `ELEVENLABS_MODEL`, `ELEVENLABS_STT_MODEL`, `ELEVENLABS_FORMAT`.

## Adding another server voice

1. Create `plugins/<name>.py` with a class that has `name`, `voice_id`, `synthesize(text, lang) -> mp3 bytes`, and
   optionally `transcribe(wav_bytes, lang) -> str`, plus a `provider()` function that returns it (read the API key
   from the environment).
2. Set `VOICE_PROVIDER=<name>` and the key in `source/.env` or on Vercel.
3. Run `python tools/make_voice_clips.py` once and commit `clips/`, so the charge explanations play from files.

A failing or missing provider never breaks the page: every call returns None and the phone's voice takes over.
Audio is cached on disk by provider, voice, language and text, so the same words are voiced once.
