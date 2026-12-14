# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""AMB geocoder: URLs and response parsing WITHOUT any QGIS dependency (testable anywhere).

Two services of the AMB Normalitzador, whose URLs were provided by the project team:

* Suggest (type-ahead search):  ``<SUGGEST_URL>?&t=<text>``
* Reverse geocoding (point -> address):  ``<REVERSE_BASE>/<x>/<y>/EPSG.<code>?srsName=EPSG:4326[&key=...]``

Formats come from the developer manual "AMB - Manual del desenvolupador del Serveis web de Geocodificacio" v2.2
(Nexus Geografics, 2018), sections 3.7.10 and 4.3.2, plus a real reverse response seen on 2026-11-16:

* Suggest: ``?t=<text>[&rows=N]`` -> ``response.docs[]`` (street candidates with ``calle_descripcion``,
  ``municipio_nombre``, ``portal`` and ``coord`` = "x,y" in EPSG:25831). To get the exact portal coordinate a
  second call is made: ``?ctc=<localidad_id>&stc=<calle_id>&stnum=<portal>`` -> ``response.coord {x, y}``.
* Reverse: ``geocodeResponseList[0].geocodedAddress[0]`` with ``point.pos``, ``address`` and ``formatedAddress``
  (the manual shows ``street``/``building`` as arrays, the real answer as objects: both are accepted).

NOT verified against the real Suggest service: only the street example of the manual is documented. Candidates of
other kinds (localities, places of interest) are read with the generic fields and may need adjusting.

Security: only https and only the hosts in ``ALLOWED_HOSTS`` are ever requested. The ``key`` parameter is NOT
stored in the code; it is a user setting (empty by default).
"""
import json
import re
from urllib.parse import quote, urlsplit

SUGGEST_URL = "https://geoportal.amb.cat/AMB_Suggest/SuggestServlet"
REVERSE_BASE = "https://geoportal.amb.cat/AMB_Normalitzador/services/rest/obteAdreca"
ALLOWED_HOSTS = ("geoportal.amb.cat",)
# No key ships with the plugin. The manual (3.4) mentions an AMB client key for the REST services, but whether the
# reverse service answers "Client no autoritzat" without one (checked 2026-12-07).
DEFAULT_KEY = ""
DEFAULT_EPSG = 25831          # ETRS89 / UTM 31N, the CRS used in the verified reverse example
MIN_CHARS = 3                 # do not query the Suggest service for shorter texts


UNAUTHORIZED_CODE = "-30"     # the reverse service answers {"error": {"code": "-30", "msg": "Client no autoritzat"}}


class GeocoderError(Exception):
    """Service error or unusable response. ``str(exc)`` is safe to show to the user."""

    def __init__(self, message, code=""):
        super().__init__(message)
        self.code = str(code or "")

    @property
    def unauthorized(self):
        return self.code == UNAUTHORIZED_CODE


def is_allowed_url(url):
    parts = urlsplit(url)
    if "@" in parts.netloc:          # user info in the address: parsers disagree about the real host
        return False
    return parts.scheme == "https" and (parts.hostname or "").lower() in ALLOWED_HOSTS


SUGGEST_ROWS = 25


def build_suggest_url(text, rows=SUGGEST_ROWS):
    """Documented form: ``SuggestServlet?t=<text>`` (manual 4.3.2); ``rows`` caps the candidates (default 15)."""
    return "%s?t=%s&rows=%d" % (SUGGEST_URL, quote(text.strip(), safe=""), int(rows))


def build_resolve_url(localidad_id, calle_id, portal):
    """Second Suggest call: exact coordinate of a portal (manual 4.3.2)."""
    return "%s?ctc=%s&stc=%s&stnum=%s" % (SUGGEST_URL, quote(str(localidad_id), safe=""),
                                          quote(str(calle_id), safe=""), quote(str(portal), safe=""))


def build_reverse_url(x, y, epsg=DEFAULT_EPSG, key=""):
    """x, y in the CRS ``epsg`` (metres for UTM). Rounded to whole metres, as in the verified example."""
    url = "%s/%d/%d/EPSG.%d?srsName=%s" % (REVERSE_BASE, round(x), round(y), int(epsg), quote("EPSG:4326", safe=""))
    if key:
        url += "&key=" + quote(key.strip(), safe="")
    return url


def redact_key(url):
    """Hide the key value in a URL before it is logged or shown."""
    return re.sub(r"([?&]key=)[^&]*", r"\1***", url)


def decode_body(content):
    """The services may answer in UTF-8 or Latin-1; try UTF-8 first."""
    if isinstance(content, str):
        return content
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("latin-1")


def _json(content):
    text = decode_body(content)
    try:
        return json.loads(text)
    except ValueError:
        raise GeocoderError("The service did not return JSON.")


def _dig(data, path):
    """Value at 'a.b.c', accepting nested dicts and/or literal dotted keys; None if absent."""
    if not isinstance(data, dict):
        return None
    if path in data:
        return data[path]
    parts = path.split(".")
    for i in range(1, len(parts)):
        head = ".".join(parts[:i])
        if head in data:
            found = _dig(data[head], ".".join(parts[i:]))
            if found is not None:
                return found
    return None


def _error_of(doc):
    """Raise GeocoderError if the service reported an error, at the top level or inside the first answer."""
    err = doc.get("error") if isinstance(doc, dict) else None
    if not err and isinstance(doc, dict):
        first = _first(doc.get("geocodeResponseList"))
        err = first.get("error") if isinstance(first, dict) else None
    if err:
        msg = err.get("msg") if isinstance(err, dict) else str(err)
        code = err.get("code", "") if isinstance(err, dict) else ""
        raise GeocoderError("The service reported an error: %s" % (msg or err), code)


class ReverseResult(object):
    def __init__(self, formatted, lon, lat, street="", number="", municipality="", match_type="", accuracy=None):
        self.formatted = formatted
        self.lon = lon
        self.lat = lat
        self.street = street
        self.number = number
        self.municipality = municipality
        self.match_type = match_type
        self.accuracy = accuracy


def _first(value):
    """The manual shows arrays, the real service objects: take the first element of a list, else the value."""
    if isinstance(value, list):
        return value[0] if value else {}
    return value if isinstance(value, dict) else {}


def parse_reverse(content):
    """Parse the ``obteAdreca`` response. Raises GeocoderError when there is no address."""
    doc = _json(content)
    _error_of(doc)
    try:
        return _parse_reverse(doc)
    except (KeyError, IndexError, TypeError, AttributeError):
        raise GeocoderError("No address was found at that point.")


def _parse_reverse(doc):
    listing = doc["geocodeResponseList"]
    item = _first(listing)
    addr = _first(item["geocodedAddress"])
    pos = _first(_dig(addr, "point.pos"))
    try:
        lon, lat = float(pos["x"]), float(pos["y"])
    except (KeyError, TypeError, ValueError):
        raise GeocoderError("The response has no usable coordinates.")
    street = _first(_dig(addr, "address.streetAddress.street"))
    building = _first(_dig(addr, "address.streetAddress.building"))
    places = _dig(addr, "address.place") or []
    if isinstance(places, dict):
        places = [places]
    muni = next((p.get("value", "") for p in places if str(p.get("type", "")).upper() == "MUNICIPALITY"), "")
    match = addr.get("geocodeMatchCode") or {}
    formatted = addr.get("formatedAddress") or addr.get("formattedAddress") or ""
    if not formatted:
        formatted = ", ".join(x for x in (street.get("value", ""), building.get("text", ""), muni) if x)
    return ReverseResult(formatted, lon, lat, street.get("value", ""), str(building.get("text", "") or ""), muni,
                         match.get("matchType", ""), match.get("accuracy"))


class Suggestion(object):
    """One candidate. ``x, y`` are in ``epsg`` (EPSG:25831 for this service), never degrees."""

    def __init__(self, label, x=None, y=None, epsg="EPSG:25831", calle_id="", localidad_id="", portal=0, raw=None):
        self.label = label
        self.x = x
        self.y = y
        self.epsg = epsg
        self.calle_id = calle_id
        self.localidad_id = localidad_id
        self.portal = portal
        self.raw = raw or {}

    @property
    def has_point(self):
        return self.x is not None and self.y is not None

    @property
    def can_resolve_portal(self):
        """A house number was typed and found, so a second call gives the exact portal coordinate."""
        return bool(self.portal) and bool(self.calle_id) and bool(self.localidad_id)


_GENERIC_LABEL_KEYS = ("desc", "descripcion", "nombre", "nom", "name", "poi_nombre", "localidad_nombre",
                       "municipio_nombre")


def _coord_of(value):
    """'429121.0,4583220.0' or {'x':..,'y':..} -> (x, y) floats, or (None, None)."""
    try:
        if isinstance(value, dict):
            return float(value["x"]), float(value["y"])
        x, y = str(value).split(",")
        return float(x), float(y)
    except (KeyError, TypeError, ValueError):
        return None, None


def _label_of(doc):
    street = doc.get("calle_descripcion")
    if street:
        parts = [str(street)]
        try:
            if doc.get("portal") and int(doc["portal"]) > 0:
                parts[0] += ", %d" % int(doc["portal"])
        except (TypeError, ValueError):
            pass
        muni = doc.get("municipio_nombre") or doc.get("localidad_nombre")
        if muni:
            parts.append(str(muni))
        return ", ".join(parts)
    for key in _GENERIC_LABEL_KEYS:
        if doc.get(key):
            muni = doc.get("municipio_nombre")
            return "%s, %s" % (doc[key], muni) if muni and key != "municipio_nombre" else str(doc[key])
    return ""


def parse_suggest(content):
    """Parse ``response.docs`` of the Suggest servlet into a list of Suggestion (manual 4.3.2).

    An empty ``docs`` is a valid "no results". A missing ``response`` or candidates without any readable text raise
    GeocoderError, so a format change is visible instead of showing an empty list.
    """
    doc = _json(content)
    _error_of(doc)
    try:
        docs = doc["response"]["docs"]
    except (KeyError, TypeError):
        raise GeocoderError("Unrecognised Suggest response (no 'response.docs').")
    if not isinstance(docs, list):
        raise GeocoderError("Unrecognised Suggest response ('docs' is not a list).")
    out = []
    for entry in docs:
        if not isinstance(entry, dict):
            continue
        label = _label_of(entry)
        if not label:
            continue
        x, y = _coord_of(entry.get("coord"))
        try:
            portal = int(entry.get("portal") or 0)
        except (TypeError, ValueError):
            portal = 0
        out.append(Suggestion(label, x, y, "EPSG:25831", str(entry.get("calle_id", "") or ""),
                              str(entry.get("localidad_id", "") or ""), portal, entry))
    if docs and not out:
        raise GeocoderError("Unrecognised Suggest response (candidates without a readable text).")
    return out


def parse_resolve(content):
    """Parse the portal call (``ctc/stc/stnum``): returns (x, y, desc) in EPSG:25831."""
    doc = _json(content)
    _error_of(doc)
    try:
        resp = doc["response"]
        x, y = _coord_of(resp["coord"])
    except (KeyError, TypeError):
        raise GeocoderError("The portal call returned no coordinate.")
    if x is None:
        raise GeocoderError("The portal call returned no coordinate.")
    return x, y, str(resp.get("desc", "") or "")
