# ScamWatch

Agentic AI for Cyber Patrolling and Digital Intelligence (TN Police Hackathon 2026, PS2).
Runs on a local computer with a local LLM (Ollama + Qwen2.5). All test data is fictional.

## Pipeline

1. `extract.py`: reads complaints (XLSX/CSV), including any "suspect" columns, and extracts URLs, domains, UPI IDs, phones, emails, social handles, bank and wallet details. Shows indicators repeated across complaints.
2. `llm_extract.py`: local Qwen classifies the fraud type with a short reason.
3. `web_check.py`: passively opens each site and records final URL, status, DNS, WHOIS, certificate, and a screenshot with SHA-256 hash. It never submits forms or pays.
4. `risk_score.py`: gives each site a risk score with a reason for every point. It also checks local blacklist/whitelist entries and lookalike domains. Weights and lists are in `risk_config.json`.
5. `app.py`: officer review screen to confirm or reject sites and red flags, with saved history.
6. `notice.py`: drafts Section 79(3)(b) notices (DOCX and PDF) for officer-confirmed sites only.

7. `network.py`: links complaints that share a UPI ID, phone, handle, domain or account into networks.

8. `run_all.py`: runs extraction, LLM classification, network linking, website checks and scoring with one command, retrying failed steps.

Test tools: `make_complaints.py` creates 20 fictional complaints; `demo_server.py` serves 3 fictional pages on localhost.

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
python network.py
python demo_server.py        # terminal 1, leave running
```

In terminal 2:

```
python web_check.py --url http://localhost:8000/invest.html http://localhost:8000/bank.html http://localhost:8000/shop.html
python risk_score.py
streamlit run app.py         # review and confirm a site
python notice.py             # terminal 3, or after closing the app
```

## Quick run

```
python run_all.py --demo    # demo pages; leave out --demo for complaint domains
streamlit run app.py
```

## Safety

Human verification is required before any classification or takedown. Notices are drafts and are not valid until signed by an authorised officer (DIG rank or above for police). Only analyse real suspicious links inside a virtual machine or on a spare device.

## Planned

Payment risk score, and periodic monitoring.
