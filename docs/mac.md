# Label Station on macOS

## Requirements

- A Mac with Apple Silicon (M1 or newer). Intel Macs are not supported.
- DYMO Connect for Mac, with a LabelWriter that already prints from DYMO Connect.
- For grandMA3 mode: a console or onPC on the same network.

## Install

1. Open `LabelStation_macOS.dmg`.
2. Drag **Label Station** onto **Applications**.
3. The `grandMA3 Plugins` folder in the DMG holds the MA plugin files.

The app is not notarized by Apple, so the first launch may report that macOS cannot verify
it. Open **System Settings → Privacy & Security**, scroll down and click **Open Anyway**.
This is needed once per machine.

## Using it

Open **Label Station** from Applications. There is no Terminal window and no Dock icon.
The browser opens at <http://127.0.0.1:5050> and an **LS** icon appears in the menu bar:

| Menu item | What it does |
| --- | --- |
| **Open Label Station** | Opens the web page. Opening the app again from Finder does the same. |
| **grandMA3 server address** | This Mac's addresses. Click one to copy it for the MA plugin. |
| **Simulate Mode (no printing)** | Dry run. Resets to real printing every time the app starts. |
| **DYMO Diagnostics** | The same report as `Check_DYMO_Service.bat` on Windows. |
| **Show Data Folder** | Opens the folder holding templates, Link Map and overrides. |
| **Show Log** | Opens `~/Library/Logs/Label Station/labelstation.log`. |
| **Quit Label Station** | Stops the server. Closing the browser tab does not. |

If macOS asks whether Label Station may accept incoming network connections, click
**Allow**, otherwise a grandMA3 console cannot reach it.

## Port 5050

macOS reserves port 5000 for the AirPlay Receiver, so the Mac build listens on **5050**.
In the MA plugin enter the Mac as `192.168.x.x:5050`; onPC on the same Mac can use
`127.0.0.1:5050`. Set the `LABEL_PORT` environment variable to use a different port.

## DYMO on Mac

DYMO Connect for Mac runs its own background web service, `DYMO.WebApi.Mac.Host.app`,
started by a LaunchAgent. Label Station restarts it through `launchctl` if it is missing or
has stopped responding.

Version 1.4.x of that service has two faults that Label Station works around:

- **It crashes when two requests arrive at once.** Label Station serializes every request,
  so a print and a status poll can never overlap.
- **It stops responding after roughly 190 connections** and does not recover on its own.
  Label Station restarts it every 150 connections. That pause takes a few seconds and can
  land in the middle of a long print run.

DYMO status on the Status page can therefore lag by up to 20 seconds; the result is cached
so that page polling does not wear the service out.

## Where your data lives

`~/Library/Application Support/Label Station/data` — use **Show Data Folder** to open it.
It holds saved templates, the Link Map, the active CSV and its column mapping, and
remembered fixture/profile overrides. Updating the app never touches it.

To move a Windows setup across: quit Label Station, copy the contents of the Windows
`data` folder into that folder, then open the app again.

## Building the app

On an Apple Silicon Mac with Python 3 from [python.org](https://www.python.org/downloads/macos/):

```bash
./build_mac.sh
```

It creates its own `.venv-mac`, installs `requirements.txt`, `requirements-build.txt` and
`requirements-mac.txt`, runs PyInstaller against `LabelStation_mac.spec`, and produces:

- `dist/Label Station.app`
- `dist/LabelStation_macOS.dmg` — the drag-to-Applications installer to hand out

The Mac build entry point is `mac_app.py`, which runs the same Flask app from `app.py`
inside a menu bar application.

### Code signing

The build is ad-hoc signed, which is why other Macs show the "cannot verify" warning. To
sign with an Apple Developer ID, set the identity before building and notarize afterwards:

```bash
CODESIGN_IDENTITY="Developer ID Application: Your Name (TEAMID)" ./build_mac.sh
xcrun notarytool submit dist/LabelStation_macOS.dmg --keychain-profile "AC_PASSWORD" --wait
xcrun stapler staple dist/LabelStation_macOS.dmg
```
