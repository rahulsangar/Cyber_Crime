"""network.py - link complaints that share an indicator into scam networks.

Run:  python network.py        (after extract.py)
Output: networks.csv and a printed summary with the reason for every link
"""
import pandas as pd

LINK_TYPES = ["upi_id", "bank_account", "phone", "crypto_wallet", "social_handle", "email", "domain"]


def build_networks(ind):
    """Return [(complaint ids, shared indicators)], biggest network first."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    shared = []
    rows = ind[ind["Indicator Type"].isin(LINK_TYPES)]
    for (kind, value), group in rows.groupby(["Indicator Type", "Value"]):
        ids = sorted(group["Complaint ID"].unique())
        if len(ids) < 2:
            continue
        shared.append((kind, value, ids))
        for other in ids[1:]:
            parent[find(other)] = find(ids[0])

    groups = {}
    for cid in list(parent):
        groups.setdefault(find(cid), set()).add(cid)
    result = [(sorted(m), [f"{k} {v} ({', '.join(i)})" for k, v, i in shared if i[0] in m])
              for m in groups.values()]
    return sorted(result, key=lambda n: (-len(n[0]), n[0]))


def main():
    try:
        ind = pd.read_csv("indicators.csv", dtype=str).fillna("")
    except FileNotFoundError:
        raise SystemExit("Missing indicators.csv. Run extract.py first.")
    out = []
    for n, (members, links) in enumerate(build_networks(ind), 1):
        print(f"\nNetwork {n}: {len(members)} complaints - {', '.join(members)}")
        for link in links:
            print(f"  linked by {link}")
        out.append({"Network": n, "Complaints": ", ".join(members), "Links": " | ".join(links)})
    pd.DataFrame(out, columns=["Network", "Complaints", "Links"]).to_csv("networks.csv", index=False)
    print(f"\n{len(out)} network(s) saved to networks.csv")


if __name__ == "__main__":
    main()
