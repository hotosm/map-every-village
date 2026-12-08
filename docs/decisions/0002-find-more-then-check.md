# Find as many villages as we can, then verify

## Context and Problem Statement

AI building maps make mistakes. A strict filter gives a shorter list but
misses real villages. A loose filter finds more villages but adds places
that turn out to be nothing.

## Considered Options

- Strict: fewer, surer candidates
- Loose: more candidates, ranked so the likeliest come first

## Decision Outcome

Loose. Checking a false candidate costs a few minutes. A village that isn't
on the list never gets visited. So:

- We use the most complete building data: VIDA, which combines Google,
  Microsoft and OSM buildings. It keeps more of Google's less certain
  buildings than Overture does.
- We keep every Google prediction, and anything with 5 or more buildings.
- We keep every candidate, even those already named in OSM, and rank them
  ([prioritising](../prioritising.md)).

### Consequences

- Good, because few real villages are left off the list.
- Bad, because the list is long, and many candidates are homesteads or parts
  of a village. Ranking, imagery checks and the pilot decide what gets
  visited.
- Bad, because VIDA includes OSM buildings, so "we found 98% of OSM villages"
  flatters us. It doesn't say how many candidates are real
  ([how it works](../how-it-works.md#testing-on-sierra-leone)).
