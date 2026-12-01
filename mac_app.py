"""
mac_app.py — macOS menu bar launcher for Label Station.

The Windows build runs app.py in a Command Prompt window. A Mac .app has no
console, so this runs the same Flask app in a background thread and adds an
"LS" menu to the menu bar for opening the website, copying the grandMA3 server
address, toggling simulate mode, and quitting.

Run from source with:  python3 mac_app.py   (needs `pip install rumps`)
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import threading
import webbrowser

# A double-clicked .app has no terminal. Send print() and server errors to a
# log file (menu: Show Log) before anything else starts writing output.
LOG_DIR = os.path.expanduser("~/Library/Logs/Label Station")
LOG_PATH = os.path.join(LOG_DIR, "labelstation.log")
if getattr(sys, "frozen", False):
    os.makedirs(LOG_DIR, exist_ok=True)
    sys.stdout = sys.stderr = open(LOG_PATH, "w", buffering=1, encoding="utf-8")
    # Keep the log to errors; the status page polls every few seconds.
    logging.getLogger("werkzeug").setLevel(logging.WARNING)

import requests
import rumps
from AppKit import NSApplication
from PyObjCTools import AppHelper
from werkzeug.serving import make_server

import app as label_station
import dymo_print

PORT = label_station.PORT
LOCAL_URL = f"http://127.0.0.1:{PORT}"
MENUBAR_ICON = os.path.join(label_station.RESOURCE_DIR, "assets", "menubar_icon.png")


def open_site(path: str = "/") -> None:
    webbrowser.open(LOCAL_URL + path)


class _AppDelegate(rumps.rumps.NSApp):
    """rumps' NSApplication delegate, plus: opening the app again while it is
    already running (Finder, Spotlight, Launchpad) opens the website."""

    def applicationShouldHandleReopen_hasVisibleWindows_(self, _app, _flag):
        open_site()
        return True


rumps.rumps.NSApp = _AppDelegate


class LabelStationMenu(rumps.App):
    def __init__(self, server):
        super().__init__("Label Station", icon=MENUBAR_ICON, template=True, quit_button=None)
        self.server = server
        self.address_titles: list[str] = []
        self.simulate_item = rumps.MenuItem("Simulate Mode (no printing)", callback=self.toggle_simulate)
        self.simulate_item.state = dymo_print.SIMULATE
        self.menu = [
            rumps.MenuItem("Open Label Station", callback=lambda _: open_site(), key="o"),
            None,
            rumps.MenuItem("grandMA3 server address (click to copy):"),
            None,
            self.simulate_item,
            rumps.MenuItem("DYMO Diagnostics", callback=lambda _: open_site("/api/dymo-debug")),
            rumps.MenuItem("Show Data Folder", callback=self.show_data_folder),
            rumps.MenuItem("Show Log", callback=self.show_log),
            None,
            rumps.MenuItem("Quit Label Station", callback=self.quit, key="q"),
        ]
        self.refresh_addresses(None)
        # Pick up Wi-Fi/Ethernet changes while the app is running.
        self.address_timer = rumps.Timer(self.refresh_addresses, 15)
        self.address_timer.start()

    def refresh_addresses(self, _timer) -> None:
        ips = label_station._local_ipv4_addresses()
        # Network addresses first; loopback only works for MA onPC on this Mac.
        ips = [ip for ip in ips if ip != "127.0.0.1"] + ["127.0.0.1"]
        titles = [f"    {ip}:{PORT}" + ("  (MA onPC on this Mac)" if ip == "127.0.0.1" else "")
                  for ip in ips]
        if titles == self.address_titles:
            return
        for title in self.address_titles:
            del self.menu[title]
        previous = "grandMA3 server address (click to copy):"
        for ip, title in zip(ips, titles):
            self.menu.insert_after(previous, rumps.MenuItem(title, callback=self._copier(f"{ip}:{PORT}")))
            previous = title
        self.address_titles = titles

    def _copier(self, text: str):
        def copy(_sender):
            subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=False)
            # Brief "Copied" next to the menu bar icon as confirmation.
            self.title = "Copied"
            AppHelper.callLater(1.5, setattr, self, "title", None)
        return copy

    def toggle_simulate(self, sender) -> None:
        dymo_print.SIMULATE = not dymo_print.SIMULATE
        sender.state = dymo_print.SIMULATE
        print(f"SIMULATE = {dymo_print.SIMULATE}")

    def show_data_folder(self, _sender) -> None:
        os.makedirs(label_station.DATA_DIR, exist_ok=True)
        subprocess.run(["open", label_station.DATA_DIR], check=False)

    def show_log(self, _sender) -> None:
        if os.path.exists(LOG_PATH):
            subprocess.run(["open", "-e", LOG_PATH], check=False)
        else:
            rumps.alert("Label Station", "No log file yet. Logs are written when running as the Label Station app.")

    def quit(self, _sender) -> None:
        threading.Thread(target=self.server.shutdown, daemon=True).start()
        rumps.quit_application()


def _label_station_running() -> bool:
    try:
        r = requests.get(f"{LOCAL_URL}/ma-test", timeout=2)
        return r.ok and "Label Station" in r.text
    except requests.RequestException:
        return False


def _startup() -> None:
    open_site()
    label_station.print_startup_info()


def main() -> None:
    try:
        server = make_server("0.0.0.0", PORT, label_station.app, threaded=True)
    except OSError as e:
        if _label_station_running():
            # Another copy is already serving; just show it.
            open_site()
            return
        NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        rumps.alert(
            title="Label Station can't start",
            message=(f"Port {PORT} is already in use by another program.\n\n{e}\n\n"
                     "Quit that program and open Label Station again."),
        )
        return

    threading.Thread(target=server.serve_forever, daemon=True).start()
    threading.Thread(target=_startup, daemon=True).start()
    LabelStationMenu(server).run()


if __name__ == "__main__":
    main()
