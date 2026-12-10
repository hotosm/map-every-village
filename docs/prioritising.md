# Prioritising candidates

There are far more candidates than teams can visit, so `prioritise` ranks
them. Big places that are missing from OSM, or have no name, come first.
Nothing is thrown away: a small candidate could be a homestead, or part of a
village.

It only reads `out/ISO3/`, so it works after the database is cleaned:

```bash
just mev prioritise @countries/africa.txt
```

## Size classes and priority

- `town`: 1,000+ buildings (`town_buildings`).
- `village`: at least the country's `village_buildings`.
- `hamlet`: smaller.

OSM villages that no group of buildings matched (`origin = osm`) have few
or no buildings to count. They take their size from their OSM tag instead
([how it works](how-it-works.md#osm-only-candidates)). So an unnamed OSM
village is priority 2 like any other, and a named one is priority 4.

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
line between hamlets and small settlements. Houses are spread out more in
some countries than others, so `scripts/calibrate.py` checks it against the
villages already on OSM (`place=village`):

1. Keep 50 if there are under 100 OSM villages to compare, or 80%+ of them
   have 50+ buildings.
2. Otherwise use the size that 80% of OSM villages reach, rounded down to
   a multiple of 5, and at least 20.

OSM-only candidates are left out, as they have no buildings to measure.

Run `just calibrate`, check the suggestions, set `village_buildings` in
`params.toml`, then re-run `prioritise`.

## Evidence

- At 50+ buildings we find a median 1.18 times GRID3's count, or 1.41 times
  across all sizes ([data](../reference/grid3_settlement_extents.csv)).
- Calibration drops Uganda to 20, keeping 78% of OSM villages in the village
  class instead of 59%. Sierra Leone goes from 52% to 84%.
- Against [official counts](../reference/official_settlements.csv), our
  village counts range from 0.67x (Gambia) to 1.58x (Niger). Lists that count
  administrative villages give much higher ratios (Burkina Faso 3.61,
  Eswatini 10.8). Don't tune to match totals.
