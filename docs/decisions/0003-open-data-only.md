# Use only open data

## Context and Problem Statement

Everything we produce gets shared: on HDX, in OSM, and in Field-TM projects,
which anyone can host (including companies). So every input has to allow
that.

## Considered Options

- Use the best data for each job, whatever its licence
- Use only openly licensed data

## Decision Outcome

Only open data. An input has to be CC0, PDDL, CC BY 4.0, CC BY-IGO or ODbL.
The pipeline checks the boundary licences every time it runs, and refuses
anything else (`mev check` lists them). Our outputs are ODbL, the same as OSM.

For admin boundaries, that rules out GADM, which doesn't allow sharing. We use:

1. OCHA's COD-AB. These are agreed with governments, and have the place codes
   (P-codes) that partners already use. We skip any COD-AB that was copied
   from GADM (e.g. Djibouti).
2. Otherwise geoBoundaries, if its licence is open.
3. Otherwise OSM's own boundaries (e.g. Angola). These often only go down to
   provinces.

### Consequences

- Good, because anyone can reuse what we make, including in OSM.
- Bad, because some useful data gets left out, like Uganda's village list on
  HDX (unclear licence) and GRID3's settlement outlines (share-alike).
- Bad, because the quality of boundaries varies by country. Each country's
  `sources.json` says which source was used.
