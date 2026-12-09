# Map Every Village

Many villages in Africa are missing from OpenStreetMap (OSM), or are mapped
without a name. That makes them harder to reach for health campaigns,
disaster response and planning.

The aim is to get these villages named and on the map:

1. Group AI-detected buildings into **candidate settlements**.
2. Check each candidate against OSM: missing, unnamed, or already named.
3. Give local mappers a ranked list of places to visit, where they ask
   residents the village name (using [Field-TM](https://github.com/hotosm/field-tm)).

## Key questions

### What counts as a village?

We count **buildings**, not people. There's no population estimate.

- A **settlement** is 5 or more buildings, each within 100 m of the next.
- It's a **village** if it has at least 50 buildings. This is GRID3's cut-off,
  lowered for some countries (to 20–45) to match the villages already in OSM.
- Under that it's a **hamlet**, and 1,000+ buildings is a **town**.
- OSM places that no cluster matched keep the class from their OSM tag.

These are size classes for planning field work, not official definitions.
Only the residents can tell us if it's really a village, and what it's called.
More in [prioritising](docs/prioritising.md#size-classes-and-priority).

### What data is used?

All openly licensed:

- **Buildings:** VIDA's building footprints, which combine Google, Microsoft
  and OSM buildings detected from satellite imagery (ODbL).
- **Existing villages:** OSM places, from HOT's exports via
  [oex](https://github.com/osgeonepal/oex) (ODbL).
- **Admin boundaries:** OCHA COD-AB (CC BY-IGO), else geoBoundaries
  (CC BY 4.0).
- **Name hints:** GeoNames (CC BY 4.0). Used afterwards to cross-check
  names. Mappers don't see them, to avoid bias.

Outputs are ODbL. Code is GPL-3.0.

### How do you decide what needs checking?

1. **Cluster buildings.** Buildings within 100 m of each other are grouped
   into one settlement, with an outline (DBSCAN clustering in PostGIS).
2. **Compare with OSM.** If there's no OSM place close to the outline, it's
   `missing`. If there is one without a name, it's `unnamed`. OSM villages
   that no cluster matched are added too, so someone local can confirm them.
3. **Rank.** Village-sized settlements that are missing or unnamed go to the
   top of the list.
4. **Check.** Volunteers look at each one on imagery in MapSwipe, then local
   mappers visit and ask residents.

Everything before step 4 is a guess. Some candidates will turn out to be
farms, parts of a bigger village, or nothing at all. More in [how it works](docs/how-it-works.md).

## Progress

The pipeline runs for any African country except Angola (see
[next steps](#next-steps)), but the field workflow is being tested and refined
one country at a time. Sierra Leone is first.

| Country | Candidates | Field tested | Names in OSM |
| ------- | :--------: | :----------: | :----------: |
| Sierra Leone | ✅ | | |

Candidates for 54 countries are in [stats/summary.csv](stats/summary.csv).
Countries are added to the table as field work starts.

## Running it

You need Docker and [just](https://github.com/casey/just):

```bash
just setup          # build the image
just db-up          # start the database
just run SLE        # one or more ISO3 codes, results go in out/SLE/
```

## Next steps

Kept out until the field pilot shows they're needed
([details and evidence](docs/next-steps.md)):

- Bring Field-TM results back, and add confirmed names to OSM.
- A gazetteer of confirmed villages for health teams, kept outside OSM.
- Cross-check names against GeoNames and other gazetteers.
- Group candidates that are parts of one village.
- Angola, which has no openly licensed admin boundaries.
- Find villages the building footprints miss (rasters, satellite embeddings).

## Docs

- [How it works](docs/how-it-works.md): pipeline steps, settings and outputs.
- [Running it](docs/running.md): setup, batch runs and re-runs.
- [Tuning](docs/tuning.md): when to change the clustering settings.
- [Prioritising](docs/prioritising.md): size classes and which candidates to
  visit first.
- [Field pilot](docs/field-pilot.md): from candidate to named village.
- [Next steps](docs/next-steps.md): what's left out for now, and why.
- [Decisions](docs/decisions/): why things are built the way they are.
