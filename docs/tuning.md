# Tuning clustering

My advice: stick with the default clustering settings unless checks on the
ground (or on imagery) show a real problem. [Prioritising](prioritising.md)
already pushes smaller candidates further down the list, so there's not much
reason to remove them just to make the total smaller.

There are two main settings:

- `eps_m` is the biggest gap allowed between buildings in the same settlement.
- `min_buildings` drops settlements smaller than this.

Raising either one can hide real villages. Check `evaluate.txt` and a sample
on imagery before changing them. How many OSM places we find is only a rough
guide, as it's limited by what's already been mapped.

For the commands to re-run a country, see
[Running it](running.md#tuning-a-country).

## What I learnt

I ran a sweep of different settings for a few countries:

- **Sparse areas (e.g. Namibia):** a bigger gap joins up scattered homesteads
  without merging many known villages. At 200 m, the number of candidates
  roughly halved, and more OSM places were found.
- **Dense areas (e.g. Eswatini and Lesotho):** a bigger gap starts joining
  separate villages together. Raising `min_buildings` reduced the number of
  candidates with fewer merges, but lost some hamlets.
- **Sierra Leone** doesn't gain much from changing the defaults. A higher
  minimum loses hamlets, and a bigger gap joins more known places.
- **A 500 m gap** merged far too much and made drawing the outlines very slow,
  so I dropped it from the sweep.

These tests were done before prioritising existed. The changes below were
**not applied** to `params.toml`, and they need checking on imagery first:

| Country | Proposed `eps_m` | Proposed `min_buildings` | Result |
| ------- | ---------------: | -----------------------: | ------ |
| NAM | 300 | 10 | 135.6 k → 27.1 k candidates; hamlets found 84% → 81% |
| SWZ | 100 | 20 | 32.0 k → 11.2 k; hamlets found 100% → 97% |
| LSO | 100 | 10 | 13.8 k → 10.6 k; hamlets found 99% → 96% |

The original goal was to cut down the number of candidates while:

- losing at most 3–5 percentage points of hamlets found,
- still finding at least 95% of villages,
- keeping merged places around or below 15%.

Lesotho is already over that merge target with the defaults.

## Sweep results

`scripts/tune.py` checks how many OSM places were found, using the same
distances as `classify`: 250 m for hamlets and 500 m for villages. It uses a
~28 m grid up to `eps_m = 150`, and ~55 m above that, so for the bigger gaps
both the gap and the grid size change.

- **Merged:** of the OSM places inside an outline, how many share that outline
  with another OSM place (`in_merged / inside`).
- **Split:** of the OSM places we matched, how many were matched by more than
  one candidate (`split_places / matched_places`).

| Country | `eps_m` | `min_buildings` | Candidates | Missing | Hamlets | Villages | Merged | Split |
| ------- | ------: | --------------: | ---------: | ------: | ------: | -------: | -----: | ----: |
| SWZ | 100 | 5 | 32.0 k | 30.6 k | 100% | 100% | 9% | 69% |
| SWZ | 100 | 10 | 21.1 k | 19.9 k | 100% | 100% | 9% | 63% |
| SWZ | 100 | 20 | 11.2 k | 10.4 k | 97% | 100% | 9% | 50% |
| SWZ | 200 | 10 | 5.1 k | 4.7 k | 100% | 100% | 52% | 14% |
| SWZ | 300 | 20 | 1.4 k | 1.2 k | 100% | 100% | 70% | 6% |
| SLE | 100 | 5 | 17.7 k | 8.6 k | 85% | 98% | 6% | 9% |
| SLE | 100 | 10 | 13.6 k | 5.5 k | 80% | 95% | 6% | 6% |
| SLE | 100 | 20 | 9.7 k | 3.1 k | 67% | 85% | 7% | 4% |
| SLE | 200 | 5 | 16.5 k | 8.1 k | 86% | 98% | 10% | 5% |
| SLE | 300 | 10 | 12.3 k | 4.9 k | 83% | 96% | 15% | 2% |
| LSO | 100 | 5 | 13.8 k | 6.4 k | 99% | 100% | 19% | 36% |
| LSO | 100 | 10 | 10.6 k | 4.2 k | 96% | 100% | 19% | 29% |
| LSO | 100 | 20 | 8.1 k | 2.7 k | 87% | 99% | 20% | 21% |
| LSO | 200 | 10 | 6.3 k | 2.1 k | 98% | 100% | 41% | 8% |
| NAM | 100 | 5 | 135.6 k | 131.4 k | 84% | 96% | 4% | 49% |
| NAM | 100 | 10 | 81.8 k | 79.1 k | 65% | 92% | 4% | 40% |
| NAM | 200 | 5 | 74.3 k | 72.2 k | 88% | 97% | 8% | 25% |
| NAM | 200 | 10 | 47.9 k | 46.2 k | 77% | 96% | 8% | 20% |
| NAM | 300 | 10 | 27.1 k | 25.8 k | 81% | 96% | 15% | 9% |
| NAM | 300 | 20 | 13.5 k | 12.4 k | 64% | 91% | 17% | 6% |

Eswatini only has 436 hamlets, villages and towns in OSM, so take its numbers
with a pinch of salt.

## Other things worth checking

The share of buildings in clusters of under 50 buildings was 56% in Namibia,
20–30% in Eswatini, Guinea-Bissau, Morocco and Burundi, and under 20% in the
other countries I checked. This might be a useful way to spot countries worth
a closer look, but it isn't used as an automatic rule.

The Togo and Burundi sweeps were interrupted. Botswana, Morocco, Rwanda,
Malawi and Ethiopia still need testing. Some useful extra runs would be
Eswatini at 150 m, and Namibia at 300 m with a minimum of 5 buildings. It's
worth checking imagery too, especially in Morocco, where farm buildings might
be getting counted as homes.

## Running a sweep

Use a separate scratch database. The script overwrites the work tables, so it
can't share a database with a running batch. It prints raw counts as TSV.

```bash
docker run -d --rm --name mev-tune -p 127.0.0.1:5440:5432 \
  -e POSTGRES_USER=mev -e POSTGRES_PASSWORD=mev -e POSTGRES_DB=mev postgis/postgis:18-3.6
MEV_DB_URL=postgresql://mev:mev@localhost:5440/mev MEV_DATA_DIR=/tmp/tune \
  uv run python scripts/tune.py TGO BDI > tune.tsv
```
