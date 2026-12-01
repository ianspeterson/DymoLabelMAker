"""
dymo_print.py — the ONLY hardware-dependent module.

Talks to the DYMO Connect web service running on localhost (port 41951). The
Windows release defaults to real printing. Set DYMO_SIMULATE=1 only when you
intentionally want to test without sending labels to the printer.

V2 DYMO notes:
- Some DYMO Connect installs respond on https://127.0.0.1, others are happier
  with localhost, and a few older/local-service variants respond over http.
- This module probes several local endpoints and remembers the one that works.
- It also uses Connection: close because the DYMO local service can be picky
  about keep-alive connections.
"""

from __future__ import annotations

import os
import re
import sys
import time
import socket
import subprocess
import threading
from pathlib import Path
from typing import Any
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Optional override for weird installs:
#   set DYMO_BASE_URL=https://localhost:41951/DYMO/DLS/Printing
DYMO_BASE_OVERRIDE = os.environ.get("DYMO_BASE_URL", "").strip().rstrip("/")

_DYMO_CANDIDATE_BASES = [
    "https://127.0.0.1:41951/DYMO/DLS/Printing",
    "https://localhost:41951/DYMO/DLS/Printing",
    "http://127.0.0.1:41951/DYMO/DLS/Printing",
    "http://localhost:41951/DYMO/DLS/Printing",
]

# Default to real printing for the packaged Label Station release.
# Use DYMO_SIMULATE=1 only for dry-run testing.
SIMULATE = os.environ.get("DYMO_SIMULATE", "0") != "0"

_WORKING_BASE: str | None = None
_LAST_DIAGNOSTIC: list[str] = []

# DYMO Connect for Mac's web service (1.4.x) crashes when it receives two
# requests at once (e.g. a print while the status page polls), and does not
# restart on its own. Every request to it goes through this lock.
_DYMO_IO_LOCK = threading.Lock()

# The same Mac service also stops answering for good after ~190 connections
# (keep-alive doesn't help; it hangs on those too). On macOS, Label Station
# counts its own connections and restarts the service before that point.
_MAC_RECYCLE_AFTER_CONNECTIONS = 150
_MAC_DYMO_AGENT = f"gui/{os.getuid()}/com.dymo.dcd.webservice" if sys.platform == "darwin" else ""
_connections_since_restart = 0

# The status page polls every few seconds from every open tab. Answer those
# from a short cache so the polling itself doesn't wear the service out.
_ALIVE_CACHE_SECONDS = 20.0
_alive_cache: tuple[float, bool] = (0.0, False)
_ALIVE_LOCK = threading.Lock()

_DYMO_HOST_PROCESS = None
_LAST_AUTOSTART_MESSAGE = "Not checked yet"
# The status page polls every few seconds; don't relaunch/restart the host
# again while a previous launch may still be starting up.
_RELAUNCH_COOLDOWN_SECONDS = 30.0
_LAST_LAUNCH_AT = 0.0
_LAUNCH_LOCK = threading.Lock()
_HOST_NAME = "DYMO.WebApi.Mac.Host.app" if sys.platform == "darwin" else "DYMO.WebApi.Win.Host.exe"


def _dymo_host_candidates() -> list[str]:
    """Return likely DYMO Web API host locations on Windows."""
    candidates: list[str] = []
    env_override = os.environ.get("DYMO_WEBAPI_EXE", "").strip()
    if env_override:
        candidates.append(env_override)

    for env_name in ("ProgramFiles(x86)", "ProgramFiles"):
        root = os.environ.get(env_name, "").strip()
        if root:
            candidates.append(os.path.join(root, "DYMO", "DYMO Connect", "DYMO.WebApi.Win.Host.exe"))

    # Explicit fallbacks cover normal Windows installs even if env vars are unusual.
    candidates += [
        r"C:\Program Files (x86)\DYMO\DYMO Connect\DYMO.WebApi.Win.Host.exe",
        r"C:\Program Files\DYMO\DYMO Connect\DYMO.WebApi.Win.Host.exe",
    ]
    out=[]
    for c in candidates:
        if c and c not in out:
            out.append(c)
    return out


def _mac_host_candidates() -> list[str]:
    """Return likely DYMO Web API host app locations on macOS.

    DYMO Connect for Mac installs DYMO.WebApi.Mac.Host.app plus a LaunchAgent
    that normally starts it at login.
    """
    candidates: list[str] = []
    env_override = os.environ.get("DYMO_WEBAPI_APP", "").strip()
    if env_override:
        candidates.append(env_override)
    candidates += [
        "/Applications/DYMO.WebApi.Mac.Host.app",
        os.path.expanduser("~/Applications/DYMO.WebApi.Mac.Host.app"),
    ]
    out = []
    for c in candidates:
        if c and c not in out:
            out.append(c)
    return out


def _host_candidates() -> list[str]:
    if sys.platform == "darwin":
        return _mac_host_candidates()
    return _dymo_host_candidates()


def _launch_dymo_host(host: str):
    """Start the DYMO Web API host found at `host` without showing a window."""
    if sys.platform == "darwin":
        # DYMO's LaunchAgent starts the host at login. Restarting it through
        # launchd also recovers a host that is still running after its web
        # server process has exited, which `open` would leave as-is.
        if _kickstart_mac_agent():
            return None
        # -g: don't bring to front, -j: launch hidden.
        return subprocess.Popen(
            ["open", "-g", "-j", host],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.Popen(
        [host],
        cwd=os.path.dirname(host),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )


def _kickstart_mac_agent() -> bool:
    """(Re)start DYMO's web service through its LaunchAgent."""
    global _connections_since_restart
    kick = subprocess.run(["launchctl", "kickstart", "-k", _MAC_DYMO_AGENT],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if kick.returncode != 0:
        return False
    _connections_since_restart = 0
    return True


def _restart_mac_service_locked(reason: str) -> bool:
    """Restart DYMO's Mac web service and wait until it answers again.

    The caller must hold _DYMO_IO_LOCK.
    """
    global _LAST_LAUNCH_AT, _WORKING_BASE, _connections_since_restart
    print(f"[DYMO] Restarting DYMO web service: {reason}")
    if not _kickstart_mac_agent():
        return False
    _LAST_LAUNCH_AT = time.time()
    _WORKING_BASE = None
    url = f"{_candidate_bases()[0]}/StatusConnected"
    deadline = time.time() + 15
    while time.time() < deadline:
        time.sleep(0.5)
        if not _port_open():
            continue
        _connections_since_restart += 1
        try:
            if requests.get(url, verify=False, timeout=3, headers=_headers()).status_code == 200:
                return True
        except requests.exceptions.RequestException:
            pass
    return False


def _port_open(host: str = "127.0.0.1", port: int = 41951, timeout: float = 0.35) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def ensure_dymo_service(wait_seconds: float = 8.0) -> tuple[bool, str]:
    """Ensure the DYMO Web API host is running and responsive.

    Safe to call repeatedly. If the API already responds, nothing is launched.
    If port 41951 is absent, the normal DYMO Web API host is launched
    (DYMO.WebApi.Win.Host.exe on Windows, DYMO.WebApi.Mac.Host.app on macOS).
    """
    global _DYMO_HOST_PROCESS, _LAST_AUTOSTART_MESSAGE, _WORKING_BASE, _LAST_LAUNCH_AT

    if SIMULATE:
        _LAST_AUTOSTART_MESSAGE = "Simulate mode"
        return True, _LAST_AUTOSTART_MESSAGE

    # First try the API itself; this catches an already-running healthy host.
    try:
        r = _request("GET", "GetPrinters", timeout=3)
        if r.status_code == 200:
            _LAST_AUTOSTART_MESSAGE = "DYMO Web API already running"
            return True, _LAST_AUTOSTART_MESSAGE
    except Exception:
        pass

    # If something is listening but unhealthy, don't spawn a competing copy.
    if _port_open():
        _LAST_AUTOSTART_MESSAGE = (
            "Port 41951 is already in use, but the DYMO Web API is not responding. "
            f"Close/restart DYMO Connect or {_HOST_NAME}."
        )
        return False, _LAST_AUTOSTART_MESSAGE

    if os.name != "nt" and sys.platform != "darwin":
        _LAST_AUTOSTART_MESSAGE = "DYMO Web API auto-start is supported on Windows and macOS only"
        return False, _LAST_AUTOSTART_MESSAGE

    exe = next((c for c in _host_candidates() if os.path.exists(c)), None)
    if not exe:
        env_name = "DYMO_WEBAPI_APP" if sys.platform == "darwin" else "DYMO_WEBAPI_EXE"
        _LAST_AUTOSTART_MESSAGE = (
            f"DYMO Web API host was not found. Install DYMO Connect, or set {env_name} "
            f"to the full path of {_HOST_NAME}."
        )
        return False, _LAST_AUTOSTART_MESSAGE

    with _LAUNCH_LOCK:
        if time.time() - _LAST_LAUNCH_AT >= _RELAUNCH_COOLDOWN_SECONDS:
            try:
                _DYMO_HOST_PROCESS = _launch_dymo_host(exe)
                _LAST_LAUNCH_AT = time.time()
            except Exception as e:
                _LAST_AUTOSTART_MESSAGE = f"Could not start DYMO Web API host: {e}"
                return False, _LAST_AUTOSTART_MESSAGE

    deadline = time.time() + max(1.0, wait_seconds)
    last_error = ""
    while time.time() < deadline:
        time.sleep(0.35)
        try:
            # Clear stale remembered base and verify with the endpoint that proved reliable.
            _WORKING_BASE = None
            r = _request("GET", "GetPrinters", timeout=2)
            if r.status_code == 200:
                _LAST_AUTOSTART_MESSAGE = f"Started DYMO Web API automatically: {exe}"
                return True, _LAST_AUTOSTART_MESSAGE
            last_error = f"HTTP {r.status_code}"
        except Exception as e:
            last_error = str(e)

    _LAST_AUTOSTART_MESSAGE = f"Started {exe}, but DYMO Web API did not become ready: {last_error}"
    return False, _LAST_AUTOSTART_MESSAGE


def autostart_status() -> str:
    return _LAST_AUTOSTART_MESSAGE


class PrinterError(RuntimeError):
    pass


def _headers() -> dict[str, str]:
    return {
        "User-Agent": "LabelStation/1.0",
        "Connection": "close",
    }


def _candidate_bases() -> list[str]:
    bases = []
    for b in ([DYMO_BASE_OVERRIDE] if DYMO_BASE_OVERRIDE else []) + _DYMO_CANDIDATE_BASES:
        b = (b or "").strip().rstrip("/")
        if b and b not in bases:
            bases.append(b)
    # Try the last known working base first.
    if _WORKING_BASE and _WORKING_BASE in bases:
        bases.remove(_WORKING_BASE)
        bases.insert(0, _WORKING_BASE)
    return bases


def _request(method: str, endpoint: str, **kwargs) -> requests.Response:
    """Request a DYMO endpoint, trying localhost/127.0.0.1 and http/https."""
    global _WORKING_BASE, _LAST_DIAGNOSTIC, _connections_since_restart
    diagnostics: list[str] = []
    endpoint = endpoint.lstrip("/")
    last_exc: Exception | None = None
    timeout = kwargs.pop("timeout", 7)
    headers = kwargs.pop("headers", {}) or {}
    merged_headers = _headers()
    merged_headers.update(headers)
    mac = sys.platform == "darwin"

    for attempt in (1, 2):
        stuck = False
        for base in _candidate_bases():
            url = f"{base}/{endpoint}"
            try:
                with _DYMO_IO_LOCK:
                    if mac and _connections_since_restart >= _MAC_RECYCLE_AFTER_CONNECTIONS:
                        _restart_mac_service_locked(
                            f"routine restart after {_connections_since_restart} connections")
                    _connections_since_restart += 1
                    r = requests.request(method, url, verify=False, timeout=timeout,
                                         headers=merged_headers, **kwargs)
                diagnostics.append(f"{method} {url} -> HTTP {r.status_code}")
                # A non-200 response is still a successfully reached DYMO service.
                _WORKING_BASE = base
                _LAST_DIAGNOSTIC = diagnostics
                return r
            except requests.exceptions.RequestException as e:
                last_exc = e
                diagnostics.append(f"{method} {url} -> {type(e).__name__}: {e}")
                if mac and isinstance(e, requests.exceptions.Timeout):
                    # Connected but never answered: the other addresses reach
                    # the same stuck service, so don't wait on each of them.
                    stuck = True
                    break
        if not (stuck and attempt == 1):
            break
        # Restart the stuck Mac service once and retry, unless it was just restarted.
        with _DYMO_IO_LOCK:
            if time.time() - _LAST_LAUNCH_AT < _RELAUNCH_COOLDOWN_SECONDS:
                break
            if not _restart_mac_service_locked("not responding"):
                break

    _LAST_DIAGNOSTIC = diagnostics
    detail = " | ".join(diagnostics) if diagnostics else str(last_exc)
    raise PrinterError(f"Could not reach DYMO service. Tried: {detail}")


def service_alive() -> bool:
    global _alive_cache
    if SIMULATE:
        return True
    with _ALIVE_LOCK:
        checked_at, alive = _alive_cache
        if time.time() - checked_at >= _ALIVE_CACHE_SECONDS:
            alive = _check_service_alive()
            _alive_cache = (time.time(), alive)
        return alive


def _check_service_alive() -> bool:
    ok, _ = ensure_dymo_service(wait_seconds=5)
    if not ok:
        return False
    try:
        r = _request("GET", "StatusConnected", timeout=5)
        text = (r.text or "").strip().lower()
        return r.status_code == 200 and (text in ("true", "1") or "true" in text)
    except Exception:
        # GetPrinters may work even when a DYMO build handles StatusConnected oddly.
        try:
            return _request("GET", "GetPrinters", timeout=5).status_code == 200
        except Exception:
            return False


def get_printer_name() -> str | None:
    if SIMULATE:
        return "SIMULATED-LabelWriter"
    ok, message = ensure_dymo_service(wait_seconds=8)
    if not ok:
        raise PrinterError(message)
    r = _request("GET", "GetPrinters", timeout=7)
    if r.status_code != 200:
        raise PrinterError(f"GetPrinters returned HTTP {r.status_code}: {r.text[:300]}")
    # Several LabelWriter drivers can be installed at once (e.g. "550" and
    # "550 Turbo"); prefer the one DYMO reports as actually connected.
    for block in re.findall(r"<(\w*Printer)>(.*?)</\1>", r.text, flags=re.S):
        name = re.search(r"<Name>(.*?)</Name>", block[1], flags=re.S)
        if name and name.group(1).strip() and re.search(r"<IsConnected>\s*True\s*</IsConnected>", block[1], flags=re.I):
            return name.group(1).strip()
    names = re.findall(r"<Name>(.*?)</Name>", r.text, flags=re.S)
    names = [n.strip() for n in names if n.strip()]
    return names[0] if names else None


def print_label_xml(label_xml: str, printer_name: str | None = None,
                    copies: int = 1) -> None:
    """
    Print one filled label. Raises PrinterError on failure.
    In SIMULATE mode this just returns successfully.
    """
    if SIMULATE:
        fid = _peek_fid(label_xml)
        print(f"[SIMULATE] would print label (fid={fid}, copies={copies})")
        return

    if printer_name is None:
        printer_name = get_printer_name()
    if not printer_name:
        raise PrinterError("No DYMO printer found. DYMO service responded, but GetPrinters returned no <Name> entries.")

    print_params_xml = (
        "<LabelWriterPrintParams>"
        f"<Copies>{copies}</Copies>"
        "<PrintQuality>Auto</PrintQuality>"
        "</LabelWriterPrintParams>"
    )
    payload = {
        "printerName": printer_name,
        "printParamsXml": print_params_xml,
        "labelXml": label_xml,
        "labelSetXml": "",
    }
    r = _request("POST", "PrintLabel", data=payload, timeout=20)
    if r.status_code != 200:
        raise PrinterError(f"PrintLabel HTTP {r.status_code}: {r.text[:500]}")


def diagnostic_report() -> str:
    """Return a human-readable DYMO service diagnostic report."""
    global _connections_since_restart
    lines: list[str] = []
    lines.append("DYMO diagnostic")
    lines.append(f"SIMULATE = {SIMULATE}")
    lines.append(f"DYMO_BASE_URL override = {DYMO_BASE_OVERRIDE or '(none)'}")
    lines.append(f"Auto-start status = {_LAST_AUTOSTART_MESSAGE}")
    if os.name == "nt" or sys.platform == "darwin":
        lines.append("Web API host candidates:")
        for c in _host_candidates():
            lines.append(f"  {'FOUND' if os.path.exists(c) else 'missing'}: {c}")
    if SIMULATE:
        lines.append("Simulate mode is on, so no real DYMO service check was performed.")
        return "\n".join(lines)

    for endpoint in ("StatusConnected", "GetPrinters"):
        lines.append("")
        lines.append(f"Endpoint: {endpoint}")
        for base in _candidate_bases():
            url = f"{base}/{endpoint}"
            try:
                with _DYMO_IO_LOCK:
                    _connections_since_restart += 1
                    r = requests.get(url, verify=False, timeout=7, headers=_headers())
                body = (r.text or "").strip().replace("\r", " ").replace("\n", " ")
                if len(body) > 600:
                    body = body[:600] + "..."
                lines.append(f"  {url}")
                lines.append(f"    HTTP {r.status_code}")
                lines.append(f"    Body: {body or '(empty)'}")
                if endpoint == "GetPrinters" and r.status_code == 200:
                    names = re.findall(r"<Name>(.*?)</Name>", r.text, flags=re.S)
                    lines.append(f"    Parsed names: {', '.join(n.strip() for n in names) or '(none)'}")
            except Exception as e:
                lines.append(f"  {url}")
                lines.append(f"    {type(e).__name__}: {e}")

    lines.append("")
    try:
        name = get_printer_name()
        lines.append(f"Selected printer: {name or '(none)'}")
        lines.append(f"Working DYMO base: {_WORKING_BASE or '(none)'}")
    except Exception as e:
        lines.append(f"Selected printer failed: {e}")
    return "\n".join(lines)


def _peek_fid(label_xml: str) -> str:
    # best-effort: the FID is the big text object; just grab first short <Text>
    for t in re.findall(r"<Text>(.*?)</Text>", label_xml, re.S):
        t = t.strip()
        if t.isdigit():
            return t
    return "?"


if __name__ == "__main__":
    print(diagnostic_report())
