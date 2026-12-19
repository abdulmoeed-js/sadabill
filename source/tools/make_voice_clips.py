"""Make the ready-made audio clips for the charge and tax explanations (feature L3), once, with the server voice.

Run from source/ after a voice provider is set up (see sadabill/speech/providers.py):
    VOICE_PROVIDER=<name> python tools/make_voice_clips.py [--force]
Writes sadabill/speech/clips/<type>[-credit]-<ur|en>.mp3. Commit them; the app then plays these files at no cost.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("ELEVENLABS_FORMAT", "mp3_22050_32")  # short spoken lines: 32 kbps is plenty, files stay small
from sadabill.speech import providers as voice  # noqa: E402
from sadabill.explain import SHORT, row_speech  # noqa: E402
from sadabill.facts import CHARGE_LABELS, TAX_LABELS  # noqa: E402
from sadabill.urdu import speakable_ur  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="remake clips that already exist")
    args = ap.parse_args()
    if not voice.server_voice_on():
        print("No server voice: set VOICE_PROVIDER (see sadabill/speech/providers.py).", file=sys.stderr)
        return 1
    labels = {**CHARGE_LABELS, **TAX_LABELS}
    voice.CLIPS_DIR.mkdir(exist_ok=True)
    made = 0
    for line_type in SHORT:
        for lang in ("ur-PK", "en-PK"):
            for credit in (False, True):
                out = voice.CLIPS_DIR / voice.clip_name(line_type, lang, credit)
                if out.exists() and not args.force:
                    continue
                text = row_speech(line_type, lang, credit, labels.get(line_type))
                clip = voice.speak(speakable_ur(text) if lang.startswith("ur") else text, lang)
                if clip is None:
                    print(f"failed: {out.name}", file=sys.stderr)
                    return 1
                out.write_bytes(clip.data)
                made += 1
                print(f"wrote {out.name} ({len(clip.data) // 1024} KB)")
    print(f"{made} clips made in {voice.CLIPS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
