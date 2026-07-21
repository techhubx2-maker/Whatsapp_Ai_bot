# TechHubX Telecaller Bot

Simple Telegram bot to collect telecalling leads for techhubx.in, export CSV, and optionally place calls or send SMS via Twilio.

Quick start

1. Copy `.env.example` to `.env` and set `BOT_TOKEN` (Telegram bot token). Optionally add Twilio keys.
2. Create a virtualenv and install requirements:

```bash
python -m venv venv
venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

3. Run the bot:

```bash
python telegram_bot.py
```

Commands
- `/start` — Intro
- `/newlead` — Start lead entry conversation
- `/listleads` — Show recent leads
- `/export` — Export leads as CSV and receive file
- `/lead <id>` — Show lead details
- `/call <id>` — (Optional) Initiate call via Twilio
- `/sms <id> <message>` — (Optional) Send SMS via Twilio

Notes
- Leads are stored in `leads.db` by default (SQLite).
- For Twilio functionality set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_FROM_NUMBER` in `.env`.
