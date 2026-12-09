# How it works

Group AI-detected buildings into **candidate settlements**, check each one
against OSM, and rank them for field mapping. Candidates missing from OSM, or
mapped without a name, come first. OSM villages that no cluster matched are
added too, so someone local still confirms them. It runs one country at a
time.

```text
VIDA buildings ──► buildings ──► cluster ──► classify ──► export ──► out/ISO3/
                   (DuckDB)      (PostGIS)   ▲
OSM via oex ───────────────────────────────┤
OCHA COD-AB / geoBoundaries ───────────────┘
```

## Steps

| Step | What it does |
| ---- | ------------ |
| `boundaries` | Admin boundaries (levels 0–4) from OCHA COD-AB, then geoBoundaries, then OSM. Drops any level covering under 95% of the country |
| `osm` | OSM places and health facilities, from HOT's oex exports |
| `buildings` | Counts VIDA buildings per ~28 m grid square. Reads bounding boxes only, so it's quick |
| `cluster` | Groups nearby squares into settlements (DBSCAN), each with an outline |
| `classify` | Adds admin codes (P-codes, from the nearest area within ~2 km if just outside), OSM status and the 3 nearest health facilities. Adds OSM places no cluster matched as candidates too |
| `export` | Writes the output files (below) |
| `split` | Splits admin areas with over 10,000 candidates into even parts (e.g. `Province 1/6`) |
| `hints` | GeoNames place names, to confirm in the field (`hints.parquet`) |
| `prioritise` | Size class, priority, `group_id` and nearest name hint. See [prioritising](prioritising.md) |
| `evaluate` | How many OSM hamlets and villages the building clusters found (`evaluate.txt`) |
| `fieldtm` | Field-TM projects and a MapSwipe file. See [field pilot](field-pilot.md) |
| `clean` | Deletes downloads and database rows, keeping only `out/ISO3/` |

### Clustering in tiles

Clustering a whole country at once needs too much memory (17 GB for
Nigeria). So `cluster` cuts the country into ~55 km tiles (0.5°) and runs 4
at a time (`MEV_WORKERS`).

Each tile also looks 200 m (2 × `eps_m`) past its edge, so a village on a
tile edge isn't cut in half. Groups that share a grid square are joined. The
result is the same as clustering the whole country in one go
([decision 0005](decisions/0005-tiled-clustering.md)).

## Clustering settings

Two buildings are in the same settlement if you can hop between them in steps
of at most `eps_m`. A settlement needs at least `min_buildings`.

| Setting | Default | Why |
| ------- | ------- | --- |
| `min_confidence` | 0.65 | Google's lowest value, so we keep everything. A false detection costs one visit, a missed village is never visited |
| `cell_deg` | ~28 m | Halves the rows to cluster. Small compared to the 100 m gap |
| `eps_m` | 100 m | Joins the houses of a village, but rarely joins two villages |
| `min_buildings` | 5 | Below this it's mostly single homesteads and false detections |

### Testing on Sierra Leone

Sierra Leone has 1.77 M buildings and 9.4 k OSM hamlets and villages. A hamlet
counts as found if a candidate is within 250 m, a village within 500 m (the
same as `classify`).

| `eps_m` | `min_buildings` | Hamlets found | Villages found | Candidates | Not in OSM | Covering 2+ OSM places |
| ------: | --------------: | ------------: | -------------: | ---------: | ---------: | ---------------------: |
| 50 | 3 | 87% | 98% | 33.6 k | 18.4 k | 108 |
| 50 | 5 | 85% | 98% | 24.2 k | 12.0 k | 108 |
| 75 | 5 | 85% | 98% | 19.6 k | 9.6 k | 137 |
| **100** | **5** | **85%** | **98%** | **17.7 k** | **8.6 k** | **156** |
| 100 | 3 | 87% | 99% | 22.4 k | 12.5 k | 156 |
| 100 | 10 | 80% | 95% | 13.6 k | 5.5 k | 154 |
| 150 | 5 | 86% | 98% | 16.8 k | 8.2 k | 214 |

- **`eps_m` barely changes what we find.** Too small splits a village into
  several candidates, too big merges neighbours. At 100 m, under 1% of
  candidates cover two known OSM places.
- **`min_buildings` matters most.** 3 finds 2% more hamlets but adds 4.7 k
  tiny candidates. 10 loses 5% of hamlets.
- **The ~28 m grid is fine.** An ~11 m grid finds the same places with 0.9%
  more candidates, but runs 4x slower.
- **16% of OSM hamlets have no building cluster nearby** (`evaluate.txt`).
  Some have 1–4 buildings, under `min_buildings`. Others have none:
  footprints are missing (thatch, tree cover), or the OSM point is in the
  wrong place or out of date. These are still added as candidates (see
  [OSM-only candidates](#osm-only-candidates)). They also
  show the limit of the method: villages without footprints that aren't in
  OSM yet can't be found this way.
- **Finding OSM places isn't proof.** Mapped villages aren't a random sample,
  and VIDA includes OSM buildings. It doesn't tell us how many `missing`
  candidates are real. Only imagery checks and field visits do.

> [!NOTE]
> A candidate is a place to look, not always one village. Towns come out as
> one big blob (all of Freetown is one 474 k-building candidate), and roadside
> houses can join neighbouring villages. Mappers should record every village
> they find within a candidate.

Start with the defaults. See [tuning](tuning.md) before adding country
overrides to `params.toml`.

## Is it in OSM?

A candidate is in OSM if an OSM place is close enough to its outline:
250 m for a hamlet, 500 m for a village, 1.5 km for a town (`place_buffer_m`).

If several places qualify, one inside the outline wins, biggest type first
(a city over its hamlets). Otherwise the closest wins.

| `osm_status` | Meaning | In the field |
| ------------ | ------- | ------------ |
| `missing` | No OSM place nearby | Full survey |
| `in_osm_unnamed` | OSM place, no name | Add the name |
| `in_osm_named` | Near a named OSM place | Check it |

`in_osm_named` only means a named place is _nearby_. These columns flag the
ones worth a closer look (about 1 in 4 in Sierra Leone):

| Column | Look closer if |
| ------ | -------------- |
| `osm_distance_m` | Over 0: the place is outside the outline |
| `osm_shared` | Over 1: other candidates matched the same place |
| `osm_nearby` | Over 1: several OSM places nearby, maybe several villages |

Mapped buildings don't count, only an OSM place.

### OSM-only candidates

Some OSM towns, villages and hamlets aren't matched by any building cluster:

- usually there's no cluster within their matching distance (`place_buffer_m`),
- sometimes a nearby cluster matched a different place: two villages close
  together, or two OSM points for one village.

They're still added as candidates, with `origin = osm` (the rest have
`origin = buildings`), because:

- someone put them on the map, so they're likely real, and only need a local
  to confirm them,
- unnamed ones still need a name,
- the gazetteer needs every village's areas and health facility, not only
  the ones the footprints found.

Each gets:

- `osm_status` `in_osm_unnamed` or `in_osm_named`, as above,
- an outline: a circle of the matching distance around the OSM point, as
  the area to search,
- `building_count`: the buildings in that area (often 0),
- `candidate_id` from the OSM id (e.g. `SLE-osm-123`), so it doesn't change
  with a new footprint release,
- P-codes and nearest health facilities, like any candidate,
- a size class from the OSM `place` tag, not from buildings.

The point may be off, the village gone, or it may be a second point for a
village that already has a candidate. Mappers record where it really is, or
that they couldn't find it.

They go to MapSwipe too. No footprints doesn't mean there's nothing to see:
the models miss thatch roofs, small huts and houses under trees, and MapSwipe
often shows imagery from a different date. If people see houses, the
footprints are missing. If not, the point may be wrong, or the village is
hard to see from above. See
[decision 0009](decisions/0009-keep-osm-places-without-buildings.md).

`evaluate` leaves them out, so its numbers still only measure the building
clusters.

## Outputs (`out/ISO3/`)

Files are per admin area, at the most detailed level up to 3
(`project_admin_level`). These areas become Field-TM tasks, and the level
above becomes projects.

| File | Contents |
| ---- | -------- |
| `candidates.parquet` | All candidates (GeoParquet), with `origin`: `buildings` or `osm` |
| `candidates/{pcode}.geojson` | Candidate outlines per admin area, highest priority first |
| `candidates/_unassigned.geojson` | Candidates over ~2 km outside every admin area. Not in any Field-TM task: check them before field work |
| `villages/{pcode}.geojson` | Priority 1–2 only: village-sized, missing or unnamed in OSM |
| `aoi/{pcode}.geojson` | Admin area outline, the Field-TM project area |
| `index.json` | Per area: project name, bbox, counts and file paths |
| `fieldtm/` | Field-TM projects, `projects.json` and `mapswipe.geojson` |
| `evaluate.txt` | OSM hamlets and villages found, and candidate sizes |
| `priority.txt` | Counts by class and priority, against OSM and official counts |
| `hints.parquet` | Gazetteer places used for name hints |
| `sources.json` | Inputs, licences and attribution |

`out/` is several GB for Africa, so it isn't committed. Instead:

- The small files (`evaluate.txt`, `priority.txt`, `sources.json`,
  `params.json`) and `units.csv` (counts per admin area) go in `stats/ISO3/`.
  Under 40 KB per country, and re-runs show as readable diffs.
- `scripts/summary.py` writes `stats/summary.csv` (`just summary` prints the
  totals).
- Full outputs are published as dated releases.

## Licences

Every input must be CC0, PDDL, CC BY 4.0, CC BY-IGO or ODbL
(`mev/licences.py`). Never GADM. `mev check ISO3` lists a country's licences.
See [decision 0003](decisions/0003-open-data-only.md).

## Not built yet

- Finding settlements the footprints miss, using rasters (Google 2.5D
  Temporal, WSF 2019).
- Pulling Field-TM submissions back in to mark candidates as verified.
- A gazetteer of confirmed villages for health teams: names, the areas
  residents give, P-codes, a point and the health facility used. Kept outside
  OSM ([decision 0007](decisions/0007-what-goes-into-osm.md)).
