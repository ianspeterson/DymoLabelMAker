# grandMA3 mode

The console sends patch data to Label Station; Label Station never calls back to MA.

## Install the plugin

`ma_plugins/` holds two Lua files:

| File | Purpose |
| --- | --- |
| `LabelStation_PrintFromPatch_V4_9_ObjectList.lua` | The plugin you run to print. |
| `LabelStation_Diagnose_FixtureType.lua` | Read-only diagnostic, only needed if labels come out wrong. |

Copy the print plugin into a grandMA3 plugin component. Earlier versions posted to the
same `/print` endpoint, so an older installed copy keeps working — but see
[Fixture name on the label](#fixture-name-on-the-label) for why V4.9 matters on MA 2.4.

## Server address

Enter the machine running Label Station as `ip:port`:

| Situation | Address |
| --- | --- |
| onPC on the same Mac | `127.0.0.1:5050` |
| onPC on the same PC | `127.0.0.1:5000` |
| Console on the network, Label Station on a Mac | `192.168.x.x:5050` |
| Console on the network, Label Station on a PC | `192.168.x.x:5000` |

The Status page lists the detected addresses. On macOS, the **LS** menu bar icon copies one
to the clipboard. The plugin remembers the last address you typed.

## Fixture ranges

- `201`
- `201 thru 208`
- `201 t 208`
- `1 thru`

The plugin reads the patch with `ObjectList` and posts normalized fixtures to `/print`.
`/ma-test` answers a POST without needing a template or printer, for connection testing.

## Fixture name on the label

The fixture field prints **the name given to the fixture in the MA patch**, for example
`QuikPunch`. A fixture with no name of its own falls back to its GDTF fixture type, for
example `FP7 LunaBulb`, so the field is never blank.

To print the fixture type for every fixture instead, set `PREFER_PATCH_NAME = false` near
the top of the plugin.

### Why V4.9 exists

On grandMA3 2.4, `h.FIXTURE` returns the fixture object itself, whose text form is
`Fixture 702`. V4.8 read that property, so labels printed `Fixture 702` instead of a name.
V4.9 reads `NAME` first, follows object handles (such as `FIXTURETYPE`) to their `.Name`,
and ignores MA's `Fixture <number>` placeholder.

V4.9 also reports which property it used — in the MA log line per fixture, and to Label
Station as `fixturetype_source`, visible under the last request on the Status page.

### If the name still comes through wrong

A future MA version may move the property again. Run
`LabelStation_Diagnose_FixtureType.lua`, enter one fixture number, and read the command
line history. It prints every property MA exposes for that fixture, resolves object
handles to their names, and ends with the value the print plugin would choose. It only
reads: nothing prints and nothing in the show changes.

Add the property holding the value you want to `PATCH_NAME_FIELDS` in the print plugin.

You can also correct the fixture type on the review screen and tick **remember**, which
applies it to matching fixtures in future jobs — see
[labels.md](labels.md#fixture-type-profile-and-description).

## Mode and profile

MA's mode text is split into the label's Profile and Description:

| MA mode | Profile | Description |
| --- | --- | --- |
| `140 140:D16 CCT GM C RGB S` | `Mode 140` | `D16 CCT GM C RGB S` |
| `38 Mode 25 - LE CCT+RGBW 16Bit` | `Mode 25` | `LE CCT+RGBW 16Bit` |
| `3 Standard` | `Mode 3` | `Standard` |

Correct either field on the review screen when a fixture type is poorly authored, and tick
**remember** to apply that correction to the same fixture/profile group in future jobs.
