# Names come from residents

## Context and Problem Statement

Lists like GeoNames already have names for many villages. Showing them to
mappers would make the survey faster. But most are CC BY licensed, which
can't be copied into OSM without permission.

## Considered Options

- Show the known name and ask mappers to confirm it
- Ask residents, without showing any name

## Decision Outcome

Mappers ask residents what the village is called. They never see a name
from another list. Those names are used only afterwards, to cross-check.

### Consequences

- Good, because the names can go straight into OSM.
- Good, because made-up answers are easier to spot: they won't match the
  lists.
- Bad, because each visit takes a little longer.
