"""
template_store.py — manages user-uploaded DYMO templates.

Users can upload their own DYMO Connect .dymo/.label/XML template as long as it
contains the required Label Station placeholder tokens.

Any number of templates are kept under data/templates/saved/, with
data/templates/library.json recording their names and which one is active, so
you can switch between templates (e.g. a big label and a small one) without
uploading again. Older installs that stored a single data/templates/active.dymo
are imported into the library on first use.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Any

REQUIRED_TOKENS = [
    "#fid",
    "#u",
    "#add",
    "#profile",
    "#description",
    "#fixturetype",
    "#link",
]


@dataclass
class TemplateStatus:
    ok: bool
    path: str | None
    name: str
    source: str
    missing_tokens: list[str]
    found_tokens: list[str]
    xml_ok: bool
    xml_error: str | None = None


@dataclass
class SavedTemplate:
    id: str
    name: str
    uploaded_at: str
    active: bool
    ok: bool
    missing_tokens: list[str]


class TemplateStore:
    def __init__(self, default_path: str, template_dir: str):
        self.default_path = default_path
        self.template_dir = template_dir
        self.saved_dir = os.path.join(template_dir, "saved")
        self.library_path = os.path.join(template_dir, "library.json")
        # Pre-library layout, imported on first use.
        self.legacy_path = os.path.join(template_dir, "active.dymo")
        self.legacy_meta_path = os.path.join(template_dir, "active_template.json")
        self._import_legacy_template()

    def _ensure_dir(self) -> None:
        os.makedirs(self.saved_dir, exist_ok=True)

    def _read_json(self, path: str) -> dict[str, Any]:
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _read_library(self) -> dict[str, Any]:
        data = self._read_json(self.library_path)
        items = [i for i in data.get("items", []) if isinstance(i, dict) and i.get("id")]
        return {"active": str(data.get("active") or ""), "items": items}

    def _write_library(self, library: dict[str, Any]) -> None:
        self._ensure_dir()
        tmp = self.library_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(library, f, indent=2, sort_keys=True)
        os.replace(tmp, self.library_path)

    def _import_legacy_template(self) -> None:
        """Move a pre-library active.dymo into the template library."""
        if os.path.exists(self.library_path) or not os.path.exists(self.legacy_path):
            return
        meta = self._read_json(self.legacy_meta_path)
        name = str(meta.get("original_filename") or "active.dymo")
        try:
            self._ensure_dir()
            template_id = self._make_id(name, [])
            shutil.move(self.legacy_path, self._path_for(template_id))
            self._write_library({
                "active": template_id,
                "items": [{
                    "id": template_id,
                    "name": name,
                    "uploaded_at": str(meta.get("uploaded_at") or time.strftime("%Y-%m-%d %H:%M:%S")),
                    "missing_tokens": list(meta.get("missing_tokens") or []),
                    "missing_tokens_allowed": bool(meta.get("missing_tokens_allowed")),
                }],
            })
            if os.path.exists(self.legacy_meta_path):
                os.remove(self.legacy_meta_path)
        except Exception:
            # Leave the legacy file alone; current_path() still falls back to it.
            pass

    def _path_for(self, template_id: str) -> str:
        return os.path.join(self.saved_dir, f"{template_id}.dymo")

    @staticmethod
    def _make_id(name: str, taken: list[str]) -> str:
        base = re.sub(r"\.(dymo|label|xml)$", "", os.path.basename(name or ""), flags=re.I)
        base = re.sub(r"[^A-Za-z0-9_-]+", "_", base).strip("_").lower() or "template"
        template_id = base
        n = 2
        while template_id in taken:
            template_id = f"{base}_{n}"
            n += 1
        return template_id

    def _active_item(self) -> dict[str, Any] | None:
        library = self._read_library()
        for item in library["items"]:
            if item.get("id") == library["active"] and os.path.exists(self._path_for(item["id"])):
                return item
        return None

    def items(self) -> list[SavedTemplate]:
        """Every saved template, newest upload last, for the Template page."""
        library = self._read_library()
        out: list[SavedTemplate] = []
        for item in library["items"]:
            template_id = str(item.get("id"))
            path = self._path_for(template_id)
            if not os.path.exists(path):
                continue
            try:
                with open(path, "r", encoding="utf-8-sig") as f:
                    text = f.read()
                xml_ok, _ = self.validate_xml(text)
                _, missing = self.scan_tokens(text)
            except Exception:
                xml_ok, missing = False, REQUIRED_TOKENS[:]
            out.append(SavedTemplate(
                id=template_id,
                name=str(item.get("name") or template_id),
                uploaded_at=str(item.get("uploaded_at") or ""),
                active=template_id == library["active"],
                ok=xml_ok and not missing,
                missing_tokens=missing,
            ))
        return out

    def activate(self, template_id: str) -> bool:
        library = self._read_library()
        if not any(i.get("id") == template_id for i in library["items"]):
            return False
        if not os.path.exists(self._path_for(template_id)):
            return False
        library["active"] = template_id
        self._write_library(library)
        return True

    def delete(self, template_id: str) -> bool:
        library = self._read_library()
        remaining = [i for i in library["items"] if i.get("id") != template_id]
        if len(remaining) == len(library["items"]):
            return False
        try:
            if os.path.exists(self._path_for(template_id)):
                os.remove(self._path_for(template_id))
        except OSError:
            pass
        if library["active"] == template_id:
            # Fall back to another saved template so printing keeps working.
            library["active"] = str(remaining[0]["id"]) if remaining else ""
        library["items"] = remaining
        self._write_library(library)
        return True

    def path_for_id(self, template_id: str) -> str | None:
        path = self._path_for(template_id)
        if any(i.get("id") == template_id for i in self._read_library()["items"]) and os.path.exists(path):
            return path
        return None

    def name_for_id(self, template_id: str) -> str:
        for item in self._read_library()["items"]:
            if item.get("id") == template_id:
                return str(item.get("name") or template_id)
        return template_id

    def current_path(self) -> str | None:
        item = self._active_item()
        if item:
            return self._path_for(str(item["id"]))
        if os.path.exists(self.legacy_path):
            return self.legacy_path
        if os.path.exists(self.default_path):
            return self.default_path
        return None

    def current_name(self) -> str:
        item = self._active_item()
        if item:
            return str(item.get("name") or item["id"])
        if os.path.exists(self.legacy_path):
            return str(self._read_json(self.legacy_meta_path).get("original_filename") or "active.dymo")
        if os.path.exists(self.default_path):
            return os.path.basename(self.default_path)
        return "No template loaded"

    def source(self) -> str:
        if self._active_item() or os.path.exists(self.legacy_path):
            return "uploaded"
        if os.path.exists(self.default_path):
            return "default"
        return "missing"

    def load(self) -> str:
        path = self.current_path()
        if not path:
            raise FileNotFoundError(
                "No active DYMO template found. Upload a template on the Template page "
                "or put LabelTemplate_2026_Python.dymo next to app.py."
            )
        with open(path, "r", encoding="utf-8-sig") as f:
            return f.read()

    def validate_xml(self, text: str) -> tuple[bool, str | None]:
        # Most DYMO Connect .dymo files are XML. We don't require a specific root
        # because legacy formats vary, but we do catch obvious broken uploads.
        stripped = text.lstrip("\ufeff\r\n\t ")
        if not stripped.startswith("<"):
            return False, "File does not look like XML/DYMO text."
        try:
            ET.fromstring(stripped.encode("utf-8"))
            return True, None
        except Exception as e:
            return False, str(e)

    def scan_tokens(self, text: str) -> tuple[list[str], list[str]]:
        found = [t for t in REQUIRED_TOKENS if t in text]
        missing = [t for t in REQUIRED_TOKENS if t not in text]
        return found, missing

    def validate_text(self, text: str) -> TemplateStatus:
        xml_ok, xml_error = self.validate_xml(text)
        found, missing = self.scan_tokens(text)
        return TemplateStatus(
            ok=xml_ok and not missing,
            path=None,
            name="uploaded file",
            source="upload-check",
            missing_tokens=missing,
            found_tokens=found,
            xml_ok=xml_ok,
            xml_error=xml_error,
        )

    def status(self) -> TemplateStatus:
        path = self.current_path()
        if not path:
            return TemplateStatus(False, None, self.current_name(), self.source(), REQUIRED_TOKENS[:], [], False, "No template file found.")
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                text = f.read()
            xml_ok, xml_error = self.validate_xml(text)
            found, missing = self.scan_tokens(text)
            return TemplateStatus(
                ok=xml_ok and not missing,
                path=path,
                name=self.current_name(),
                source=self.source(),
                missing_tokens=missing,
                found_tokens=found,
                xml_ok=xml_ok,
                xml_error=xml_error,
            )
        except Exception as e:
            return TemplateStatus(False, path, self.current_name(), self.source(), REQUIRED_TOKENS[:], [], False, str(e))

    def save_upload(self, file_bytes: bytes, original_filename: str, allow_missing: bool = False) -> TemplateStatus:
        name = os.path.basename(original_filename or "uploaded_template.dymo")
        if not re.search(r"\.(dymo|label|xml)$", name, re.I):
            raise ValueError("Template file must end in .dymo, .label, or .xml")
        try:
            text = file_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = file_bytes.decode("utf-8", errors="replace")
        status = self.validate_text(text)
        if not status.xml_ok:
            raise ValueError(f"Template is not valid readable DYMO XML: {status.xml_error}")
        if status.missing_tokens and not allow_missing:
            raise ValueError("Template is missing required token(s): " + ", ".join(status.missing_tokens))

        self._ensure_dir()
        library = self._read_library()
        # Uploading the same file name again replaces that saved template
        # instead of filling the library with copies.
        existing = next((i for i in library["items"] if str(i.get("name")) == name), None)
        template_id = str(existing["id"]) if existing else self._make_id(
            name, [str(i.get("id")) for i in library["items"]])

        path = self._path_for(template_id)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)

        entry = {
            "id": template_id,
            "name": name,
            "uploaded_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "missing_tokens_allowed": bool(status.missing_tokens and allow_missing),
            "missing_tokens": status.missing_tokens,
        }
        if existing:
            library["items"] = [entry if str(i.get("id")) == template_id else i for i in library["items"]]
        else:
            library["items"].append(entry)
        library["active"] = template_id
        self._write_library(library)
        return self.status()

    def restore_default(self) -> None:
        """Print from the bundled default template, keeping saved templates."""
        library = self._read_library()
        library["active"] = ""
        self._write_library(library)
        for path in (self.legacy_path, self.legacy_meta_path):
            try:
                if os.path.exists(path):
                    os.remove(path)
            except OSError:
                pass

    def copy_default_to_active(self) -> None:
        if not os.path.exists(self.default_path):
            raise FileNotFoundError("Default template is missing.")
        with open(self.default_path, "rb") as f:
            self.save_upload(f.read(), os.path.basename(self.default_path), allow_missing=True)
