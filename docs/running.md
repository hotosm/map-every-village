# Running it

The usual way to run this is over a list of countries, one at a time,
cleaning up after each one so the disk doesn't fill up.

## Before you start

- **Software:** Docker and [just](https://github.com/casey/just). Everything
  else runs in containers.
- **Machine:** 16 GB RAM, 4+ cores, ~20 GB of free disk and a steady internet
  connection. The building data is ~85 GB on VIDA's server, but we only
  stream the columns we need.
- **Time:** about 15 hours for all of Africa on 10 cores. For comparison,
  Sierra Leone takes 2–3 minutes, and Africa is ~380 times bigger. Set
  `MEV_WORKERS` to your number of cores to speed up clustering.

## Run

```bash
just setup
just db-up
just mev check @countries/africa.txt   # check all inputs are openly licensed

tmux new -s mev                        # so it keeps going if you close the terminal
just batch                             # runs countries/africa.txt, smallest first
# detach: Ctrl-b d    reattach: tmux attach -t mev
```

To run a different list: `just batch countries/my-list.txt`, with one ISO3
code per line (`#` for comments).

## What happens for each country

The [pipeline](how-it-works.md#steps) downloads the inputs, clusters the
buildings, classifies and exports the candidates, then splits large areas,
adds name hints, prioritises, evaluates, and cleans up.

- Only `out/ISO3/` is kept, so disk use peaks at the largest country (Nigeria,
  ~7 GB in PostGIS), rather than adding up.
- If a country fails, the error is logged, it's cleaned up, and the batch
  moves on to the next one.
- A finished country gets an `out/ISO3/.done` marker and is skipped next
  time. So it's safe to re-run `just batch`: it only retries countries that
  failed or never ran.
- If you change `params.toml`, re-run a country with `just run XXX` (which
  doesn't skip finished countries), or delete its `.done` file.
- To speed things up, the database doesn't wait for writes to hit the disk.
  This means a crash or power cut can corrupt it, so run `just db-reset`
  before the next batch if that happens. Ctrl-C is fine.

## Once it's finished

```bash
grep -E "Failed|ERROR" logs/batch-*.log    # anything to retry?
ls out/ | wc -l                            # how many countries are done
cat out/*/evaluate.txt                     # what we found
```

To debug a single country, keep its data around:

```bash
just mev run NGA --keep
just mev clean NGA                     # when you're done
```

Commit `stats/` to keep a record of the run. Then `just db-down` (or
`just db-reset` to delete the database too).

## Tuning a country

Run `just mev run XXX --keep` and read `out/XXX/evaluate.txt`. Have a look
at the [tuning notes](tuning.md) before changing any clustering settings in an
`[XXX]` table in `params.toml`.

The building grid stays cached in `data/XXX/` until `clean` runs, so
re-running just the clustering is quick:

```bash
just mev cluster XXX && just mev classify XXX && just mev export XXX \
  && just mev split XXX && just mev prioritise XXX && just mev evaluate XXX
```

To change `village_buildings`, run `just calibrate` (it reads `out/`), set the
value, then run `just mev prioritise XXX`. This only needs `out/XXX/`, so it
works even after `clean`.
