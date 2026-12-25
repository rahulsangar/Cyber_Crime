"""risk_score.py - Step 4: explainable, configurable risk score for each website.

Run:  python risk_score.py
Needs (from earlier steps): indicators.csv, web_results.csv, llm_results.csv
Settings: risk_config.json (weights and word lists can be edited without code)
Output: risk_report.csv

Every point in a score has a written reason. The score only RANKS sites for review:
a human officer must verify before any notice or action.
"""
import json
import re
import sys
import time
from difflib import SequenceMatcher

import pandas as pd


def read(name, required=True):
    try:
        return pd.read_csv(name, dtype=str).fillna("")
    except FileNotFoundError:
        if required:
            sys.exit(f"Missing {name}. Run the earlier steps first.")
        return pd.DataFrame()


def split_ids(s):
    return [x.strip() for x in str(s).split(",") if x.strip() and x.strip() != "TEST"]


def build_context(cfg):
    ind = read("indicators.csv")
    llm = read("llm_results.csv", required=False)
    fraud = dict(zip(llm["Complaint ID"], llm["fraud_type"])) if not llm.empty else {}

    # indicators (UPI, bank, phone...) that appear in 2+ complaints = linked cases
    shared = {}  # complaint id -> list of shared values
    sel = ind[ind["Indicator Type"].isin(cfg["shared_identifier_types"])]
    counts = sel.groupby("Value")["Complaint ID"].nunique()
    for _, r in sel.iterrows():
        if counts[r["Value"]] >= 2:
            shared.setdefault(r["Complaint ID"], set()).add(r["Value"])
    return fraud, shared


def domain_status(domain, cfg):
    """Compare a domain with the local lists in risk_config.json."""
    def listed(name):
        return any(domain == d or domain.endswith("." + d) for d in cfg.get(name, []))
    if listed("blacklist"):
        return "Blacklisted"
    if listed("whitelist"):
        return "Whitelisted"
    if listed("previously_reported"):
        return "Previously Reported"
    return "New"


def lookalike(domain, cfg):
    """Find typo copies (amaz0n) of brand names. Returns a reason or ''."""
    for part in re.split(r"[.-]", domain):
        fixed = part.translate(str.maketrans("0135", "oles"))
        for brand in cfg.get("protected_brands", []):
            if part == brand:
                continue
            if fixed == brand or (len(brand) >= 5 and SequenceMatcher(None, part, brand).ratio() >= 0.8):
                return f"'{part}' looks like '{brand}'"
    return ""


def score_row(row, cfg, fraud, shared):
    w, reasons, score = cfg["weights"], [], 0

    def add(key, text):
        nonlocal score
        score += w[key]
        reasons.append(f"+{w[key]} {text}")

    ids = split_ids(row["Complaint IDs"])
    reached = row.get("http_status", "") != ""
    domain = row["Domain"].lower()

    # ----- evidence from the live page (only if the page could be opened) -----
    if reached:
        words = [x for x in row.get("payment_words_found", "").split(", ") if x]
        if words:
            add("payment_words", f"page asks for payment ({', '.join(words)})")
            if len(words) >= cfg["many_payment_words_min"]:
                add("many_payment_words", f"{len(words)} different payment terms on one page")
        if row.get("has_login_form", "").lower() == "true":
            add("login_form", "page has a password field (possible credential collection)")

        age = pd.to_numeric(row.get("domain_age_days", ""), errors="coerce")
        if pd.isna(age):
            add("domain_age_unknown", "domain age could not be verified")
        elif age < 30:
            add("domain_age_lt_30_days", f"domain registered only {int(age)} days ago")
        elif age < 180:
            add("domain_age_lt_180_days", f"domain is young ({int(age)} days old)")
        elif age < 365:
            add("domain_age_lt_365_days", f"domain is under a year old ({int(age)} days)")

        if row.get("ssl_issuer", "").startswith("none"):
            add("no_https", "site uses plain HTTP, no certificate")

        text = (row.get("title", "") + " " + row.get("visible_text", "")).lower()
        hits = [k for k in cfg["suspicious_keywords"] if k in text]
        if len(hits) >= cfg["suspicious_text_min_matches"]:
            add("suspicious_text", f"scam-style wording ({', '.join(hits[:4])})")

    # ----- local intelligence lists -----
    known = domain_status(domain, cfg)
    if known == "Blacklisted":
        add("blacklisted", "domain is in the local blacklist")
    elif known == "Previously Reported":
        add("previously_reported", "domain was reported earlier")
    copy = lookalike(domain, cfg)
    if copy and known != "Whitelisted":
        add("typo_lookalike", f"possible typo copy: {copy}")

    # ----- evidence from the complaints (works even if the site is down) -----
    brand = [b for b in cfg["brand_words"] if b in domain]
    if brand:
        add("brand_lookalike", f"domain name uses trusted-looking words ({', '.join(brand[:3])})")

    if len(ids) >= 3:
        add("three_plus_complaints", f"reported in {len(ids)} complaints")
    elif len(ids) == 2:
        add("two_complaints", "reported in 2 complaints")

    linked = sorted({v for i in ids for v in shared.get(i, [])})
    if linked:
        add("shared_identifier", f"linked by shared identifiers ({', '.join(linked[:3])})")

    types = sorted({fraud.get(i, "") for i in ids} - {""})
    if any(t in cfg["high_risk_fraud_types"] for t in types):
        add("high_risk_fraud_type", f"complaint classified as {', '.join(types)}")

    score = min(score, 100)
    level = "High" if score >= cfg["levels"]["high"] else "Medium" if score >= cfg["levels"]["medium"] else "Low"

    if not reached:
        status = row.get("access_error") or "Not opened"
        reasons.append(f"NOTE: site not verified ({status}); score uses complaint evidence only")
        level += " (unverified)"
    else:
        status = f"HTTP {row.get('http_status', '').split('.')[0]}"

    return {
        "Domain": row["Domain"], "Domain Status": known, "URL": row["URL"], "Risk Score": score, "Risk Level": level,
        "Reasons": " | ".join(reasons) if reasons else "no risk indicators found",
        "Complaint IDs": row["Complaint IDs"], "Fraud Types": ", ".join(types),
        "Site Status": status, "Screenshot": row.get("screenshot", ""),
        "Screenshot SHA256": row.get("screenshot_sha256", ""),
        "Officer Decision": "PENDING HUMAN REVIEW",
    }


def main():
    with open("risk_config.json", encoding="utf-8") as f:
        cfg = json.load(f)
    web = read("web_results.csv")
    fraud, shared = build_context(cfg)
    report = pd.DataFrame([score_row(r, cfg, fraud, shared) for _, r in web.iterrows()])
    report = report.sort_values("Risk Score", ascending=False)

    name = "risk_report.csv"
    try:
        report.to_csv(name, index=False)
    except PermissionError:
        name = f"risk_report_{int(time.time())}.csv"
        report.to_csv(name, index=False)

    print(report[["URL", "Risk Score", "Risk Level", "Site Status"]].to_string(index=False))
    print(f"\nSaved {name}. Open it to read the reasons for each score.")


if __name__ == "__main__":
    main()
