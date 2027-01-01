"""Shared settings. Standard library only."""
import csv, gzip, io, json, os, pathlib, time, urllib.error, urllib.request

ROOT = pathlib.Path(os.environ.get("SLD_ROOT", pathlib.Path(__file__).resolve().parent.parent))
DAYS = ROOT / "data" / "days"
CATALOG = ROOT / "data" / "catalog.json"
MISSING = ROOT / "data" / "missing.txt"
BASE = os.environ.get("TCGCSV_BASE", "https://tcgcsv.com")
CATEGORY = 1                      # Magic: The Gathering
GROUPS = [2576]                   # Secret Lair Drop Series (SLD)
# More Secret Lair groups. Add ids before the first run, saved days are not fetched again:
# 2632 Secret Lair Series, 17667 Countdown Kit, 22970 Showdown, 24836 x MSCHF
ARCHIVE_START = "2024-02-08"
UA = "SLDPriceTracker/1.0.0"


def fetch(path, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 429) or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
        time.sleep(5 * (i + 1))


def results(raw):
    d = json.loads(raw)
    if not d.get("success", True):
        raise RuntimeError(f"TCGCSV returned errors: {d.get('errors')}")
    return d["results"]


def price_rows(items):
    """One row per product and finish. Rows with neither price are skipped."""
    out = []
    for p in items:
        m, mid = p.get("marketPrice"), p.get("midPrice")
        if m is None and mid is None:
            continue
        out.append((p["productId"], "F" if p.get("subTypeName") == "Foil" else "N", m, mid, p.get("lowPrice")))
    return sorted(out, key=lambda r: (r[0], r[1]))


def write_day(day, rows):
    DAYS.mkdir(parents=True, exist_ok=True)
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(["id", "finish", "market", "mid", "low"])
    w.writerows(rows)
    tmp = DAYS / (day + ".tmp")
    tmp.write_bytes(gzip.compress(s.getvalue().encode(), mtime=0))
    tmp.replace(DAYS / f"{day}.csv.gz")


def have_days():
    return sorted(p.name[:10] for p in DAYS.glob("*.csv.gz"))


def read_day(day):
    num = lambda v: float(v) if v else None
    with gzip.open(DAYS / f"{day}.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            yield int(r["id"]), r["finish"], num(r["market"]), num(r["mid"]), num(r["low"])
