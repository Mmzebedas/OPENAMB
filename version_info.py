# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""Plugin and catalogue version shown in the Help window. Does not import QGIS.

The plugin version is read straight from ``metadata.txt`` and the catalogue revision/date from the catalogue file, so
there is no separate version file that could go stale.
"""
import json
import os
from datetime import datetime

from . import catalog

_DIR = os.path.dirname(os.path.abspath(__file__))


def _read_pairs(path):
    out = {}
    try:
        with open(path, encoding="utf-8-sig") as fh:
            for line in fh:
                key, sep, value = line.strip().partition("=")
                if sep and key:
                    out[key.strip()] = value.strip()
    except OSError:
        pass
    return out


def read(base=_DIR):
    """Return ``{"plugin_version", "catalogue_revision", "catalogue_updated"}`` (empty strings if unknown)."""
    found = {"plugin_version": _read_pairs(os.path.join(base, "metadata.txt")).get("version", "")}
    try:
        with open(os.path.join(base, "data", catalog.CATALOG_FILE), encoding="utf-8-sig") as fh:
            data = json.load(fh)
        found["catalogue_revision"] = str(data.get("revision", ""))
        found["catalogue_updated"] = str(data.get("updated_at", ""))
    except (OSError, ValueError):
        pass
    return {k: found.get(k, "") for k in ("plugin_version", "catalogue_revision", "catalogue_updated")}


def short_date(iso):
    """``2026-12-02T11:43:22Z`` -> ``02/12/2026``; anything else is returned unchanged."""
    try:
        return datetime.strptime(iso[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return iso
