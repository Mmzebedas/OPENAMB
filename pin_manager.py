# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""Pin manager window: save places of interest with a name, go to them, delete them.

Opened from the toolbar, or from the "Add pin" button of the street search and of the click-on-map result (then it
arrives with the place already filled in and only needs a name).
"""
import os

from qgis.PyQt.QtCore import QSettings, Qt
from qgis.PyQt.QtWidgets import (
    QCheckBox, QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
    QPushButton, QVBoxLayout,
)
from qgis.core import QgsApplication

from . import geocoder_tools
from .i18n import tr
from .pins import NAME_MAX, PinError, clean_text

SETTING_VISIBLE = "OpenAMB/pins_visible"
FILE_NAME = "open_amb_pins.json"


def pins_path():
    """The pins file lives in the user's own QGIS profile folder."""
    return os.path.join(str(QgsApplication.qgisSettingsDirPath()), FILE_NAME)


def pins_visible():
    return str(QSettings().value(SETTING_VISIBLE, True)).strip().lower() in ("1", "true", "yes")


class PinManagerDialog(QDialog):
    def __init__(self, iface, store, on_changed, on_saved, parent=None):
        super().__init__(parent)
        self.iface, self.store = iface, store
        self._on_changed, self._on_saved = on_changed, on_saved
        self._pending = None
        self.setWindowTitle(tr("pm_title"))
        self.resize(520, 520)
        self.setMinimumSize(440, 380)

        # New pin (only when a place is waiting to be saved)
        self.hint = QLabel(tr("pm_hint"))
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet("color: #666;")
        self.new_box = QFrame()
        self.new_box.setFrameShape(QFrame.Shape.StyledPanel)
        self.place_label = QLabel()
        self.place_label.setWordWrap(True)
        self.name_edit = QLineEdit()
        self.name_edit.setMaxLength(NAME_MAX)
        self.name_edit.setPlaceholderText(tr("pm_name_ph"))
        self.save_btn = QPushButton(tr("pm_save"))
        self.save_btn.setDefault(True)
        self.discard_btn = QPushButton(tr("pm_discard"))
        self.error = QLabel()
        self.error.setStyleSheet("color: #b3261e;")
        self.error.setWordWrap(True)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.discard_btn)
        buttons.addWidget(self.save_btn)
        box = QVBoxLayout(self.new_box)
        title = QLabel("<b>%s</b>" % tr("pm_new"))
        box.addWidget(title)
        box.addWidget(self.place_label)
        box.addWidget(self.name_edit)
        box.addWidget(self.error)
        box.addLayout(buttons)

        # Saved pins
        self.list_title = QLabel()
        self.list = QListWidget()
        self.list.setAlternatingRowColors(True)
        self.goto_btn = QPushButton(tr("pm_goto"))
        self.delete_btn = QPushButton(tr("pm_delete"))
        row = QHBoxLayout()
        row.addWidget(self.goto_btn)
        row.addWidget(self.delete_btn)
        row.addStretch(1)
        self.show_box = QCheckBox(tr("pm_show"))
        self.show_box.setChecked(pins_visible())
        close_btn = QPushButton(tr("close"))
        foot = QHBoxLayout()
        foot.addWidget(self.show_box)
        foot.addStretch(1)
        foot.addWidget(close_btn)

        lay = QVBoxLayout(self)
        lay.setSpacing(8)
        lay.addWidget(self.hint)
        lay.addWidget(self.new_box)
        lay.addWidget(self.list_title)
        lay.addWidget(self.list, 1)
        lay.addLayout(row)
        lay.addLayout(foot)

        self.save_btn.clicked.connect(self._save)
        self.name_edit.returnPressed.connect(self._save)
        self.discard_btn.clicked.connect(self.discard_pending)
        self.goto_btn.clicked.connect(self._goto)
        self.delete_btn.clicked.connect(self._delete)
        self.list.itemDoubleClicked.connect(lambda _item: self._goto())
        self.list.currentItemChanged.connect(lambda *_: self._buttons())
        self.show_box.toggled.connect(self._toggle_visible)
        close_btn.clicked.connect(self.close)
        self._refresh()
        self.set_pending(None)
        if self.store.recovered:
            self.error.setText(tr("pm_recovered"))

    # -- a place waiting for a name ------------------------------------------
    def set_pending(self, location):
        self._pending = location
        has = location is not None
        self.new_box.setVisible(has)
        self.hint.setVisible(not has)
        if has:
            place = location.place or "%.1f, %.1f (%s)" % (location.x, location.y, location.crs)
            self.place_label.setText(place)
            self.name_edit.setText(clean_text(location.place, NAME_MAX))
            self.error.setText("")
            self.name_edit.setFocus()
            self.name_edit.selectAll()

    def discard_pending(self):
        self.set_pending(None)

    def _save(self):
        if self._pending is None:
            return
        try:
            pin = self.store.add(self.name_edit.text(), self._pending)
        except PinError as exc:
            self.error.setText(tr(str(exc)))
            return
        self._pending = None
        self.set_pending(None)
        self._refresh(select=pin.id)
        self._on_changed()
        self._on_saved()
        self.iface.messageBar().pushMessage("Open AMB", tr("pm_saved", name=pin.name), duration=5)

    # -- the list ------------------------------------------------------------
    def _refresh(self, select=None):
        self.list.clear()
        for pin in self.store.pins:
            text = pin.name if not pin.place or pin.place == pin.name else "%s — %s" % (pin.name, pin.place)
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, pin.id)
            item.setToolTip(pin.place or "%.1f, %.1f (%s)" % (pin.x, pin.y, pin.crs))
            self.list.addItem(item)
            if pin.id == select:
                self.list.setCurrentItem(item)
        self.list_title.setText(tr("pm_list", n=len(self.store.pins)) if self.store.pins else tr("pm_empty"))
        self._buttons()

    def _buttons(self):
        has = self._current() is not None
        self.goto_btn.setEnabled(has)
        self.delete_btn.setEnabled(has)

    def _current(self):
        item = self.list.currentItem()
        return self.store.get(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def _goto(self):
        pin = self._current()
        if pin is not None:
            geocoder_tools.zoom_to_point(self.iface, pin.x, pin.y, pin.crs, None)

    def _delete(self):
        pin = self._current()
        if pin is None:
            return
        yes = QMessageBox.StandardButton.Yes
        answer = QMessageBox.question(self, "Open AMB", tr("pm_delete_q", name=pin.name),
                                      yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if answer != yes:
            return
        try:
            self.store.delete(pin.id)
        except PinError as exc:
            self.error.setText(tr(str(exc)))
            return
        self._refresh()
        self._on_changed()

    def _toggle_visible(self, flag):
        QSettings().setValue(SETTING_VISIBLE, bool(flag))
        self._on_changed()
