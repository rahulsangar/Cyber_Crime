# ScamWatch

Agentic AI for Cyber Patrolling and Digital Intelligence (TN Police Hackathon 2026, PS2).
Runs fully on a local computer with a local LLM (Ollama + Qwen2.5). All test data is fictional.

## Pipeline

1. `extract.py`: reads complaints (XLSX/CSV) and extracts URLs, domains, UPI IDs, phones, emails, handles, bank and wallet details with regex. Writes `indicators.csv` and shows indicators repeated across complaints.
2. `llm_extract.py`: local Qwen classifies the fraud type with a short reason (`llm_results.csv`).
3. `web_check.py`: passively opens each site in a headless browser. Records final URL, status, title, DNS, WHOIS, certificate, login-form and payment-word detection, plus a screenshot with SHA-256 hash. Failures are recorded. It never submits forms, pays, or bypasses CAPTCHA.
4. `demo_server.py`: serves 3 fictional training pages on localhost for safe testing.
5. `make_complaints.py`: generates 20 fictional complaints (`.example` domains never resolve).

## Setup

```
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium
ollama pull qwen2.5:7b
```

## Run

```
python make_complaints.py
python extract.py complaints.xlsx
python llm_extract.py complaints.xlsx 3
python demo_server.py                      # terminal 1
python web_check.py --url http://localhost:8000/invest.html   # terminal 2
```

## Safety

Human verification is required before any classification or takedown. Only analyse real suspicious links inside a virtual machine or on a spare device.
