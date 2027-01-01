"""Fill in missing days from the TCGCSV archive, newest first.

Each archive is downloaded once, and the day is then kept in data/days.
Exit code 0: nothing is left. 3: more days remain. 1: stopped on errors.
"""
import argparse, datetime as dt, pathlib, subprocess, sys, tempfile, time, urllib.error
from common import *


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=40)
    limit = ap.parse_args().limit
    gone = set(MISSING.read_text().split()) if MISSING.exists() else set()
    have = set(have_days())
    if not have:
        sys.exit("Run collect.py first.")
    d, end = dt.date.fromisoformat(ARCHIVE_START), dt.date.fromisoformat(max(have))
    todo = []
    while d < end:
        if d.isoformat() not in have | gone:
            todo.append(d.isoformat())
        d += dt.timedelta(1)
    todo.reverse()
    fails = 0
    for day in todo[:limit]:
        try:
            raw = fetch(f"/archive/tcgplayer/prices-{day}.ppmd.7z", tries=2)
            items = []
            with tempfile.TemporaryDirectory() as t:
                f = pathlib.Path(t) / "a.7z"
                f.write_bytes(raw)
                want = [f"{day}/{CATEGORY}/{g}/prices" for g in GROUPS]
                subprocess.run(["7z", "x", "-y", f"-o{t}", str(f), *want], check=True, stdout=subprocess.DEVNULL)
                for w in want:
                    p = pathlib.Path(t) / w
                    if p.exists():
                        items += results(p.read_bytes())
            rows = price_rows(items)
            if rows:
                write_day(day, rows)
                print(f"{day}: {len(rows)}", flush=True)
            else:
                gone.add(day)
                print(f"{day}: no Secret Lair prices in the archive", flush=True)
            fails = 0
        except urllib.error.HTTPError as e:
            if e.code == 404:
                # A recent day may still appear, so only old ones are given up on.
                if (end - dt.date.fromisoformat(day)).days > 7:
                    gone.add(day)
                print(f"{day}: not in the archive", flush=True)
            else:
                print(f"{day}: HTTP {e.code}, server={e.headers.get('server')}, says: {e.read(600).decode(errors='replace')}")
                if day == todo[0]:
                    # One request for the archive their FAQ gives as its example:
                    # tells a single missing day from archives being closed to us.
                    time.sleep(2)
                    try:
                        print("Example archive opens, bytes:", len(fetch(f"/archive/tcgplayer/prices-{ARCHIVE_START}.ppmd.7z", tries=1)))
                    except urllib.error.HTTPError as x:
                        print(f"Example archive: HTTP {x.code}")
                sys.exit("Stopping so as not to overload TCGCSV")
        except Exception as e:
            fails += 1
            print(f"{day}: {e}", flush=True)
            if fails >= 3:
                sys.exit("Three failures in a row, stopping")
        finally:
            MISSING.write_text("\n".join(sorted(gone)) + "\n" if gone else "")
        time.sleep(1)
    sys.exit(3 if len(todo) > limit else 0)


if __name__ == "__main__":
    main()
