# Deploying SadaBill (shared link)

Nothing here is live yet. Deploying creates a web address anyone with the link can open, so do it only when
the owner has decided to share the app. The GitHub repo can stay private: Streamlit Community Cloud can
deploy from a private repo once you grant it access (it needs admin rights on the repo).

## What the hosted app does differently

Set `SADABILL_PUBLIC = "1"` in the host's secrets to turn on public mode:

- The **batch tab is hidden** (it reads and writes folders on the server).
- The training-bill picker is hidden (`data/` is not in the repo).
- Each visit can read at most `SADABILL_MAX_READS` bills (default 6) and ask `SADABILL_MAX_QUESTIONS`
  questions (default 20), so a shared link can't run up API cost.
- There is no passcode: anyone with the link lands straight on the bill upload page.
- Bill images go to the Anthropic API for reading and are not stored. Extracted bill data (no names, numbers
  or addresses) is cached on the server's disk, which Community Cloud wipes when the app restarts.

## Streamlit Community Cloud, step by step

1. Go to share.streamlit.io, sign in with GitHub, and allow access to private repos.
2. **Create app** > from GitHub: repo `abdulmoeed-js/sadabill`, branch = the default branch,
   main file `source/app.py`.
3. **Advanced settings**: Python 3.12, then paste the secrets below.
4. Deploy. The theme comes from `.streamlit/config.toml` at the repo root (a copy of `source/.streamlit/config.toml`;
   a test keeps them identical). Dependencies come from `source/requirements.txt`.
5. Open the link, read one training bill, and check the sidebar says "Bill reader: Ready".

```toml
# Secrets (Community Cloud > app > Settings > Secrets). Never commit these.
ANTHROPIC_API_KEY = "sk-ant-..."
SADABILL_PUBLIC = "1"
SADABILL_MAX_READS = "6"
SADABILL_MAX_QUESTIONS = "20"
```

Root-level secrets are copied into environment variables by `sadabill/deploy.py`, so the app reads them the
same way it reads `source/.env` locally.

## Vercel (Python runtime with WebSockets)

Streamlit 1.68 can run as a plain ASGI app (`st.App`), and Vercel Functions accept WebSockets, so the same app
runs on Vercel without a rewrite:

- `index.py` (repo root) wraps `source/app.py` in `st.App` and points the cache and log folders at `/tmp`
  (the only writable place on Vercel).
- `requirements.txt` (root) has the same pins as `source/requirements.txt`; `.python-version` picks 3.12.
- `vercel.json` gives the function 300 s and leaves tests, demo and output out of the bundle.

Environment variables (Vercel > Project > Settings > Environment Variables, type **Sensitive**):
`ANTHROPIC_API_KEY`, `SADABILL_PUBLIC=1`, `SADABILL_MAX_READS=6`, `SADABILL_MAX_QUESTIONS=20`.
Redeploy after changing them.

Known limits on Vercel: one visit is one WebSocket, which Vercel closes after the function's max duration
(300 s). Streamlit reconnects on its own and keeps the visit if the same instance answers; if a new instance
answers, the visitor starts over. Local runs and Streamlit Community Cloud have no such limit.

## Before sharing the link

- Set a monthly spend limit on the Anthropic API key you use here (Anthropic Console > Limits).
- The challenge rules don't require a hosted app; the submission is the repo or ZIP.
- To take the app down, delete it from the Community Cloud dashboard; the link stops working at once.

## Install to home screen and share-in (Dec 2026)

`index.py` serves `/` itself (Streamlit's page plus a manifest link and service worker registration, see
`source/sadabill/pwa.py`), `/sw.js`, `/sb-pwa/*` (manifest and icons) and a `POST /share-target` fallback.
On Android, once SadaBill is installed, it appears in the share sheet: a shared bill photo is kept in the
phone's own Cache Storage by the service worker and read by the main uploader. Nothing is stored on the server.
Optional env var: `SADABILL_SHARE_URL` (the link in "Send to family" messages; default https://sadabill.vercel.app).

## Usage counts (Vercel Web Analytics, Dec 2026)

Turn it on once: Vercel > project **sadabill** > **Analytics** > **Enable** (free on Hobby: 50,000 events a
month, 1-month window, page views only). SadaBill sends each funnel step as a page view of a fixed path under
`/e/` (see `source/sadabill/analytics.py`): `start`, `read/<ke|lesco|iesco|other>`, `fail/<not-a-bill|photo|error|limit>`,
`ask`, `compare`, `share`, `shared-in`, `installed`, `open-app`. Read them in the **Pages** panel. No cookies,
no bill data in any path.
