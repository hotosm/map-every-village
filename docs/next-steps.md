# Next steps

The pipeline is kept to what the field pilot needs: candidates, a priority,
and Field-TM projects. These are left for later, once field results show
whether they're worth it. The evidence gathered so far is kept here.

## After the pilot

- **Bring field results back.** Join Field-TM submissions to candidates by
  `candidate_id`, mark them verified, and add names to OSM
  ([decision 0007](decisions/0007-what-goes-into-osm.md)).
- **A gazetteer of confirmed villages** for health teams: names, the areas
  residents give, P-codes, a point and the health facility used. Kept outside
  OSM.
- **Check names against other sources** ([name hints](#name-hints)).
- **Group candidates that are parts of one village**
  ([grouping](#grouping-candidates)). The form's `part_of` answer shows how
  often this happens.

## More countries and more villages

- **Angola admin boundaries.** Its COD-AB is derived from GADM and its
  geoBoundaries are CC BY-SA, so Angola can't be run. An earlier version used
  OSM admin boundaries (ODbL) from Overpass. They're often partial below
  level 2, so check them first.
- **Villages without footprints.** Rasters (Google 2.5D Temporal, WSF 2019)
  or [satellite embeddings](#satellite-embeddings-olmoearth-v13) could find
  settlements the footprint models miss.

## Name hints

Names from open gazetteers near each candidate, to cross-check what
residents say. Not shown to mappers
([decision 0004](decisions/0004-names-from-residents.md)). GeoNames is CC BY
4.0, so names can't be copied into OSM without a waiver.

GeoNames populated places were joined to candidates in an earlier version.
Within 500 m of a candidate, hints stop matching OSM names well (difflib
similarity ≥ 0.8):

| Country | Inside | 0–250 m | 250–500 m | 500–1000 m |
| ------- | -----: | ------: | --------: | ---------: |
| SLE | 82% | 71% | 65% | 45% |
| NGA | 73% | 78% | 71% | 55% |
| TZA | 58% | 53% | 43% | 38% |
| UGA | 50% | 56% | 48% | 21% |

OSM and GeoNames sometimes share source data, so a match isn't proof.

Other name sources:

| Source | Licence | Status |
| ------ | ------- | ------ |
| [GRID3 settlement names](https://grid3.org/geospatial-data-nigeria) (NGA) | CC BY 4.0 | Compatible, manual download only |
| [NGA GNS](https://geonames.nga.mil/) | US Government, no restrictions | Mostly duplicates GeoNames |
| [Overture places](https://docs.overturemaps.org/guides/places) | CDLA Permissive 2.0 | Points of interest, not settlements |
| Overture divisions | ODbL | From OSM, which we already use |
| OCHA COD populated places | Varies | Some countries only, check each licence |
| Wikidata | CC0 | Village coverage not checked |

## Grouping candidates

A village can have a main cluster plus smaller ones around it. An earlier
version gave these a shared `group_id`:

- Each candidate links to its biggest larger neighbour within `group_m`
  (distances estimated from centre point and area, radius capped at 500 m).
- Following the links ends at the biggest candidate, whose ID is the group.
- Candidates matched to an OSM place only link to others matched to that place.

This avoids chaining a whole hillside into one group, but can still group
separate villages. To pick `group_m`, calibration hid the OSM matches and
checked how often named places ended up grouped. **Merged:** named places
grouped with another named place. **Split:** matched places still across
several groups (before grouping in brackets).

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

Tried and dropped:

- **Joining all nearby candidates:** merged 80% of OSM villages in Uganda and
  92% in Rwanda at 100 m.
- **A size threshold separating OSM villages from hamlets:** lost about a
  quarter of known villages. The sizes overlap too much.
- **Splitting at density peaks:** fast, but increased counts.

## Satellite embeddings (OlmoEarth v1.3)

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
