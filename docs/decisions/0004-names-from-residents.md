# Names come from residents

## Context and Problem Statement

Lists like GeoNames already have names for a lot of villages. Showing these
to mappers would make the survey faster. But most of them are CC BY
licensed, and can't be copied into OSM without permission.

## Considered Options

- Show mappers the known name, and ask them to confirm it
- Ask residents, without showing any name

## Decision Outcome

Mappers ask residents what the village is called, and never see a name from
another list. Those other names are only used afterwards, as a cross-check.

### Consequences

- Good, because the names can go straight into OSM.
- Good, because made-up answers are easier to spot, as they won't match the
  other lists.
- Bad, because each visit takes a little longer.
