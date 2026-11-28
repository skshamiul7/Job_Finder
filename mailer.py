"""Sends the password-reset code by email.

Settings come from mail_config.json (next to app.py) or from environment variables.
Gmail example: host smtp.gmail.com, port 587, user = your Gmail address, password = a Google "App password".
If nothing is configured, the app prints the code in its own terminal window instead (fine on your own PC).
"""
import json, os, smtplib, ssl
from email.message import EmailMessage

CONFIG_FILE = "mail_config.json"
ENV = {"host": "JOBFINDER_SMTP_HOST", "port": "JOBFINDER_SMTP_PORT", "user": "JOBFINDER_SMTP_USER",
       "password": "JOBFINDER_SMTP_PASSWORD", "from": "JOBFINDER_SMTP_FROM"}


def load():
    cfg = {}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, encoding="utf-8") as f:
                cfg = json.load(f)
        except Exception as e:
            print(f"[mail] Could not read {CONFIG_FILE}: {e}")
    for k, name in ENV.items():
        if os.environ.get(name):
            cfg[k] = os.environ[name]
    cfg["password"] = str(cfg.get("password", "")).replace(" ", "")     # Google shows app passwords with spaces
    cfg["port"] = int(cfg.get("port") or 587)
    return cfg


def configured():
    c = load()
    return bool(c.get("host") and c.get("user") and c.get("password"))


def send(to, subject, body):
    c = load()
    msg = EmailMessage()
    msg["Subject"], msg["To"] = subject, to
    msg["From"] = c.get("from") or c["user"]
    msg.set_content(body)
    if c["port"] == 465:
        with smtplib.SMTP_SSL(c["host"], 465, timeout=20, context=ssl.create_default_context()) as s:
            s.login(c["user"], c["password"]); s.send_message(msg)
    else:
        with smtplib.SMTP(c["host"], c["port"], timeout=20) as s:
            s.starttls(context=ssl.create_default_context())
            s.login(c["user"], c["password"]); s.send_message(msg)
