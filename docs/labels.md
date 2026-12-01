# Templates, Link Map and the review screen

## DYMO templates

Open the **Template** page. You can upload a template, keep several saved and switch
between them, validate the placeholders, preview a sample label, download any saved
template, or fall back to the bundled default.

### Required placeholder tokens

Design the label in DYMO Connect and type these tokens where the data should appear.
Label Station replaces them immediately before preview and printing.

| Token | Value |
| --- | --- |
| `#fid` | Fixture ID / fixture number |
| `#u` | DMX universe |
| `#add` | DMX address, zero-padded to 3 digits |
| `#profile` | Fixture mode/profile |
| `#description` | Profile/mode description |
| `#fixturetype` | Fixture name/type |
| `#link` | Link Map or CSV Link value |

Addresses format as universe/address: `1/001`, `1/037`, `21/361`.

A template missing tokens can still be uploaded by ticking **allow template with missing
tokens**; those fields simply will not print.

### Saved templates

Every template you upload stays saved, so you can keep, for example, a large label and a
small label and switch without uploading again.

The **Saved templates** table lists each one with its upload date and whether its tokens
are complete. **Use this** switches. The next print uses it immediately, including for a
batch already on the review screen, so you can switch stock and print the same batch
again; reload the review page to see its previews redrawn.

Uploading a file whose name is already listed replaces that entry instead of adding a
copy. **Delete** removes one, and deleting the one in use switches to another saved
template.

## Link Map

Open **Link Map**. Link values are stored **per universe**: every fixture on a universe
gets the same Link, unless a CSV row supplies its own mapped Link value.

| Field | Notes |
| --- | --- |
| Universe | The DMX universe number. |
| Link Key | For CRMX / CRMX², the 8-digit linking key, e.g. `11111111`. |
| Letter | Optional one-character suffix, e.g. `A`. |
| Type | `CRMX`, `CRMX²`, `DMX Hardline` or `Other`. |

A CRMX² entry prints as `11111111A CRMX²`. For **Other**, the custom text becomes the
whole `#link` field.

**Bulk Add** creates many universe rows at once: enter a starting universe and a count,
fill in the new rows, then save. **Reset All** clears the Link Map only — templates, CSV
mapping and profile overrides are left alone.

## Review screen

grandMA3 and CSV jobs share one review screen, and **every batch stops here first**, even
when nothing needs fixing, so nothing prints unchecked. When a job arrives from MA, Label
Station opens the review screen in the browser and any open Status page jumps to it.

To print immediately whenever nothing needs fixing, start Label Station with
`LABEL_AUTO_PRINT=1`.

Each fixture row shows its ID, universe/address, copies and a live label preview, with
editable Link, Fixture type, Profile and Description.

### Link

Link is universe-based: editing it on one fixture updates every fixture on that universe
in the batch. Tick **remember Link for Ux** to save it to the Link Map for future jobs.

### Fixture type, Profile and Description

These sync by matching fixture/profile group rather than by universe. Ticking
**remember** saves all three for that group and applies them automatically to matching
fixtures in future jobs — useful when MA sends a wrong or ugly name.

Clearing the fixture type keeps the value MA or the CSV sent, so the field never prints
blank.

### Add ballast label

Each row has an **add ballast label for all [fixture type] fixtures** checkbox. Ticking it
sets every fixture of that type in the batch to print **2 copies**, whatever their
profile. It applies to the current batch only and is never saved.

With six `Titan Tube` fixtures across three profiles, ticking ballast on one prints two
labels for all six.

Ballast selections follow the fixture type that MA or the CSV sent, so renaming the
fixture type on this screen keeps the ballast copies you ticked.

### New incoming jobs

Label Station keeps one active review batch. If a corrected batch arrives from MA or CSV,
open review pages switch to the newest batch automatically. **Discard this batch** drops
one without printing.

## Where your data lives

| Platform | Folder |
| --- | --- |
| macOS | `~/Library/Application Support/Label Station/data` (menu bar → **Show Data Folder**) |
| Windows | the `data` folder next to `LabelStation.exe` |

It holds saved templates and which one is active, the Link Map, the active CSV and its
column mapping, and remembered fixture/profile overrides. Copy the folder to move a setup
to another machine; set `LABEL_DATA_DIR` to put it somewhere else.
