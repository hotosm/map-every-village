"""Assign admin units, OSM status and nearest health facilities to clusters.

OSM towns, villages and hamlets that no cluster matched are added as candidates too
(origin 'osm'), so they still get visited.
"""

import json
import logging

from mev import config, db

log = logging.getLogger(__name__)


def run(iso3: str, params: config.Params) -> None:
    with db.pg() as conn:
        row = conn.execute("SELECT iso3, srid FROM work_meta").fetchone()
        if row is None or row[0] != iso3:
            raise RuntimeError(f"Work tables hold {row and row[0]}: run `mev cluster {iso3}` first")
        db.run_sql(
            conn,
            "classify.sql",
            iso3=iso3,
            srid=row[1],
            buffers=json.dumps(params.place_buffer_m),
            max_buffer=max(params.place_buffer_m.values()),
        )
        expected = conn.execute("SELECT count(*) FROM work_cands").fetchone()[0]
        counts = conn.execute(
            "SELECT origin, osm_status, count(*) FROM candidates WHERE iso3 = %s"
            " GROUP BY 1, 2 ORDER BY 1, 2",
            [iso3],
        ).fetchall()
    log.info("%s: %s", iso3, ", ".join(f"{o}/{status} {n}" for o, status, n in counts))
    dropped = expected - sum(n for *_, n in counts)
    if dropped:  # two candidates with the same id (centroids within ~1 m)
        log.warning("%s: %d candidates dropped as duplicate ids", iso3, dropped)
