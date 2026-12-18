Ready-made audio for the fixed charge and tax explanations (feature L3).

Empty until a server voice is set up. Then run, from source/:

    VOICE_PROVIDER=<name> python tools/make_voice_clips.py

It writes one short mp3 per explanation and language (`<type>-ur.mp3`, `<type>-credit-ur.mp3`, `<type>-en.mp3`).
Commit them: the app plays these files, so the explanations cost nothing per user. Without them, the phone's own
voice reads the same text.
