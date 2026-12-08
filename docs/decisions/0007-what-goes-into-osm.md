# What goes into OpenStreetMap

## Context and Problem Statement

Field results are only useful to most people once they're in OSM. OSM has
rules for organised editing, and not everything we collect has an OSM tag.

## Decision Outcome

Proposed:

- Only the place (`place=hamlet` or `village`), its names (`name`,
  `alt_name`, `name:<language>`) and `source=survey` go into OSM.
- Local validators upload them, with a MapRoulette challenge or JOSM.
- The work is announced first, following the OSM organised editing
  guidelines.
- Admin areas and nearest health facility stay in HOT's own dataset.

For the pilot, this is done by hand. What's slow decides what we build.

### Consequences

- Good, because OSM gets survey data checked by local mappers.
- Bad, because it's manual until we build tools for it.
