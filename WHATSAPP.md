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

Redeploy after saving them.

## 3. Connect the webhook

In the Meta app: **WhatsApp > Configuration** > Webhook > **Edit**.
Callback URL `https://sadabill.vercel.app/wa/webhook`, Verify token = your `WHATSAPP_VERIFY_TOKEN`,
then **Verify and save**. Under **Webhook fields**, subscribe to **messages**.

## 4. Test

From your own WhatsApp, send "hi" to the test number: you get the welcome. Send a bill photo: you get the
answer, then an Urdu voice note (needs `ELEVENLABS_API_KEY`, already set).

## Privacy and rules

- Nothing is stored: the photo is read in memory, the reply is sent, and it's gone. The daily cap keeps a
  hashed number in memory for the day only.
- Replies to people who messaged first are free on Meta's side (24-hour service window).
- Before going beyond the test number: Meta business verification, a display name, and a real number.
  Sending reminders later needs opt-in and approved message templates.
