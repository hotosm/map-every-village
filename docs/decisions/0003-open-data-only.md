# Use only open data

## Context and Problem Statement

Everything we produce is shared: on HDX, in OSM and in Field-TM projects,
which anyone can host, including companies. Every input has to allow that.

## Considered Options

- Use the best data for each job, whatever its licence
- Use only openly licensed data

## Decision Outcome

Only open data. An input must be CC0, PDDL, CC BY 4.0, CC BY-IGO or ODbL.
The pipeline checks boundary licences each time it runs and refuses anything
else (`mev check` lists them). Our outputs are ODbL, like OSM.

For admin boundaries, that rules out GADM, which forbids sharing. We use:

1. OCHA's COD-AB: agreed with governments, with the place codes (P-codes)
   that partners already use. We skip any COD-AB copied from GADM
   (Djibouti).
2. Else geoBoundaries, when its licence is open.
3. Else OSM's own boundaries (Angola). These are often only provinces.

### Consequences

- Good, because anyone can reuse what we make, including in OSM.
- Bad, because some useful data is left out, such as Uganda's village list
  on HDX (unclear licence) and GRID3's settlement outlines (share-alike).
- Bad, because boundary quality varies by country. Each country's
  `sources.json` says which source was used.
