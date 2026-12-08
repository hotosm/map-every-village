# Map Every Village

Many African villages aren't in OpenStreetMap (OSM), or are there without a
name. That makes them hard to reach for health campaigns, disaster response
and planning.

This project looks for groups of buildings in AI building maps, checks
whether OSM already has a village there, and makes a list of places to visit.
Local mappers then visit each place and ask residents its name, using
[Field-TM](https://github.com/hotosm/field-tm).

**Status:** there are candidates for all 54 African countries
([summary](stats/summary.csv)). The next step is a field pilot in Sierra Leone.
We don't yet know how many candidates are real, unmapped villages. The pilot
will tell us.

## Run it

```bash
just setup          # builds the image; needs only Docker and just
just db-up
just run SLE        # one or more ISO3 codes; results in out/SLE/
```

## Docs

- [How it works](docs/how-it-works.md): the pipeline, clustering defaults and
  outputs.
- [Running it](docs/running.md): setup, batch runs and reruns.
- [Tuning](docs/tuning.md): when to change clustering settings and what we tested.
- [Prioritising](docs/prioritising.md): size classes, field priority, and how
  our counts compare with official village counts.
- [Field pilot](docs/field-pilot.md): the method from candidate to named
  village, and the steps to run it.
- [Decisions](docs/decisions/): why the method and code are the way they are.

## Data

All inputs are openly licensed:

- Buildings: VIDA Google-Microsoft-OSM Open Buildings (ODbL)
- OSM: HOT's exports via [oex](https://github.com/osgeonepal/oex) (ODbL)
- Boundaries: OCHA COD-AB (CC BY-IGO), else geoBoundaries (CC BY 4.0), else OSM (ODbL)
- Name hints: GeoNames (CC BY 4.0)

Outputs are ODbL. Code is GPL-3.0.
