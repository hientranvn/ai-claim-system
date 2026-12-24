"""APP 2 - Rules engine (no web page): checks every SUBMITTED claim and decides.

  - all rules pass  -> AUTO_APPROVED
  - any rule fails  -> PENDING_REVIEW (goes to the claim officer, with the reasons)

Run once:          python rules_engine.py
Keep running:      python rules_engine.py --watch      (checks every 5 seconds)
"""
import sys
import time

from shared import db
from shared.config import AUTO_APPROVED, PENDING_REVIEW, SUBMITTED
from shared.rules import evaluate


def process_new_claims() -> int:
    claims = sorted(db.get_claims([SUBMITTED]), key=lambda c: c["claim_id"])   # oldest first
    for c in claims:
        claim = db.get_claim(c["claim_id"])
        flags = evaluate(claim)
        if flags:
            db.set_status(claim["claim_id"], PENDING_REVIEW, "rules_engine", flags,
                          f"{len(flags)} check(s) need a claim officer")
            print(f"Claim #{claim['claim_id']}: PENDING_REVIEW -> {flags}")
        else:
            db.set_status(claim["claim_id"], AUTO_APPROVED, "rules_engine", [], "All checks passed")
            print(f"Claim #{claim['claim_id']}: AUTO_APPROVED")
    return len(claims)


if __name__ == "__main__":
    if "--watch" in sys.argv:
        print("Rules engine running. Press Ctrl+C to stop.")
        while True:
            process_new_claims()
            time.sleep(5)
    else:
        n = process_new_claims()
        print(f"Processed {n} claim(s).")
