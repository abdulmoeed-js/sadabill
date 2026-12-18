"""Speech for SadaBill, built to be reused: speak in (mic), listen (buttons, clips), and Urdu wording.

Layers, each usable on its own:
- urdu_text: Urdu words for numbers, rupees and dates; speakable_ur() words any Urdu text for a voice.
- providers: the server voice switch (VOICE_PROVIDER). Unset = the phone's own voice. Plugins go in plugins/.
- html: listen buttons and inline say buttons as plain HTML (no Streamlit).
- st_widgets: Streamlit wrappers: mic_input(), listen(), enable_say_buttons().
See README.md in this folder for examples.
"""
