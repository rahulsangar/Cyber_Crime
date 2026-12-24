"""notice.py - Step 6: draft Section 79(3)(b) notices for officer-CONFIRMED sites only.

Run:  python notice.py
Needs: risk_report.csv, web_results.csv, decisions.csv (from app.py), notice_templates.json
Output: notices/<name>.docx and .pdf

These are DRAFTS. Under Rule 3(1)(d) of the IT Rules, 2021 (amended 2025), a police
intimation must come from a specially authorised officer not below the rank of DIG.
"""
import hashlib
import json
import os
import re
from datetime import date

import pandas as pd
from docx import Document
from fpdf import FPDF

OUT = "notices"
TITLE = "DRAFT - NOT VALID UNTIL REVIEWED AND SIGNED BY AN AUTHORISED OFFICER"


def sections(row, d, tpl):
    """The notice as (heading, text) pairs, shared by DOCX and PDF."""
    flags = "\n".join("- " + re.sub(r"^\+\d+ ", "", f) for f in d["Confirmed Flags"].split(" | "))
    return [
        ("", f"Date: {date.today():%d-%m-%Y}\nReference No: [TO BE ASSIGNED]\n"
             "To: The Grievance / Nodal Officer, [NAME OF INTERMEDIARY]"),
        ("Subject", "Intimation under Section 79(3)(b) of the Information Technology Act, 2000, read "
                    "with Rule 3(1)(d) of the IT (Intermediary Guidelines and Digital Media Ethics "
                    "Code) Rules, 2021"),
        ("Specific URL", f"{d['URL']}\nFinal URL after redirection: {row.get('final_url') or d['URL']}"),
        ("Legal provision", tpl["provision"]),
        ("Nature of the unlawful act", f"{tpl['act']}\nCategory verified by officer: {d['Category']}"),
        ("Grounds confirmed on review", flags),
        ("Officer remarks", d["Remarks"] or "-"),
        ("Evidence", f"Complaint IDs: {d['Complaint IDs']}\nScreenshot: {row['Screenshot']}\n"
                     f"SHA-256: {d['Screenshot SHA256']}"),
        ("Action requested", "Remove or disable access to the resource above expeditiously, within the "
                             "time the rules prescribe. Preserve the related records and confirm the "
                             "action taken."),
        ("Issuing authority", "Signature: ____________________\nName: \nRank (DIG or above): \n"
                              "Office and authorisation details: "),
    ]


def write_docx(path, parts):
    doc = Document()
    doc.add_heading(TITLE, level=1)
    for head, text in parts:
        if head:
            doc.add_heading(head, level=2)
        doc.add_paragraph(text)
    doc.save(path)


def write_pdf(path, parts):
    pdf = FPDF()
    pdf.add_page()

    def put(text, size, style=""):
        pdf.set_font("Helvetica", style, size)
        safe = text.encode("latin-1", "replace").decode("latin-1")  # built-in font limit
        pdf.multi_cell(0, size * 0.5, safe, wrapmode="CHAR" if len(max(safe.split(), key=len, default="")) > 60 else "WORD",
                       new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    put(TITLE, 13, "B")
    for head, text in parts:
        if head:
            put(head, 11, "B")
        put(text, 10)
    pdf.output(path)


def main():
    report = pd.read_csv("risk_report.csv", dtype=str).fillna("")
    try:
        history = pd.read_csv("decisions.csv", dtype=str).fillna("")
    except FileNotFoundError:
        raise SystemExit("No decisions.csv. Review sites in app.py first.")
    with open("notice_templates.json", encoding="utf-8") as f:
        templates = json.load(f)

    web = pd.read_csv("web_results.csv", dtype=str).fillna("")
    final = dict(zip(web["URL"], web["final_url"]))
    made = 0
    for _, d in history.drop_duplicates("URL", keep="last").iterrows():
        url = d["URL"]
        match = report[report["URL"] == url]
        why = ""
        if d["Decision"] != "Confirmed" or d["Category"] == "Benign/legitimate website":
            why = f"decision is {d['Decision']} / {d['Category']}"
        elif not d["Confirmed Flags"]:
            why = "no red flags were confirmed"
        elif match.empty:
            why = "not in the current risk_report.csv"
        else:
            row = match.iloc[0]
            shot = row["Screenshot"]
            if not shot or not os.path.exists(shot):
                why = "no screenshot evidence"
            else:
                with open(shot, "rb") as f:
                    if hashlib.sha256(f.read()).hexdigest() != d["Screenshot SHA256"]:
                        why = "screenshot differs from what the officer reviewed"
        if why:
            print(f"Skipped {url}: {why}")
            continue

        os.makedirs(OUT, exist_ok=True)
        # hash suffix keeps names unique when two URLs look alike
        name = re.sub(r"[^A-Za-z0-9]+", "_", url)[:60] + "_" + hashlib.sha256(url.encode()).hexdigest()[:8]
        row = dict(row, final_url=final.get(url, ""))
        parts = sections(row, d, templates.get(d["Category"], templates["default"]))
        write_docx(os.path.join(OUT, name + ".docx"), parts)
        write_pdf(os.path.join(OUT, name + ".pdf"), parts)
        print(f"Draft created: {OUT}/{name}.docx and .pdf")
        made += 1
    print(f"\n{made} draft(s) created.")


if __name__ == "__main__":
    main()
