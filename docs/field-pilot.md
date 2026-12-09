# Field pilot

How a candidate turns into a named village on the map, and the steps to run
the pilot. The first pilot is in Sierra Leone.

## The method

1. **Find candidates.** The pipeline ([how it works](how-it-works.md)) finds
   settlements in AI building data. The ones we send people to visit are
   priority 1–2: village-sized candidates that are missing from OSM, or there
   without a name ([prioritising](prioritising.md)).
2. **Check them on imagery.** Volunteers look at each one in a
   [MapSwipe](https://mapswipe.org) Validate project and answer "is there a
   settlement here?". During the pilot every candidate still gets visited, so
   we can compare MapSwipe's answers with what's actually on the ground
   ([decision 0006](decisions/0006-test-mapswipe-first.md)).
3. **Visit and ask.** Mappers go to each village with ODK Collect and ask
   residents:
   - what it's called, and any other names,
   - roughly how big it is,
   - which areas it's in,
   - where they go for health care.

   Field-TM organises the work, with one project per district and one task per
   chiefdom.
4. **Bring the results back.** Submissions are joined back to the candidates
   using `candidate_id`, and the names go into OSM.

### Why it's done this way

- **Names come from residents, and mappers aren't shown any hints**
  ([decision 0004](decisions/0004-names-from-residents.md)).
- **ODK Collect, not web forms.** Rural areas need forms and maps that work
  offline.
- **Districts and chiefdoms.** A district makes a project of a few hundred
  villages (41–494 in Sierra Leone). Field-TM can't split areas that big into
  tasks itself, so we upload the chiefdoms as tasks instead. They also match
  how local permission to map works.
- **No imagery in the field.** Mappers find villages using GPS and the outlines
  on the map. The imagery check has already been done in MapSwipe.
- **Some villages won't have a candidate, or won't be on the list.** About 13%
  of OSM hamlets have no buildings nearby. Hamlet-sized candidates, and ones
  near a named OSM place, aren't on the visit list either, so a missing
  village there would be skipped. To catch these:
  - mappers add any village they come across using the "new feature" option,
  - the pilot also sweeps a few areas, where mappers record _every_ village,
    whether it's on the list or not.
- **Finding OSM villages doesn't mean the candidates are right.** We found
  98% of the villages already in OSM, but that only means a candidate was near
  each one ([how it works](how-it-works.md#testing-on-sierra-leone)). How many
  candidates are real, separate, unmapped villages is exactly what the pilot
  is there to find out.

## What the pilot measures

| Question | Answered by |
| -------- | ----------- |
| How many candidates aren't villages? Broken down by size and `osm_status` | The "Does it exist?" answers |
| Does MapSwipe agree with the field, including on the ones it rejects? Can big candidates skip MapSwipe? | MapSwipe answers compared with field answers |
| How often is a candidate only part of a village, or several villages? | `part_of` answers, and `group_id` |
| How many villages did we miss, and what kind? | New features added, and the sweeps |
| Do residents name the same areas as the official boundaries? | `reported_area` and `reported_parent_area` compared with the candidate's P-codes |
| How many new or corrected OSM villages per mapper-day, including travel and review? | Submissions, and team leads' time logs |

The answers decide how the wider rollout works: which candidates need
MapSwipe, what `village_buildings` and `group_m` should be for each country,
and how many mappers a district needs.

## Steps

### 1. Prepare the files

```bash
just run SLE            # or `just mev fieldtm SLE` if out/SLE/ already exists
```

`out/SLE/fieldtm/` will then have:

| File | Contents |
| ---- | -------- |
| `projects.json` | One entry per district: name, counts and file paths |
| `{district}/outline.geojson` | The project area (the district's chiefdoms merged together) |
| `{district}/tasks.geojson` | One task per chiefdom that has villages to visit |
| `{district}/villages.geojson` | The villages to visit, without name hints |
| `mapswipe.geojson` | All villages to visit, with only their `candidate_id` |

### 2. Check on imagery (MapSwipe)

1. Publish `mapswipe.geojson` at a public URL (e.g. as a GitHub release asset).
2. Create a MapSwipe Validate project from that URL. Ask "Is there a
   settlement here?", with at least 3 answers per candidate.
3. Keep hold of the results export, but don't share it with the mappers.
   Their answers in the field shouldn't be influenced by it. Compare the two
   after the field work is done.

MapSwipe's results export lists tasks with their geometry. When the first
export comes in, check how it maps back to `candidate_id`, and write it down
here.

### 3. Test one district by hand

In Field-TM, create an ODK project:

1. Area: upload `outline.geojson`.
2. Form: upload `villages.xlsx`, made with `uvx yxf forms/villages.yaml`.
3. Data: upload `villages.geojson` as your own GeoJSON.
4. Tasks: on the project page, upload `tasks.geojson` as the task plan file.

Install it on one or two phones and check that:

- the form works offline, and takes under 2 minutes per village,
- the map is still usable with all of the district's villages loaded (up to
  ~500 in Sierra Leone, but test a 2,000-village file from a bigger country
  before scaling up),
- the health facility choices show real names.

### 4. Create the other districts

Field-TM's `create_projects_from_manifest.py` script does steps 3.1–3.4 for
every district, then publishes them to ODK Central. Copy the files into the
backend container and run it there:

```bash
docker compose cp ../map-every-village/out/SLE/fieldtm backend:/tmp/sle
docker compose cp ../map-every-village/forms/villages.yaml backend:/tmp/sle/
docker compose cp src/backend/scripts/create_projects_from_manifest.py backend:/tmp/
docker compose exec backend python /tmp/create_projects_from_manifest.py \
  /tmp/sle/projects.json --form /tmp/sle/villages.yaml \
  --user-sub <your user sub> --hashtags "#MapEveryVillage" \
  --description "Visit each village and ask residents its name."
```

Do a `--dry-run` first. Districts that already have a project are skipped, so
it's safe to re-run if something fails part way. If a project was only half
created, delete it in the UI first.

### 5. Field work

- One team per district. Each mapper picks a chiefdom task, then works through
  the villages in it.
- At each village: confirm it exists, stand near the middle, and ask a
  resident.
- If you find a village with no outline on the map, add it as a new feature.
- Sweep a few areas in every district (including some with nothing on the
  list), and record every village there.
- Team leads log the mapper-days spent each day, including travel.

### 6. Results

Download each project's submissions from Field-TM as GeoJSON. Each one has
the `candidate_id`, the answers, and where the mapper was standing. Candidates
the mappers rejected show as `invalid` in the ODK entity list.

Joining the results back into `candidates.parquet`, checking the answers and
uploading names to OSM isn't built yet. For the pilot it's done by hand, which
will show what's worth automating.

While checking, look out for:

- **Repeated names** within the same reported area. Health case reports find a
  village by its name and area, so these need something extra to tell them
  apart, like an `alt_name` or the health facility they use.
- **Area mismatches**, where the areas residents gave don't match the
  candidate's P-codes. Keep both, as health teams use the names residents
  give.
