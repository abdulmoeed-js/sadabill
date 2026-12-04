# Accessibility

SadaBill aims to meet [WCAG 2.2](https://www.w3.org/TR/WCAG22/) level AA on phones first, then desktop.

## What works

| Area | What SadaBill does |
|---|---|
| Keyboard | Every control is reachable with Tab. Focus rings are visible on buttons, tabs, links, inputs and fold-outs. Scrollable areas (tables, the JSON view) take focus so they scroll with the arrow keys. |
| Screen readers | Custom cards use headings, lists and labelled sections. Tables have captions. When a bill is read, a short summary is announced once ("Bill read. Amount due ..."). Answers are announced as they appear. |
| Charts | The usage chart has a text alternative that lists every month's units. The "Where your money goes" bar has the same numbers in a list. |
| Colour and contrast | Forest text on lime is 9.5:1, ink on the grey surface 17.4:1, input borders 3:1, chart bars 4.8:1. Colour is never the only signal; every chip also has an icon and words. Windows high-contrast mode is supported. |
| Text size | A "Larger text" switch in the sidebar makes everything about 20% bigger. Browser zoom to 200% also works. Body text is at least 14 px; buttons are 48 px tall. |
| Read aloud | "Read the summary aloud" and "Read the answer aloud" buttons use the phone's or browser's own voice. |
| Language | Every charge and tax line has a "What is this?" explanation in English and Urdu. Urdu text is marked as Urdu and right-to-left, so screen readers pronounce it correctly. |
| Plain words | Checks that need a second look are written in plain words ("the amount payable by the due date"), not field names. |
| Photos | "Tips for a clear photo" sits under the upload box, and a blurry photo gets a message saying how to retake it. |
| Motion | Animations stop when the device asks for reduced motion. |

## How it is checked

- `python -m pytest` includes `tests/test_a11y.py` (chart text, spoken summary, announcements, plain wording).
- `tools/a11y_audit.py` runs [axe-core](https://github.com/dequelabs/axe-core) against WCAG 2.0, 2.1 and 2.2 A and AA rules on the start screen and on a read bill, at phone and desktop sizes. On 5 Dec 2026 it reported 0 issues at both sizes. It needs Playwright and `npm i axe-core`; see the script's docstring.

## Known gaps

- Menus and buttons are in English only. Line explanations are also in Urdu.
- Read aloud depends on the voices installed on the device; many phones have no Urdu voice, so read aloud is English only for now.
- Not yet tested by hand with TalkBack (Android) or VoiceOver (iPhone).
- Streamlit draws its own upload box, tabs and text box, so a few details of those controls can't be changed.

## Report a problem

Open an issue on the project's GitHub page and say which screen, which device, and which assistive technology you use.
