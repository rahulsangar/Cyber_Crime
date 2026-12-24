"""extract.py - Step 1: read complaints and pull out cyber indicators with regex.

Run:  python extract.py complaints.xlsx
Output: indicators.csv (one row per indicator, linked to its complaint)
"""
import re
import sys
from urllib.parse import urlparse

import pandas as pd

TEXT_COL = "Crime Additional Information"
ID_COL = "Complaint ID"

# --- patterns -------------------------------------------------------------
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
URL = re.compile(r"(?:https?://|www\.)[^\s,;<>\"')]+", re.I)
# word@word with NO dot after it = UPI ID (emails were removed before this runs)
UPI = re.compile(r"\b[\w.\-]{2,}@[a-zA-Z]{2,}\b")
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)")
TOLLFREE = re.compile(r"(?<!\d)1800\d{6,7}(?!\d)")
IFSC = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")
BANK_ACC = re.compile(r"(?<!\d)\d{9,18}(?!\d)")
TELEGRAM_HANDLE = re.compile(r"(?<![\w.])@[A-Za-z][\w]{3,31}\b")
TRON_WALLET = re.compile(r"\bT[A-Za-z0-9]{30,36}\b")
BARE_DOMAIN = re.compile(
    r"\b(?:[a-z0-9-]+\.)+(?:example|xyz|top|shop|online|cc|site|club|live|vip|in\.net|com|in|net|org)\b",
    re.I,
)
# social links, with or without http://
SOCIAL_LINK = re.compile(
    r"(?<![\w.@-])(?:https?://)?(?:www\.)?"
    r"(t\.me|telegram\.me|instagram\.com|facebook\.com|fb\.com|wa\.me)/"
    r"(profile\.php\?id=\d+|[\w.+-]+)"
    r"[^\s,;<>\"')|]*",   # rest of the link, kept as evidence
    re.I,
)
PLATFORMS = {"t.me", "telegram.me", "instagram.com", "facebook.com", "fb.com", "wa.me"}
NOT_PROFILES = {"p", "reel", "reels", "stories", "explore", "share", "watch", "groups", "pages", "joinchat"}


def clean(s):
    return s.rstrip(".,;:)")


def extract(text):
    """Return list of (type, value) found in one complaint text."""
    found = []
    work = text

    def take(pattern, label, transform=None):
        nonlocal work
        for m in pattern.finditer(work):
            v = clean(m.group(0))
            found.append((label, transform(v) if transform else v))
        work = pattern.sub(" ", work)  # remove so later patterns don't re-match

    take(EMAIL, "email", str.lower)

    # social links first, so the channel / profile name is not lost
    def social(m):
        site, name = m.group(1).lower(), clean(m.group(2))
        link = clean(m.group(0))
        found.append(("url", link))
        if site == "wa.me":
            if re.fullmatch(r"\+?\d{10,13}", name):
                found.append(("phone", re.sub(r"\D", "", name)[-10:]))
        elif name.lower() not in NOT_PROFILES and not name.startswith("+"):
            if site in ("t.me", "telegram.me"):
                found.append(("social_handle", "@" + name.lower()))
            elif site == "instagram.com":
                found.append(("social_handle", "instagram:" + name.lower()))
            else:
                found.append(("social_handle", "facebook:" + name.lower().removeprefix("profile.php?id=")))
        return " "

    work = SOCIAL_LINK.sub(social, work)
    take(URL, "url")
    # derive domains from URLs
    for label, v in list(found):
        if label == "url":
            host = urlparse(v if v.lower().startswith("http") else "http://" + v).hostname
            if host and host.lower().removeprefix("www.") not in PLATFORMS:
                found.append(("domain", host.lower().removeprefix("www.")))
    take(UPI, "upi_id", str.lower)
    take(TOLLFREE, "phone", None)
    take(PHONE, "phone", lambda p: re.sub(r"\D", "", p)[-10:])
    take(IFSC, "ifsc")
    take(TRON_WALLET, "crypto_wallet")
    take(BANK_ACC, "bank_account")
    take(TELEGRAM_HANDLE, "social_handle", str.lower)
    # bare domains mentioned without http:// (e.g. "abc-invest.xyz")
    for m in BARE_DOMAIN.finditer(work):
        found.append(("domain", clean(m.group(0)).lower().removeprefix("www.")))

    # emails give domains too
    for label, v in list(found):
        if label == "email":
            found.append(("email_domain", v.split("@")[1]))

    # de-duplicate, keep order
    seen, out = set(), []
    for item in found:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def main(path):
    df = pd.read_excel(path) if path.endswith(("xlsx", "xls")) else pd.read_csv(path)
    rows = []
    for _, r in df.iterrows():
        # main text plus any "suspect ..." columns
        cols = [TEXT_COL] + [c for c in df.columns if "suspect" in str(c).lower()]
        text = " | ".join(str(r[c]) for c in cols if pd.notna(r[c]))
        for label, value in extract(text):
            rows.append(
                {
                    "Complaint ID": r[ID_COL],
                    "Indicator Type": label,
                    "Value": value,
                    "Source Text": text,  # keeps evidence link to original
                }
            )
    out = pd.DataFrame(rows)
    out.to_csv("indicators.csv", index=False)
    print(f"{len(df)} complaints -> {len(out)} indicators saved to indicators.csv\n")
    print(out.groupby("Indicator Type").size().to_string())

    # repeated indicators across complaints = correlation preview
    rep = (
        out[~out["Indicator Type"].isin(["email_domain"])]
        .groupby(["Indicator Type", "Value"])["Complaint ID"]
        .nunique()
        .reset_index(name="complaints")
    )
    rep = rep[rep["complaints"] > 1].sort_values("complaints", ascending=False)
    print("\nRepeated across complaints:")
    print(rep.to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "complaints.xlsx")
