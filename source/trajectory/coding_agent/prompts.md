# Coding-agent prompts (Claude Code)

Every prompt the user gave the coding agents while building SadaBill, in order, copied word for word from the
project's chat and threads (times in PKT, 4 to 6 Dec 2026). The user worked with one coordinating Claude session,
which started separate Claude Code sessions ("threads") for each piece of work. Coordinator relays only passed
these prompts on, so they are not repeated. Image attachments (the user's reference app screenshots) are not
included. Names are left out.

| # | Time (PKT) | Prompt | Where it went | Result |
|---|---|---|---|---|
| 1 | Fri 7:26 PM | I'll upload the product brief of what i want to build in SadaBill here. | Coordinator | Waited for the brief |
| 2 | Fri 8:09 PM | (uploaded the 10Pearls challenge brief, no text) | Thread "Map SadaBill product and current state" | Product brief doc |
| 3 | Fri 8:31 PM | Now use our claude skills and let's plan work for this brief. | Same thread | Weekend sprint plan doc (P0, P1, P2) |
| 4 | Fri 8:54 PM | Great - can we start with p0 now? Send me updates periodically when you 1. start a feature 2. when you end it 3. estimated time to completion. Until then, i'll share pictures from which we will extract a design system, color palette and then use it throughout our app. | Thread "Build SadaBill P0 features" | P0 code, PR #1 |
| 5 | Fri 9:21 PM | These are the bills | Same thread | Hand labels for the 5 training bills, layout rules in the prompt, `eval_training.py` |
| 6 | Fri 9:52 PM | before I send api key, have you pushed all work to github repo? | Same thread | Confirmed everything was pushed |
| 7 | Fri 9:53 PM | before I do that, show me how the frontend looks right now | Same thread | App screenshots |
| 8 | Fri 9:59 PM | move this to main thread | Same thread | Screenshots posted in the main chat |
| 9 | Fri 10:00 PM | These are the color pallette, designs that i want to follow in the app. Extract all components from this, make a design system of it extensively. Based on this, do a /product-management:product-brainstorming about our app | Threads "Build SadaBill design system" and "Brainstorm SadaBill product direction" | Design system doc, PR #2, product brainstorm doc |
| 10 | Fri 10:17 PM | (doc comment) Keep amber | Design system thread | Amber kept as the warning colour |
| 11 | Fri 10:18 PM | (doc comment) Keep Inter Tight | Design system thread | Inter Tight kept as the logo font |
| 12 | Fri 10:31 PM | We need to enhance and add more accessibility. Make the important dates more visible in a dashboard-widget style on the homepage once extraction is complete. do that, push changes and let's move to p1 | Design system thread | Key-date cards, accessibility pass, demo recorder (PR #4) |
| 13 | Fri 10:59 PM | Can we complete P2 first? | Design system thread | Urdu explanations, compare two bills, deploy prep (PR #4) |
| 14 | Fri 11:14 PM | What's in P3? | Coordinator | Answered: no P3 in the plan |
| 15 | Fri 11:26 PM | Show mockups of enhanced widgets of data post extraction | Design system thread | 9-widget mockups (images only) |
| 16 | Fri 11:32 PM | /design:design-critique but also, a direct feedback is "Too much happening on home page" Simplify, the bill and highlight in widgets the MAIN & Key parts only.. identify 3-4 widgets that should work for each bill post-extraction | Thread "Simplify home page to key bill widgets" | Design critique doc, four-widget home (PR #5) |
| 17 | Fri 11:37 PM | while design critique is running in background, guide me how to add the Api key of anthropic in our project here after i've created a new api key from anthropic console | Coordinator | Step-by-step guide |
| 18 | Fri 11:44 PM | guide how to do this (about opening the environment settings) | Coordinator | Exact clicks |
| 19 | Fri 11:48 PM | I set the key now - verify if this was added | Thread "Tune SadaBill on real bills" | Key not yet reaching sessions |
| 20 | Fri 11:51 PM | Based on my project brief, create a checklist of 1. What was supposed to be done 2. What is done 3. What can be done as a linked feature 4. What accessibility info or feature can be added | Thread "Check SadaBill progress against brief" | Brief-vs-progress checklist doc |
| 21 | Sat 12:01 AM | 1. List down all prs with links that i need to review on github and merge. 2. Do all accessibility fixes right now in a new PR 3. Complete ALL the rows of the "what is left" part from the what is done section from all p0, p1, p2 | Same thread | PR merge list, accessibility PR #6, sync PR #7, clean-clone test, this file |
| 22 | Sat 12:19 AM | (quoting: switch the default branch to main; check the API key environment) verify if both are done. I added it | Thread "Run live tuning and demo on real bills" | Default branch confirmed; key needed under the name API_KEY |
| 23 | Sat 12:22 AM | (quoting: add the same key under the name API_KEY) done now | Thread "Tune and demo SadaBill with live key" | Live run: 90/90 training fields, both sample answers match, first demo video, PR #9 |
| 24 | Sat 1:07 AM | Merged. Can you Use my connected vercel to deploy at sadabill.abdulmoeeeed.vercel.app ? Everything weve done in working format | Thread "Deploy SadaBill to Vercel" | Streamlit on Vercel via `index.py` (PR #10), live at sadabill.vercel.app |
| 25 | Sat 11:12 AM | (quoting: add ANTHROPIC_API_KEY and SADABILL_PASSCODE in Vercel) guide how to fix this | Same thread | Step-by-step guide |
| 26 | Sat 11:16 AM | all done | Same thread | Secrets verified on the live site |
| 27 | Sat 11:21 AM | FIX THESE UX ERRORS (ATTACHED SCREENSHOT) ALSO, I uploaded KESC_004, look at my attachments... widget says 0 yet the total summary below says 45k rupees.. the widget data should be consistent with the uploaded bills even if they are in the past. | Same thread | Amount card explains credits, past-bill wording, photo fix on Vercel (PR #11) |
| 28 | Sat 11:28 AM | Merge it | Same thread | PR #11 merged |
| 29 | Sat 6:02 PM | Hide this. Research the internet and major Finance websites and suggest more design fancifications, animations and other captivating linked UI features | Vercel thread and thread "Research fintech UI polish for SadaBill" | Sidebar removed (PR #12), ranked UI polish research doc |
| 30 | Sat 6:15 PM | (doc comment) Build all 7, add animations, parallax and zoom (when hovered on uploaded bill) as well | Research thread | Motion and polish build (PR #13) |
| 31 | Sat 6:30 PM | I've merged 12 and 13. But there's still TOO MUCH TEXT when we are explaining the bill. We need to make it less text, more visuals and more engaging. Use our claude skills, plugins and show me 3 mockups that can enhance it on Desktop & on phone. | Same thread | 3 mockup directions (A, B, C) |
| 32 | Sat 6:59 PM | (decision card) C plus B's tap rows | Same thread | Bridge chart, usage gauge, tap-to-explain rows (PR #14) |
| 33 | Sat 7:33 PM | 1. Button of 'Read this bill' should be changed to 'Explain Bill' and make this button bigger but aligning with the design sense 2. why is there a 'level 1 json' displayed? hide it | Same thread | Explain Bill button, Level 1 JSON hidden from the UI (PR #14) |
| 34 | Sat 8:05 PM | 1. instead of 'Press enter to submit form', it should say 'Press Enter SadaBill below' and then below button should say 'Enter SadaBill' 2. The icon should be a Bill or a Receipt instead of lightning 3. Make the Logo Centered and Large ALONGWITH the title of SadaBill while "Explaining Utility Bills" should be the smaller font company motto below the Logo & Title. 4. Once entered, remove the label of "Upload or Scan" and just rename the button below to "Upload Your Bill" - remove the file extensions WITHIN the button row and move this helpful text of size & extensions below the button so the BUTTON becomes primary CTA on this page. 5. Add More colors (from our color pallete & color scheme & design system) to make this & all pages a splash of more color. 6. Once Bill Photo is being uploaded show more clear loader, and while the bill photo is loading below to be shown for Zoom, show a loader there too...also add a container for where the zoom-able photo bill will appear with helpful text of "Tap or Zoom Bill" 7. Reading Your BIll loaders should be more animated and this whole page should have MORE motion & animations. 8. Remove the section about "Ask about this Bill" (unless Initial Project brief doc says otherwise) 9. Once all this is done, then create a new PR and make all these pages. 10. Once PR is created, we need to add Read Aloud in Urdu feature for which we need to a /product-management:product-brainstorming and then do a /product-management:write-spec 11. Once all this is done, do a /design:design-critique as well. | Thread "Polish entry, upload and reading screens" | Entry, upload and reading screens (PR #15), Urdu read-aloud spec, design critique |
| 35 | Sat 8:06 PM | (decision card) Fold it into one small button | Same thread | Q&A kept (the brief requires it), folded into "Ask a question" |
| 36 | Sat 9:01 PM | We only have to do Urdu Read Aloud for the 1. Bill Amount within Due Date 2. Due Date of Bill 3. Bill Amount After Due Date. Think logically of the order above but these 3 are the most key pieces of information that should definitely have widgets for them in design as well | Same thread | Urdu read-aloud of the 3 key facts, each with its own widget (`sadabill/urdu.py`) |
| 37 | Sat 9:13 PM | Fix these per your own recommendations. Four accent colours (lime, forest, amber, dark lime) with no stated meaning / Header uses a Lucide-style receipt; Explain Bill uses Material's receipt_long / Tips and Full bill details are white; Ask is a lime pill. Once done above do the 3 priority fixes as well | Same thread | One meaning per colour, one receipt icon, compact header, part pills inside Ask, tips under Explain Bill |
| 38 | Sat 9:26 PM | Add more space between the widgets so the Urdu and English text has more padding and space. currently it looks congested | Same thread | More spacing (PR #15, merged) |
| 39 | Sat 10:02 PM | Sending you this MOCKUP to follow spacing guidelines & page content style for Phone displays. Remember this is only a mockup, critically analyse it and do the execution as per our Design System & Color Pallette. | Same thread | Phone layout from the mockup (PR #16) |
| 40 | Sat 10:53 PM | Fix this bug on upload | Same thread | Upload 400 on Vercel fixed: photo now sent over the websocket (PR #17) |
| 41 | Sun 1:55 PM | first, do an audit against the project brief 1. What is done 2. What is required to do against brief but is left 3. any improvements? | Same thread | Audit doc against the brief |
| 42 | Sun 2:02 PM | (quoting: .env.example missing variables, prompt history stops on 5 Dec, README missing live URL and demo link, old demo video) how do we fix all this | Same thread | This update, `.env.example` and README fixes |
| 43 | Sun 2:16 PM | i'm uploading the test bills in this chat that we have to utilize, you need to structure it exactly how the project brief wants. and in my next prompt, i'll share the template of output CSVs that we have to generate | Same thread | Found the 5 files were the training bills; asked for the test folder |
| 44 | Sun 2:26 PM | I'm uploading the whole folder structure, analyze it properly and make arrangements before we submit | Same thread | Test bills placed in data/test, batch run, outputs checked against the bill images; answer prompt and late-surcharge facts tightened; output/ committed |

## Instructions the agents followed throughout

These came from the user's standing project preferences and decisions, not from single prompts:

- Understand the what and why before the how and when.
- Python + Streamlit UI; Anthropic Claude for reading bills; every number computed in Python.
- No paid plans or monetisation for now; mobile web first; WCAG AA accessibility.
- Keep the repo private until the product is complete and the user says to make it public.
- Never merge without the user's OK; never commit API keys or the user's reference screenshots.
