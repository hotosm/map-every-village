"""Towns and villages missing or unnamed in OSM, per country, from stats/*/priority.txt.

just summary   # writes stats/summary.csv, prints Africa totals

Hamlets are left out. "Unnamed" means in OSM but without a name.
"""

import csv
import re

from mev import config

ROW = re.compile(r"^\s+(town|village)\s+(\d+)\s+(\d+)\s+(\d+)$")
STATUSES = ("missing", "unnamed", "named")
COUNTS = [f"{cls}_{status}" for cls in ("town", "village") for status in STATUSES]
COLS = ["iso3", *COUNTS, "village_buildings"]


def parse(iso3: str) -> dict:
    text = (config.STATS_DIR / iso3 / "priority.txt").read_text()
    row = {"iso3": iso3, "village_buildings": re.search(r"village >= (\d+)", text)[1]}
    for line in text.splitlines():
        if m := ROW.match(line):
            for status, n in zip(STATUSES, m.groups()[1:], strict=True):
                row[f"{m[1]}_{status}"] = int(n)
    return row


def main() -> None:
    rows = [parse(p.parent.name) for p in sorted(config.STATS_DIR.glob("*/priority.txt"))]
    with (config.STATS_DIR / "summary.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, COLS, restval=0)
        w.writeheader()
        w.writerows(rows)
    total = {k: sum(r.get(k, 0) for r in rows) for k in COUNTS}
    print(f"{len(rows)} countries (hamlets excluded)")
    print(f"  {'class':8} {'missing':>9} {'unnamed':>9} {'named':>9}")
    for cls in ("town", "village"):
        n = [total[f"{cls}_{s}"] for s in STATUSES]
        print(f"  {cls:8} {n[0]:>9,} {n[1]:>9,} {n[2]:>9,}")
    top = sorted(rows, key=lambda r: -(r.get("village_missing", 0) + r.get("town_missing", 0)))
    print("Most missing (town + village):")
    for r in top[:10]:
        print(f"  {r['iso3']}  {r.get('village_missing', 0) + r.get('town_missing', 0):>8,}")


if __name__ == "__main__":
    main()
