# Field pilot

How a candidate becomes a named village. This runs first in Sierra Leone.

## Method

1. **Find candidates.** Field targets are priority 1–2: village-sized
   candidates missing or unnamed in OSM ([prioritising](prioritising.md)).
   This includes unnamed OSM villages that no building cluster matched
   (`origin = osm`).
2. **Check on imagery.** Volunteers answer "is there a settlement here?" in
   [MapSwipe](https://mapswipe.org). In the pilot every target is still
   visited, to compare against the field
   ([decision 0006](decisions/0006-test-mapswipe-first.md)). OSM-only
   candidates are checked too. The footprint models miss thatch and houses
   under trees, but people can often see them. If houses are seen, the
   footprints are missing. If not, the OSM point may be wrong.
3. **Visit and ask.** Mappers use ODK Collect, a phone app for forms, to
   ask residents the village name, other names, size, which areas it's in,
   and where they go for health care. Field-TM has one project per district,
   and one task per chiefdom (the admin level below a district in Sierra
   Leone).
4. **Bring results back.** Each answer carries its `candidate_id`, so it
   can be matched to its candidate, then names go into OSM. Keep the
   `candidates.parquet` each Field-TM project was made from. Candidate ids
   come from the centre point, so they can change when new footprints are
   released.

Notes:

- Mappers aren't shown names from other sources
  ([decision 0004](decisions/0004-names-from-residents.md)).
- ODK Collect works offline, which rural areas need.
- Chiefdoms are uploaded as tasks, as Field-TM can't split large areas itself.
- Some villages won't have a candidate. Mappers add these as new features,
  and a few areas are swept to record every village.

## What the pilot measures

| Question | Answered by |
| -------- | ----------- |
| How many candidates aren't villages? | "Does it exist?" answers (`confirmed = no` is unknown, not absent) |
| Does MapSwipe agree with the field? | MapSwipe vs field answers |
| How often is a candidate part of a village, or several? | `part_of` answers |
| How many villages did we miss? | New features and sweeps |
| Are OSM-only villages real, and where? | `origin = osm` visits: found, moved or gone |
| Do residents' areas match official boundaries? | `reported_area` vs the official admin areas (P-codes) |
| Cost per new, verified village | Team lead logs (travel and cleanup included) over distinct villages: two visits to one village count once |

## Steps

### 1. Prepare the files

```bash
just run SLE            # or `just mev fieldtm SLE` if out/SLE/ exists
```

`out/SLE/fieldtm/` then has:

| File | Contents |
| ---- | -------- |
| `projects.json` | One entry per district |
| `{district}/outline.geojson` | Project area |
| `{district}/tasks.geojson` | One task per chiefdom |
| `{district}/villages.geojson` | Villages to visit, biggest first |
| `mapswipe.geojson` | All targets, `candidate_id` and `origin` only |

### 2. MapSwipe

1. Publish `mapswipe.geojson` at a public URL (e.g. a GitHub release).
2. Create a MapSwipe Validate project from it: "Is there a settlement
   here?", 3+ answers per candidate.
3. Keep the results away from mappers until field work is done.

### 3. Test one district by hand

In Field-TM, create an ODK project:

1. Area: `outline.geojson`.
2. Form: `villages.xlsx`, made with `uvx yxf forms/villages.yaml`.
3. Data: `villages.geojson`.
4. Tasks: `tasks.geojson` as the task plan file.

On one or two phones, check:

- the form works offline and takes under 2 minutes,
- the map is usable with ~500 villages (test 2,000 before bigger countries),
- health facility choices show real names,
- a round trip, before paying for visits. Submit an existing target from
  somewhere else, a new village, a "does it exist?" no and a "couldn't
  confirm". Then check the export keeps each `candidate_id`, and that
  `centre` holds the point where you stood. Field-TM exports the target's
  original outline as the geometry, so `centre` is the only real location.

### 4. Create the other districts

Field-TM's `create_projects_from_manifest.py` does step 3 for every district.
Check it's in the Field-TM version you'll deploy first (it isn't on every
branch). Then import one district and check its task and village counts
before the rest. Run it in the backend container:

```bash
docker compose cp ../map-every-village/out/SLE/fieldtm backend:/tmp/sle
docker compose cp ../map-every-village/forms/villages.yaml backend:/tmp/sle/
docker compose cp src/backend/scripts/create_projects_from_manifest.py backend:/tmp/
docker compose exec backend python /tmp/create_projects_from_manifest.py \
  /tmp/sle/projects.json --form /tmp/sle/villages.yaml \
  --user-sub <your user sub> --hashtags "#MapEveryVillage" \
  --description "Visit each village and ask residents its name."
```

Try `--dry-run` first. Existing projects are skipped, so it's safe to re-run.

### 5. Field work

- One team per district. Mappers pick a chiefdom, then each village.
- At each village: confirm it exists, stand near the middle, ask a resident.
- For `origin = osm` villages, the outline is only the area around an
  existing OSM point. Look around it and record where the village really
  is. If it's the same village as a nearby candidate, give that village's
  name in `part_of`.
- Answer "does it exist?" with no only if residents say there's no village
  there. If you couldn't find out (no one knew, couldn't get there), answer
  yes, then "couldn't confirm" with the reason. A wrong "no" would make the
  village look like a false detection.
- Add villages with no outline as new features.
- Sweep a few areas per district and record every village. Choose them at
  random (e.g. random admin level 4 units or grid squares), not where the
  candidates are, so they show fairly what the candidates miss.
- Team leads log mapper-days, including travel.

### 6. Results

Download submissions from Field-TM as GeoJSON. Joining them back and
uploading to OSM is manual for now. Take the location from `centre`, not the
feature geometry. Look out for:

- **Repeated names** in the same area. These need an `alt_name` or health
  facility to tell them apart.
- **Area mismatches** with the P-codes. Keep both.
