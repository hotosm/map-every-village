"""Field-TM projects and a MapSwipe file, from out/ISO3/ only. See docs/field-pilot.md.

One project per parent admin unit (a district), whose tasks are its units (chiefdoms).
Uploading the tasks avoids Field-TM's task splitting, which fails on large areas.
Only priority 1-2 candidates (village-size, missing or unnamed in OSM) are included.
"""

import json
import logging
import re
import shutil
from itertools import groupby
from pathlib import Path

from mev import config, db

log = logging.getLogger(__name__)

# Properties of each village in Field-TM. The form reads candidate_id and health_*.
FIELD_COLUMNS = (
    "candidate_id", "origin", "osm_status", "size_class", "priority", "building_count",
    "mean_confidence", "osm_id", "osm_name", "osm_place", "osm_distance_m", "osm_nearby",
    "osm_shared", "adm1_name", "adm2_name", "adm3_name", "adm4_name",
    "health_1_name", "health_1_distance_m", "health_2_name", "health_2_distance_m",
    "health_3_name", "health_3_distance_m",
)  # fmt: skip
MAX_TASK_VILLAGES = 10_000  # the most that fits Field-TM in one admin area


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _feature(properties: dict, geometry: str) -> dict:
    return {"type": "Feature", "properties": properties, "geometry": json.loads(geometry)}


def _write(path: Path, features: list[dict]) -> None:
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features}))


def village(row: tuple) -> dict:
    """Field-TM takes entity properties from the first feature and stringifies values,
    so keep every key and write "" rather than "None". It labels entities by `id`."""
    *values, lon, lat, outline = row
    props = {k: "" if v is None else v for k, v in zip(FIELD_COLUMNS, values, strict=True)}
    props |= {"lon": round(lon, 6), "lat": round(lat, 6)}
    return {**_feature(props, outline), "id": props["candidate_id"]}


def write_project(con, out: Path, project: str, units: list[tuple]) -> dict:
    """Write one project's outline, tasks and villages; return its manifest entry."""
    folder = Path("fieldtm") / slug(project)
    (out / folder).mkdir()  # a slug clash with another project fails here
    tasks, villages = [], []
    for task_id, (_, pcode, name, geometry) in enumerate(units, start=1):
        # Field-TM keeps only task_id, comment, assigned_group and colour.
        tasks.append(_feature({"task_id": task_id, "comment": f"{name} ({pcode})"}, geometry))
        rows = con.execute(
            "SELECT * EXCLUDE (pcode) FROM villages WHERE pcode = ?"
            " ORDER BY priority, building_count DESC, candidate_id",
            [pcode],
        ).fetchall()
        if len(rows) > MAX_TASK_VILLAGES:
            log.warning("%s: %d villages, may not fit Field-TM", pcode, len(rows))
        villages += [village(r) for r in rows]
    (outline,) = con.execute(
        "SELECT ST_AsGeoJSON(ST_Union_Agg(ST_GeomFromGeoJSON(g))) FROM unnest(?) t(g)",
        [[u[3] for u in units]],
    ).fetchone()
    files = {
        "outline": [_feature({"name": project}, outline)],
        "tasks": tasks,
        "villages": villages,
    }
    for name, features in files.items():
        _write(out / folder / f"{name}.geojson", features)
    entry = {"key": project, "n_tasks": len(tasks), "n_villages": len(villages)}
    return entry | {name: str(folder / f"{name}.geojson") for name in files}


def run(iso3: str, params: config.Params) -> None:
    out = config.OUT_DIR / iso3
    con = db.duck(attach_pg=False, extensions=("spatial",))
    units = f"read_parquet({db.quote(out / 'units.parquet')})"
    (level,) = con.execute(f"SELECT max(level) FROM {units}").fetchone()
    con.execute(f"""
        CREATE TABLE villages AS
        SELECT adm{int(level)}_pcode AS pcode, {", ".join(FIELD_COLUMNS)},
            ST_X(geometry) AS lon, ST_Y(geometry) AS lat, ST_AsGeoJSON(outline) AS outline
        FROM read_parquet({db.quote(out / "candidates.parquet")})
        WHERE priority <= 2
    """)
    (unassigned,) = con.execute("SELECT count(*) FROM villages WHERE pcode IS NULL").fetchone()
    if unassigned:
        log.warning("%s: %d villages outside every admin unit, not in Field-TM", iso3, unassigned)
    # Units with villages become tasks, grouped into projects.
    tasks = con.execute(f"""
        SELECT project, pcode, name, ST_AsGeoJSON(geometry) FROM {units}
        WHERE pcode IN (SELECT pcode FROM villages) ORDER BY project, pcode
    """).fetchall()
    if not tasks:
        raise RuntimeError(f"{iso3}: no priority 1-2 villages: run `mev prioritise {iso3}`")

    shutil.rmtree(out / "fieldtm", ignore_errors=True)
    (out / "fieldtm").mkdir()
    manifest = [
        {"name": f"MEV {iso3} {project}"} | write_project(con, out, project, list(units_in))
        for project, units_in in groupby(tasks, key=lambda t: t[0])
    ]
    (out / "fieldtm" / "projects.json").write_text(json.dumps(manifest, indent=1))

    # MapSwipe asks "is there a settlement here?": outline, id and origin only.
    # OSM-only candidates stay in: the footprint models miss thatch and houses under
    # trees that people can still see.
    mapswipe = con.execute(
        "SELECT candidate_id, origin, outline FROM villages WHERE pcode IS NOT NULL"
        " ORDER BY pcode, priority, building_count DESC, candidate_id"
    ).fetchall()
    _write(
        out / "fieldtm" / "mapswipe.geojson",
        [_feature({"candidate_id": c, "origin": o}, g) for c, o, g in mapswipe],
    )
    n_villages = sum(p["n_villages"] for p in manifest)
    log.info("%s: %d Field-TM projects, %d villages", iso3, len(manifest), n_villages)
