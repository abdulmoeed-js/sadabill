# SadaBill on WhatsApp: setup

The bot runs inside the same Vercel app (`/wa/webhook` in `index.py`, code in `source/sadabill/whatsapp/`).
It stays off (the route answers 404) until all four `WHATSAPP_*` variables are set.

## 1. Meta app (about 20 minutes, free)

1. Go to developers.facebook.com > **My Apps** > **Create app**. Pick the use case
   **Connect with customers through WhatsApp**, and create or pick a business portfolio.
2. In the app, open **WhatsApp > API Setup**. Meta gives you a **test phone number** (free, can message up to
   5 numbers you add). Note the **Phone number ID**.
3. Under **To**, add your own WhatsApp number and confirm the code Meta sends you.
4. Copy the **temporary access token** (lasts 24 hours; fine for the first test). For a lasting token:
   Business settings > **System users** > add an admin system user > **Generate token** for this app with
   `whatsapp_business_messaging` and `whatsapp_business_management`.
5. **App settings > Basic** > **App secret** > Show, and copy it.

## 2. Vercel environment variables (Production and Preview, type Sensitive)

| Name | Value |
| --- | --- |
| `WHATSAPP_TOKEN` | the access token from step 4 |
| `WHATSAPP_PHONE_NUMBER_ID` | the Phone number ID from step 2 (not the phone number itself) |
| `WHATSAPP_APP_SECRET` | the App secret from step 5 |
| `WHATSAPP_VERIFY_TOKEN` | any long random phrase you make up; you type the same phrase in step 3 below |
| `WHATSAPP_DAILY_BILLS` | optional, bills per number per day (default 5) |
| `WHATSAPP_DAILY_QUESTIONS` | optional, questions per number per day (default 20) |
| `CRON_SECRET` | any long random phrase; Vercel sends it to the daily reminder job, which refuses calls without it |
| `WHATSAPP_REMINDER_TEMPLATE` | optional, the approved template's name (step 5); reminders stay off until it is set |
| `WHATSAPP_REMINDER_LANG` | optional, the template's language code (default `en`) |

Redeploy after saving them.

## 2b. Storage: what the bot remembers (Upstash Redis, free)

Vercel > **Storage** > **Create Database** > **Upstash for Redis** (free plan) > connect it to the
**sadabill** project. That adds `KV_REST_API_URL` and `KV_REST_API_TOKEN` (the bot also accepts
`UPSTASH_REDIS_REST_URL` / `UPSTASH_REDIS_REST_TOKEN`). Without them the bot works but keeps nothing:
no follow-up questions, no reminders.

## 3. Connect the webhook

In the Meta app: **WhatsApp > Configuration** > Webhook > **Edit**.
Callback URL `https://sadabill.vercel.app/wa/webhook`, Verify token = your `WHATSAPP_VERIFY_TOKEN`,
then **Verify and save**. Under **Webhook fields**, subscribe to **messages**.

## 4. Test

From your own WhatsApp, send "hi" to the test number: you get the welcome. Send a bill photo: you get the
answer, then an Urdu voice note (needs `ELEVENLABS_API_KEY`, already set). Then ask a question by text or
voice note, reply REMIND, and finally DELETE.

## 5. Reminder template (optional, needs Meta approval)

WhatsApp > **Message templates** > Create: category **Utility**, name e.g. `bill_due`, language English,
body with three values:

> Your {{1}} electricity bill of {{2}} is due on {{3}}. Paying on time avoids the late payment surcharge. Reply DELETE to stop reminders.

After Meta approves it, set `WHATSAPP_REMINDER_TEMPLATE=bill_due`. `vercel.json` runs `/wa/cron` daily at
04:00 UTC (9 AM in Pakistan). It sends each reminder once, 2 days before the due date, only to people who
replied REMIND. Cost: about $0.015 per reminder in Pakistan.

## Privacy and rules

- Decision (19 Dec 2026): keep minimal data for 30 days. Per number: the number itself (needed for
  reminders), the last bill's computed figures and checks, and the reminder date. Never the photo, never the
  model's raw output. The database key is a keyed hash, not the number. Each new bill resets the 30 days.
- DELETE or STOP erases the record and any reminder at once. The welcome message says all this.
- Daily caps are counted in the same store under a hashed key and expire after 2 days.
- Replies to people who messaged first are free on Meta's side (24-hour service window).
- Before going beyond the test number: Meta business verification, a display name, and a real number.
  Sending reminders later needs opt-in and approved message templates.
