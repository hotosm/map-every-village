# Prioritising candidates

`prioritise` ranks the candidates, so field teams know where to go first.
It doesn't throw any away. A small candidate might be a single homestead, or
might be part of a bigger village. Official village counts also often
describe areas of land rather than separate groups of houses, so it's hard to
say for sure what's "too small".

It only reads `out/ISO3/`, so it still works after the database has been
cleaned up:

```bash
just mev prioritise @countries/africa.txt
```

## Size classes and priority

Each candidate gets a `size_class` based on how many buildings it has:

- `town`: 1,000 buildings or more (`town_buildings`).
- `village`: at least the country's `village_buildings` threshold.
- `hamlet`: anything smaller.

These are rough working classes for planning a survey, not official
definitions.

| Priority | Candidates |
| -------: | ---------- |
| 1 | Village or town, missing from OSM |
| 2 | Village or town, in OSM but unnamed |
| 3 | Hamlet, missing or unnamed in OSM |
| 4 | Any size, already named in OSM (worth checking in the field) |

- `candidates/{pcode}.geojson` is sorted by priority, then biggest first.
- `villages/{pcode}.geojson` only has priorities 1–2, for a first Field-TM
  campaign. `index.json` gives the file path and the counts per priority for
  each admin area.
- `priority.txt` has counts by class, priority and group, plus comparisons
  with OSM villages and official counts.

## Choosing the village threshold

The default is 50 buildings. That's where
[GRID3](https://grid3.org/news/grid3-updates-settlement-extents-for-all-of-sub-saharan-africa)
draws the line between hamlets and small settlements. But building patterns
differ a lot from place to place, so I check it against the villages already
in OSM (`place=village`), using the biggest candidate matched to each one.

`scripts/calibrate.py` suggests a threshold for each country:

1. Keep 50 if there are fewer than 100 OSM villages to compare against, or if
   at least 80% of them have 50 or more buildings.
2. Otherwise, take the size that 80% of OSM villages are bigger than (the
   20th percentile), rounded down to a multiple of 5, and no lower than 20.

Run `just calibrate`, look over the suggestions, then set `village_buildings`
in `params.toml` and re-run `prioritise`.

The floor of 20 stops too many small homesteads counting as villages, but it
also means some countries can't hit the 80% target. Keep in mind that OSM
imports and patchy mapping affect this check too.

## Grouping candidates (`group_id`)

A village might have a main cluster of houses, plus a few smaller clusters
around the edges. These can share a `group_id`, which helps when planning
visits and joining field results back together later. Each one still keeps
its own outline and priority, and it's up to the field visit to confirm
whether they really are one village.

How it works:

- Each candidate links to its biggest larger neighbour within `group_m`.
- Follow those links upwards and you end at the biggest candidate in the
  area. Its ID becomes the `group_id`.
- Distances are estimated from each candidate's centre point and area, with
  the radius capped at 500 m.
- A candidate matched to an OSM place can only link to another one matched
  to the same place.

This stops every candidate on a hillside being chained together into one
giant group, though it can still group separate villages by mistake.

To pick `group_m` for each country, calibration hides the OSM matches, runs
the grouping, and checks how often named OSM villages and hamlets end up in
the same group. It picks the biggest of 200, 150 or 100 m where at most 10%
end up grouped with another named place. If none of them manage that,
grouping is turned off (`group_m = 0`).

The headline counts are still per candidate. If you add up a group's
buildings, several hamlets can add up to a village-sized group, which pushes
the village count up. `priority.txt` shows both.

## Name hints

`mev hints` downloads populated places from GeoNames. `prioritise` then adds
the closest name within roughly 500 m of each candidate's outline:
`hint_name`, `hint_source` and `hint_distance_m` (0 means it's inside). The
distance is an estimate based on the candidate's centre point and area, not
its actual outline.

Use the hint to ask about the name in the field, but always record the name
residents actually confirm. GeoNames is CC BY 4.0, so it can't be copied into
OSM without a waiver.

`priority.txt` reports how often the hint matches a nearby OSM name. Two names
count as matching if their Jaro-Winkler similarity (a measure of how alike two
spellings are) is 0.9 or more. This can look better than it really is if both
came from the same source data, or worse because of spelling differences.

## Evidence and experiments (October 2026)

### Size thresholds and official counts

Counting only candidates with 50 or more buildings, we find a median of 1.18
times as many settlements as GRID3. Across all sizes it's 1.41 times
([comparison data](../reference/grid3_settlement_extents.csv)).

Calibrating per country helps. Uganda's threshold drops to 20, which keeps
78% of OSM villages in the village class instead of 59%. Sierra Leone goes
from 52% to 84%.

[Official counts](../reference/official_settlements.csv) are another check,
but they don't always count the same thing:

- Where the official list counts physical settlements, our village-sized
  counts range from 0.67 times the official count in Gambia, to 1.58 times in
  Niger.
- Some lists count administrative villages or chiefdoms, which can contain
  several settlements each. That gives much higher ratios (Burkina Faso 3.61,
  Eswatini 10.8).
- Some lists are old or incomplete.

So don't tune things just to make the totals match.

### Grouping results

With the OSM matches hidden:

- **Merged** is the share of named OSM places grouped with another named place.
- **Split** is the share of matched places still spread over more than one
  group. The number in brackets is before grouping.

| Country | `group_m` | Merged | Split |
| ------- | --------: | -----: | ----: |
| ETH | 200 | 3% | 23% (49%) |
| BFA | 200 | 4% | 25% (56%) |
| TZA | 200 | 5% | 36% (57%) |
| ZWE | 200 | 4% | 43% (65%) |
| SLE | 200 | 2% | 3% (9%) |
| RWA | 200 | 8% | 23% (34%) |
| MWI | 100 | 9% | 50% (60%) |
| UGA | 200 (not used) | 34% | 47% (65%) |
| KEN | 200 (not used) | 27% | 44% (64%) |

Grouping is turned off in Uganda, Kenya and Madagascar, as even the smaller
gaps merge too many named places. Counting groups instead of candidates
raises the village-sized totals in Tanzania (3.8 → 5.0 times the official
count) and Ethiopia (5.3 → 6.5).

I tried and dropped a few other approaches:

- **Joining every nearby candidate by distance.** At 100 m this merged 80% of
  OSM villages in Uganda, and 92% in Rwanda. Where it was safe to use, it only
  found 1–4% more villages.
- **A threshold that separates OSM villages from hamlets.** This lost about a
  quarter of known villages. The two tags overlap too much in size to separate
  cleanly (Sierra Leone: Youden's J of 0.13, where 1 would be a perfect split
  and 0 no better than chance).
- **Splitting the building grid at density peaks.** It was fast (about 0.5 s
  per 0.5° tile), but it increased the counts, so I didn't add it.

### Name hint distance

The 500 m limit comes from how quickly hints stop matching OSM names as the
distance grows. This test used a simpler measure than the current report
(difflib similarity of 0.8 or more, on letters only).

| Country | Inside | 0–250 m | 250–500 m | 500–1000 m |
| ------- | -----: | ------: | --------: | ---------: |
| SLE | 82% | 71% | 65% | 45% |
| NGA | 73% | 78% | 71% | 55% |
| TZA | 58% | 53% | 43% | 38% |
| UGA | 50% | 56% | 48% | 21% |

OSM and GeoNames sometimes share the same GNS source data, so a match doesn't
prove the name is right.

### Other name sources I looked at

| Source | Licence | Status |
| ------ | ------- | ------ |
| [GRID3 settlement names](https://grid3.org/geospatial-data-nigeria) (NGA 2020, COD v8.0) | CC BY 4.0 | Compatible, but the downloads are behind bot protection, so it'd be a manual download. Not added yet |
| [NGA GNS](https://geonames.nga.mil/) | No restrictions (US Government) | Mostly duplicates GeoNames in Africa |
| [Overture places](https://docs.overturemaps.org/guides/places) | CDLA Permissive 2.0 (some sources CC0, Apache) | Points of interest (shops, schools etc), not settlements |
| Overture divisions (localities) | ODbL | Comes from OSM, which we already use |
| OCHA COD populated places (HDX) | Varies by country | Only some countries have them, and each licence needs checking |
| Wikidata | CC0 | Haven't checked how many villages it covers |

### Satellite embeddings (OlmoEarth v1.3)

I also tested [OlmoEarth's](https://source.coop/olmoearth/olmoearth-v1-3-embeddings)
satellite embeddings. These are a yearly summary of what each 10 m patch of
ground looks like from space, boiled down to a list of numbers.

The test: pick 6 rural 10 km windows per country, train a simple model
(logistic regression on 64 dimensions) on 4 of them, and test it on the other
2. The training labels were "inside a candidate outline" versus "more than
300 m from one".

| Country | AUC | Found at 1% false positives: 5–9 / 10–19 / 20–49 / 50+ buildings |
| ------- | --: | ---------------------------------------------------------------- |
| SLE | 0.97–0.99 | 83–100% / 100% / 100% / 100% |
| MWI | 0.92–0.95 | 77–98% / 91–97% / 99–100% / 100% |
| ZWE | 0.94–0.97 | 46–94% / 86–100% / 100% / 100% |
| BFA | 0.91–0.97 | 75–86% / 90–96% / 97–100% / 100% |

(AUC is a score from 0.5 to 1 of how well the model tells settlement from
non-settlement, where 1 is perfect and 0.5 is a coin toss.)

Training on just one window didn't carry over well to other windows (AUC
0.49–0.94).

So the embeddings are good at spotting settlements, but the building
footprints already cover most of these. Where they could help is finding
settlements with no footprints, and ranking small candidates once the field
results give us real labels.

They're not in the pipeline yet, for two reasons:

- **Size.** Reading the 64 dimensions takes ~65 MB per 100 km² (7 s). Uganda
  alone would need about 150 GB, and Africa about 20 TB per year. Compare that
  with 85 GB of building footprints for the whole of Africa.
- **Licence.** The OlmoEarth Artifact License carries usage restrictions into
  anything made from it, so for the pilot the embeddings were only used
  internally, and kept out of the ODbL outputs.

The test scripts aren't in this repo, but the setup above is how it was run.
