"""AI step: send all documents of ONE claim to Gemini and get a filled claim draft back."""
import time
from pathlib import Path
from typing import List, Tuple

from google import genai
from google.genai import types

from shared.config import GEMINI_FALLBACK_MODELS, GEMINI_MODEL
from shared.models import ClaimDraft

MIME = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
        ".webp": "image/webp"}

PROMPT = """You are an insurance claims assistant. The files above are ALL the documents a customer uploaded for
ONE health insurance claim (for example invoice, prescription, X-ray report, discharge summary).

Fill in the claim schema:
- Use ONLY information written in the documents. Never guess or invent values; use null when missing.
- Dates must be YYYY-MM-DD.
- items: every charge line on the invoice(s); total_amount: the final invoice total.
- documents: one entry per file, using the exact file name shown in the label before it. Copy the patient name
  exactly as written on THAT document (do not correct spelling differences between documents).
- summary: 2-3 plain sentences a customer can easily check.
"""


def mime_for(file_name: str) -> str:
    return MIME.get(Path(file_name).suffix.lower(), "application/octet-stream")


def extract_claim(api_key: str, files: List[Tuple[str, bytes]]) -> ClaimDraft:
    """files = [(file_name, bytes), ...] -> ClaimDraft (validated)."""
    client = genai.Client(api_key=api_key)
    contents = []
    for name, data in files:
        contents.append(f"--- File: {name} ---")
        contents.append(types.Part.from_bytes(data=data, mime_type=mime_for(name)))
    contents.append(PROMPT)
    config = types.GenerateContentConfig(response_mime_type="application/json", response_schema=ClaimDraft)
    global LAST_MODEL
    response, LAST_MODEL = _generate_with_retry(client, contents, config)
    return ClaimDraft.model_validate_json(response.text)


LAST_MODEL = None   # which Gemini model read the last claim (shown in the customer app)

BUSY_WORDS = ("503", "UNAVAILABLE", "overloaded", "high demand", "429", "RESOURCE_EXHAUSTED", "500", "INTERNAL")
MISSING_WORDS = ("404", "NOT_FOUND", "not found", "not supported")


def _generate_with_retry(client, contents, config, tries_per_model: int = 3):
    """Call Gemini; if the model is busy, wait and retry, then switch to a backup model."""
    models = [GEMINI_MODEL] + [m for m in GEMINI_FALLBACK_MODELS if m != GEMINI_MODEL]
    problems = []                              # what went wrong with each model, for a clear message
    for model in models:
        for attempt in range(tries_per_model):
            try:
                response = client.models.generate_content(model=model, contents=contents, config=config)
                return response, model         # model name lets the app show which model read the documents
            except Exception as e:  # the SDK raises different error classes across versions
                text = str(e)
                if any(w in text for w in MISSING_WORDS):
                    problems.append(f"{model}: not available for this API key")
                    break                      # this model does not exist for this key: try the next one
                if any(w in text for w in BUSY_WORDS):
                    if attempt == tries_per_model - 1:
                        problems.append(f"{model}: busy (high demand)")
                    else:
                        time.sleep(2 * (2 ** attempt))   # wait 2s, 4s
                    continue
                raise                          # other errors (bad key, bad file): show them
    raise RuntimeError("No Gemini model could read the documents. " + " | ".join(problems)
                       + ". Try again in a few minutes, or set GEMINI_MODEL to a model your key can use.")
