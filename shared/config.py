"""Shared settings for every app in the claim system."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("CLAIMS_DB", BASE_DIR / "data" / "claims.db"))
STORAGE_DIR = Path(os.environ.get("CLAIMS_STORAGE", BASE_DIR / "data" / "documents"))

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-4-hydrogen")
# If the main model is busy (503) or not available, try these next, in order
GEMINI_FALLBACK_MODELS = [m.strip() for m in os.environ.get(
    "GEMINI_FALLBACK_MODELS", "gemini-3.5-flash-lite,gemini-flash-latest,gemini-flash-lite-latest").split(",") if m.strip()]

# Auto-approval policy (change these to tune the rules engine)
AUTO_APPROVE_MAX_AMOUNT = float(os.environ.get("AUTO_APPROVE_MAX_AMOUNT", 500))   # SGD
DATE_TOLERANCE_DAYS = 3          # documents may be dated up to N days after discharge
AMOUNT_TOLERANCE = 0.01          # 1% tolerance when comparing totals

# Limits on AI use (protect the Gemini key when the app is online)
AI_DAILY_LIMIT = int(os.environ.get("AI_DAILY_LIMIT", 0))      # AI reads per day for the whole app; 0 = no limit
AI_SESSION_LIMIT = int(os.environ.get("AI_SESSION_LIMIT", 0))  # AI reads per visitor session; 0 = no limit
MAX_FILES_PER_READ = 6
MAX_FILE_MB = 5

# Customer login with one-time passwords (OTP)
OTP_LENGTH = 6
OTP_TTL_MINUTES = 5            # a code expires after 5 minutes
OTP_MAX_ATTEMPTS = 5           # wrong tries allowed per code
OTP_RESEND_SECONDS = 30        # wait before asking for a new code
# How codes are delivered: "demo" shows the code on screen + in the terminal (no real email/SMS needed).
# Set OTP_DELIVERY=email and SMTP_HOST / SMTP_PORT / SMTP_USER / SMTP_PASSWORD to send real e-mails.
OTP_DELIVERY = os.environ.get("OTP_DELIVERY", "demo")

# Claim statuses (the life cycle of a claim)
SUBMITTED = "SUBMITTED"              # customer submitted, waiting for rules engine
AUTO_APPROVED = "AUTO_APPROVED"      # rules engine approved it
PENDING_REVIEW = "PENDING_REVIEW"    # sent to a claim officer
APPROVED = "APPROVED"                # officer approved
REJECTED = "REJECTED"                # officer rejected
ALL_STATUSES = [SUBMITTED, AUTO_APPROVED, PENDING_REVIEW, APPROVED, REJECTED]
