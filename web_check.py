"""web_check.py - Step 3: passive website + domain evidence capture.

Run:
  python web_check.py                    # all scam-looking domains from indicators.csv
  python web_check.py 3                  # first 3 domains only
  python web_check.py --url https://example.com   # test one URL

Output: web_results.csv  +  evidence/ folder (screenshots)
SAFETY: only loads pages. Never fills or submits forms, never pays, blocks downloads.
Only open real suspicious links inside a virtual machine or on a spare device.
"""
import hashlib
import os
import re
import socket
import sys
import time
from datetime import datetime
from urllib.parse import urlparse

import pandas as pd

EVIDENCE_DIR = "evidence"
# normal platforms, not scam sites themselves -> skip
SKIP_DOMAINS = {"instagram.com", "facebook.com", "wa.me", "t.me", "youtube.com",
                "google.com", "gmail.com", "x.com", "twitter.com"}
PAYMENT_WORDS = ["upi", "bhim", "paytm", "phonepe", "gpay", "bank transfer", "neft",
                 "imps", "ifsc", "account number", "usdt", "bitcoin", "gift card",
                 "scan qr", "pay now", "payment"]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------- domain intelligence (each part may fail, so each is wrapped) ----------
def dns_info(domain):
    info = {"ip": "", "nameservers": "", "mx": ""}
    try:
        info["ip"] = ", ".join(sorted(set(socket.gethostbyname_ex(domain)[2])))
    except Exception:
        return info, "DNS resolution failure"
    try:
        import dns.resolver
        for rtype, key in (("NS", "nameservers"), ("MX", "mx")):
            try:
                ans = dns.resolver.resolve(domain, rtype, lifetime=5)
                info[key] = ", ".join(sorted(str(r).rstrip(".") for r in ans))
            except Exception:
                pass
    except ImportError:
        pass
    return info, ""


def whois_info(domain):
    out = {"registrar": "", "created": "", "expires": "", "domain_age_days": ""}
    try:
        import whois
        w = whois.whois(domain)

        def first(v):
            return v[0] if isinstance(v, list) and v else v

        created, expires = first(w.creation_date), first(w.expiration_date)
        out["registrar"] = str(w.registrar or "")
        out["created"] = str(created or "")
        out["expires"] = str(expires or "")
        if created:
            out["domain_age_days"] = (datetime.now() - created.replace(tzinfo=None)).days
    except Exception as e:
        out["registrar"] = f"whois unavailable ({type(e).__name__})"
    return out


# ---------- page visit (passive) ----------
def classify_error(msg):
    m = msg.upper()
    if "NAME_NOT_RESOLVED" in m:
        return "DNS resolution failure"
    if "TIMED OUT" in m or "TIMEOUT" in m:
        return "Timeout"
    if "CERT" in m or "SSL" in m:
        return "SSL/certificate error"
    if "CONNECTION_REFUSED" in m or "CONNECTION_RESET" in m or "CONNECTION_CLOSED" in m:
        return "Connection refused/reset"
    return "Page unavailable"


def visit(page_url, domain, browser):
    res = {"final_url": "", "http_status": "", "title": "", "access_time": "",
           "ssl_issuer": "", "ssl_valid_to": "", "screenshot": "", "screenshot_sha256": "", "visible_text": "",
           "has_login_form": "", "has_payment_words": "", "payment_words_found": "",
           "access_error": ""}
    res["access_time"] = datetime.now().isoformat(timespec="seconds")
    ctx = browser.new_context(accept_downloads=False, ignore_https_errors=False,
                              viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    try:
        resp = page.goto(page_url, timeout=20000, wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        res["final_url"] = page.url
        res["http_status"] = resp.status if resp else ""
        res["title"] = page.title()
        sd = resp.security_details() if resp else None  # certificate as the browser saw it
        if sd:
            res["ssl_issuer"] = sd.get("issuer", "")
            if sd.get("validTo"):
                res["ssl_valid_to"] = datetime.fromtimestamp(sd["validTo"]).date().isoformat()
        else:
            res["ssl_issuer"] = "none (plain HTTP)"
        text = page.inner_text("body")[:3000]
        res["visible_text"] = " ".join(text.split())[:500]
        res["has_login_form"] = page.locator("input[type=password]").count() > 0
        found = [w for w in PAYMENT_WORDS if w in text.lower()]
        res["has_payment_words"] = bool(found)
        res["payment_words_found"] = ", ".join(found)
        os.makedirs(EVIDENCE_DIR, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "_", urlparse(page_url).path.lower()).strip("_")
        path = os.path.join(EVIDENCE_DIR, f"{domain}_{slug}_{int(time.time())}.png".replace("__", "_"))
        page.screenshot(path=path, full_page=False)
        res["screenshot"] = path
        res["screenshot_sha256"] = sha256_file(path)
        if res["http_status"] in (403, 429) or "captcha" in text.lower():
            res["access_error"] = "Access denied / CAPTCHA (stopped, not bypassed)"
    except Exception as e:
        res["access_error"] = classify_error(str(e))
    finally:
        ctx.close()
    return res


def check_domain(complaint_ids, url, domain, browser):
    row = {"Complaint IDs": complaint_ids, "URL": url, "Domain": domain}
    dns, dns_err = dns_info(domain)
    row.update(dns)
    row.update(whois_info(domain))
    if dns_err:  # no point opening the browser if the domain does not exist
        row.update({"access_error": dns_err})
        return row
    row.update(visit(url, domain, browser))
    return row


def load_targets(limit=None):
    df = pd.read_csv("indicators.csv")
    urls = df[df["Indicator Type"] == "url"]
    targets = {}
    for _, r in urls.iterrows():
        u = r["Value"]
        u = u if u.lower().startswith("http") else "http://" + u
        host = (urlparse(u).hostname or "").lower().removeprefix("www.")
        if not host or any(host == d or host.endswith("." + d) for d in SKIP_DOMAINS):
            continue
        t = targets.setdefault(host, {"url": u, "ids": set()})
        t["ids"].add(str(r["Complaint ID"]))
    items = [(", ".join(sorted(v["ids"])), v["url"], d) for d, v in targets.items()]
    return items[:limit] if limit else items


def main():
    args = sys.argv[1:]
    if args and args[0] == "--url":
        items = [("TEST", u, (urlparse(u).hostname or "").removeprefix("www."))
                 for u in args[1:]]  # one or more URLs
    else:
        items = load_targets(int(args[0]) if args else None)

    from playwright.sync_api import sync_playwright
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for ids, url, domain in items:
            print(f"Checking {domain} ...", end=" ", flush=True)
            row = check_domain(ids, url, domain, browser)
            print(row.get("access_error") or f"OK status={row.get('http_status')}")
            rows.append(row)
        browser.close()

    name = "web_results.csv"
    df = pd.DataFrame(rows)
    try:
        df.to_csv(name, index=False)
    except PermissionError:
        name = f"web_results_{int(time.time())}.csv"
        df.to_csv(name, index=False)
    print(f"\nSaved {name} ({len(df)} domains). Screenshots are in the '{EVIDENCE_DIR}' folder.")


if __name__ == "__main__":
    main()
