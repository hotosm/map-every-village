"""Suggest village_buildings from out/*/candidates.parquet.

`just calibrate` writes calibrate.tsv. Rules and evidence: docs/prioritising.md.
"""

import csv
import sys

import duckdb

from mev import config

DEFAULT, KEEP, FLOOR, MIN_SAMPLE = 50, 0.8, 20, 100


def suggest(n_villages: int, kept: float, p20: int) -> int:
    if n_villages < MIN_SAMPLE or kept >= KEEP:
        return DEFAULT
    return max(FLOOR, p20 // 5 * 5)


def read_csv(name: str) -> dict[str, dict]:
    with open(config.ROOT / "reference" / name) as f:
        return {r["iso3"]: r for r in csv.DictReader(line for line in f if line[0] != "#")}


def main() -> None:
    grid3 = read_csv("grid3_settlement_extents.csv")
    official = read_csv("official_settlements.csv")
    cols = [
        "iso3", "candidates", "ge20", "ge50", "osm_villages", "kept50", "p20", "suggested",
        "kept_suggested", "n_suggested", "official", "unit_kind", "ratio", "grid3_ge5",
        "grid3_ge50",
    ]  # fmt: skip
    print("\t".join(cols))
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial")
    for path in sorted(config.OUT_DIR.glob("*/candidates.parquet")):
        iso3 = path.parent.name
        # Building clusters only: OSM-only candidates have no size to calibrate on.
        con.execute(
            f"CREATE OR REPLACE VIEW c AS SELECT * FROM '{path}' WHERE origin = 'buildings'"
        )
        n, ge20, ge50 = con.execute(
            "SELECT count(*), count(*) FILTER (building_count >= 20),"
            " count(*) FILTER (building_count >= 50) FROM c"
        ).fetchone()
        con.execute("""
            CREATE OR REPLACE TABLE v AS SELECT max(building_count) AS b FROM c
            WHERE osm_place = 'village' GROUP BY osm_id
        """)
        nv, kept50, p20 = con.execute(
            "SELECT count(*), coalesce(avg((b >= 50)::INT), 0), coalesce(quantile_disc(b, 0.2), 0)"
            " FROM v"
        ).fetchone()
        k = suggest(nv, kept50, p20)
        kept_k = con.execute(f"SELECT coalesce(avg((b >= {k})::INT), 0) FROM v").fetchone()[0]
        n_k = con.execute(f"SELECT count(*) FROM c WHERE building_count >= {k}").fetchone()[0]
        ref = official.get(iso3, {})
        g = grid3.get(iso3)
        row = [
            iso3, n, ge20, ge50, nv, f"{kept50:.2f}", p20, k, f"{kept_k:.2f}", n_k,
            ref.get("count", ""), ref.get("unit_kind", ""),
            f"{n_k / int(ref['count']):.2f}" if ref else "",
            int(g["hamlet_ge5"]) + int(g["small_settlement"]) + int(g["built_up"]) if g else "",
            int(g["small_settlement"]) + int(g["built_up"]) if g else "",
        ]  # fmt: skip
        print("\t".join(map(str, row)), flush=True)


if __name__ == "__main__":
    sys.exit(main())
