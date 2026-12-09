# How it works

The basic idea: take AI-detected buildings, group the ones that are close
together into **candidate settlements**, check each one against OSM, then
rank them for field mapping in Field-TM. Candidates that are missing from
OSM, or mapped without a name, go to the top of the list.

It runs one country at a time.

```text
VIDA buildings ──► buildings ──► cluster ──► classify ──► export ──► out/ISO3/
                   (DuckDB)      (PostGIS)   ▲
OSM via oex ───────────────────────────────┤
OCHA COD-AB / geoBoundaries ───────────────┘
```

## Steps

| Step | What it does |
| ---- | ------------ |
| `boundaries` | Gets admin boundaries (levels 0–4) from OCHA COD-AB, falling back to geoBoundaries, then OSM. A level is dropped if it covers less than 95% of the country |
| `osm` | Gets OSM places (villages, towns etc) and health facilities, from HOT's oex exports |
| `buildings` | Counts VIDA buildings in each ~28 m grid square. It only reads each building's bounding box, so it's quick |
| `cluster` | Groups nearby squares into settlements (using DBSCAN), and draws an outline around each one |
| `classify` | Adds the admin area codes (P-codes), whether it's in OSM, and the 3 nearest health facilities |
| `export` | Writes the output files (see below) |
| `split` | Splits any admin area with over 10,000 candidates into evenly sized parts (e.g. `Province 1/6`), to keep Field-TM projects a sensible size |
| `hints` | Gets GeoNames place names, as hints to confirm in the field (`hints.parquet`) |
| `prioritise` | Adds a size class, a field priority, a `group_id` and the nearest name hint. See [prioritising](prioritising.md) |
| `evaluate` | Reports how many of the hamlets and villages already in OSM we found (`evaluate.txt`) |
| `fieldtm` | Writes the Field-TM projects and a MapSwipe file. See [field pilot](field-pilot.md) |
| `clean` | Deletes the downloads and database rows, keeping only `out/ISO3/` |

### Clustering in tiles

Grouping a whole country in one go needs far too much memory (17 GB for
Nigeria). So `cluster` cuts the country into tiles about 55 km across (0.5°),
and groups each tile separately, 4 at a time (set by `MEV_WORKERS`).

The catch is that a village sitting on a tile edge would be cut in half.
To get around this, each tile also looks 200 m (2 × `eps_m`) past its own edge.
If a grid square ends up in two tiles, the groups it belongs to on each side
are joined into one.

The end result is exactly the same as grouping the whole country at once.
More on why in [decision 0005](decisions/0005-tiled-clustering.md).

## Clustering settings

Two buildings are in the same settlement if you can hop from one to the other
in steps of at most `eps_m`. A settlement needs at least `min_buildings`
buildings to count.

| Setting | Default | Why |
| ------- | ------- | --- |
| `min_confidence` | 0.65 | Google's lowest value, so we keep every building it predicted. A false detection costs one wasted visit, but a missed village never gets visited at all |
| `cell_deg` | ~28 m | Halves the number of rows to cluster. It's small compared to the 100 m gap, so it barely changes the result |
| `eps_m` | 100 m | Big enough to join the houses of one village, but rarely joins two villages together |
| `min_buildings` | 5 | Below this it's mostly single homesteads and false detections |

### Testing on Sierra Leone

Sierra Leone has 1.77 M buildings, and 9.4 k hamlets and villages already in
OSM. To test the settings, I checked how many of those OSM places we "found".
A hamlet counts as found if a candidate is within 250 m of it, and a village
within 500 m (the same distances `classify` uses).

| `eps_m` | `min_buildings` | Hamlets found | Villages found | Candidates | Not in OSM | Covering 2+ OSM places |
| ------: | --------------: | ------------: | -------------: | ---------: | ---------: | ---------------------: |
| 50 | 3 | 87% | 98% | 33.6 k | 18.4 k | 108 |
| 50 | 5 | 85% | 98% | 24.2 k | 12.0 k | 108 |
| 75 | 5 | 85% | 98% | 19.6 k | 9.6 k | 137 |
| **100** | **5** | **85%** | **98%** | **17.7 k** | **8.6 k** | **156** |
| 100 | 3 | 87% | 99% | 22.4 k | 12.5 k | 156 |
| 100 | 10 | 80% | 95% | 13.6 k | 5.5 k | 154 |
| 150 | 5 | 86% | 98% | 16.8 k | 8.2 k | 214 |

What I took from this:

- **`eps_m` barely changes how much we find.** Too small, and one village gets
  split into several candidates (so it's visited twice). Too big, and
  neighbouring villages get merged into one. At 100 m, fewer than 1% of
  candidates cover two known OSM places. We can't count merges of two
  _unmapped_ villages this way though.
- **`min_buildings` matters most.** Dropping it to 3 finds 2% more hamlets,
  but adds 4.7 k mostly tiny candidates. Raising it to 10 loses 5% of hamlets.
- **The ~28 m grid is fine.** An ~11 m grid finds exactly the same places with
  0.9% more candidates, but runs 4x slower.
- **13% of OSM hamlets have no buildings nearby.** Either the building
  footprints are missing (e.g. thatched roofs, or tree cover), or the OSM point
  is in the wrong place. Villages like this get no candidate at all, so the
  pilot should also survey a few areas with no candidates. Settlement rasters
  could help here (not built yet).
- **Finding OSM places only tells us so much.** The villages already in OSM
  aren't a random sample, and VIDA includes OSM buildings, so it's a bit of a
  self-fulfilling test. It doesn't tell us how many `missing` candidates are
  real villages. For that, check a random sample on imagery before the pilot,
  then use the field results.

> [!NOTE]
> A candidate is a place to go and look. It won't always be exactly one
> village. Towns come out as one big blob (all of Freetown is a single
> 474 k-building candidate), and houses along a road can join up neighbouring
> villages. Mappers should record every village they find within a candidate.

### Tuning a country

Start with the defaults. Look at `evaluate.txt` and some imagery before adding
any country overrides to `params.toml`. See [tuning](tuning.md) for the
trade-offs, and [running it](running.md#tuning-a-country) for the commands.

## Is it in OSM?

A candidate counts as "in OSM" if an OSM place is close enough to its outline.
How close depends on the type of place (`place_buffer_m`): 250 m for a hamlet,
500 m for a village, 1.5 km for a town.

If several places are close enough, one inside the outline wins, with the
biggest type first (e.g. a city wins over the hamlets inside it). If none are
inside, the closest wins, so a hamlet 100 m away beats a town 1 km away.

| `osm_status` | Meaning | In the field |
| ------------ | ------- | ------------ |
| `missing` | No OSM place nearby | Full survey |
| `in_osm_unnamed` | An OSM place, but with no name | Add the name |
| `in_osm_named` | Near a named OSM place | Check it (see below) |

`in_osm_named` only means there's a named place _nearby_. It might not be the
same village. These columns help spot the ones worth a closer look:

| Column | Look closer if |
| ------ | -------------- |
| `osm_distance_m` | Over 0: the place is outside the outline |
| `osm_shared` | Over 1: other candidates matched the same place (either they're parts of one village, or one has borrowed a neighbour's name) |
| `osm_nearby` | Over 1: there are several OSM places nearby, so it could be several villages |

In Sierra Leone, about 1 in 4 `in_osm_named` candidates get flagged like this.

Buildings already mapped in OSM don't count here. Only an OSM place (a point
or an area) does.

## Outputs (`out/ISO3/`)

Files are split by admin area, using the most detailed level available, up to
level 3 (`project_admin_level`). These areas become Field-TM tasks, and the
level above becomes Field-TM projects (`fieldtm/`). Where the open boundaries
are very coarse (e.g. Angola only has provinces), `split` cuts any area with
over 10,000 candidates into parts.

| File | Contents |
| ---- | -------- |
| `candidates.parquet` | All candidates (GeoParquet) |
| `candidates/{pcode}.geojson` | Candidate outlines for each admin area, highest priority first |
| `villages/{pcode}.geojson` | Priority 1–2 only: village-sized candidates that are missing or unnamed in OSM |
| `aoi/{pcode}.geojson` | The admin area outline, used as the Field-TM project area |
| `index.json` | For each area: project name, bbox, counts by status and priority, and file paths |
| `fieldtm/` | Field-TM projects (outline, tasks, villages), `projects.json` and `mapswipe.geojson` |
| `evaluate.txt` | How many OSM hamlets and villages we found, and candidate sizes |
| `priority.txt` | Counts by class and priority, compared with OSM villages and the official count |
| `hints.parquet` | The gazetteer places used for name hints |
| `sources.json` | Inputs, licences and attribution |

`out/` isn't committed to git. It's several GB for Africa, and every re-run
would add another copy to the history. Instead:

- The small files (`evaluate.txt`, `priority.txt`, `sources.json` and
  `params.json`) are copied into `stats/ISO3/` and committed. Alongside them is
  `units.csv`, which is `index.json` flattened to one row per admin area
  (just the counts, no bbox or file paths). That's under 40 KB per country,
  and a re-run shows up as a readable diff. Both `mev run` and
  `mev prioritise` update it.
- `scripts/summary.py` writes `stats/summary.csv`: towns and villages that are
  missing, unnamed or named in OSM, per country (`just summary` prints the
  totals).
- The full outputs are published as dated releases.

## Licences

Every input has to be openly licensed: CC0, PDDL, CC BY 4.0, CC BY-IGO or ODbL
(see `mev/licences.py`). Boundaries come from OCHA COD-AB, then geoBoundaries,
then OSM, and never GADM. `mev check ISO3` lists the licences for a country.
The outputs are ODbL. The reasoning is in
[decision 0003](decisions/0003-open-data-only.md).

## Not built yet

- Using settlement rasters (Google 2.5D Temporal, WSF 2019) to find
  settlements the building footprints miss.
- Pulling Field-TM submissions back in, to mark candidates as verified.
- A gazetteer of confirmed villages for health teams: names, the areas
  residents say they're in, the official P-codes, a point, and the health
  facility residents actually use. This would be ODbL, kept outside OSM. Only
  names and places go into OSM
  ([decision 0007](decisions/0007-what-goes-into-osm.md)).
