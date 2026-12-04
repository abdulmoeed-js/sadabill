# SadaBill demo video (3 minutes max)

The video must come from the real app reading a real training bill. `record_demo.py` drives the browser
and records it with on-screen captions; you can also follow the same shot list by hand with a screen recorder.

## Record it automatically

1. Put the training bills in `data/train/bills/` and your key in `source/.env`.
2. One-time: `pip install playwright` then `playwright install chromium`.
3. Terminal 1: `cd source && streamlit run app.py`
4. Warm the cache once: in the app, upload the bill you'll demo and press **Read this bill**. The recording
   then skips the 20 to 60 second read, which keeps the video well under 3 minutes.
5. Terminal 2, from the repo root:
   `python demo/record_demo.py --bill data/train/bills/KESC_0008.png --bill2 data/train/bills/KESC_0004.png`
   (read both bills once in step 4 so neither read slows the video)
6. The video is saved as `demo/sadabill-demo.webm` (about 2.5 minutes). Add `--batch` to also show CSV
   generation once the test data is in `data/test/`, and `--mobile` for a phone-sized recording.

## Shot list

| Time | Screen | Caption / voice-over |
| --- | --- | --- |
| 0:00 | Start screen | SadaBill: upload an electricity bill and understand every rupee |
| 0:05 | Upload a training bill, press Read this bill | Claude reads the bill; all maths is done in Python |
| 0:15 | Amount due, units, checks | Amount due, units, and arithmetic checks at the top |
| 0:20 | Key dates row | Key dates: when to pay and when the late fee starts |
| 0:25 | Summary card | The bill in one card: charges, taxes, arrears, late amount |
| 0:30 | Charge and tax rows | Every charge and tax, line by line (credits in green) |
| 0:33 | Open a line's explanation | Tap any line for a plain explanation in English and Urdu |
| 0:38 | Usage history chart | 12-month usage history, as printed on the bill |
| 0:40 | Ask: taxes | How much of my bill is taxes? |
| 0:55 | Ask: late payment | How much extra will I pay if I pay after the due date? |
| 1:10 | Ask: history | How does this month's usage compare with my history? |
| 1:25 | How this was calculated | Every number shows how it was calculated |
| 1:30 | Compare tab with a second bill | What changed, and the line that drove it, all computed in Python |
| 1:45 | Batch tab (optional: Generate results) | Batch mode writes level1.csv and level2.csv from the challenge templates |
| 1:55 | End | SadaBill: your electricity bill, explained |

## Before you submit

- Watch it once: no names, addresses, CNIC, account, reference, consumer or meter numbers should appear on
  screen. The app's results never show them. The bill photo is visible on the upload screen, so demo only a
  challenge training bill (their personal fields are already blacked out), never your own bill.
- The challenge accepts a link or a file; a `.webm` plays in any browser, or convert with
  `ffmpeg -i demo/sadabill-demo.webm demo/sadabill-demo.mp4`.
