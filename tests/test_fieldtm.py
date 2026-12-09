import json

from mev import config, fieldtm


def _square(x: float) -> dict:
    ring = [[x, 0], [x + 1, 0], [x + 1, 1], [x, 1], [x, 0]]
    return {"type": "Polygon", "coordinates": [ring]}


def _write_unit(
    out, pcode: str, project_name: str, x: float, villages: list[str], osm_only=()
) -> dict:
    (out / "aoi").mkdir(exist_ok=True)
    (out / "villages").mkdir(exist_ok=True)
    aoi = {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": _square(x)}]}
    (out / "aoi" / f"{pcode}.geojson").write_text(json.dumps(aoi))
    features = [
        {
            "type": "Feature",
            "properties": {
                "candidate_id": cid,
                "origin": "osm" if cid in osm_only else "buildings",
                "hint_name": "X",
                "hint_distance_m": 1,
            },
            "geometry": _square(x + 0.1),
        }
        for cid in villages
    ]
    fc = {"type": "FeatureCollection", "features": features}
    (out / "villages" / f"{pcode}.geojson").write_text(json.dumps(fc))
    return {
        "pcode": pcode,
        "name": project_name.split(" | ")[-1],
        "project_name": project_name,
        "aoi": f"aoi/{pcode}.geojson",
        "villages": f"villages/{pcode}.geojson",
    }


def test_run_groups_units_into_projects(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUT_DIR", tmp_path)
    out = tmp_path / "XXX"
    out.mkdir()
    index = [
        _write_unit(out, "A1", "East | Kai | Dea", 0, ["v1", "v2"]),
        _write_unit(out, "A2", "East | Kai | Jawi", 1, ["v3"]),
        _write_unit(out, "B1", "East | Ken | Nongowa", 5, ["v4", "v5"], osm_only={"v5"}),
        {"pcode": "C1", "project_name": "East | Ken | Empty", "villages": None},
    ]
    (out / "index.json").write_text(json.dumps(index))

    fieldtm.run("XXX", config.Params())

    manifest = json.loads((out / "fieldtm" / "projects.json").read_text())
    assert [(p["name"], p["n_tasks"], p["n_villages"]) for p in manifest] == [
        ("MEV XXX East | Kai", 2, 3),
        ("MEV XXX East | Ken", 1, 2),
    ]
    kai = manifest[0]
    tasks = json.loads((out / kai["tasks"]).read_text())["features"]
    assert [t["properties"] for t in tasks] == [
        {"task_id": 1, "comment": "Dea (A1)"},
        {"task_id": 2, "comment": "Jawi (A2)"},
    ]
    villages = json.loads((out / kai["villages"]).read_text())["features"]
    assert [v["properties"]["candidate_id"] for v in villages] == ["v1", "v2", "v3"]
    assert all("hint_name" not in v["properties"] for v in villages)
    outline = json.loads((out / kai["outline"]).read_text())["features"][0]["geometry"]
    assert outline["type"] == "Polygon"  # the two adjacent squares, merged
    mapswipe = json.loads((out / "fieldtm" / "mapswipe.geojson").read_text())["features"]
    # v5, an OSM place with no building cluster, is checked on imagery too.
    assert [f["properties"] for f in mapswipe][-2:] == [
        {"candidate_id": "v4", "origin": "buildings"},
        {"candidate_id": "v5", "origin": "osm"},
    ]


def test_project_key_without_parents():
    assert fieldtm.project_key({"project_name": "Luanda 1/6"}) == "Luanda 1/6"
