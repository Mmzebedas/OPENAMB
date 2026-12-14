# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""QGIS side of the AMB geocoder: address search dialog (type-ahead) and the click-on-map coordinate tool.

All network traffic goes through the QGIS stack (``layer_loader.fetch``), only https and only to the hosts
in ``geocoder.ALLOWED_HOSTS``. The optional ``key`` is a user setting, never stored in the source code.
"""
from qgis.PyQt.QtCore import Qt, QTimer
from qgis.PyQt.QtGui import QGuiApplication
from qgis.PyQt.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout,
)
from qgis.core import QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsPointXY, QgsProject
from qgis.gui import QgsMapToolEmitPoint

from . import geocoder
from .pins import Location
from .compat import msg_critical, msg_info, msg_warning
from .i18n import tr
from .layer_loader import fetch, log

SUGGEST_TIMEOUT_MS = 6000
REVERSE_TIMEOUT_MS = 10000
DEBOUNCE_MS = 350
ZOOM_SCALE = 1000


def get_key():
    """Client key of the AMB reverse geocoder. The plugin ships none (``geocoder.DEFAULT_KEY`` is empty)."""
    return geocoder.DEFAULT_KEY


def _crs(authid):
    return QgsCoordinateReferenceSystem(authid)


def _transform(src_crs, dst_crs):
    return QgsCoordinateTransform(src_crs, dst_crs, QgsProject.instance())


def _get_json(url, timeout_ms):
    """Fetch an allowed URL. Returns (bytes, None) or (None, user-facing error text)."""
    if not geocoder.is_allowed_url(url):
        return None, tr("geo_blocked")
    result = fetch(url, timeout_ms)
    log("Geocoder GET %s -> %s" % (geocoder.redact_key(url), "OK" if result.ok else "ERROR %s" % result.message))
    if not result.ok:
        return None, tr("geo_net_error", error=result.message or result.kind)
    log("Geocoder response (first 400 chars): %r" % geocoder.decode_body(result.content)[:400])
    return result.content, None


def to_canvas_point(iface, x, y, crs_authid):
    """(x, y) given in ``crs_authid`` as a point in the current CRS of the map."""
    canvas = iface.mapCanvas()
    return _transform(_crs(crs_authid), canvas.mapSettings().destinationCrs()).transform(QgsPointXY(x, y))


def zoom_to_point(iface, x, y, crs_authid, marker=None, scale=ZOOM_SCALE):
    """Centre the map on (x, y) given in ``crs_authid`` and drop the marker there."""
    canvas = iface.mapCanvas()
    point = to_canvas_point(iface, x, y, crs_authid)
    canvas.setCenter(point)
    canvas.zoomScale(scale)
    canvas.refresh()
    if marker is not None:
        marker.show(point)
    return point


class AddressSearchDialog(QDialog):
    """Type-ahead search: the list updates while you type (after a short pause, from 3 characters).

    The plugin opens it when the street-search button is pressed. Closing the window does NOT end the tool: the button
    stays pressed and the pin stays on the map until the button is released or another plugin tool is chosen.
    ``on_add_pin(Location)`` is called by the "Add pin" button.
    """

    def __init__(self, iface, marker, parent=None, on_add_pin=None):
        super().__init__(parent)
        self.iface = iface
        self.marker = marker
        self._on_add_pin = on_add_pin
        self._location = None          # the place shown on the map now (what "Add pin" would save)
        self._suggestions = []
        self.setWindowTitle(tr("addr_title"))
        self.setMinimumWidth(460)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, False)

        layout = QVBoxLayout(self)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(tr("addr_placeholder"))
        self.edit.setClearButtonEnabled(True)
        layout.addWidget(self.edit)
        self.status = QLabel(tr("addr_hint", n=geocoder.MIN_CHARS))
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.list = QListWidget()
        layout.addWidget(self.list)
        row = QHBoxLayout()
        self.add_pin_btn = QPushButton(tr("pin_add"))
        self.add_pin_btn.setEnabled(False)
        self.add_pin_btn.clicked.connect(self._add_pin)
        row.addWidget(self.add_pin_btn)
        row.addStretch(1)
        close = QPushButton(tr("close"))
        close.clicked.connect(self.close)
        row.addWidget(close)
        layout.addLayout(row)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(DEBOUNCE_MS)
        self._timer.timeout.connect(self._search)
        self.edit.textChanged.connect(lambda _t: self._timer.start())
        self.edit.returnPressed.connect(self._search)
        self.list.itemActivated.connect(self._on_item)
        self.list.itemClicked.connect(self._on_item)

    def _search(self):
        text = self.edit.text().strip()
        self.list.clear()
        self._suggestions = []
        if len(text) < geocoder.MIN_CHARS:
            self.status.setText(tr("addr_hint", n=geocoder.MIN_CHARS))
            return
        content, error = _get_json(geocoder.build_suggest_url(text), SUGGEST_TIMEOUT_MS)
        if error:
            self.status.setText(error)
            return
        try:
            self._suggestions = geocoder.parse_suggest(content)
        except geocoder.GeocoderError as exc:
            log("Suggest response not usable: %s | raw=%r" % (exc, geocoder.decode_body(content)[:400]), msg_warning())
            self.status.setText(tr("addr_error", error=exc))
            return
        if not self._suggestions:
            self.status.setText(tr("addr_none"))
            return
        self.status.setText(tr("addr_count", n=len(self._suggestions)))
        for index, suggestion in enumerate(self._suggestions):
            item = QListWidgetItem(suggestion.label)
            item.setData(Qt.ItemDataRole.UserRole, index)
            self.list.addItem(item)

    def _on_item(self, item):
        suggestion = self._suggestions[item.data(Qt.ItemDataRole.UserRole)]
        x, y, label = suggestion.x, suggestion.y, suggestion.label
        if suggestion.can_resolve_portal:
            # The candidate's own coordinate is the centre of the street: the exact portal needs a second call.
            url = geocoder.build_resolve_url(suggestion.localidad_id, suggestion.calle_id, suggestion.portal)
            content, error = _get_json(url, SUGGEST_TIMEOUT_MS)
            if not error:
                try:
                    x, y, desc = geocoder.parse_resolve(content)
                    label = desc or label
                except geocoder.GeocoderError as exc:
                    log("Portal call not usable (%s); using the street centre." % exc, msg_warning())
        if x is None or y is None:
            self.status.setText(tr("addr_no_coords"))
            log("Suggestion without coordinates: %r" % (suggestion.raw,), msg_warning())
            return
        zoom_to_point(self.iface, x, y, suggestion.epsg, self.marker)
        self.status.setText(tr("addr_located", label=label))
        self._location = Location(x, y, suggestion.epsg, label)
        self.add_pin_btn.setEnabled(True)

    def _add_pin(self):
        if self._location is not None and self._on_add_pin is not None:
            self._on_add_pin(self._location)

    def reset_located(self):
        """The pin on the map was removed or saved: nothing to add any more."""
        self._location = None
        self.add_pin_btn.setEnabled(False)
        self.status.setText(tr("addr_hint", n=geocoder.MIN_CHARS))

    def closeEvent(self, event):  # noqa: N802
        self._timer.stop()
        super().closeEvent(event)


class CoordinateTool(QgsMapToolEmitPoint):
    """Click on the map -> nearest AMB address (reverse geocoding)."""

    def __init__(self, iface, marker, on_add_pin=None):
        super().__init__(iface.mapCanvas())
        self.iface = iface
        self.marker = marker
        self._on_add_pin = on_add_pin
        self.canvasClicked.connect(self._on_click)

    def activate(self):
        super().activate()
        self.iface.messageBar().pushMessage("Open AMB", tr("coords_hint"), level=msg_info(), duration=6)

    def deactivate(self):
        """The tool is switched off (button unchecked or another map tool chosen): remove the info pin."""
        self.marker.clear()
        super().deactivate()

    def _on_click(self, point, _button):
        canvas = self.iface.mapCanvas()
        canvas_crs = canvas.mapSettings().destinationCrs()
        utm = _transform(canvas_crs, _crs("EPSG:%d" % geocoder.DEFAULT_EPSG)).transform(point)
        self.marker.show(point)
        key = get_key()
        url = geocoder.build_reverse_url(utm.x(), utm.y(), geocoder.DEFAULT_EPSG, key)
        content, error = _get_json(url, REVERSE_TIMEOUT_MS)
        if error:
            self.iface.messageBar().pushMessage("Open AMB", error, level=msg_critical(), duration=10)
            return
        try:
            result = geocoder.parse_reverse(content)
        except geocoder.GeocoderError as exc:
            text = tr("geo_unauth") if exc.unauthorized else tr("coords_error", error=exc)
            self.iface.messageBar().pushMessage("Open AMB", text, level=msg_warning(), duration=12)
            return
        self._result_dialog = ResultDialog(result, utm, self.iface.mainWindow(), self._on_add_pin)
        self._result_dialog.show()


class ResultDialog(QDialog):
    def __init__(self, result, utm, parent=None, on_add_pin=None):
        super().__init__(parent)
        self.setWindowTitle(tr("coords_title"))
        self.setMinimumWidth(420)
        self._text = tr("coords_result", address=result.formatted or "-", lon="%.6f" % result.lon,
                        lat="%.6f" % result.lat, x="%.0f" % utm.x(), y="%.0f" % utm.y(),
                        epsg=geocoder.DEFAULT_EPSG, match=result.match_type or "-")
        layout = QVBoxLayout(self)
        label = QLabel(self._text.replace("\n", "<br>"))
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setWordWrap(True)
        layout.addWidget(label)
        row = QHBoxLayout()
        copy = QPushButton(tr("copy"))
        copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(self._text))
        close = QPushButton(tr("close"))
        close.clicked.connect(self.close)
        if on_add_pin is not None:
            add = QPushButton(tr("pin_add"))
            location = Location(utm.x(), utm.y(), "EPSG:%d" % geocoder.DEFAULT_EPSG, result.formatted or "")
            add.clicked.connect(lambda: (on_add_pin(location), self.close()))
            row.addWidget(add)
        row.addStretch(1)
        row.addWidget(copy)
        row.addWidget(close)
        layout.addLayout(row)
