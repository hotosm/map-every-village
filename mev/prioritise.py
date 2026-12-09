"""Size classes and field priority, from out/ISO3/ only. See docs/prioritising.md.

Adds size_class and priority to candidates.parquet, and writes priority.txt and units.csv.
"""

import logging

from mev import config, db

log = logging.getLogger(__name__)

PRIORITY_LABELS = {
    1: "village-size, not in OSM",
    2: "village-size, OSM unnamed",
    3: "hamlet",
    4: "named in OSM (check)",
}
STATUSES = ("missing", "in_osm_unnamed", "in_osm_named")


def classes_sql(params: config.Params) -> str:
    """size_class and priority. OSM-only candidates (origin 'osm') take
    their class from the OSM place tag, as they have few or no buildings to count."""
    v, t = int(params.village_buildings), int(params.town_buildings)
    size = f"""
        CASE WHEN origin = 'osm' THEN CASE osm_place WHEN 'town' THEN 'town'
                 WHEN 'village' THEN 'village' ELSE 'hamlet' END
             WHEN building_count >= {t} THEN 'town'
             WHEN building_count >= {v} THEN 'village'
             ELSE 'hamlet' END"""
    return f"""
        {size} AS size_class,
        CASE WHEN osm_status = 'in_osm_named' THEN 4
             WHEN {size} = 'hamlet' THEN 3
             WHEN osm_status = 'missing' THEN 1
             ELSE 2 END AS priority
    """


def report(con, iso3: str, params: config.Params) -> str:
    lines = [
        f"{iso3}: classes (village >= {int(params.village_buildings)} buildings,"
        f" town >= {int(params.town_buildings)})",
        f"  {'class':10} {'missing':>9} {'unnamed':>9} {'named':>9}",
    ]
    for row in con.execute("""
        SELECT size_class,
            count(*) FILTER (osm_status = 'missing'),
            count(*) FILTER (osm_status = 'in_osm_unnamed'),
            count(*) FILTER (osm_status = 'in_osm_named')
        FROM ranked GROUP BY 1
        ORDER BY list_position(['town', 'village', 'hamlet'], size_class)
    """).fetchall():
        lines.append("  {:10} {:>9} {:>9} {:>9}".format(*row))
    lines.append("Priority")
    for p, n in con.execute(
        "SELECT priority, count(*) FROM ranked GROUP BY 1 ORDER BY 1"
    ).fetchall():
        lines.append(f"  {p} {PRIORITY_LABELS[p]:28} {n:>9}")
    return "\n".join(lines)


def write_units_csv(con, out) -> None:
    """Candidates per admin unit, by priority and OSM status."""
    (level,) = con.execute(f"SELECT max(level) FROM {_units(out)}").fetchone()
    priorities = [f"count(c.priority) FILTER (c.priority = {p}) AS p{p}" for p in range(1, 5)]
    statuses = [f"count(c.priority) FILTER (c.osm_status = '{s}') AS {s}" for s in STATUSES]
    con.execute(f"""
        COPY (
            SELECT u.pcode, u.name, u.level, {", ".join(priorities + statuses)}
            FROM {_units(out)} u LEFT JOIN ranked c ON c.adm{int(level)}_pcode = u.pcode
            GROUP BY ALL ORDER BY u.pcode
        ) TO {db.quote(out / "units.csv")} (HEADER)
    """)


def _units(out) -> str:
    return f"read_parquet({db.quote(out / 'units.parquet')})"


def run(iso3: str, params: config.Params) -> None:
    out = config.OUT_DIR / iso3
    parquet = out / "candidates.parquet"
    if not parquet.exists():
        raise RuntimeError(f"{parquet} missing: run `mev export {iso3}` first")
    con = db.duck(attach_pg=False, extensions=("spatial",))
    con.execute(f"""
        CREATE TABLE ranked AS
        SELECT COLUMNS(c -> c NOT IN ('size_class', 'priority')), {classes_sql(params)}
        FROM read_parquet({db.quote(parquet)})
    """)
    tmp = parquet.with_suffix(".tmp")
    con.execute(f"COPY ranked TO {db.quote(tmp)} (FORMAT parquet, COMPRESSION zstd)")
    tmp.replace(parquet)
    write_units_csv(con, out)
    text = report(con, iso3, params)
    print(text)
    (out / "priority.txt").write_text(text + "\n")
