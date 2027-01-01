"""Turn data/days into the static files the page reads, in _site/."""
import bisect, datetime as dt, json, shutil
from common import *

OUT = ROOT / "_site"
SHARDS = 128
WINDOWS = [1, 7, 30, 90, 365]
# A jump: the market price moved this much against 7 days earlier.
JUMP_DAYS, JUMP_PCT, JUMP_USD, COOLDOWN = 7, 20, 3, 14
FEED_DAYS = 180


def num(v):
    return None if v is None else (int(v) if v == int(v) else round(v, 2))


def main():
    cat = json.loads(CATALOG.read_text())
    days = have_days()
    ords = [dt.date.fromisoformat(d).toordinal() for d in days]
    empty = (None, None, None)
    series = {}
    for i, day in enumerate(days):
        for pid, fin, m, mid, low in read_day(day):
            s = series.get((pid, fin))
            if s is None:
                s = series[(pid, fin)] = [empty] * len(days)
            s[i] = (m, mid, low)

    def back(i, n):
        """Index of the day n days before day i, allowing a few missing days."""
        t = ords[i] - n
        j = bisect.bisect_right(ords, t) - 1
        return j if j >= 0 and t - ords[j] <= max(3, n // 10) else None

    last = len(days) - 1
    refs = [back(last, w) for w in WINDOWS]
    wk = [back(i, JUMP_DAYS) for i in range(len(days))]
    rows, feed, shards = [], [], [{} for _ in range(SHARDS)]
    for (pid, fin), s in sorted(series.items()):
        if str(pid) not in cat:
            continue
        pts, prev = [], None
        for i, (m, mid, _) in enumerate(s):
            if (m, mid) != prev and not (prev is None and m is None and mid is None):
                pts.append([ords[i] - ords[0], num(m), num(mid)])
                prev = (m, mid)
        shards[pid % SHARDS][f"{pid}{fin}"] = pts

        quiet = {1: -99999, -1: -99999}
        for i in range(len(days)):
            j = wk[i]
            if j is None or s[i][0] is None or s[j][0] is None:
                continue
            a, b = s[j][0], s[i][0]
            if a <= 0 or abs(b - a) < JUMP_USD or abs(b / a - 1) * 100 < JUMP_PCT:
                continue
            sign = 1 if b > a else -1
            fresh = ords[i] - quiet[sign] > COOLDOWN
            quiet[sign] = ords[i]           # one long climb is one jump, not one a day
            if fresh and ords[last] - ords[i] <= FEED_DAYS:
                feed.append([pid, fin, ords[i] - ords[0], num(a), num(b), num(s[j][1]), num(s[i][1])])
        m, mid, low = s[last]
        if m is None and mid is None:
            continue
        seen = [x[0] for x in s if x[0] is not None]
        rows.append([pid, fin, num(m), num(mid), num(low),
                     [num(s[r][0]) if r is not None else None for r in refs],
                     [num(s[r][1]) if r is not None else None for r in refs],
                     num(max(seen)) if seen else None, num(min(seen)) if seen else None])

    feed.sort(key=lambda e: (-e[2], -abs(e[4] - e[3])))
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "site", OUT)
    (OUT / "data" / "h").mkdir(parents=True)
    dump = lambda name, o: (OUT / "data" / name).write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")))
    used = {r[0] for r in rows} | {e[0] for e in feed}
    dump("now.json", {
        "first": days[0], "day": days[-1], "days": len(days), "windows": WINDOWS, "shards": SHARDS,
        "jump": {"days": JUMP_DAYS, "pct": JUMP_PCT, "usd": JUMP_USD},
        "cat": {k: [v["n"], v["num"], v["r"], v["s"], v["u"]] for k, v in cat.items() if int(k) in used},
        "rows": rows, "feed": feed})
    for i, h in enumerate(shards):
        dump(f"h/{i}.json", h)
    print(f"Built {len(rows)} prices, {len(feed)} jumps, {len(days)} days")


if __name__ == "__main__":
    main()
