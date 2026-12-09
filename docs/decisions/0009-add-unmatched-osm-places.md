# Add OSM places that no building cluster matched

## Context and Problem Statement

Candidates came only from building clusters. An OSM town, village or hamlet
that no cluster matched got no candidate. Usually there was no cluster
nearby: in Sierra Leone that was 16% of OSM hamlets and 2% of OSM villages
(`evaluate.txt`). Sometimes the nearby cluster had matched a different
place.

These places never reached a mapper, even unnamed ones. They also could
never get into the gazetteer of villages, with their areas and health
facility, that health teams need. Yet someone put each one on the map, so
most are probably real. Others are in the wrong place, duplicates, or gone.

## Considered Options

| Option | Good | Bad |
| ------ | ---- | --- |
| Leave them out | Simple. They're already in OSM | Unnamed ones never get a name. No areas or health facility for the gazetteer. Bad OSM points are never found |
| A separate list | Kept apart from the building candidates | A second file for mappers and tools to handle |
| Add them as candidates, with `origin = osm` | One list for Field-TM, P-codes and health facilities like any candidate | Their outline is a guess, and they have no building count to size them by |

## Decision Outcome

Add them as candidates, with `origin = osm`
([how it works](../how-it-works.md#osm-only-candidates)):

- OSM `place=town`, `village` or `hamlet` that no cluster matched. Mostly
  there's no cluster within its matching distance (`place_buffer_m`). But a
  nearby cluster that matched a different place doesn't count, or the second
  of two close villages would be lost.
- The outline is that distance around the point. `building_count` is the
  buildings inside (often 0).
- `candidate_id` comes from the OSM id, not the centroid, so it's unique per
  place and doesn't change with a new footprint release.
- `osm_status` is `in_osm_unnamed` or `in_osm_named`. The size class comes
  from the `place` tag, so unnamed villages land in priority 2.
- They go to MapSwipe like other targets, with `origin` in the file. The
  footprint models miss thatch and houses under trees that people can still
  see. If houses are seen, the footprints are missing. If not, the point
  may be wrong.
- `evaluate` and the calibration scripts leave them out, so they still
  measure the building clusters.

### Consequences

- Good, because every OSM village in the area gets a visit, and the
  gazetteer can be complete.
- Good, because field visits find OSM points that are wrong or gone.
- Bad, because a mapper may search an area and find nothing. The form's
  "does it exist?" answer records that.
- Neutral, because it doesn't find villages missing from both OSM and the
  footprints. That still needs rasters or sweeps
  ([how it works](../how-it-works.md#not-built-yet)).
