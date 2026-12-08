# Keep the pipeline separate from Field-TM

## Context and Problem Statement

Finding villages means grouping hundreds of millions of buildings across
Africa. That takes hours. Field-TM is a web app that plans field work: it
works on one area at a time and limits how many features a project can have.

## Considered Options

- Build village detection into Field-TM
- A separate pipeline whose output Field-TM can load

## Decision Outcome

A separate pipeline (this repo). It publishes village candidates as open
data, and Field-TM loads them like any other set of features to map.

### Consequences

- Good, because Field-TM needs no new code to use the candidates.
- Good, because others can use the candidates too, on HDX, MapRoulette or
  the Tasking Manager.
- Bad, because two projects must agree on file formats. `index.json` and
  `fieldtm/projects.json` are that agreement.
