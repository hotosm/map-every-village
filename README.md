# Map Every Village

Many villages in Africa are missing from OpenStreetMap (OSM), or are mapped
without a name. That makes them harder to reach for health campaigns,
disaster response and planning.

The aim is to get these villages named and on the map:

1. Group AI-detected buildings into **candidate settlements**.
2. Check each candidate against OSM: missing, unnamed, or already named.
3. Give local mappers a ranked list of places to visit, where they ask
   residents the village name (using [Field-TM](https://github.com/hotosm/field-tm)).

## Progress

The pipeline runs for any African country, but the field workflow is being
tested and refined one country at a time. Sierra Leone is first.

| Country | Candidates | Field tested | Names in OSM |
| ------- | :--------: | :----------: | :----------: |
| Sierra Leone | ✅ | | |

Candidates for all 54 countries are in [stats/summary.csv](stats/summary.csv).
Countries are added to the table as field work starts.

## Running it

You need Docker and [just](https://github.com/casey/just):

```bash
just setup          # build the image
just db-up          # start the database
just run SLE        # one or more ISO3 codes, results go in out/SLE/
```

## Docs

- [How it works](docs/how-it-works.md): pipeline steps, settings and outputs.
- [Running it](docs/running.md): setup, batch runs and re-runs.
- [Tuning](docs/tuning.md): when to change the clustering settings.
- [Prioritising](docs/prioritising.md): size classes and which candidates to
  visit first.
- [Field pilot](docs/field-pilot.md): from candidate to named village.
- [Decisions](docs/decisions/): why things are built the way they are.

## Data

All inputs are openly licensed:

- **Buildings:** VIDA's combined Google, Microsoft and OSM buildings (ODbL).
- **OSM:** HOT's country exports via [oex](https://github.com/osgeonepal/oex) (ODbL).
- **Admin boundaries:** OCHA COD-AB (CC BY-IGO), then geoBoundaries
  (CC BY 4.0), then OSM (ODbL).
- **Name hints:** GeoNames (CC BY 4.0).

Outputs are ODbL. Code is GPL-3.0.
