"""Customer accounts: sign up with e-mail + phone, log in with a one-time password (OTP).

Flow
  Create account:  name + e-mail + phone  ->  OTP sent  ->  customer types the code  ->  account verified, logged in
  Log in:          e-mail or phone        ->  OTP sent  ->  customer types the code  ->  logged in

Security choices (kept simple for a prototype, same ideas as real apps)
  - the OTP is never stored, only a salted SHA-256 hash of it
  - a code expires after OTP_TTL_MINUTES and can be tried OTP_MAX_ATTEMPTS times
  - a new code can only be requested every OTP_RESEND_SECONDS; asking for a new code cancels the old one
"""
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta
from typing import Optional, Tuple

from shared.config import OTP_LENGTH, OTP_MAX_ATTEMPTS, OTP_RESEND_SECONDS, OTP_TTL_MINUTES
from shared.db import connect, now

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")


class AuthError(Exception):
    """A message that can be shown to the customer as it is."""


# ---------------------------------------------------------------- input checks
def clean_email(email: str) -> str:
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise AuthError("Please enter a valid e-mail address.")
    return email


def clean_phone(phone: str) -> str:
    """Return +<country code><number>. Singapore numbers without a country code get +65."""
    raw = (phone or "").strip()
    digits = re.sub(r"\D", "", raw)
    if raw.startswith("+"):
        number = "+" + digits
    elif len(digits) == 8 and digits[0] in "689":          # local Singapore number
        number = "+65" + digits
    elif digits.startswith("00"):
        number = "+" + digits[2:]
    else:
        number = "+" + digits
    if not 9 <= len(number) <= 16:
        raise AuthError("Please enter a valid phone number, e.g. 8123 4567 or +65 8123 4567.")
    return number


def mask(destination: str) -> str:
    """Show only part of an e-mail / phone, e.g. t•••@gmail.com or +65••••4567."""
    if "@" in destination:
        name, domain = destination.split("@", 1)
        return f"{name[0]}•••@{domain}"
    return destination[:3] + "•" * (len(destination) - 7) + destination[-4:]


# ---------------------------------------------------------------- accounts
def register(full_name: str, email: str, phone: str) -> dict:
    full_name = (full_name or "").strip()
    if len(full_name) < 2:
        raise AuthError("Please enter your full name.")
    email, phone = clean_email(email), clean_phone(phone)
    with connect() as conn:
        old = conn.execute("SELECT * FROM users WHERE email=? OR phone=?", (email, phone)).fetchone()
        if old and old["verified_at"]:
            raise AuthError("An account with this e-mail or phone already exists. Please log in instead.")
        if old:   # signed up before but never confirmed the code: update the details and try again
            conn.execute("UPDATE users SET full_name=?, email=?, phone=? WHERE user_id=?",
                         (full_name, email, phone, old["user_id"]))
            user_id = old["user_id"]
        else:
            user_id = conn.execute("INSERT INTO users (full_name, email, phone, created_at) VALUES (?,?,?,?)",
                                   (full_name, email, phone, now())).lastrowid
    return get_user(user_id)


def get_user(user_id: int) -> Optional[dict]:
    with connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
    return dict(row) if row else None


def find_user(email_or_phone: str) -> dict:
    """Find a verified account by e-mail or phone number."""
    value = (email_or_phone or "").strip()
    with connect() as conn:
        if "@" in value:
            row = conn.execute("SELECT * FROM users WHERE email=?", (clean_email(value),)).fetchone()
        else:
            row = conn.execute("SELECT * FROM users WHERE phone=?", (clean_phone(value),)).fetchone()
    if not row or not row["verified_at"]:
        raise AuthError("We could not find an account with these details. Please create an account first.")
    return dict(row)


# ---------------------------------------------------------------- one-time passwords
def _hash(code: str, salt: str) -> str:
    return hashlib.sha256((salt + code).encode()).hexdigest()


def create_otp(user: dict, channel: str) -> Tuple[str, str]:
    """Make a new code for this user. Returns (code, destination). The caller sends it."""
    destination = user["email"] if channel == "email" else user["phone"]
    with connect() as conn:
        last = conn.execute("SELECT created_at FROM otp_codes WHERE user_id=? ORDER BY otp_id DESC LIMIT 1",
                            (user["user_id"],)).fetchone()
        if last:
            wait = OTP_RESEND_SECONDS - (datetime.now() - datetime.fromisoformat(last["created_at"])).total_seconds()
            if wait > 0:
                raise AuthError(f"Please wait {int(wait) + 1} seconds before asking for a new code.")
        # a new code cancels any older unused code
        conn.execute("UPDATE otp_codes SET used_at=? WHERE user_id=? AND used_at IS NULL", (now(), user["user_id"]))
        code = "".join(secrets.choice("0123456789") for _ in range(OTP_LENGTH))
        salt = secrets.token_hex(8)
        expires = (datetime.now() + timedelta(minutes=OTP_TTL_MINUTES)).isoformat(timespec="seconds")
        conn.execute("""INSERT INTO otp_codes (user_id, channel, destination, code_hash, salt, created_at, expires_at)
                        VALUES (?,?,?,?,?,?,?)""",
                     (user["user_id"], channel, destination, _hash(code, salt), salt, now(), expires))
    return code, destination


def verify_otp(user: dict, code: str) -> dict:
    """Check the code the customer typed. Returns the logged-in user or raises AuthError."""
    code = re.sub(r"\D", "", code or "")
    with connect() as conn:
        otp = conn.execute("SELECT * FROM otp_codes WHERE user_id=? AND used_at IS NULL ORDER BY otp_id DESC LIMIT 1",
                           (user["user_id"],)).fetchone()
        if not otp:
            raise AuthError("Please ask for a new code.")
        if datetime.now() > datetime.fromisoformat(otp["expires_at"]):
            raise AuthError("This code has expired. Please ask for a new one.")
        if otp["attempts"] >= OTP_MAX_ATTEMPTS:
            raise AuthError("Too many wrong tries. Please ask for a new code.")
        correct = hmac.compare_digest(_hash(code, otp["salt"]), otp["code_hash"])
        if correct:
            conn.execute("UPDATE otp_codes SET used_at=? WHERE otp_id=?", (now(), otp["otp_id"]))
            conn.execute("UPDATE users SET verified_at=COALESCE(verified_at, ?), last_login_at=? WHERE user_id=?",
                         (now(), now(), user["user_id"]))
        else:
            conn.execute("UPDATE otp_codes SET attempts = attempts + 1 WHERE otp_id=?", (otp["otp_id"],))
    # raise only after the block above has saved (an error inside 'with' would undo the attempt counter)
    if not correct:
        left = OTP_MAX_ATTEMPTS - otp["attempts"] - 1
        raise AuthError(f"Wrong code. {left} tries left." if left > 0 else "Wrong code. Please ask for a new code.")
    return get_user(user["user_id"])
