# Find as many villages as we can, then check them

## Context and Problem Statement

AI building maps make mistakes. A strict filter gives a shorter list, but
misses real villages. A loose filter finds more villages, but also adds
places that turn out to be nothing.

## Considered Options

- Strict: fewer candidates, but more of them are real
- Loose: more candidates, ranked so the most likely ones come first

## Decision Outcome

Loose. Checking a false candidate costs a few minutes, but a village that
never makes the list never gets visited. So:

- We use the most complete building data available: VIDA, which combines
  Google, Microsoft and OSM buildings. It keeps more of Google's less certain
  buildings than Overture does.
- We keep every building Google predicted, and every group of 5 or more
  buildings.
- We keep every candidate, even the ones already named in OSM, and rank them
  ([prioritising](../prioritising.md)).

### Consequences

- Good, because very few real villages get left off the list.
- Bad, because the list is long, and plenty of candidates are single
  homesteads or parts of a village. Ranking, imagery checks and the pilot
  decide what actually gets visited.
- Bad, because VIDA includes OSM buildings, so "we found 98% of OSM villages"
  makes us look better than we are. It doesn't say how many candidates are
  real ([how it works](../how-it-works.md#testing-on-sierra-leone)).
