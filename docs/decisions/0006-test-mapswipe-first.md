# Use MapSwipe to verify if a settlement exists

## Context and Problem Statement

MapSwipe volunteers can look at each candidate on satellite imagery and say
whether there's a settlement. Skipping the ones they reject would save field
visits. But if nobody visits the rejects, we never learn how many of them
were real villages.

## Considered Options

- Drop candidates that MapSwipe rejects
- Visit every candidate in the pilot, then compare with MapSwipe

## Decision Outcome

In the pilot, field teams visit every candidate without seeing MapSwipe's
answers. Afterwards we compare the two, and decide which candidates
MapSwipe can safely filter in later rounds.

### Consequences

- Good, because we learn how often imagery is wrong, and on which kinds of
  candidates.
- Bad, because the pilot spends time visiting false candidates.
