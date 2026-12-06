# SadaBill demo video (3 minutes max)

The video must come from the real app reading a real training bill. `record_demo.py` drives the browser
and records it with on-screen captions; you can also follow the same shot list by hand with a screen recorder.

## Record it automatically

1. Put the challenge data in `data/` (`data/train/bills`, `data/test/bills`, `data/test/csv`) and your key in `source/.env`.
2. Run `python run_batch.py` once from `source/` so every bill read and answer is cached (the video then
   doesn't wait on the model for the batch step).
3. Terminal 1: `cd source && streamlit run app.py > /tmp/st.log` (no `SADABILL_PASSCODE`, no `SADABILL_PUBLIC`,
   so the Batch tab shows). Keep the two start-up lines for the opening shot:
   `grep -E "You can now|Local URL" /tmp/st.log > /tmp/startup.txt`
4. Terminal 2, from the repo root (Playwright is a dev-only tool, not in requirements.txt):
   `python demo/record_demo.py --bill data/test/bills/KESC_0002.png --batch --startup-log /tmp/startup.txt --out /tmp/raw.webm`
5. Scale it up 1.5x so text is readable, and save as MP4:
   `ffmpeg -i /tmp/raw.webm -vf "scale=1536:960:flags=lanczos,fps=25" -c:v libx264 -crf 18 -pix_fmt yuv420p -an demo/demo.mp4`

`demo/demo.mp4` (1:42) was made this way on 6 Dec 2026 from test bill KESC_0002.

## Shot list (follows section 8.6 of the brief)

| Time | Screen | Caption |
| --- | --- | --- |
| 0:00 | Terminal: README commands and the app's real start-up output | 1. Start the app with the README commands |
| 0:08 | Start screen | SadaBill: upload a K-Electric, LESCO or IESCO bill and understand every rupee |
| 0:12 | Upload a bill; the photo appears beside it | 2. Upload a bill photo / the bill image is shown on screen |
| 0:20 | Explain Bill, amount due, money split, usage | 3. Extracted details |
| 0:35 | Full bill details: charges, taxes, totals, readings, dates | Every Level 1 field |
| 0:48 | Ask: "Late fee?" chip, then two typed questions | 4. Ask questions in plain words |
| 1:20 | How this was calculated | Every number comes from the bill or a logged calculation |
| 1:25 | Batch (CSV) tab, Generate results, results table | 5. Generate level1.csv and level2.csv for the 10 test bills |
| 1:40 | End | SadaBill: your electricity bill, explained |

## Before you submit

- Watch it once: no names, addresses, CNIC, account, reference, consumer or meter numbers should appear on
  screen. The app's results never show them. The bill photo is visible on the upload screen, so demo only a
  challenge training bill (their personal fields are already blacked out), never your own bill.
- The challenge accepts a link or a file; a `.webm` plays in any browser, or convert with
  `ffmpeg -i demo/sadabill-demo.webm demo/sadabill-demo.mp4`.
