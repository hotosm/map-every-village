# Next steps

The pipeline only does what the field pilot needs: candidates, a priority,
and Field-TM projects. The rest waits until field results show it's worth
doing.

## After the pilot

- **Bring field results back.** Match Field-TM answers to candidates by
  `candidate_id`, mark them checked, and add names to OSM
  ([decision 0007](decisions/0007-what-goes-into-osm.md)).
- **A gazetteer of confirmed villages** for health teams: names, the areas
  residents give, P-codes, a point and the health facility used. Kept outside
  OSM.
- **Check names against other sources** ([name hints](#name-hints)).
- **Group candidates that are parts of one village**
  ([grouping](#grouping-candidates)). The form's `part_of` answer shows how
  often this happens.

## More countries and more villages

- **Angola.** Its COD-AB is copied from GADM, and its geoBoundaries are
  CC BY-SA, so it has no open admin areas. OSM's boundaries (ODbL) could work,
  but are often incomplete below level 2.
- **Villages with no footprints.** Rasters (Google 2.5D Temporal, WSF 2019)
  or [satellite embeddings](#satellite-embeddings) could find settlements the
  footprint models miss.

## Per-country clustering settings

Every country uses the defaults: a 100 m gap (`eps_m`) and 5 buildings
(`min_buildings`). Some countries look better with other values, but none are
used until checked on imagery.

- **Sparse areas (Namibia):** a bigger gap joins scattered homesteads without
  joining many villages.
- **Dense areas (Eswatini, Lesotho):** a bigger gap joins separate villages,
  so raise `min_buildings` instead. That loses a few hamlets.
- **Sierra Leone:** the defaults work.

Proposed, aiming for far fewer candidates while finding at most 3–5% fewer
OSM hamlets:

| Country | `eps_m` | `min_buildings` | Candidates | OSM hamlets found |
| ------- | ------: | --------------: | ---------- | ----------------- |
| NAM | 300 | 10 | 135.6 k → 27.1 k | 84% → 81% |
| SWZ | 100 | 20 | 32.0 k → 11.2 k | 100% → 97% |
| LSO | 100 | 10 | 13.8 k → 10.6 k | 99% → 96% |

Still to test: Togo, Burundi, Botswana, Morocco (check for farm buildings),
Rwanda, Malawi and Ethiopia.

`scripts/tune.py` runs the sweeps. It overwrites the work tables, so use a
scratch database:

```bash
docker run -d --rm --name mev-tune -p 127.0.0.1:5440:5432 \
  -e POSTGRES_USER=mev -e POSTGRES_PASSWORD=mev -e POSTGRES_DB=mev postgis/postgis:18-3.6
MEV_DB_URL=postgresql://mev:mev@localhost:5440/mev MEV_DATA_DIR=/tmp/tune \
  uv run python scripts/tune.py TGO BDI > tune.tsv
```

## Name hints

Names from other lists near each candidate, to cross-check what residents
say. Never shown to mappers
([decision 0004](decisions/0004-names-from-residents.md)).

- Only look within about 500 m of a candidate. Further out, GeoNames names
  mostly don't match the OSM name.
- A match isn't proof: OSM and GeoNames sometimes copy the same source.
- GeoNames is CC BY 4.0, so its names can't go into OSM without permission.

Other sources:

| Source | Licence | Notes |
| ------ | ------- | ----- |
| [GRID3 settlement names](https://grid3.org/geospatial-data-nigeria) (Nigeria) | CC BY 4.0 | Manual download only |
| OCHA COD populated places | Varies | Some countries only, check each licence |
| Wikidata | CC0 | Village coverage not checked |

## Grouping candidates

A village can be one main group of buildings with smaller ones around it.
Linking each candidate to its biggest larger neighbour within 200 m works in
Sierra Leone (2% of named villages wrongly joined), but not in Uganda or
Kenya (around 30%). Joining all nearby candidates, or splitting by size, was
worse. Wait for the pilot's `part_of` answers before choosing a method.

## Satellite embeddings

[OlmoEarth](https://source.coop/olmoearth/olmoearth-v1-3-embeddings)
summarises each 10 m patch of ground as a list of numbers. A simple model
trained on them spotted settlements well in Sierra Leone, Malawi, Zimbabwe
and Burkina Faso, including most with 10+ buildings. But footprints already
cover most of these, and the data is ~20 TB a year for Africa (footprints are
85 GB). Its licence also carries restrictions into anything made from it.
Only worth it for finding villages with no footprints.
