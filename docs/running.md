# Running it

## Requirements

- Docker and [just](https://github.com/casey/just).
- 16 GB RAM, 4+ cores, ~20 GB free disk.
- Sierra Leone takes 2–3 minutes. All of Africa takes about 15 hours on 10
  cores. Set `MEV_WORKERS` to your core count.

## One country

```bash
just setup
just db-up
just run SLE
```

## A list of countries

```bash
just mev check @countries/africa.txt   # check all inputs are openly licensed
tmux new -s mev                        # keeps going if the terminal closes
just batch                             # countries/africa.txt, smallest first
```

Or `just batch countries/my-list.txt`, with one ISO3 code per line.

- Only `out/ISO3/` is kept, so disk use peaks at the biggest country (Nigeria,
  ~7 GB).
- A failed country is logged, cleaned up and skipped.
- Finished countries get an `out/ISO3/.done` marker and are skipped next time,
  so `just batch` is safe to re-run.
- After changing `params.toml`, use `just run XXX` (doesn't skip) or delete
  the `.done` file.
- The database skips disk syncs for speed. After a crash or power cut, run
  `just db-reset`. Ctrl-C is fine.

Afterwards:

```bash
grep -E "Failed|ERROR" logs/batch-*.log    # anything to retry?
cat out/*/evaluate.txt                     # what we found
```

Commit `stats/` to record the run, then `just db-down`.

## Tuning a country

Keep the data with `--keep`, so re-running the clustering is quick:

```bash
just mev run XXX --keep
# edit the [XXX] table in params.toml, then:
just mev cluster XXX && just mev classify XXX && just mev export XXX \
  && just mev split XXX && just mev prioritise XXX && just mev evaluate XXX
just mev clean XXX                     # when done
```

To change `village_buildings`, run `just calibrate`, set the value, then
`just mev prioritise XXX`. This only needs `out/XXX/`.
