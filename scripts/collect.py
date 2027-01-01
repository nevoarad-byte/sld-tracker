"""Save today's prices and refresh the product list. Does nothing if today is already saved."""
import json, sys, time
from common import *


def main():
    day = fetch("/last-updated.txt").decode().strip()[:10]
    time.strptime(day, "%Y-%m-%d")
    if day in have_days() and CATALOG.exists():
        print(f"{day} is already saved")
        return
    old = json.loads(CATALOG.read_text()) if CATALOG.exists() else {}
    prices = []
    for g in GROUPS:
        time.sleep(.3)
        for p in results(fetch(f"/tcgplayer/{CATEGORY}/{g}/products")):
            ext = {e["name"]: e["value"] for e in p.get("extendedData") or []}
            pid = str(p["productId"])
            old[pid] = {"n": p["name"], "num": ext.get("Number", ""), "r": ext.get("Rarity", ""),
                        "s": int("Number" not in ext and "Rarity" not in ext),
                        "u": p.get("url", ""), "a": old.get(pid, {}).get("a", day)}
        time.sleep(.3)
        prices += results(fetch(f"/tcgplayer/{CATEGORY}/{g}/prices"))
    rows = price_rows(prices)
    # A half-empty answer must never be stored as a real day.
    prev = have_days()
    if prev:
        n = sum(1 for _ in read_day(prev[-1]))
        if len(rows) < n * .6:
            sys.exit(f"Only {len(rows)} prices, {n} on {prev[-1]}. Not saving.")
    elif not rows:
        sys.exit("No prices returned.")
    CATALOG.parent.mkdir(parents=True, exist_ok=True)
    CATALOG.write_text(json.dumps(old, ensure_ascii=False, indent=0, sort_keys=True))
    write_day(day, rows)
    print(f"Saved {day}: {len(rows)} prices, {len(old)} products")


if __name__ == "__main__":
    main()
