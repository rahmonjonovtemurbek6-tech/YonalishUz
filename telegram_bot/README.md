# Telegram bot

The bot runs as a separate process, while using the Django backend for its
database, account, and Telegram update handling.

Install the dependencies from `backend/requirements.txt` and configure
`TELEGRAM_BOT_TOKEN` in `backend/.env`. From the repository root, start polling
with:

```powershell
python telegram_bot\run.py
```

The backend's `python manage.py run_telegram_bot` command remains available.
Do not run polling while a Telegram webhook is active.
