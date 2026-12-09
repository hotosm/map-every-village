# Build our own settlement candidates

## Context and Problem Statement

Several datasets already map settlements in Africa. We need a list of places
to visit that we can share openly, put into OSM after a field visit, and check
against what OSM already has.

## Considered Options

| Option | Good | Bad |
| ------ | ---- | --- |
| GRID3 Settlement Extents | Settlement outlines from building footprints, sorted into hamlets, small settlements and built-up areas | CC BY-SA 4.0: share-alike, so can't go into ODbL outputs or OSM. The v3 layers cover 46 of our 54 countries (not NGA, ETH, COD or North Africa). No link to OSM |
| Meta High Resolution Settlement Layer | Population per ~30 m pixel, CC BY 4.0 | Pixels, not separate settlements. Older imagery |
| DLR World Settlement Footprint 2019 | Built-up area per 10 m pixel, CC BY 4.0 | Pixels, not separate settlements. Small, scattered villages are often missing |
| Group VIDA buildings ourselves | ODbL like OSM. We choose what to keep. Each candidate gets OSM status, admin P-codes and nearby health facilities | We maintain the method. More candidates than GRID3, some of them parts of one village |

## Decision Outcome

Group VIDA buildings ourselves ([how it works](../how-it-works.md)). Only this
option gives outlines we can share, compare with OSM, and turn into Field-TM
projects.

GRID3 is used only as aggregate counts per country, to sanity-check our size
classes ([prioritising](../prioritising.md#size-thresholds-and-official-counts)).
At 50 or more buildings, we find a median 1.18 times GRID3's count. A
`present_in_grid3` field per candidate was considered and dropped: it would
carry GRID3's share-alike licence into our outputs
([decision 0003](0003-open-data-only.md)).

### Consequences

- Good, because outputs stay open and OSM-compatible.
- Good, because candidates link to OSM, admin units and health facilities.
- Bad, because agreement with GRID3 isn't evidence a village exists. Both start
  from much the same building footprints. Only imagery checks and fieldwork
  measure that.
- Neutral, because CIESIN/GRID3 could grant an OSM-compatible waiver. That
  would allow per-candidate comparison and their CC BY 4.0 Nigeria settlement
  names.
