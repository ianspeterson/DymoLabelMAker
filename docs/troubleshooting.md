# Troubleshooting

## The web page does not open

**macOS** — check the **LS** icon is in the menu bar, then open <http://127.0.0.1:5050>.
If the app reports the port is in use, another program holds 5050; quit it or set
`LABEL_PORT` to something else.

**Windows** — check the console window is still running, then open
<http://127.0.0.1:5000>. Use plain HTTP, not HTTPS.

## grandMA3 cannot reach Label Station

- Console and computer must be on the same network.
- Use an address from the Status page, with the right port (5050 on Mac, 5000 on Windows).
- On Windows, check Windows Firewall for inbound connections to the port.
- On macOS, answer **Allow** when asked about incoming network connections.
- onPC on the same machine can use `127.0.0.1`.
- `POST /ma-test` proves the connection without needing a template or printer.

## DYMO Connect prints, but Label Station does not

DYMO Connect's own printing and its local Web API are separate services. Label Station
uses the Web API on port 41951.

**macOS** — menu bar → **DYMO Diagnostics**. Label Station restarts the Mac web service
automatically when it is missing or stuck, which takes a few seconds. See
[mac.md](mac.md#dymo-on-mac) for the two known faults in DYMO's 1.4.x service.

**Windows** — run `Check_DYMO_Service.bat`. If port 41951 is held by an unhealthy
process, restart DYMO Connect or `DYMO.WebApi.Win.Host.exe`.

Either way, a healthy service answers
<https://127.0.0.1:41951/DYMO/DLS/Printing/GetPrinters> with XML naming the printer.

## "Invalid label file" when printing

The DYMO service rejected the template, usually because it was saved by a newer DYMO
Connect than the one installed — for example `The element 'DYMOLabel' has invalid child
element 'HasFixedLength'`.

Update DYMO Connect on the printing machine, or open the template in the local DYMO
Connect, save it again, and upload that copy on the **Template** page.

## The wrong printer is used

With several LabelWriter drivers installed, Label Station picks the one DYMO reports as
connected, falling back to the first listed. Check the name under **DYMO Diagnostics**.

## Template missing

Open **Template** and upload a DYMO template containing all the required tokens, or use
the bundled default.

## CSV mapping needs setup

Open **Patch CSV**, check the detected headers, map the required fields and save.

## Wrong range

Discard the review batch and send or build a new one. A newer batch always replaces the
previous pending batch.

## Labels print "Fixture 702" instead of a fixture name

The MA plugin is an older version. Use
`LabelStation_PrintFromPatch_V4_9_ObjectList.lua` — see
[grandma3.md](grandma3.md#fixture-name-on-the-label).

## Where to look next

- macOS log: `~/Library/Logs/Label Station/labelstation.log` (menu bar → **Show Log**).
- Windows: the console window.
- Status page: DYMO state, active template, Link Map count and the last request received.
- `/api/dymo-debug` returns the full DYMO diagnostic as text.
