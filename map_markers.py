# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""Pin markers drawn on the map canvas (replace the red cross).

Three kinds: ``info`` (result of the click-on-map tool), ``street`` (result of the street search) and ``pin`` (a saved
pin; it also draws its name in small letters above the symbol).

``PinMarker`` is a map canvas item that draws a PNG with its TIP exactly on the map point and keeps a fixed size in
screen pixels (it does not grow or shrink with the zoom). The tip position inside each image was measured when the
images were prepared (``tools/prepare_markers.py``) and is checked against the real files in the tests.

If the item cannot be created for any reason, ``Marker`` falls back to the standard QGIS vertex marker so the feature
keeps working (the problem is logged).
"""
import os

from qgis.PyQt.QtCore import QPointF, QRectF, Qt
from qgis.PyQt.QtGui import QColor, QFont, QFontMetricsF, QPixmap
from qgis.core import QgsMessageLog
from qgis.gui import QgsMapCanvasItem, QgsVertexMarker

from .compat import msg_warning

ICON_DIR = os.path.join(os.path.dirname(__file__), "icons")
DISPLAY_HEIGHT = 40          # logical pixels on screen

# kind -> (file, tip x, tip y) in pixels of the saved file (measured, see tools/prepare_markers.py)
MARKERS = {
    "info": ("marker_info.png", 52, 124),
    "street": ("marker_street.png", 46, 111),
    "pin": ("marker_pin.png", 51, 124),
}
LABEL_POINT_SIZE = 8


class PinMarker(QgsMapCanvasItem):
    def __init__(self, canvas, file_name, tip_x, tip_y, label=""):
        super().__init__(canvas)
        source = QPixmap(os.path.join(ICON_DIR, file_name))
        if source.isNull():
            raise ValueError("marker image not found: %s" % file_name)
        ratio = float(canvas.devicePixelRatioF()) if hasattr(canvas, "devicePixelRatioF") else 1.0
        scale = DISPLAY_HEIGHT * ratio / source.height()
        mode = getattr(Qt, "TransformationMode", Qt).SmoothTransformation
        aspect = getattr(Qt, "AspectRatioMode", Qt).IgnoreAspectRatio
        self._pixmap = source.scaled(round(source.width() * scale), round(source.height() * scale), aspect, mode)
        self._pixmap.setDevicePixelRatio(ratio)
        self._w = self._pixmap.width() / ratio
        self._h = self._pixmap.height() / ratio
        self._ax = tip_x * scale / ratio       # tip, in logical pixels from the top-left corner of the image
        self._ay = tip_y * scale / ratio
        self._center = None
        self._label = label or ""
        self._label_rect = QRectF()
        self._font = QFont()
        self._font.setPointSizeF(LABEL_POINT_SIZE)
        if self._label:
            fm = QFontMetricsF(self._font)
            measure = fm.horizontalAdvance if hasattr(fm, "horizontalAdvance") else fm.width
            width = measure(self._label) + 8
            height = fm.height() + 2
            self._label_rect = QRectF(-width / 2.0, -self._ay - height - 2, width, height)   # centred above the pin

    def boundingRect(self):  # noqa: N802
        rect = QRectF(-self._ax, -self._ay, self._w, self._h)
        if self._label:
            rect = rect.united(self._label_rect)
        return rect.adjusted(-1, -1, 1, 1)

    def paint(self, painter, option=None, widget=None):
        painter.drawPixmap(QPointF(-self._ax, -self._ay), self._pixmap)
        if self._label:
            painter.setFont(self._font)
            painter.setPen(Qt.PenStyle.NoPen if hasattr(Qt, "PenStyle") else Qt.NoPen)
            painter.setBrush(QColor(255, 255, 255, 225))
            painter.drawRoundedRect(self._label_rect, 3, 3)
            painter.setPen(QColor(30, 30, 30))
            center = getattr(Qt.AlignmentFlag, "AlignCenter", getattr(Qt, "AlignCenter", 0x84))
            painter.drawText(self._label_rect, int(center), self._label)

    def setCenter(self, point):  # noqa: N802 - same name as QgsVertexMarker
        self._center = point
        self.setPos(self.toCanvasCoordinates(point))

    def updatePosition(self):  # noqa: N802 - called by the canvas after pan / zoom
        if self._center is not None:
            self.setCenter(self._center)


class Marker(object):
    """One marker on the canvas, replaced on every new result and removed on unload."""

    def __init__(self, canvas, kind):
        self.canvas = canvas
        self.kind = kind
        self._item = None

    def show(self, point_canvas_crs, label=""):
        self.clear()
        try:
            name, tip_x, tip_y = MARKERS[self.kind]
            item = PinMarker(self.canvas, name, tip_x, tip_y, label)
            item.setCenter(point_canvas_crs)
        except Exception as exc:  # noqa: BLE001 - never lose the location because of a cosmetic problem
            QgsMessageLog.logMessage("Pin marker unavailable (%s); using the standard cross." % exc,
                                     "Open AMB", msg_warning())
            item = QgsVertexMarker(self.canvas)
            item.setCenter(point_canvas_crs)
            item.setColor(Qt.GlobalColor.red if hasattr(Qt, "GlobalColor") else Qt.red)
            item.setIconSize(16)
            item.setPenWidth(3)
        self._item = item

    def clear(self):
        if self._item is not None:
            self.canvas.scene().removeItem(self._item)
            self._item = None


class PinLayer(object):
    """All the saved pins on the map: symbol plus the name in small letters above it."""

    def __init__(self, canvas):
        self.canvas = canvas
        self._markers = []

    def refresh(self, pins, to_canvas_point, visible=True):
        """Redraw every pin. ``to_canvas_point(pin)`` gives the point in the current CRS of the map."""
        from .pins import short_label
        self.clear()
        if not visible:
            return
        for pin in pins:
            marker = Marker(self.canvas, "pin")
            try:
                marker.show(to_canvas_point(pin), short_label(pin.name))
            except Exception as exc:  # noqa: BLE001 - a pin that cannot be drawn must not stop the others
                QgsMessageLog.logMessage("Pin %r not drawn: %s" % (pin.name, exc), "Open AMB", msg_warning())
                continue
            self._markers.append(marker)

    def clear(self):
        for marker in self._markers:
            marker.clear()
        self._markers = []
