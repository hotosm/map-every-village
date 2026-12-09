import duckdb

from mev import config, prioritise

UNITS = [("U1", "One", 3, "East", 0), ("U2", "Two", 3, "East", 1)]
CANDIDATES = [
    # id, buildings, status
    ("a", 22, "missing"),
    ("b", 20, "missing"),
    ("c", 55, "in_osm_unnamed"),
    ("d", 8, "missing"),
    ("e", 60, "missing"),
    ("f", 1200, "in_osm_named"),
]


def candidate(cid: str, n: int, status: str, **kw) -> dict:
    place = None if status == "missing" else "village"
    return {"candidate_id": cid, "building_count": n, "osm_status": status,
            "osm_place": place, "adm3_pcode": "U1", **kw}  # fmt: skip


def classes(out):
    return duckdb.execute(
        f"SELECT candidate_id, size_class, priority FROM '{out / 'candidates.parquet'}' ORDER BY 1"
    ).fetchall()


def test_prioritise(write_out):
    out = write_out([candidate(*c) for c in CANDIDATES], UNITS)
    prioritise.run("TST", config.Params(village_buildings=50, town_buildings=1000))
    assert classes(out) == [
        ("a", "hamlet", 3),
        ("b", "hamlet", 3),
        ("c", "village", 2),
        ("d", "hamlet", 3),
        ("e", "village", 1),
        ("f", "town", 4),
    ]
    assert (out / "units.csv").read_text().splitlines() == [
        "pcode,name,level,p1,p2,p3,p4,missing,in_osm_unnamed,in_osm_named",
        "U1,One,3,1,1,3,1,4,1,1",
        "U2,Two,3,0,0,0,0,0,0,0",
    ]
    lines = (out / "priority.txt").read_text().splitlines()
    assert "  village            1         1         0" in lines
    assert "  1 village-size, not in OSM             1" in lines

    # A re-run with another threshold replaces the columns.
    prioritise.run("TST", config.Params(village_buildings=20))
    assert dict((c, p) for c, _, p in classes(out))["b"] == 1
    cols = duckdb.execute(f"DESCRIBE SELECT * FROM '{out / 'candidates.parquet'}'").fetchall()
    assert [c[0] for c in cols].count("priority") == 1


def test_osm_places_without_buildings(write_out):
    # g, h, i: OSM-only candidates, sized by their OSM tag, not buildings.
    osm_only = [
        candidate("g", 0, "in_osm_unnamed", origin="osm"),
        candidate("h", 3, "in_osm_named", origin="osm"),
        candidate("i", 0, "in_osm_unnamed", origin="osm", osm_place="hamlet"),
    ]
    out = write_out([*(candidate(*c) for c in CANDIDATES), *osm_only], UNITS)
    prioritise.run("TST", config.Params(village_buildings=50, town_buildings=1000))
    got = {c: (cls, p) for c, cls, p in classes(out)}
    assert got["g"] == ("village", 2)  # unnamed village: get its name
    assert got["h"] == ("village", 4)  # named: check it
    assert got["i"] == ("hamlet", 3)
    assert got["e"] == ("village", 1)  # building candidates unchanged
