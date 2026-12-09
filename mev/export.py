"""Write out/{ISO3}/: candidates.parquet, units.parquet and sources.json.

Later steps (`prioritise`, `fieldtm`) read only these, so they run without the database.
"""

import logging
import shutil

from mev import boundaries, config, db, licences

log = logging.getLogger(__name__)

# Flat columns, as Field-TM and ODK take them. The outline is a single polygon.
CANDIDATES_SQL = """
SELECT
    candidate_id, iso3, origin, building_count, cell_count, n_google, n_microsoft, n_osm,
    round(mean_confidence::numeric, 2)::float8 AS mean_confidence, max_confidence, area_m2,
    adm1_pcode, adm1_name, adm2_pcode, adm2_name, adm3_pcode, adm3_name, adm4_pcode, adm4_name,
    osm_status, osm_id, osm_name, osm_place, osm_distance_m, osm_nearby, osm_shared,
    health_facilities -> 0 ->> 'name' AS health_1_name,
    (health_facilities -> 0 ->> 'distance_m')::int AS health_1_distance_m,
    health_facilities -> 1 ->> 'name' AS health_2_name,
    (health_facilities -> 1 ->> 'distance_m')::int AS health_2_distance_m,
    health_facilities -> 2 ->> 'name' AS health_3_name,
    (health_facilities -> 2 ->> 'distance_m')::int AS health_3_distance_m,
    ST_AsBinary(geom) AS point_wkb,
    ST_AsBinary(CASE WHEN ST_NumGeometries(hull) = 1 THEN ST_GeometryN(hull, 1)
                     ELSE ST_ConvexHull(hull) END) AS outline_wkb
FROM candidates WHERE iso3 = '{iso3}'
"""

# Admin units at the output level. `project`: the names of the units above, which
# group units into Field-TM projects.
UNITS_SQL = """
SELECT
    u.pcode, u.name, u.level,
    coalesce((
        SELECT string_agg(p.name, ' | ' ORDER BY p.level)
        FROM admin_units p
        WHERE p.iso3 = u.iso3 AND p.level BETWEEN 1 AND u.level - 1
            AND ST_Intersects(p.geom, ST_PointOnSurface(u.geom))
    ), u.name, u.pcode) AS project,
    ST_AsBinary(u.geom) AS wkb
FROM admin_units u
WHERE u.iso3 = '{iso3}' AND u.level = {level}
"""


def run(iso3: str, params: config.Params) -> None:
    with db.pg() as conn:
        max_level = conn.execute(
            "SELECT max(level) FROM admin_units WHERE iso3 = %s", [iso3]
        ).fetchone()[0]
    level = min(params.project_admin_level, max_level or 0)
    if level < 1:
        raise RuntimeError(f"{iso3}: no admin level >= 1 to split outputs by")

    # Built aside and swapped in, so a failed export never mixes with an old one.
    final = config.OUT_DIR / iso3
    out = config.OUT_DIR / f".{iso3}.partial"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    con = db.duck()
    candidates = db.quote(CANDIDATES_SQL.format(iso3=iso3))
    con.execute(f"""
        COPY (SELECT * EXCLUDE (point_wkb, outline_wkb), ST_GeomFromWKB(point_wkb) AS geometry,
                ST_GeomFromWKB(outline_wkb) AS outline
              FROM postgres_query('pg', {candidates}))
        TO {db.quote(out / "candidates.parquet")} (FORMAT parquet, COMPRESSION zstd)
    """)
    units = db.quote(UNITS_SQL.format(iso3=iso3, level=int(level)))
    con.execute(f"""
        COPY (SELECT * EXCLUDE (wkb), ST_GeomFromWKB(wkb) AS geometry
              FROM postgres_query('pg', {units}))
        TO {db.quote(out / "units.parquet")} (FORMAT parquet, COMPRESSION zstd)
    """)
    sources = [licences.VIDA, licences.OSM, *licences.load(boundaries.source_path(iso3))]
    licences.save(sources, out / "sources.json")
    shutil.rmtree(final, ignore_errors=True)
    out.rename(final)
    log.info("%s: exported candidates and admin level %d units to %s", iso3, level, final)
