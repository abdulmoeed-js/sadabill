"""SadaBill on WhatsApp (pick 5, Dec 2026): send a bill photo, get the answer and an Urdu voice note back.

- graph.py    talks to Meta's WhatsApp Cloud API (download a photo, send text and audio)
- bot.py      what to reply to each incoming message (pure logic, testable without Meta)
- webhook.py  the HTTP side: Meta's verify handshake, signature check, then hand off to the bot
Turned on by setting WHATSAPP_TOKEN, WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_APP_SECRET and WHATSAPP_VERIFY_TOKEN.
"""
