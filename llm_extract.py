"""llm_extract.py - Step 2: use local Qwen (via Ollama) on top of regex.

Needs Ollama running and:  ollama pull qwen2.5:7b
Run:  python llm_extract.py complaints.xlsx
Output: llm_results.csv (fraud type + extra indicators per complaint)
Tip: test with 3 rows first:  python llm_extract.py complaints.xlsx 3
"""
import json
import re
import sys
import time

import pandas as pd
import requests

from extract import extract, TEXT_COL, ID_COL  # reuse Step 1 regex

MODEL = "qwen2.5:7b"          # use "qwen2.5:3b" for faster testing
OLLAMA_URL = "http://localhost:11434/api/generate"

FRAUD_TYPES = [
    "investment_trading_fraud", "fake_job_task_scam", "fake_ecommerce",
    "customer_care_impersonation", "phishing", "loan_app_fraud",
    "fake_government_site", "sextortion", "gift_card_lottery", "other",
]

PROMPT = """You are a cyber crime analyst assistant. Read the complaint and return ONLY JSON.

Rules:
- Only list indicators that are written in the complaint text. Never invent any.
- indicator types allowed: url, domain, upi_id, phone, email, social_handle, bank_account, crypto_wallet, other
- fraud_type must be one of: {types}
- reason: one short sentence explaining the fraud_type from the text.

JSON format:
{{"fraud_type": "...", "reason": "...", "indicators": [{{"type": "...", "value": "..."}}]}}

Complaint:
\"\"\"{text}\"\"\"
"""


# Speed switch. On a CPU, time depends mostly on how many words the model WRITES.
# False = only fraud_type + short reason (about 3x faster; regex already finds indicators)
# True  = also ask the model for extra indicators (slower)
FIND_EXTRA = False

PROMPT_FAST = """You are a cyber crime analyst assistant. Return ONLY JSON.
fraud_type must be one of: {types}
reason: max 12 words, based only on the text.
Format: {{"fraud_type": "...", "reason": "..."}}

Complaint:
\"\"\"{text}\"\"\"
"""


def norm(v):
    """Lowercase and drop spaces/symbols so '+91 98765 01234' matches '9876501234'."""
    return re.sub(r"[^a-z0-9@.]", "", str(v).lower())


def ask_qwen(text):
    body = {
        "model": MODEL,
        "prompt": (PROMPT if FIND_EXTRA else PROMPT_FAST).format(
            types=", ".join(FRAUD_TYPES), text=text),
        "format": "json",          # forces valid JSON
        "stream": False,
        "options": {"temperature": 0, "num_predict": 250 if FIND_EXTRA else 80, "num_ctx": 2048},
        "keep_alive": "10m",       # keep model in RAM between calls
    }
    r = requests.post(OLLAMA_URL, json=body, timeout=300)
    r.raise_for_status()
    return json.loads(r.json()["response"])


def main(path, limit=None):
    df = pd.read_excel(path)
    if limit:
        df = df.head(limit)

    out_rows = []
    for i, r in df.iterrows():
        text = str(r[TEXT_COL])
        regex_found = {(t, v) for t, v in extract(text)}
        t0 = time.time()
        try:
            data = ask_qwen(text)
        except Exception as e:  # keep going if one complaint fails
            print(f"{r[ID_COL]}: LLM failed -> {e}")
            out_rows.append({"Complaint ID": r[ID_COL], "fraud_type": "error",
                             "reason": str(e), "llm_only_indicators": ""})
            continue

        fraud = data.get("fraud_type", "other")
        if fraud not in FRAUD_TYPES:
            fraud = "other"

        # keep only LLM indicators that really appear in the text (anti-hallucination)
        regex_values = [norm(v) for _, v in regex_found if len(norm(v)) >= 4]
        extra = []
        for ind in data.get("indicators", []):
            val = str(ind.get("value", "")).strip()
            nv = norm(val)
            if not val or val.lower() not in text.lower():
                continue  # not in the complaint text -> ignore (hallucination)
            # skip if regex already found it (even if formatted differently)
            if any(rv in nv or nv in rv for rv in regex_values):
                continue
            extra.append(f"{ind.get('type', 'other')}:{val}")

        print(f"{r[ID_COL]}  {fraud:<28} extra={len(extra)}  ({time.time()-t0:.1f}s)")
        out_rows.append({
            "Complaint ID": r[ID_COL],
            "fraud_type": fraud,
            "reason": data.get("reason", ""),
            "llm_only_indicators": "; ".join(extra),
        })

    result = pd.DataFrame(out_rows)
    name = "llm_results.csv"
    try:
        result.to_csv(name, index=False)
    except PermissionError:  # file is open in Excel -> save under a new name
        name = f"llm_results_{int(time.time())}.csv"
        result.to_csv(name, index=False)
        print("llm_results.csv is open in another program, so I used a new name.")
    print(f"\nSaved {name}")


if __name__ == "__main__":
    p = sys.argv[1] if len(sys.argv) > 1 else "complaints.xlsx"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else None
    main(p, n)
