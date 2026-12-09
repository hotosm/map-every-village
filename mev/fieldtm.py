"""Field-TM project files, from out/ISO3/ only. See docs/field-pilot.md.

One project per parent admin unit (a district), whose tasks are its child units
(chiefdoms) from index.json. Uploading the tasks avoids Field-TM's task splitting,
which fails on large areas. Only units with priority 1-2 villages become tasks.
"""

import json
import logging
import re
import shutil
from pathlib import Path

from mev import config, db

log = logging.getLogger(__name__)


def project_key(unit: dict) -> str:
    """The parent units' names, e.g. 'Eastern | Kailahun' for 'Eastern | Kailahun | Dea'."""
    names = unit["project_name"].split(" | ")
    return " | ".join(names[:-1] or names)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def field_feature(feature: dict) -> dict:
    """Drop name hints: mappers record names from residents without seeing them."""
    props = {k: v for k, v in feature["properties"].items() if not k.startswith("hint_")}
    return {**feature, "properties": props}


def _feature_collection(features: list[dict]) -> dict:
    return {"type": "FeatureCollection", "features": features}


def _union(con, geometries: list[dict]) -> dict:
    (geojson,) = con.execute(
        "SELECT ST_AsGeoJSON(ST_Union_Agg(ST_GeomFromGeoJSON(g))) FROM unnest(?) t(g)",
        [[json.dumps(g) for g in geometries]],
    ).fetchone()
    return json.loads(geojson)


def write_project(con, out: Path, key: str, units: list[dict]) -> dict:
    """Write one project's outline, tasks and villages; return its manifest entry."""
    tasks, villages = [], []
    for task_id, unit in enumerate(units, start=1):
        geometry = json.loads((out / unit["aoi"]).read_text())["features"][0]["geometry"]
        # Field-TM keeps only task_id, comment, assigned_group and colour.
        props = {"task_id": task_id, "comment": f"{unit['name']} ({unit['pcode']})"}
        tasks.append({"type": "Feature", "properties": props, "geometry": geometry})
        features = json.loads((out / unit["villages"]).read_text())["features"]
        villages += [field_feature(f) for f in features]
    outline = {"type": "Feature", "properties": {"name": key}}
    outline["geometry"] = _union(con, [t["geometry"] for t in tasks])

    folder = Path("fieldtm") / slug(key)
    (out / folder).mkdir(parents=True)  # a slug clash with another project fails here
    files = {
        "outline": _feature_collection([outline]),
        "tasks": _feature_collection(tasks),
        "villages": _feature_collection(villages),
    }
    for name, fc in files.items():
        (out / folder / f"{name}.geojson").write_text(json.dumps(fc))
    entry = {"key": key, "n_tasks": len(tasks), "n_villages": len(villages)}
    return entry | {name: str(folder / f"{name}.geojson") for name in files}


def mapswipe_features(out: Path, units: list[dict]) -> list[dict]:
    """Village outlines with their ID and origin, for a MapSwipe Validate project.

    OSM places with no building cluster (origin 'osm') stay in: the footprint models
    miss thatch and houses under trees that people can still see. If houses are seen,
    the footprints are missing. If not, the OSM point may be wrong or out of date.
    """
    features = []
    for unit in units:
        for f in json.loads((out / unit["villages"]).read_text())["features"]:
            props = {k: f["properties"].get(k, "") for k in ("candidate_id", "origin")}
            features.append({"type": "Feature", "properties": props, "geometry": f["geometry"]})
    return features


def run(iso3: str, params: config.Params) -> None:
    out = config.OUT_DIR / iso3
    index = json.loads((out / "index.json").read_text())
    units = [u for u in index if u.get("villages")]
    if not units:
        raise RuntimeError(f"{iso3}: no villages in index.json: run `mev prioritise {iso3}`")
    projects: dict[str, list[dict]] = {}
    for unit in units:
        projects.setdefault(project_key(unit), []).append(unit)

    shutil.rmtree(out / "fieldtm", ignore_errors=True)
    con = db.duck(attach_pg=False, extensions=("spatial",))
    manifest = [
        {"name": f"MEV {iso3} {key}"} | write_project(con, out, key, members)
        for key, members in projects.items()
    ]
    (out / "fieldtm" / "projects.json").write_text(json.dumps(manifest, indent=1))
    mapswipe = _feature_collection(mapswipe_features(out, units))
    (out / "fieldtm" / "mapswipe.geojson").write_text(json.dumps(mapswipe))
    n_villages = sum(p["n_villages"] for p in manifest)
    log.info("%s: %d Field-TM projects, %d villages", iso3, len(manifest), n_villages)
