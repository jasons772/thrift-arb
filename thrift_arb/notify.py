"""
thrift_arb/notify.py

Gmail SMTP send. Minimal, no rate limiting yet (add if we run into
digest spam). Fresh implementation informed by the trading bot's
`src/notify/notifier.py` (which has a 700-line class heavy on
trading-specific templates); this version is just the SMTP core.
"""
from __future__ import annotations

import logging
import os
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


log = logging.getLogger(__name__)


def send_email(
    subject: str,
    body_text: str,
    body_html: str | None = None,
    to_addr: str | None = None,
) -> bool:
    """Send an email via Gmail SMTP. Returns True on success.

    Uses env vars: GMAIL_SENDER, GMAIL_APP_PASSWORD, GMAIL_RECIPIENT
    (recipient defaults to sender if unset).
    """
    sender = os.environ.get("GMAIL_SENDER")
    password = os.environ.get("GMAIL_APP_PASSWORD")
    recipient = to_addr or os.environ.get("GMAIL_RECIPIENT") or sender

    if not (sender and password and recipient):
        log.error("Gmail env not configured (GMAIL_SENDER / GMAIL_APP_PASSWORD)")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient
    msg.attach(MIMEText(body_text, "plain"))
    if body_html:
        msg.attach(MIMEText(body_html, "html"))

    try:
        ctx = ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ctx) as s:
            s.login(sender, password)
            s.send_message(msg)
    except Exception as e:
        log.exception("SMTP send failed: %s", e)
        return False

    log.info("email sent to %s: %s", recipient, subject)
    return True
