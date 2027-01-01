"""One-time start: about 90 days of TCGplayer prices for SLD cards from MTGJSON.

MTGJSON has one price per card and finish, which matches TCGplayer's market price.
It has no mid price and no sealed products, so those stay empty for these days.
Before saving, its prices are compared with a day we collected ourselves.
"""
import json, lzma, os, re, statistics, sys, urllib.request
from common import *

MTGJSON = os.environ.get("MTGJSON_BASE", "https://mtgjson.com/api/v5")
DONE = ROOT / "data" / "mtgjson.txt"


def get(name):
    req = urllib.request.Request(f"{MTGJSON}/{name}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=600) as r:
        return lzma.decompress(r.read()).decode()


def main():
    if DONE.exists():
        print("Already imported")
        return
    first = have_days()[0]
    ours = {(p, f): m for p, f, m, _, _ in read_day(first) if m}
    ids = {}
    for c in json.loads(get("SLD.json.xz"))["data"]["cards"]:
        i = c.get("identifiers", {})
        ids[c["uuid"]] = (i.get("tcgplayerProductId"), i.get("tcgplayerEtchedProductId"))
    text, dec, days = get("AllPrices.json.xz"), json.JSONDecoder(), {}
    for m in re.finditer(r'"([0-9a-f]{8}-[0-9a-f-]{27})":\s*(?=\{)', text):
        if m[1] not in ids:
            continue
        card, _ = dec.raw_decode(text, m.end())
        retail = ((card.get("paper") or {}).get("tcgplayer") or {}).get("retail") or {}
        plain, etched = ids[m[1]]
        for finish, pid, f in (("normal", plain, "N"), ("foil", plain, "F"), ("etched", etched or plain, "F")):
            if pid and (int(pid), f) in ours:
                for day, price in (retail.get(finish) or {}).items():
                    days.setdefault(day, {})[int(pid), f] = price
    if not days:
        sys.exit("No matching prices found")
    # Their date can differ from ours by a day, so check the closest ones.
    best = None
    for day in sorted(days)[-4:]:
        d = [abs(v / ours[k] - 1) for k, v in days[day].items() if ours[k] >= 2]
        if len(d) > 100:
            exact = sum(x < .01 for x in d) / len(d)
            print(f"{day} against our {first}: {len(d)} cards, {exact:.0%} within 1%, median gap {statistics.median(d):.1%}")
            best = max(best or (0, ""), (exact, day))
    if not best or best[0] < .7:
        sys.exit("Prices do not match ours well enough, importing nothing")
    n = 0
    for day, prices in days.items():
        if day < first and len(prices) > 500:
            write_day(day, [(p, f, v, None, None) for (p, f), v in sorted(prices.items())])
            n += 1
    DONE.write_text(f"{n} days imported, best match {best[1]} at {best[0]:.0%}\n")
    print(DONE.read_text())


if __name__ == "__main__":
    main()
