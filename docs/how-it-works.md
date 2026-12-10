# How it works

In short: we take building outlines that AI has traced from satellite
images, group buildings that sit close together into possible settlements,
check whether each one is already on OpenStreetMap (OSM), and make a ranked
list of places for local mappers to visit. It runs one country at a time.

## The idea

1. **Start from buildings.** We use [VIDA's](https://source.coop/vida/google-microsoft-osm-open-buildings)
   building footprints: Google, Microsoft and OSM buildings combined. Most
   were detected by AI, so a few are wrong, and some houses are missed
   (thatch roofs, houses under trees).
2. **Group them into settlements.** Buildings within 100 m of each other
   form one group. A group needs at least 5 buildings. We call each group a
   **candidate**: a place that is probably a settlement, but nobody has
   checked yet.
3. **Check OSM.** For each candidate, is there a village, hamlet or town
   point on OSM close by? If not, it's **missing**. If there is one with no
   name, it's **unnamed**. Otherwise it's **named**.
4. **Add the OSM villages we didn't find.** Some OSM villages have no
   buildings near them in the footprint data. They're added as candidates
   too, so someone local can confirm them.
5. **Rank them.** Missing or unnamed village-sized candidates come first
   ([prioritising](prioritising.md)).
6. **Make field projects.** The top of the list goes to Field-TM, the app
   mappers use to visit each place and ask residents its name
   ([field pilot](field-pilot.md)).

Every candidate is a guess until someone checks it. Some will be farms, part
of a bigger village, or nothing at all.

## Words used here

| Word | Meaning |
| ---- | ------- |
| Candidate | A group of buildings, or an OSM village, that might be a settlement we need to visit |
| OSM place | A point on OSM tagged as a town, village or hamlet, usually with a name |
| Admin area | An official area such as a region, district or chiefdom. Level 1 is the biggest below the country |
| P-code | The official code for an admin area, from the UN (OCHA). Health and aid teams use them to join data |
| ISO3 | Three-letter country code, e.g. `SLE` for Sierra Leone |
| Field-TM | HOT's app for organising field mapping. Each project is split into tasks (areas) |
| MapSwipe | An app where volunteers look at satellite images and answer simple questions |

## The steps

Each step is a command (`just mev <step> SLE`). `just run SLE` runs them all.

```text
building footprints ──► count ──► group ──► check OSM ──► export ──► rank ──► Field-TM
(VIDA)              (buildings) (cluster)  (classify)             (prioritise) (fieldtm)
                                               ▲
OSM places ────────────────────────────────────┤
admin areas ───────────────────────────────────┘
```

| Step | What it does |
| ---- | ------------ |
| `boundaries` | Downloads admin areas (levels 0–4) from OCHA COD-AB, or geoBoundaries if there's none. Drops any level that covers less than 95% of the country |
| `osm` | Downloads OSM places and health facilities, from HOT's exports ([oex](https://github.com/osgeonepal/oex)) |
| `buildings` | Counts buildings in a grid of ~28 m squares. Only reads each building's box, not its shape, so it's quick |
| `cluster` | Groups nearby squares into candidates, each with an outline |
| `classify` | Finds each candidate's admin areas (the nearest one within ~2 km if it's just outside), whether it's in OSM, and the 3 nearest health facilities. Adds OSM places no group matched |
| `export` | Saves the candidates and admin areas to `out/ISO3/`. The steps after this only need these files, not the database |
| `evaluate` | Counts how many OSM hamlets and villages the groups found, as a sanity check (`evaluate.txt`) |
| `prioritise` | Gives each candidate a size and priority ([prioritising](prioritising.md)) |
| `fieldtm` | Makes Field-TM projects and a MapSwipe file ([field pilot](field-pilot.md)) |
| `clean` | Deletes downloads and database tables, keeping only `out/ISO3/` |

The heavy steps use a PostGIS database, and DuckDB to read the footprints.

### Clustering in tiles

Grouping a whole country at once needs too much memory (17 GB for Nigeria).
So `cluster` cuts the country into tiles about 55 km across, and works on 4
at a time (`MEV_WORKERS`).

Each tile looks 200 m past its edge, so a village on the edge isn't cut in
half. Groups that share a grid square are then joined. The result is the
same as doing the whole country in one go
([decision 0005](decisions/0005-tiled-clustering.md)).

## Clustering settings

Two buildings are in the same candidate if you can get from one to the other
in hops of at most `eps_m`, each hop landing on a building. A candidate needs
at least `min_buildings`. This grouping method is called DBSCAN.

| Setting | Default | Why |
| ------- | ------- | --- |
| `min_confidence` | 0.65 | The lowest AI confidence Google publishes, so we keep every building. A wrong building costs one visit, a missed village is never visited |
| `cell_deg` | ~28 m | Size of the grid squares. Halves the work, and is small next to the 100 m gap |
| `eps_m` | 100 m | Joins the houses of a village, but rarely joins two villages |
| `min_buildings` | 5 | Below this it's mostly single homesteads and false detections |

### Testing on Sierra Leone

To pick the settings, we checked how many of the hamlets and villages already
on OSM each setting finds. Sierra Leone has 1.77 M buildings and 9.4 k OSM
hamlets and villages. A hamlet counts as found if a candidate is within
250 m, a village within 500 m.

| `eps_m` | `min_buildings` | Hamlets found | Villages found | Candidates | Not in OSM | Covering 2+ OSM places |
| ------: | --------------: | ------------: | -------------: | ---------: | ---------: | ---------------------: |
| 50 | 3 | 87% | 98% | 33.6 k | 18.4 k | 108 |
| 50 | 5 | 85% | 98% | 24.2 k | 12.0 k | 108 |
| 75 | 5 | 85% | 98% | 19.6 k | 9.6 k | 137 |
| **100** | **5** | **85%** | **98%** | **17.7 k** | **8.6 k** | **156** |
| 100 | 3 | 87% | 99% | 22.4 k | 12.5 k | 156 |
| 100 | 10 | 80% | 95% | 13.6 k | 5.5 k | 154 |
| 150 | 5 | 86% | 98% | 16.8 k | 8.2 k | 214 |

- **The gap (`eps_m`) makes little difference.** Too small splits a village
  into several candidates, too big joins neighbours. At 100 m, under 1% of
  candidates cover two OSM places.
- **The minimum size (`min_buildings`) matters most.** 3 finds 2% more
  hamlets but adds 4.7 k tiny candidates. 10 misses 5% more hamlets.
- **The ~28 m grid is fine.** An ~11 m grid finds the same places with 0.9%
  more candidates, but is 4x slower.
- **16% of OSM hamlets have no group nearby.** They have too few buildings,
  their footprints are missing, or the OSM point is wrong. They're added as
  [OSM-only candidates](#osm-only-candidates). A village with no footprints
  and no OSM point can't be found this way.
- **Finding OSM places isn't proof.** Villages already on OSM aren't a random
  sample, and VIDA includes OSM buildings. It doesn't tell us how many
  missing candidates are real. Only imagery checks and field visits can.

> [!NOTE]
> A candidate is a place to look, not always one village. A town comes out
> as one big group (all of Freetown is one candidate of 474 k buildings), and
> houses along a road can join two villages. Mappers should record every
> village they find in a candidate.

### Changing the settings

Keep the defaults unless imagery or field checks show a problem. Small
candidates already go to the bottom of the list. Raising `eps_m` or
`min_buildings` can hide real villages, so check `evaluate.txt` and a sample
on imagery first ([commands](running.md#tuning-a-country),
[other countries](next-steps.md#per-country-clustering-settings)).

## Is it in OSM?

A candidate is in OSM if an OSM place is close enough to its outline:
250 m for a hamlet, 500 m for a village, 1.5 km for a town (`place_buffer_m`).
If several are close enough, one inside the outline wins, biggest first (a
city over its hamlets). Otherwise the closest wins.

| `osm_status` | Meaning | In the field |
| ------------ | ------- | ------------ |
| `missing` | No OSM place nearby | Full survey |
| `in_osm_unnamed` | OSM place with no name | Add the name |
| `in_osm_named` | A named OSM place nearby | Check it |

Only OSM places count. A candidate whose buildings are on OSM, but with no
place point nearby, is still `missing`.

"Named" only means a named place is _nearby_. It might be a different
village. These columns show which ones to look at again (about 1 in 4 in
Sierra Leone):

| Column | Look again if |
| ------ | ------------- |
| `osm_distance_m` | Over 0: the place is outside the outline |
| `osm_shared` | Over 1: other candidates matched the same place |
| `osm_nearby` | Over 1: several OSM places nearby, maybe several villages |

### OSM-only candidates

OSM towns, villages and hamlets that no group of buildings matched are added
as candidates, with `origin = osm` (the rest have `origin = buildings`).
Someone put them on the map, so they're probably real, and unnamed ones still
need a name. The outline is a circle around the OSM point, as wide as its
matching distance above. That's the area to search. They take their size
from the OSM tag, and `evaluate` leaves them out. More in
[decision 0009](decisions/0009-add-unmatched-osm-places.md).

## Outputs (`out/ISO3/`)

| File | Contents |
| ---- | -------- |
| `candidates.parquet` | Every candidate: point, outline, OSM status, P-codes, nearest health facilities, size and priority |
| `units.parquet` | The admin areas that become Field-TM tasks: the most detailed level up to 3 (`project_admin_level`). Each project is one area from the level above |
| `fieldtm/` | Field-TM projects (priority 1–2 only), `projects.json` and `mapswipe.geojson` |
| `evaluate.txt` | OSM hamlets and villages found, and candidate sizes |
| `priority.txt` | Counts by size and priority |
| `units.csv` | Counts per admin area |
| `sources.json` | Data used, with licences and attribution |

Candidates more than ~2 km outside every admin area have no P-code, so
they're in no Field-TM task. `fieldtm` logs how many.

`out/` is several GB for Africa, so it isn't in git. Instead:

- The small files (`evaluate.txt`, `priority.txt`, `units.csv`,
  `sources.json`) and `params.json` go in `stats/ISO3/`. They're under
  40 KB per country, so re-runs show up as readable diffs.
- `scripts/summary.py` writes `stats/summary.csv` (`just summary` prints the
  totals).
- Full outputs are published as dated releases.

## Licences

Every input must be CC0, PDDL, CC BY 4.0, CC BY-IGO or ODbL
(`mev/licences.py`). Never GADM. `mev check ISO3` lists a country's licences.
See [decision 0003](decisions/0003-open-data-only.md).

## Not built yet

See [next steps](next-steps.md).
