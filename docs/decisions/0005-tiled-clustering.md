# Cluster buildings in tiles, in PostGIS

## Context and Problem Statement

We turn building points into villages with one rule: two buildings are in the
same village if they're within 100 m of each other. Chains count too, so if A
is near B, and B is near C, then A, B and C are all one village.

Doing that for a whole country at once means holding every building in memory
at the same time. For Nigeria that took 17 GB, which is more than a normal
laptop has. I want this to run on an ordinary 16 GB laptop.

## Considered Options

- Group each country in one go
- Cut the country into squares (tiles), group each one, then join them up

## Decision Outcome

Tiles, about 55 km across (half a degree):

1. Group the buildings in each tile on their own, with four tiles running at
   once.
2. A village on the line between two tiles would be cut in half. So each tile
   also looks 200 m past its edge, meaning neighbouring tiles overlap a little.
3. If the same building turns up in both tiles, its two groups must be the
   same village, so they're joined.

The result is exactly the same as doing it all in one go, but it only needs
memory for one tile at a time.

Two other details:

- Before grouping, buildings are snapped to a 28 m grid, and buildings in the
  same grid square count as one point. That roughly halves the work, and
  doesn't change the result much, because 28 m is small compared to the 100 m
  rule.
- DuckDB is great at reading the big building files quickly, but can't do the
  grouping, so that part runs in a second database, PostGIS.

### Consequences

- Good, because all of Africa runs in about 15 hours on a laptop.
- Good, because each country is deleted from the database once it's done, so
  disk use stays small.
- Bad, because there are two databases to run (though both are in Docker).
- Bad, because joining the tiles back up is extra code to get right. A test
  checks that a village crossing a tile edge comes out as one.

The settings, and how they were tested, are in
[how it works](../how-it-works.md#clustering-settings).
