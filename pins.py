# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""Saved pins (places of interest): data model and storage. No QGIS dependency (testable anywhere).

Pins are stored in a small JSON file in the user's own QGIS profile. They never leave the computer and are never part of
the usage statistics. Coordinates are kept with their CRS (the geocoder works in EPSG:25831).
"""
import datetime
import json
import math
import os
import re
import tempfile
import uuid
from collections import namedtuple

FILE_VERSION = 1
MAX_PINS = 500
NAME_MAX = 60
PLACE_MAX = 200
LABEL_MAX = 24           # characters drawn above the pin on the map
CRS_RE = re.compile(r"^EPSG:[0-9]{4,6}$")

Location = namedtuple("Location", "x y crs place")      # a place waiting to be saved as a pin


class PinError(ValueError):
    """The pin cannot be saved; ``str(exc)`` is a key of ``i18n.STRINGS`` explaining why."""


class Pin(object):
    def __init__(self, pin_id, name, x, y, crs, place="", created=""):
        self.id, self.name, self.x, self.y, self.crs, self.place, self.created = pin_id, name, x, y, crs, place, created

    def as_dict(self):
        return {"id": self.id, "name": self.name, "x": self.x, "y": self.y, "crs": self.crs,
                "place": self.place, "created": self.created}


def clean_text(text, limit):
    """No control characters, single spaces, trimmed, cut to ``limit``."""
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", str(text or ""))
    return re.sub(r"\s+", " ", text).strip()[:limit]


def clean_name(name):
    """Valid pin name or PinError('pin_err_name')."""
    name = clean_text(name, NAME_MAX + 1)
    if not name or len(name) > NAME_MAX:
        raise PinError("pin_err_name")
    return name


def short_label(name, limit=LABEL_MAX):
    """Text drawn above the pin on the map: long names are shortened with an ellipsis."""
    name = clean_text(name, 1000)
    return name if len(name) <= limit else name[:limit - 1].rstrip() + "…"


def _valid_point(x, y, crs):
    try:
        x, y = float(x), float(y)
    except (TypeError, ValueError):
        return False
    in_range = math.isfinite(x) and math.isfinite(y) and abs(x) < 1e9 and abs(y) < 1e9
    return in_range and bool(CRS_RE.match(str(crs or "")))


class PinStore(object):
    """List of pins saved in ``path``. Every change is written at once (atomically)."""

    def __init__(self, path):
        self.path = path
        self.pins = []
        self.recovered = False       # True if the file was unreadable and a copy was kept
        self.load()

    # -- reading -------------------------------------------------------------
    def load(self):
        self.pins = []
        self.recovered = False
        if not os.path.isfile(self.path):
            return
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            raw = data["pins"]
            if not isinstance(raw, list):
                raise ValueError("pins is not a list")
        except (OSError, ValueError, KeyError, TypeError):
            self._keep_bad_copy()
            return
        for item in raw:
            try:
                name = clean_name(item["name"])
                if not _valid_point(item["x"], item["y"], item["crs"]):
                    continue
                place = clean_text(item.get("place", ""), PLACE_MAX)
                created = clean_text(item.get("created", ""), 10)
                self.pins.append(Pin(str(item["id"])[:40], name, float(item["x"]), float(item["y"]), item["crs"],
                                     place, created))
            except (KeyError, TypeError, PinError):
                continue          # a damaged entry is skipped, the others are kept
        del self.pins[MAX_PINS:]

    def _keep_bad_copy(self):
        self.recovered = True
        try:
            os.replace(self.path, self.path + ".bad")
        except OSError:
            pass

    # -- changes -------------------------------------------------------------
    def get(self, pin_id):
        return next((p for p in self.pins if p.id == pin_id), None)

    def add(self, name, location):
        """Save ``location`` as a pin called ``name`` and return it. Raises PinError."""
        name = clean_name(name)
        if len(self.pins) >= MAX_PINS:
            raise PinError("pin_err_limit")
        if not _valid_point(location.x, location.y, location.crs):
            raise PinError("pin_err_point")
        pin = Pin(uuid.uuid4().hex[:12], name, float(location.x), float(location.y), location.crs,
                  clean_text(location.place, PLACE_MAX), datetime.date.today().isoformat())
        self.pins.append(pin)
        self._save()
        return pin

    def delete(self, pin_id):
        before = len(self.pins)
        self.pins = [p for p in self.pins if p.id != pin_id]
        if len(self.pins) != before:
            self._save()
        return len(self.pins) != before

    def _save(self):
        folder = os.path.dirname(self.path) or "."
        os.makedirs(folder, exist_ok=True)
        payload = {"version": FILE_VERSION, "pins": [p.as_dict() for p in self.pins]}
        fd, tmp = tempfile.mkstemp(prefix=".pins-", suffix=".tmp", dir=folder)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except OSError:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise PinError("pin_err_save")
