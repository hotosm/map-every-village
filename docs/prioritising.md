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

OSM-only candidates (`origin = osm`) have few or no
buildings to count, so they take their class from the OSM `place` tag
instead ([how it works](how-it-works.md#osm-only-candidates)). An
unnamed OSM village then lands in priority 2 like any other, and a named one
in priority 4.

| Priority | Candidates |
| -------: | ---------- |
| 1 | Village or town, missing from OSM |
| 2 | Village or town, in OSM but unnamed |
| 3 | Hamlet, missing or unnamed in OSM |
| 4 | Any size, already named in OSM (check in the field) |

- `candidates/{pcode}.geojson` is sorted by priority, then biggest first.
- `villages/{pcode}.geojson` has priorities 1–2 only, for a first Field-TM
  campaign.
- `priority.txt` has counts by class, priority and group, against OSM and
  official counts. The class tables include the OSM-only candidates, which
  also get a table of their own.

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

## Grouping (`group_id`)

A village can have a main cluster plus smaller ones around it. These share a
`group_id`, to help plan visits and join results later. Each keeps its own
outline and priority.

- Each candidate links to its biggest larger neighbour within `group_m`.
- Following the links ends at the biggest candidate, whose ID is the
  `group_id`.
- Distances are estimated from centre point and area (radius capped at 500 m).
- Candidates matched to an OSM place only link to others matched to that
  place.

This avoids chaining a whole hillside into one group, but can still group
separate villages.

To pick `group_m`, calibration hides the OSM matches and checks how often
named places end up grouped together. It picks the biggest of 200, 150 or
100 m with at most 10% grouped. Otherwise grouping is off (`group_m = 0`).

Headline counts stay per candidate. `priority.txt` shows both.

## Name hints

`mev hints` downloads GeoNames populated places. `prioritise` adds the closest
name within ~500 m of each candidate: `hint_name`, `hint_source` and
`hint_distance_m` (0 means inside).

Hints are for asking in the field. Always record the name residents give.
GeoNames is CC BY 4.0, so can't be copied into OSM without a waiver.

`priority.txt` reports how often hints match nearby OSM names (Jaro-Winkler
similarity ≥ 0.9).

## Evidence (October 2026)

### Size thresholds and official counts

- At 50+ buildings we find a median 1.18 times GRID3's count, or 1.41 times
  across all sizes ([data](../reference/grid3_settlement_extents.csv)).
- Calibration drops Uganda to 20, keeping 78% of OSM villages in the village
  class instead of 59%. Sierra Leone goes from 52% to 84%.
- Against [official counts](../reference/official_settlements.csv), our
  village counts range from 0.67x (Gambia) to 1.58x (Niger). Lists that count
  administrative villages give much higher ratios (Burkina Faso 3.61,
  Eswatini 10.8). Don't tune to match totals.

### Grouping results

With OSM matches hidden. **Merged:** named places grouped with another named
place. **Split:** matched places still across several groups (before grouping
in brackets).

| Country | `group_m` | Merged | Split |
| ------- | --------: | -----: | ----: |
| ETH | 200 | 3% | 23% (49%) |
| BFA | 200 | 4% | 25% (56%) |
| TZA | 200 | 5% | 36% (57%) |
| ZWE | 200 | 4% | 43% (65%) |
| SLE | 200 | 2% | 3% (9%) |
| RWA | 200 | 8% | 23% (34%) |
| MWI | 100 | 9% | 50% (60%) |
| UGA | 200 (not used) | 34% | 47% (65%) |
| KEN | 200 (not used) | 27% | 44% (64%) |

Grouping is off in Uganda, Kenya and Madagascar.

Tried and dropped:

- **Joining all nearby candidates:** merged 80% of OSM villages in Uganda and
  92% in Rwanda at 100 m.
- **A size threshold separating OSM villages from hamlets:** lost about a
  quarter of known villages. The sizes overlap too much.
- **Splitting at density peaks:** fast, but increased counts.

### Name hint distance

The 500 m limit is where hints stop matching OSM names well (difflib
similarity ≥ 0.8):

| Country | Inside | 0–250 m | 250–500 m | 500–1000 m |
| ------- | -----: | ------: | --------: | ---------: |
| SLE | 82% | 71% | 65% | 45% |
| NGA | 73% | 78% | 71% | 55% |
| TZA | 58% | 53% | 43% | 38% |
| UGA | 50% | 56% | 48% | 21% |

OSM and GeoNames sometimes share source data, so a match isn't proof.

### Other name sources

| Source | Licence | Status |
| ------ | ------- | ------ |
| [GRID3 settlement names](https://grid3.org/geospatial-data-nigeria) (NGA) | CC BY 4.0 | Compatible, manual download only. Not added yet |
| [NGA GNS](https://geonames.nga.mil/) | US Government, no restrictions | Mostly duplicates GeoNames |
| [Overture places](https://docs.overturemaps.org/guides/places) | CDLA Permissive 2.0 | Points of interest, not settlements |
| Overture divisions | ODbL | From OSM, which we already use |
| OCHA COD populated places | Varies | Some countries only, check each licence |
| Wikidata | CC0 | Village coverage not checked |

### Satellite embeddings (OlmoEarth v1.3)

[OlmoEarth](https://source.coop/olmoearth/olmoearth-v1-3-embeddings)
embeddings summarise each 10 m patch of ground as a list of numbers. A simple
model trained on 4 rural windows per country and tested on 2 more:

| Country | AUC | Found at 1% false positives: 5–9 / 10–19 / 20–49 / 50+ buildings |
| ------- | --: | ---------------------------------------------------------------- |
| SLE | 0.97–0.99 | 83–100% / 100% / 100% / 100% |
| MWI | 0.92–0.95 | 77–98% / 91–97% / 99–100% / 100% |
| ZWE | 0.94–0.97 | 46–94% / 86–100% / 100% / 100% |
| BFA | 0.91–0.97 | 75–86% / 90–96% / 97–100% / 100% |

They spot settlements well, but footprints already cover most of them. They
could help find settlements without footprints. Not added because:

- **Size:** ~20 TB per year for Africa, against 85 GB of footprints.
- **Licence:** the OlmoEarth licence carries restrictions into derived data.
