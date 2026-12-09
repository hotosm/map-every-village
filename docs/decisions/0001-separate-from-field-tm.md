# Keep the pipeline separate from Field-TM

## Context and Problem Statement

Finding villages means grouping hundreds of millions of buildings across
Africa, which takes hours. Field-TM is a web app for planning field work. It
works on one area at a time, and has a limit on how many features a project
can have.

## Considered Options

- Build village detection into Field-TM
- A separate pipeline that produces files Field-TM can load

## Decision Outcome

A separate pipeline (this repo). It publishes the village candidates as open
data, and Field-TM loads them like any other set of features to map.

### Consequences

- Good, because Field-TM doesn't need any new code to use the candidates.
- Good, because other people can use the candidates too, e.g. on HDX,
  MapRoulette or the Tasking Manager.
- Bad, because the two projects need to agree on file formats. `index.json`
  and `fieldtm/projects.json` are that agreement.
