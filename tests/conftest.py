import duckdb
import pytest

from mev import config

# The columns `export` writes that the no-database steps read, with test defaults.
CANDIDATE_COLUMNS = {
    "candidate_id": ("VARCHAR", None),
    "origin": ("VARCHAR", "buildings"),
    "building_count": ("INTEGER", 0),
    "mean_confidence": ("REAL", None),
    "osm_status": ("VARCHAR", "missing"),
    "osm_id": ("VARCHAR", None),
    "osm_name": ("VARCHAR", None),
    "osm_place": ("VARCHAR", None),
    "osm_distance_m": ("REAL", None),
    "osm_nearby": ("INTEGER", 0),
    "osm_shared": ("INTEGER", 0),
    **{f"adm{i}_name": ("VARCHAR", None) for i in range(1, 5)},
    **{f"adm{i}_pcode": ("VARCHAR", None) for i in range(1, 5)},
    **{f"health_{i}_name": ("VARCHAR", None) for i in range(1, 4)},
    **{f"health_{i}_distance_m": ("INTEGER", None) for i in range(1, 4)},
    "size_class": ("VARCHAR", None),
    "priority": ("INTEGER", None),
    "lon": ("DOUBLE", 30.0),
}


def square(x: float, y: float = 0, size: float = 1) -> str:
    return f"POLYGON(({x} {y}, {x + size} {y}, {x + size} {y + size}, {x} {y + size}, {x} {y}))"


@pytest.fixture
def write_out(tmp_path, monkeypatch):
    """write_out(candidates, units) -> out/TST/, as `export` leaves it.

    candidates: dicts over CANDIDATE_COLUMNS; each is a point at (lon, 0.5) with a small
    square outline. units: (pcode, name, level, project, x) with a 1° square at x.
    """
    monkeypatch.setattr(config, "OUT_DIR", tmp_path / "out")
    out = tmp_path / "out" / "TST"
    out.mkdir(parents=True)

    def write(candidates: list[dict], units: list[tuple]) -> object:
        con = duckdb.connect()
        con.execute("LOAD spatial")
        cols = ", ".join(f"{name} {kind}" for name, (kind, _) in CANDIDATE_COLUMNS.items())
        con.execute(f"CREATE TABLE c ({cols})")
        for cand in candidates:
            row = {k: cand.get(k, default) for k, (_, default) in CANDIDATE_COLUMNS.items()}
            con.execute(f"INSERT INTO c VALUES ({', '.join('?' * len(row))})", list(row.values()))
        con.execute(f"""
            COPY (SELECT * EXCLUDE (lon), ST_Point(lon, 0.5) AS geometry,
                    ST_GeomFromText('{square(0, 0, 0.1)}') AS outline FROM c)
            TO '{out / "candidates.parquet"}' (FORMAT parquet)
        """)
        con.execute(
            "CREATE TABLE u (pcode VARCHAR, name VARCHAR, level INT, project VARCHAR, wkt VARCHAR)"
        )
        con.executemany(
            "INSERT INTO u VALUES (?, ?, ?, ?, ?)", [(*u[:4], square(u[4])) for u in units]
        )
        con.execute(f"""
            COPY (SELECT * EXCLUDE (wkt), ST_GeomFromText(wkt) AS geometry FROM u)
            TO '{out / "units.parquet"}' (FORMAT parquet)
        """)
        return out

    return write
