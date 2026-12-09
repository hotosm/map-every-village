# Field pilot

How candidates become named villages, and the steps to run it. First pilot:
Sierra Leone.

## Method

1. **Find candidates.** The pipeline ([how it works](how-it-works.md)) finds
   settlements in AI building data. Field targets are priority 1–2: village-size
   candidates missing from OSM or unnamed there ([prioritising](prioritising.md)).
2. **Check on imagery.** Volunteers check each target in a
   [MapSwipe](https://mapswipe.org) Validate project: settlement, yes or no?
   In the pilot every target is still visited, so MapSwipe's answers can be
   checked against the field
   ([decision 0006](decisions/0006-test-mapswipe-first.md)).
3. **Visit and ask.** Mappers visit each village with ODK Collect and ask
   residents its name, other names, size, which areas it's in and where they
   go for health care.
   Field-TM organises the work: one project per district, one task per chiefdom.
4. **Bring results back.** Submissions are joined to candidates by
   `candidate_id`, then names go to OSM.

### Why

- **Names come from residents, without hints**
  ([decision 0004](decisions/0004-names-from-residents.md)).
- **ODK Collect, not web forms.** Rural areas need forms and maps that work
  offline.
- **Districts and chiefdoms.** Districts give projects of a few hundred villages
  (41–494 in Sierra Leone). Field-TM can't split such large areas into tasks, so
  we upload the chiefdoms as tasks. They also match how local permission works.
- **No imagery in the field.** Mappers find villages by GPS and the outlines on
  the map. The imagery check happens before, in MapSwipe.
- **Some villages have no candidate, or aren't targets.** About 13% of OSM
  hamlets have no buildings nearby. Hamlet-size candidates and those near a
  named OSM place aren't targets, so a missing village there is skipped. Mappers
  add villages they find with the "new feature" option, and the pilot also
  sweeps a few areas: there, mappers record every village, target or not.
- **Recall isn't accuracy.** The 98% of OSM villages found only means a
  candidate is near each one ([how it works](how-it-works.md#testing-on-sierra-leone)).
  How many targets are real, separate, unmapped villages is what the pilot
  measures.

## What the pilot measures

| Question | From |
| -------- | ---- |
| How many candidates aren't villages? By size and `osm_status` | "Does it exist?" answers |
| Does MapSwipe agree with the field, including on the ones it rejects? Can big candidates skip it? | MapSwipe answers against field answers |
| How often is a candidate part of a village, or several? | `part_of` answers, `group_id` |
| How many villages did we miss, and of what kind? | New features, and the sweeps |
| Do residents name the same areas as the official boundaries? | `reported_area` and `reported_parent_area` against the candidate's P-codes |
| New or corrected OSM villages per mapper-day, with travel and review | Submissions, and team leads' time logs |

These decide the rollout: which candidates need MapSwipe, `village_buildings`
and `group_m` per country, and how many mappers a district needs.

## Steps

### 1. Prepare the files

```bash
just run SLE            # or `just mev fieldtm SLE` if out/SLE/ exists
```

`out/SLE/fieldtm/` then holds:

| File | Contents |
| ---- | -------- |
| `projects.json` | One entry per district: name, counts, file paths |
| `{district}/outline.geojson` | The project area: its chiefdoms merged |
| `{district}/tasks.geojson` | One task per chiefdom with targets |
| `{district}/villages.geojson` | Targets to visit, without name hints |
| `mapswipe.geojson` | All targets, with only `candidate_id` |

### 2. Check on imagery (MapSwipe)

1. Publish `mapswipe.geojson` at a public URL (e.g. a GitHub release asset).
2. Create a MapSwipe Validate project from that URL. Ask: "Is there a
   settlement here?", with at least 3 answers per candidate.
3. Keep the results export. Don't share it with mappers: field answers should
   be blind to it. Compare the two after field work.

MapSwipe's results export lists tasks with their geometry. Check how they map
back to `candidate_id` on the first export, and note it here.

### 3. Test one district by hand

In Field-TM, create an ODK project:

1. Area: upload `outline.geojson`.
2. Form: upload `villages.xlsx`, made with `uvx yxf forms/villages.yaml`.
3. Data: upload `villages.geojson` as your own GeoJSON.
4. Tasks: on the project page, upload `tasks.geojson` as the task plan file.

Install it on one or two phones and check:

- the form works offline and takes under 2 minutes per village;
- the map stays usable with the district's villages (up to ~500 in Sierra
  Leone; test a 2,000-village file from a big country before scaling);
- the health facility choices show real names.

### 4. Create the other districts

Field-TM's `create_projects_from_manifest.py` script does steps 3.1–3.4 for
every district, then publishes to ODK Central. Copy the files into the backend
container and run it there:

```bash
docker compose cp ../map-every-village/out/SLE/fieldtm backend:/tmp/sle
docker compose cp ../map-every-village/forms/villages.yaml backend:/tmp/sle/
docker compose cp src/backend/scripts/create_projects_from_manifest.py backend:/tmp/
docker compose exec backend python /tmp/create_projects_from_manifest.py \
  /tmp/sle/projects.json --form /tmp/sle/villages.yaml \
  --user-sub <your user sub> --hashtags "#MapEveryVillage" \
  --description "Visit each village and ask residents its name."
```

Run with `--dry-run` first. Districts whose project exists are skipped, so it's
safe to re-run after a failure. Delete any half-created project in the UI first.

### 5. Field work

- One team per district. Each mapper picks a chiefdom task, then each village.
- At each village: confirm it exists, stand near the middle, and ask a resident.
- Add villages with no outline as new features.
- Sweep a few areas in every district, some with no targets, and record every
  village there.
- Team leads log each day's mapper-days, including travel.

### 6. Results

Download each project's submissions as GeoJSON from Field-TM. Each has
`candidate_id`, the answers and the mapper's location. Rejected candidates
show as `invalid` in the ODK entity list. Joining them back into
`candidates.parquet`, checking the answers and uploading names to OSM isn't
built yet. Do it by hand for the pilot, and use that to decide what to build.

While checking, flag:

- **Repeated names** within one reported area. Case reports find a village by
  its name and area, so these need another detail, such as `alt_name` or the
  health facility.
- **Area mismatches**, where the reported areas differ from the candidate's
  P-codes. Keep both: health teams use the names residents give.
