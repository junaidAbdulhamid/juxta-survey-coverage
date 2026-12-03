# Survey Coverage Preflight

An independent, offline data-quality prototype for fictional museum exhibit surveys. A folder of survey records can look complete even when a room is under-covered. This check compares each area's target to qualified records and shows why other records did not count.

Inspired by the dataset validation responsibilities in [Juxta's Data Collection/Processing Intern listing](https://www.ycombinator.com/companies/juxta/jobs/goX2NaF-data-collection-processing-intern), reviewed Dec. 3, 2026. [Juxta's product](https://www.juxta.com/) provides infrastructure-free positioning. This prototype is not a Juxta integration or a claim about missing features. It does not process location traces or collect, infer, or track anyone's movement.

## Try the demo

Requires Python 3.9+; no dependencies or network access.

```sh
python preflight.py plan.json surveys.json
python -m unittest -v
```

The included inputs produce **REVIEW** (exit code 1): **3 of 8** records count toward coverage. Atrium meets its quota (2/2); East Gallery (1/2) and Print Room (0/1) need another qualified record. Five rows are excluded: one lacks a photo flag, one names the wrong floor, one names an unknown gallery, and two share a duplicate ID. The result is available as [example JSON](report.json).

## Inputs and behavior

- Plan JSON: `areas` array of exact `floor` / `zone` labels, positive integer `minimum`, and unique nonempty `required` modality strings. A zone label may occur on more than one floor; each pair has its own quota.
- Manifest JSON: `surveys` array of rows with unique `id`, `floor`, `zone`, and a `modalities` list of flags. A duplicate ID disqualifies every occurrence rather than trusting whichever row happens to arrive first. Known zone on an unplanned floor and unknown zone are reported separately.
- Exit 0 means all planned areas met quota with no rejected rows; exit 1 requests review; exit 2 means input could not be read or the plan/top-level manifest shape is invalid.
- Coverage is only a description of declared metadata. The program never opens photos or checklists and does not prove their authenticity or assess data quality beyond the checks above. All example content is synthetic, and there are no coordinates, device or sensor outputs, timestamp traces, or personal details.
