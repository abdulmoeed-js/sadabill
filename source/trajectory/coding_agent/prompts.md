# Coding-agent prompts (Claude Code)

Every prompt the user gave the coding agents while building SadaBill, in order, copied word for word from the
project's chat and threads (times in PKT, 4 to 5 Dec 2026). The user worked with one coordinating Claude session,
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

## Instructions the agents followed throughout

These came from the user's standing project preferences and decisions, not from single prompts:

- Understand the what and why before the how and when.
- Python + Streamlit UI; Anthropic Claude for reading bills; every number computed in Python.
- No paid plans or monetisation for now; mobile web first; WCAG AA accessibility.
- Keep the repo private until the product is complete and the user says to make it public.
- Never merge without the user's OK; never commit API keys or the user's reference screenshots.
