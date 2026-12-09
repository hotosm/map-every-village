# Build our own settlement candidates

## Context and Problem Statement

There are already several datasets mapping settlements in Africa. We need a
list of places to visit that we can share openly, add to OSM after a field
visit, and compare with what OSM already has.

## Considered Options

| Option | Good | Bad |
| ------ | ---- | --- |
| GRID3 Settlement Extents | Settlement outlines made from building footprints, sorted into hamlets, small settlements and built-up areas | CC BY-SA 4.0. That's share-alike, so it can't go into ODbL outputs or OSM. The v3 layers cover 46 of our 54 countries (not NGA, ETH, COD or North Africa). No link to OSM |
| Meta High Resolution Settlement Layer | Population per ~30 m pixel, CC BY 4.0 | Pixels rather than separate settlements. Older imagery |
| DLR World Settlement Footprint 2019 | Built-up area per 10 m pixel, CC BY 4.0 | Pixels rather than separate settlements. Often misses small, scattered villages |
| Group VIDA buildings ourselves | ODbL, the same as OSM. We choose what to keep. Each candidate gets its OSM status, admin P-codes and nearby health facilities | We have to maintain the method. More candidates than GRID3, and some are parts of the same village |

## Decision Outcome

Group the VIDA buildings ourselves ([how it works](../how-it-works.md)). It's
the only option that gives us outlines we can share, compare with OSM, and
turn into Field-TM projects.

GRID3 is only used as overall counts per country, to sanity check our size
classes ([prioritising](../prioritising.md#size-thresholds-and-official-counts)).
At 50 or more buildings, we find a median of 1.18 times as many settlements
as GRID3. I considered adding a `present_in_grid3` field to each candidate,
but dropped it, as it would bring GRID3's share-alike licence into our
outputs ([decision 0003](0003-open-data-only.md)).

### Consequences

- Good, because the outputs stay open and OSM-compatible.
- Good, because candidates link to OSM, admin areas and health facilities.
- Bad, because agreeing with GRID3 doesn't prove a village exists, as both
  start from much the same building footprints. Only imagery checks and field
  work can tell us that.
- Neutral, because CIESIN/GRID3 could give us an OSM-compatible waiver. That
  would let us compare each candidate, and use their CC BY 4.0 Nigeria
  settlement names.
