import json

from mev import config, fieldtm

UNITS = [
    ("A1", "Dea", 3, "East | Kai", 0),
    ("A2", "Jawi", 3, "East | Kai", 1),
    ("B1", "Nongowa", 3, "East | Ken", 5),
    ("C1", "Empty", 3, "East | Ken", 6),
]


def village(cid: str, pcode: str | None, priority: int = 1, n: int = 50, **kw) -> dict:
    return {"candidate_id": cid, "adm3_pcode": pcode, "priority": priority,
            "building_count": n, "size_class": "village", **kw}  # fmt: skip


def test_run_groups_units_into_projects(write_out):
    out = write_out(
        [
            village("v1", "A1", n=40),
            village("v2", "A1", n=90),
            village("v3", "A2", priority=2, health_1_name="Dea CHC"),
            village("v4", "B1"),
            village("v5", "B1", origin="osm"),
            village("h1", "C1", priority=3),  # a hamlet: not a target
            village("x1", None),  # outside every unit
        ],
        UNITS,
    )

    fieldtm.run("TST", config.Params())

    manifest = json.loads((out / "fieldtm" / "projects.json").read_text())
    assert [(p["name"], p["n_tasks"], p["n_villages"]) for p in manifest] == [
        ("MEV TST East | Kai", 2, 3),
        ("MEV TST East | Ken", 1, 2),
    ]
    kai = manifest[0]
    tasks = json.loads((out / kai["tasks"]).read_text())["features"]
    assert [t["properties"] for t in tasks] == [
        {"task_id": 1, "comment": "Dea (A1)"},
        {"task_id": 2, "comment": "Jawi (A2)"},
    ]
    villages = json.loads((out / kai["villages"]).read_text())["features"]
    # Biggest first within a task; Field-TM labels entities by id and needs no nulls.
    assert [v["id"] for v in villages] == ["v2", "v1", "v3"]
    assert all(v is not None for f in villages for v in f["properties"].values())
    assert villages[2]["properties"]["health_1_name"] == "Dea CHC"
    assert villages[0]["properties"]["osm_name"] == ""
    assert villages[0]["geometry"]["type"] == "Polygon"
    outline = json.loads((out / kai["outline"]).read_text())["features"][0]["geometry"]
    assert outline["type"] == "Polygon"  # the two adjacent squares, merged
    mapswipe = json.loads((out / "fieldtm" / "mapswipe.geojson").read_text())["features"]
    # v5, an OSM-only candidate, is checked on imagery too.
    assert [f["properties"] for f in mapswipe][-2:] == [
        {"candidate_id": "v4", "origin": "buildings"},
        {"candidate_id": "v5", "origin": "osm"},
    ]


def test_project_without_parents(write_out):
    write_out([village("v1", "L1")], [("L1", "Luanda", 3, "Luanda", 0)])
    fieldtm.run("TST", config.Params())
    manifest = json.loads((config.OUT_DIR / "TST" / "fieldtm" / "projects.json").read_text())
    assert manifest[0]["name"] == "MEV TST Luanda"
