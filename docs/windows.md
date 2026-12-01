# Label Station on Windows

## Requirements

- Windows 10 or Windows 11.
- DYMO Connect, with a LabelWriter that already prints from DYMO Connect.
- For grandMA3 mode: a console or onPC on the same network.

## Install and run

Unzip `LabelStation_Windows_Portable.zip` anywhere, then run:

```
Start_LabelStation_Real_Print.bat
```

Leave the console window open while using Label Station. The browser opens at
<http://127.0.0.1:5000> (plain HTTP — not HTTPS).

The server listens on every active IPv4 adapter; the Status page lists the addresses a
grandMA3 console can use. If the console cannot reach the PC, check Windows Firewall.

| Script | Purpose |
| --- | --- |
| `Start_LabelStation_Real_Print.bat` | Normal use: real printing. |
| `Start_LabelStation_Simulate.bat` | Dry run: fills templates but prints nothing. |
| `Check_DYMO_Service.bat` | DYMO Web API diagnostic report. |
| `Run_Source_Real_Print.bat` | Runs `app.py` from source instead of the EXE. |
| `BUILD_EXE_FIRST.bat` | Builds the EXE and the portable ZIP. |

## DYMO Web API

Label Station talks to the DYMO Connect local Web API on port 41951, not to the printer.
Some installs do not start `DYMO.WebApi.Win.Host.exe` on their own, so Label Station looks
for it and launches it when port 41951 is free:

```
C:\Program Files (x86)\DYMO\DYMO Connect\DYMO.WebApi.Win.Host.exe
C:\Program Files\DYMO\DYMO Connect\DYMO.WebApi.Win.Host.exe
```

Set `DYMO_WEBAPI_EXE` to point at it if yours lives elsewhere. A healthy service answers
<https://127.0.0.1:41951/DYMO/DLS/Printing/GetPrinters> with XML naming the printer.

## Where your data lives

The `data` folder next to `LabelStation.exe`, holding saved templates, the Link Map, the
active CSV and its column mapping, and remembered fixture/profile overrides. Back it up to
move a setup to another computer.

## Building the EXE

On a Windows PC with Python 3 installed (tick **Add python.exe to PATH** in the installer):

```
BUILD_EXE_FIRST.bat
```

It creates a `.venv`, installs `requirements.txt` and `requirements-build.txt`, runs
PyInstaller against `LabelStation.spec`, and produces:

- `dist\LabelStation\LabelStation.exe`
- `dist\LabelStation_Windows_Portable.zip` — the package to hand out

Hand out the portable ZIP rather than the bare EXE: the folder also carries the web assets,
MA plugin files, startup scripts and writable data storage.

The Windows build entry point is `app.py`. The macOS build wraps the same app in
`mac_app.py`; see [mac.md](mac.md#building-the-app).

## Environment variables

Both platforms read the same settings. The `.bat` files set the first three.

| Variable | Default | Effect |
| --- | --- | --- |
| `DYMO_SIMULATE` | `0` | `1` fills templates but never prints. |
| `LABEL_AUTO_PRINT` | `0` | `1` prints without the review screen when nothing needs fixing. |
| `LABEL_OPEN_BROWSER` | `1` | `0` stops it opening the review page for an incoming job. |
| `LABEL_PORT` | `5000` (`5050` on macOS) | Port to listen on. |
| `LABEL_DATA_DIR` | platform default | Where saved data is written. |
| `LABEL_PENDING_TTL` | `7200` | Seconds a pending review batch is kept. |
| `LABEL_STATION_TOKEN` | unset | If set, `/print` and `/ma-test` require the `X-Label-Station-Token` header. |
| `LABEL_ALLOWED_IPS` | unset | Comma-separated list of IPs allowed to POST. |
| `DYMO_WEBAPI_EXE` | unset | Full path to `DYMO.WebApi.Win.Host.exe` (Windows). |
| `DYMO_WEBAPI_APP` | unset | Full path to `DYMO.WebApi.Mac.Host.app` (macOS). |
| `DYMO_BASE_URL` | unset | Override the DYMO service base URL. |
