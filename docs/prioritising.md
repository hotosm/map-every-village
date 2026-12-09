# Prioritising candidates

`prioritise` ranks candidates so field teams know where to go first. Nothing
is thrown away: a small candidate could be a homestead or part of a village.

It only reads `out/ISO3/`, so it works after the database is cleaned:

```bash
just mev prioritise @countries/africa.txt
```

## Size classes and priority

- `town`: 1,000+ buildings (`town_buildings`).
- `village`: at least the country's `village_buildings`.
- `hamlet`: smaller.

OSM-only candidates (`origin = osm`) have few or no buildings to count, so they take their class from the OSM `place` tag
instead ([how it works](how-it-works.md#osm-only-candidates)). An
unnamed OSM village then lands in priority 2 like any other, and a named one
in priority 4.

| Priority | Candidates |
| -------: | ---------- |
| 1 | Village or town, missing from OSM |
| 2 | Village or town, in OSM but unnamed |
| 3 | Hamlet, missing or unnamed in OSM |
| 4 | Any size, already named in OSM (check in the field) |

Priorities 1–2 go to Field-TM (`fieldtm`), biggest first. `priority.txt`
has the counts by class and priority, and `units.csv` the counts per admin
area.

## Village threshold

The default is 50 buildings, [GRID3's](https://grid3.org/news/grid3-updates-settlement-extents-for-all-of-sub-saharan-africa)
line between hamlets and small settlements. Building patterns vary, so
`scripts/calibrate.py` checks it against `place=village` in OSM:

1. Keep 50 if there are under 100 OSM villages to compare, or 80%+ of them
   have 50+ buildings.
2. Otherwise use the size 80% of OSM villages reach (20th percentile),
   rounded down to a multiple of 5, minimum 20.

OSM-only candidates are left out, as they have no buildings to measure.

Run `just calibrate`, check the suggestions, set `village_buildings` in
`params.toml`, then re-run `prioritise`.

## Evidence (October 2026)

- At 50+ buildings we find a median 1.18 times GRID3's count, or 1.41 times
  across all sizes ([data](../reference/grid3_settlement_extents.csv)).
- Calibration drops Uganda to 20, keeping 78% of OSM villages in the village
  class instead of 59%. Sierra Leone goes from 52% to 84%.
- Against [official counts](../reference/official_settlements.csv), our
  village counts range from 0.67x (Gambia) to 1.58x (Niger). Lists that count
  administrative villages give much higher ratios (Burkina Faso 3.61,
  Eswatini 10.8). Don't tune to match totals.

Grouping candidates, name hints and satellite embeddings were also tested.
See [next steps](next-steps.md).
