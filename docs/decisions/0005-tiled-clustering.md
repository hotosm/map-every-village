# Cluster buildings in tiles, in PostGIS

## Context and Problem Statement

We turn building dots into villages with one rule: two buildings are in the
same village if they're within 100 m of each other. Chains count too. If A is
near B and B is near C, then A, B and C are one village.

Doing that for a whole country at once means holding every building in memory
together. For Nigeria that took 17 GB, more than a normal laptop has. We want
this to run on an ordinary laptop (16 GB).

## Considered Options

- Group each country in one go
- Cut the country into squares (tiles), group each one, then join them up

## Decision Outcome

Tiles, about 55 km across (half a degree):

1. Group the buildings in each tile on its own. Four tiles run at once.
2. A village on the line between two tiles would be cut in half. So each tile
   also looks 200 m past its edge, and neighbouring tiles overlap slightly.
3. If the same building turns up in both tiles, its two groups are the same
   village, and they're joined.

The result is exactly what we'd get in one go, but it only needs memory for
one tile at a time. It's like counting crowds in a big aerial photo by cutting
it into overlapping pieces, then joining any group that crosses a seam.

Two details:

- Before grouping, buildings are snapped to a 28 m grid, and buildings in the
  same square count as one dot. That roughly halves the work. It doesn't
  change the result, because 28 m is small next to the 100 m rule.
- DuckDB reads the large building files quickly but can't do the grouping, so
  the grouping runs in a second database, PostGIS.

### Consequences

- Good, because all of Africa runs in about 15 hours on a laptop.
- Good, because each country is deleted from the database when it's done,
  so disk use stays small.
- Bad, because there are two databases to run. Both are in Docker.
- Bad, because the joining step is extra code to get right. A test checks
  that a village crossing a tile edge comes out as one.

The settings and how we tested them are in
[how it works](../how-it-works.md#clustering-defaults).
