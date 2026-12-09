# Map Every Village

A lot of villages in Africa are missing from OpenStreetMap (OSM), or are
mapped without a name. If a village isn't on the map, it's much harder to
reach it with a vaccination campaign, send help after a flood, or plan a
new clinic.

This project is my attempt to find those villages, using open data.

In short:

1. Take the AI-detected building footprints that already cover the continent.
2. Group buildings that sit close together into **candidate settlements**.
3. Check each candidate against OSM: is it missing, mapped without a name,
   or already named?
4. Produce a ranked list of places for local mappers to visit, where they ask
   residents what their village is called (using
   [Field-TM](https://github.com/hotosm/field-tm)).

**Where it's at:** there are candidates for all 54 African countries
([summary](stats/summary.csv)). Next up is a field pilot in Sierra Leone.
Right now I don't know how many candidates are real, unmapped villages.
That's what the pilot is for.

## Running it

You only need Docker and [just](https://github.com/casey/just):

```bash
just setup          # build the image
just db-up          # start the database
just run SLE        # one or more ISO3 country codes, results go in out/SLE/
```

## Docs

- [How it works](docs/how-it-works.md): the pipeline step by step, the
  clustering settings, and what ends up in the output files.
- [Running it](docs/running.md): setup, running all of Africa, and re-runs.
- [Tuning](docs/tuning.md): when it's worth changing the clustering settings,
  and what I tested.
- [Prioritising](docs/prioritising.md): size classes, which candidates to
  visit first, and how our counts compare with official village counts.
- [Field pilot](docs/field-pilot.md): how a candidate becomes a named village,
  and the steps to run the pilot.
- [Decisions](docs/decisions/): why things were built the way they were.

## Data

Every input is openly licensed:

- **Buildings:** VIDA's combined Google, Microsoft and OSM buildings (ODbL).
- **OSM:** HOT's country exports via [oex](https://github.com/osgeonepal/oex)
  (ODbL).
- **Admin boundaries:** OCHA COD-AB (CC BY-IGO) where available, then
  geoBoundaries (CC BY 4.0), then OSM (ODbL).
- **Name hints:** GeoNames (CC BY 4.0).

The outputs are ODbL, and the code is GPL-3.0.
