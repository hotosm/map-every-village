# Tuning clustering

Keep the defaults unless imagery or field checks show a problem.
[Prioritising](prioritising.md) already pushes small candidates down the list,
so there's little reason to remove them.

- `eps_m`: the biggest gap between buildings in one settlement.
- `min_buildings`: the smallest settlement kept.

Raising either can hide real villages. Check `evaluate.txt` and a sample on
imagery first. Commands are in [running it](running.md#tuning-a-country).

## Findings

- **Sparse areas (Namibia):** a bigger gap joins scattered homesteads without
  merging many villages. At 200 m, candidates roughly halved.
- **Dense areas (Eswatini, Lesotho):** a bigger gap joins separate villages.
  A higher `min_buildings` is safer, but loses some hamlets.
- **Sierra Leone:** the defaults work. Changing them loses hamlets or merges
  places.
- **500 m gap:** merged far too much and was very slow. Dropped.

Proposed overrides, **not applied** until checked on imagery:

| Country | `eps_m` | `min_buildings` | Result |
| ------- | ------: | --------------: | ------ |
| NAM | 300 | 10 | 135.6 k → 27.1 k candidates; hamlets found 84% → 81% |
| SWZ | 100 | 20 | 32.0 k → 11.2 k; hamlets found 100% → 97% |
| LSO | 100 | 10 | 13.8 k → 10.6 k; hamlets found 99% → 96% |

The target was fewer candidates while losing at most 3–5 points of hamlets
found, keeping villages found ≥ 95%, and merged places ≤ ~15%. Lesotho is
already over the merge target at the defaults.

## Sweep results

`scripts/tune.py` uses the same distances as `classify` (250 m hamlets, 500 m
villages). The grid is ~28 m up to `eps_m = 150`, and ~55 m above that.

- **Merged:** OSM places inside an outline that share it with another place.
- **Split:** matched OSM places claimed by more than one candidate.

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

Eswatini only has 436 OSM places, so treat its numbers with caution.

## Still to check

- Share of buildings in clusters under 50 buildings: 56% in Namibia, 20–30%
  in Eswatini, Guinea-Bissau, Morocco and Burundi, under 20% elsewhere. Could
  flag countries to look at.
- Togo and Burundi sweeps were interrupted. Botswana, Morocco, Rwanda, Malawi
  and Ethiopia aren't tested yet.
- Worth running: Eswatini at 150 m, Namibia at 300 m with a minimum of 5.
- Morocco: check imagery for farm buildings counted as homes.

## Running a sweep

Use a scratch database, as the script overwrites the work tables. Output is
TSV.

```bash
docker run -d --rm --name mev-tune -p 127.0.0.1:5440:5432 \
  -e POSTGRES_USER=mev -e POSTGRES_PASSWORD=mev -e POSTGRES_DB=mev postgis/postgis:18-3.6
MEV_DB_URL=postgresql://mev:mev@localhost:5440/mev MEV_DATA_DIR=/tmp/tune \
  uv run python scripts/tune.py TGO BDI > tune.tsv
```
