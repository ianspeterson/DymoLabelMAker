# Label Station

Print DYMO fixture labels from a **grandMA3** patch or a **Blackout / CSV** patch export.

One DYMO template, one universe Link Map and one set of profile overrides serve both
input methods, so there is only one setup to maintain. Runs on **macOS** (menu bar app)
and **Windows** (console app), and talks to the DYMO Connect Web API on the same machine:

```
grandMA3 plugin  ─┐
                  ├─→  Label Station  →  DYMO Connect Web API  →  LabelWriter
Blackout CSV     ─┘        (local web page in your browser)
```

The printer can be USB or network; Label Station never talks to the printer directly.

## What it does

- Receives fixture patch data straight from a grandMA3 plugin, or from an uploaded CSV.
- Selects fixtures with console syntax: `201`, `201 thru 208`, `201 t 208`, `1 thru`.
- Auto-detects CSV columns by header name, with manual remapping when an exporter changes.
- Stores Link values per universe (CRMX, CRMX², DMX Hardline, or custom text).
- Keeps several DYMO templates saved and switches between them without re-uploading.
- Shows every batch on a review screen with live label previews before anything prints.
- Lets you correct fixture type, profile and description, and remember those corrections
  for matching fixtures in future jobs.
- Prints a second **ballast** label for every fixture of a chosen type in the batch.

## Quick start

### macOS (Apple Silicon)

1. Install DYMO Connect for Mac and check the LabelWriter prints from DYMO Connect.
2. Open `LabelStation_macOS.dmg` and drag **Label Station** to Applications.
3. Open it. The browser opens at <http://127.0.0.1:5050> and an **LS** icon appears in the
   menu bar. There is no Terminal window.

Mac uses port **5050**, because macOS reserves 5000 for the AirPlay Receiver.
Full details: [docs/mac.md](docs/mac.md).

### Windows 10 / 11

1. Install DYMO Connect and check the LabelWriter prints from DYMO Connect.
2. Unzip `LabelStation_Windows_Portable.zip`.
3. Run `Start_LabelStation_Real_Print.bat` and leave the console window open.
   The browser opens at <http://127.0.0.1:5000>.

Full details: [docs/windows.md](docs/windows.md).

### Then, on either platform

1. **Template** → upload a DYMO template containing the placeholder tokens.
2. **Link Map** → add the Link value for each universe.
3. Send a range from the MA plugin, or upload a CSV and build a range from the Status page.
4. Check the batch on the review screen and print.

## Building

Both builds come from this one source tree. Each must be built on its own platform.

| Platform | Command | Output to hand out |
| --- | --- | --- |
| macOS (Apple Silicon) | `./build_mac.sh` | `dist/LabelStation_macOS.dmg` |
| Windows 10 / 11 | `BUILD_EXE_FIRST.bat` | `dist\LabelStation_Windows_Portable.zip` |

Both scripts create their own virtual environment, install requirements and run PyInstaller.
Hand out the DMG or the portable ZIP, not the bare executable: the package also carries the
web assets, MA plugins and startup scripts.

See [docs/mac.md](docs/mac.md#building-the-app) and
[docs/windows.md](docs/windows.md#building-the-exe) for prerequisites and code signing.

To run from source instead:

```bash
pip install -r requirements.txt -r requirements-mac.txt   # drop requirements-mac.txt on Windows
python3 mac_app.py                                        # macOS menu bar app
python3 app.py                                            # plain server, both platforms
```

## Documentation

| Guide | Covers |
| --- | --- |
| [docs/mac.md](docs/mac.md) | Install, menu bar, port 5050, DYMO-on-Mac workarounds, building |
| [docs/windows.md](docs/windows.md) | Install, startup scripts, DYMO service, building |
| [docs/grandma3.md](docs/grandma3.md) | Plugin install, server address, fixture naming, diagnostics |
| [docs/csv.md](docs/csv.md) | Blackout / CSV upload, column mapping, Link column |
| [docs/labels.md](docs/labels.md) | Template tokens, saved templates, Link Map, review screen |
| [docs/troubleshooting.md](docs/troubleshooting.md) | When something does not print |

## Repository layout

```
app.py                     Flask app: routes, review flow, print pipeline
mac_app.py                 macOS menu bar launcher (wraps app.py)
dymo_print.py              The only hardware-dependent module (DYMO Web API)
label_fill.py              Token replacement into the DYMO template
label_render.py            PNG preview renderer for the review screen
csv_store.py               CSV upload, header detection, column mapping
link_store.py              Universe → Link map
profile_store.py           Remembered fixture type / profile / description overrides
template_store.py          Saved DYMO templates and which one is active
range_parse.py             "201 thru 208" style range parsing
templates/ static/ assets/ Web pages, favicon, app icons
ma_plugins/                grandMA3 Lua plugins (print + diagnostic)
LabelTemplate_2026_Python.dymo   Default label template
build_mac.sh               macOS build  → dist/LabelStation_macOS.dmg
LabelStation_mac.spec      PyInstaller spec, macOS
BUILD_EXE_FIRST.bat        Windows build → dist\LabelStation_Windows_Portable.zip
LabelStation.spec          PyInstaller spec, Windows
Start_*.bat, Check_*.bat   Windows startup and DYMO diagnostic scripts
```

Saved data (templates, Link Map, CSV, overrides) lives outside the program, so updating
the app never touches it. See [docs/labels.md](docs/labels.md#where-your-data-lives).

## License

MIT — see [LICENSE](LICENSE).
