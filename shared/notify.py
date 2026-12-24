"""Deliver one-time passwords.

OTP_DELIVERY=demo  (default)  no real message is sent: the code is printed in the terminal and shown on the page,
                              so the prototype works without an e-mail or SMS account.
OTP_DELIVERY=email            send a real e-mail through SMTP (e.g. Gmail with an App Password):
                              export SMTP_HOST=smtp.gmail.com SMTP_PORT=587 SMTP_USER=you@gmail.com
                              export SMTP_PASSWORD=<16-character app password>
SMS needs a paid provider (e.g. Twilio); in this prototype SMS codes always use demo mode.
"""
import os
import smtplib
from email.message import EmailMessage

from shared.config import OTP_DELIVERY, OTP_TTL_MINUTES


def send_otp(channel: str, destination: str, code: str) -> str:
    """Send the code. Returns 'email' if a real e-mail was sent, otherwise 'demo'."""
    if channel == "email" and OTP_DELIVERY == "email" and os.environ.get("SMTP_HOST"):
        msg = EmailMessage()
        msg["Subject"] = f"Your claim portal code: {code}"
        msg["From"] = os.environ.get("SMTP_FROM", os.environ.get("SMTP_USER", ""))
        msg["To"] = destination
        msg.set_content(f"Your one-time code is {code}.\nIt expires in {OTP_TTL_MINUTES} minutes.\n"
                        "If you did not ask for this code, you can ignore this e-mail.")
        with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", 587)), timeout=20) as s:
            s.starttls()
            s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            s.send_message(msg)
        return "email"
    print(f"[DEMO OTP] {channel} to {destination}: {code}", flush=True)
    return "demo"
