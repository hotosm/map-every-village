# What goes into OpenStreetMap

## Context and Problem Statement

For most people, field results are only useful once they're in OSM. But OSM
has rules for organised editing, and not everything we collect has an OSM tag.

## Decision Outcome

Proposed:

- Only the place (`place=hamlet` or `village`), its names (`name`,
  `alt_name`, `name:<language>`) and `source=survey` go into OSM.
- Local validators upload them, using a MapRoulette challenge or JOSM.
- The work is announced first, following the OSM organised editing
  guidelines.
- Admin areas and the nearest health facility stay in HOT's own dataset.

For the pilot this is all done by hand. Whatever turns out to be slow is what
we build tools for.

### Consequences

- Good, because OSM gets survey data that local mappers have checked.
- Bad, because it's manual until we build tools for it.
