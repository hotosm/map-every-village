# Use MapSwipe to check if a settlement exists

## Context and Problem Statement

MapSwipe volunteers can look at each candidate on satellite imagery, and say
whether there's a settlement there. Skipping the ones they reject would save
field visits. But if nobody visits the rejects, we'll never know how many of
them were actually real villages.

## Considered Options

- Drop the candidates MapSwipe rejects
- Visit every candidate in the pilot, then compare with MapSwipe

## Decision Outcome

In the pilot, field teams visit every candidate, without seeing MapSwipe's
answers. Afterwards we compare the two, and decide which candidates MapSwipe
can safely filter out in later rounds.

### Consequences

- Good, because we learn how often the imagery check is wrong, and for which
  kinds of candidates.
- Bad, because the pilot spends time visiting false candidates.
