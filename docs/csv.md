# Blackout / CSV mode

Open **Patch CSV** from the top navigation.

## Uploading a patch

Upload a CSV exported from Blackout or any other patch source. You can replace the active
CSV at any time without restarting Label Station.

Label Station reads the **column headers**, not the column order, so:

- Columns can move.
- Extra columns are fine.
- Unused columns do not need to be mapped.
- Familiar header names are detected automatically.
- You can remap fields by hand when an exporter changes its names.

## Column mapping

The mapping page supports these fields:

| Field | Notes |
| --- | --- |
| Fixture ID | Required. |
| Address for Labels | A combined address, if your export has one. |
| Universe | Use with Address when there is no combined column. |
| Address | |
| Fixture Type | Required; prints in the fixture field. |
| Profile | |
| Description | |
| Link | Optional — see below. |

The practical minimum is fixture number, fixture type and enough address information to
work out universe and address.

Combined address values can look like `2/001`, `21.361` or `2 / 1-33`.

## Optional Link column

A Link column is **not** required. When a row has a non-empty mapped Link value, that value
is used for the fixture. When it is blank, or no Link column is mapped, the saved universe
[Link Map](labels.md#link-map) is used instead.

## Building a batch

On the Status page, type fixture syntax into the Blackout/CSV section — `201`,
`201 t 208`, `201 thru 208`, `1 thru` — and click **Build labels**.

CSV batches go to the same [review screen](labels.md#review-screen) as grandMA3 jobs.
