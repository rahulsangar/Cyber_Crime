"""app.py - Step 5: officer review screen.

Run:  streamlit run app.py
Needs: risk_report.csv (from risk_score.py)
Saves: decisions.csv (every save is added as a new line, so there is a history)
"""
import hashlib
import os
from datetime import datetime

import pandas as pd
import streamlit as st

REPORT, DECISIONS = "risk_report.csv", "decisions.csv"
DECISION_OPTIONS = ["Confirmed", "Rejected", "Requires Further Examination",
                    "Benign / False Positive"]
CATEGORIES = [
    "Phishing website", "Fake website", "Impersonation website", "Fake government website",
    "Fake banking/financial website", "Fake investment/trading website", "Fake loan website",
    "Fake job/recruitment website", "Fake e-commerce/shopping website",
    "Fake customer-care/support website", "Fake service-provider website",
    "Fake social-media/login page", "Malware/malicious download website",
    "Scam/fraud landing page", "Gambling/betting-related website", "Illegal content website",
    "Fraudulent payment website", "Cryptocurrency scam website", "Other cyber-fraud website",
    "Suspicious - category undetermined", "Benign/legitimate website",
]
# suggestion from the complaint's fraud type (the officer can change it)
SUGGEST = {
    "investment_trading_fraud": "Fake investment/trading website",
    "fake_job_task_scam": "Fake job/recruitment website",
    "fake_ecommerce": "Fake e-commerce/shopping website",
    "customer_care_impersonation": "Fake customer-care/support website",
    "phishing": "Phishing website",
    "loan_app_fraud": "Fake loan website",
    "fake_government_site": "Fake government website",
}


def load(path):
    try:
        return pd.read_csv(path, dtype=str).fillna("")
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame()


def latest_decision(history, url):
    if history.empty:
        return {}
    rows = history[history["URL"] == url]
    return {} if rows.empty else rows.iloc[-1].to_dict()


st.set_page_config(page_title="ScamWatch Review", layout="wide")
st.title("ScamWatch - Officer Review")

report = load(REPORT)
if report.empty:
    st.error("No risk_report.csv found. Run web_check.py and then risk_score.py first.")
    st.stop()
history = load(DECISIONS)


def status(row):
    d = latest_decision(history, row["URL"])
    if not d:
        return "Pending"
    if d.get("Screenshot SHA256", "") != row.get("Screenshot SHA256", ""):
        return "Pending (new evidence)"
    return d["Decision"]


report["Review"] = report.apply(status, axis=1)
st.dataframe(report[["URL", "Domain Status", "Risk Score", "Risk Level", "Site Status", "Review"]],
             hide_index=True)

url = st.selectbox("Website to review", report["URL"].tolist())
row = report[report["URL"] == url].iloc[0]
prev = latest_decision(history, url)

left, right = st.columns(2)
with left:
    st.subheader("Evidence")
    shot = row.get("Screenshot", "")
    if shot and os.path.exists(shot):
        with open(shot, "rb") as f:
            data = f.read()
        st.image(data)
        if hashlib.sha256(data).hexdigest() == row.get("Screenshot SHA256", ""):
            st.success("Screenshot hash matches the recorded SHA-256")
        else:
            st.error("Screenshot has CHANGED since capture. Do not use as evidence.")
    else:
        st.warning("No screenshot for this site")
    st.caption(f"SHA-256: {row.get('Screenshot SHA256', '') or '-'}")
    st.write("**Complaint IDs:**", row.get("Complaint IDs", ""))
    st.write("**Fraud type from complaint:**", row.get("Fraud Types", "") or "-")

with right:
    st.subheader(f"Risk {row['Risk Score']}/100 - {row['Risk Level']}")
    with st.form(f"review_{url}"):
        st.write("Tick each red flag you agree with:")
        saved_flags = prev.get("Confirmed Flags", "").split(" | ")
        confirmed = []
        for i, reason in enumerate(row["Reasons"].split(" | ")):
            if reason.startswith("NOTE:") or reason == "no risk indicators found":
                st.info(reason)
            elif st.checkbox(reason, value=reason in saved_flags, key=f"{url}_{i}"):
                confirmed.append(reason)

        first_type = row.get("Fraud Types", "").split(", ")[0]
        default = prev.get("Category") or SUGGEST.get(first_type, "Suspicious - category undetermined")
        category = st.selectbox("Website category", CATEGORIES,
                                index=CATEGORIES.index(default), key=f"cat_{url}")
        decision = st.radio("Decision", DECISION_OPTIONS, index=None, key=f"dec_{url}")
        officer = st.text_input("Officer name", key="officer")
        remarks = st.text_area("Remarks / supporting evidence",
                               value=prev.get("Remarks", ""), key=f"rem_{url}")
        submitted = st.form_submit_button("Save decision")

    if submitted:
        if not decision or not officer.strip():
            st.error("Choose a decision and enter the officer name.")
        else:
            entry = pd.DataFrame([{
                "Time": datetime.now().isoformat(timespec="seconds"), "URL": url,
                "Domain": row["Domain"], "Decision": decision, "Category": category,
                "Confirmed Flags": " | ".join(confirmed), "Officer": officer.strip(),
                "Remarks": remarks, "Screenshot SHA256": row.get("Screenshot SHA256", ""),
                "Complaint IDs": row.get("Complaint IDs", ""),
            }])
            entry.to_csv(DECISIONS, mode="a", header=not os.path.exists(DECISIONS), index=False)
            st.rerun()

    if prev:
        st.caption(f"Last saved: {prev['Decision']} by {prev['Officer']} at {prev['Time']}")
