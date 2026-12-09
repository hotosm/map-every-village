"""Needs the dev database (`just db-up`); skipped without it. Clobbers work tables."""

import dataclasses

import duckdb
import psycopg
import pytest

from mev import buildings, classify, cluster, config, db, evaluate


@pytest.fixture
def pg_or_skip():
    try:
        psycopg.connect(config.DB_URL, connect_timeout=2).close()
    except psycopg.OperationalError:
        pytest.skip("database not running")
    db.init_schema()
    with db.pg() as conn:
        busy = conn.execute("SELECT iso3 FROM work_meta WHERE iso3 <> 'TST'").fetchone()
    if busy:  # a batch is using the work tables; this test would wreck its country
        pytest.skip(f"work tables hold {busy[0]}")


def test_chain_across_tiles_is_one_settlement(pg_or_skip, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    # Tiles of ~1.1 km; a 121-cell chain ~6.6 km long crosses several of them.
    params = dataclasses.replace(config.load_params("TST"), tile_deg=0.01, min_buildings=5)
    chain = [(gx, 0) for gx in range(-40, 202, 2)]  # 0.0005° (~55 m) apart
    hamlet = [(4000 + i, 4000) for i in range(0, 10, 2)]  # 5 cells, far away
    rows = ", ".join(f"({gx}, {gy}, 1, 1, 0, 0, 0.8, 0.8)" for gx, gy in chain + hamlet)
    duckdb.execute(
        f"COPY (SELECT * FROM (VALUES {rows}) t(gx, gy, n, n_google, n_microsoft, n_osm,"
        f" mean_conf, max_conf)) TO '{buildings.cells_path('TST', params)}' (FORMAT parquet)"
    )
    cluster.run("TST", params)
    with db.pg() as conn:
        sizes = sorted(r[0] for r in conn.execute("SELECT n_buildings FROM work_clusters"))
    assert sizes == [5, 121]


def test_osm_places_without_a_cluster_become_candidates(pg_or_skip, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    params = config.load_params("TST")
    hamlet = [(4000 + i, 4000) for i in range(0, 10, 2)]  # a 5-building cluster at (1, 1)
    strays = [(8000, 0), (8002, 0)]  # 2 buildings at (2, 0): too few for a cluster
    rows = ", ".join(f"({gx}, {gy}, 1, 1, 0, 0, 0.8, 0.8)" for gx, gy in hamlet + strays)
    duckdb.execute(
        f"COPY (SELECT * FROM (VALUES {rows}) t(gx, gy, n, n_google, n_microsoft, n_osm,"
        f" mean_conf, max_conf)) TO '{buildings.cells_path('TST', params)}' (FORMAT parquet)"
    )
    places = [
        ("near", "Near", "hamlet", 1.001, 1.0),  # inside the cluster: matched
        ("near2", None, "hamlet", 1.0015, 1.0),  # same cluster, which matched "near"
        ("strays", None, "village", 2.0005, 0.0001),  # by the strays, no cluster
        ("lone", "Lone", "hamlet", 3.0, 0.5),  # no buildings at all
        ("house", "House", "isolated_dwelling", 4.0, 0.0),  # not a village: left out
    ]
    with db.pg() as conn:
        conn.execute("DELETE FROM osm_places WHERE iso3 = 'TST'")
        # A unit ending ~100 m west of the cluster at (1, 1): a boundary sliver.
        conn.execute("DELETE FROM admin_units WHERE iso3 = 'TST'")
        conn.execute(
            "INSERT INTO admin_units (iso3, level, pcode, name, source, geom) VALUES"
            " ('TST', 1, 'T1', 'One', 'test',"
            " ST_Multi(ST_MakeEnvelope(0.9, 0.9, 1.0, 1.1, 4326)))"
        )
        for osm_id, name, place, lon, lat in places:
            conn.execute(
                "INSERT INTO osm_places (iso3, osm_id, name, place, geom)"
                " VALUES ('TST', %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326))",
                [osm_id, name, place, lon, lat],
            )
    try:
        cluster.run("TST", params)
        classify.run("TST", params)
        with db.pg() as conn:
            got = conn.execute("""
                SELECT candidate_id LIKE 'TST-osm-%%', origin, osm_id, osm_status,
                    building_count, osm_distance_m, round(ST_Area(hull::geography) / 1e4),
                    adm1_pcode
                FROM candidates WHERE iso3 = 'TST' ORDER BY osm_id
            """).fetchall()
        report = evaluate.report("TST", params)
    finally:
        with db.pg() as conn:
            conn.execute("DELETE FROM osm_places WHERE iso3 = 'TST'")
            conn.execute("DELETE FROM candidates WHERE iso3 = 'TST'")
            conn.execute("DELETE FROM admin_units WHERE iso3 = 'TST'")
    # Outline: the matching distance around the point (250 m hamlet ~19 ha, 500 m ~77 ha).
    # OSM-only ids come from the OSM id; cluster ids from the centroid. Candidates just
    # outside the unit take it; ones far away stay unassigned.
    assert got == [
        (True, "osm", "lone", "in_osm_named", 0, 0, 19, None),
        (False, "buildings", "near", "in_osm_named", 5, 0, 3, "T1"),
        (True, "osm", "near2", "in_osm_unnamed", 5, 0, 19, "T1"),
        (True, "osm", "strays", "in_osm_unnamed", 2, 0, 77, None),
    ]
    # Recall counts clusters only: the OSM-only candidates don't find themselves.
    assert "hamlet         2/3       67%" in report
    assert "village        0/1       0%" in report
    assert "in_osm_unnamed         2  2/2/5" in report
