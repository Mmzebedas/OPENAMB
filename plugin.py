# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""Main plugin class: toolbar, actions and life cycle (load / unload)."""
import os

from qgis.PyQt.QtCore import QSettings
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtCore import QUrl
from qgis.PyQt.QtGui import QDesktopServices
from qgis.PyQt.QtWidgets import (
    QAction, QComboBox, QLabel, QMenu, QPushButton, QToolButton,
)
from qgis.core import QgsApplication

from . import catalog as catalog_mod
from . import dialogs, geocoder_tools, i18n, links, map_markers, pin_manager, tool_modes
from .compat import msg_critical
from .i18n import tr
from .pins import PinStore

PLUGIN_DIR = os.path.dirname(__file__)
MENU = "&Open AMB"
TOOLBAR_NAME = "Open AMB"


SETTING_LANG = "OpenAMB/language"      # "auto" | "en" | "ca" | "es"


def qgis_locale():
    try:
        return QgsApplication.locale()
    except Exception:  # noqa: BLE001
        return str(QSettings().value("locale/userLocale", "en") or "en")


def apply_language():
    """Set the interface language from the saved choice ("auto" follows QGIS)."""
    choice = str(QSettings().value(SETTING_LANG, "auto") or "auto")
    return i18n.set_language(qgis_locale() if choice == "auto" else choice)


def msg_info_box(parent, text):
    from qgis.PyQt.QtWidgets import QMessageBox
    QMessageBox.information(parent, "Open AMB", text)


def icon(name):
    return QIcon(os.path.join(PLUGIN_DIR, "icons", name))


class OpenAMBPlugin(object):
    def __init__(self, iface):
        self.iface = iface
        self.toolbar = None
        self.actions = []
        self.catalog = None
        self._dialogs = {}
        self._menu_button = None
        self._menu_widget_action = None
        self._menu = None
        self._marker_info = None
        self._marker_street = None
        self._pin_layer = None
        self._pin_store = None
        self._address_dlg = None
        self._address_action = None
        self._coord_tool = None
        self._coord_action = None

    # -- life cycle ----------------------------------------------------------
    def initGui(self):  # noqa: N802 - name required by QGIS
        apply_language()
        try:
            self.catalog = catalog_mod.load_catalog()
        except catalog_mod.CatalogError as exc:
            self.iface.messageBar().pushMessage("Open AMB", tr("catalog_invalid", error=exc), level=msg_critical())
            return

        self.toolbar = self.iface.addToolBar(TOOLBAR_NAME)
        self.toolbar.setObjectName("OpenAMBToolbar")

        # Image 1: the logo opens the AMB Cartography Geoportal in the browser.
        self._logo = QAction(icon("icon_1_logo.png"), "Open AMB", self.iface.mainWindow())
        self._logo.triggered.connect(self.open_geoportal)
        self.toolbar.addAction(self._logo)
        self.actions.append(self._logo)
        self.toolbar.addSeparator()

        # Image 2: drop-down menu (category > product, with the sheet index under each product), like Open ICGC.
        self._menu_button = QToolButton()
        self._menu_button.setIcon(icon("icon_2_cataleg.png"))
        mode = getattr(QToolButton, "ToolButtonPopupMode", QToolButton)
        self._menu_button.setPopupMode(mode.InstantPopup)
        self._menu_widget_action = self.toolbar.addWidget(self._menu_button)

        self._buttons = []   # (action, text key), so a language change can refresh the texts
        self._add_action("icon_3_cercador.png", "tb_catsearch", self.show_catalog)
        canvas = self.iface.mapCanvas()
        self._marker_info = map_markers.Marker(canvas, "info")          # result of the click tool
        self._marker_street = map_markers.Marker(canvas, "street")      # result of the street search
        self._pin_layer = map_markers.PinLayer(canvas)                  # saved pins, with their names
        self._pin_store = PinStore(pin_manager.pins_path())
        self._add_address_action()
        self._add_coordinate_action()
        self._add_action("icon_8_pins.png", "tb_pins", self.open_pin_manager)
        try:
            canvas.destinationCrsChanged.connect(self._redraw_pins)
        except AttributeError:
            pass
        self._redraw_pins()
        self._add_action("icon_5_ajuda.png", "tb_help", self.show_help)
        self._retranslate()

    def _add_action(self, icon_name, text_key, slot):
        action = QAction(icon(icon_name), tr(text_key), self.iface.mainWindow())
        action.triggered.connect(lambda _checked=False: slot())
        self.toolbar.addAction(action)
        self.iface.addPluginToMenu(MENU, action)
        self.actions.append(action)
        self._buttons.append((action, text_key))

    def _add_address_action(self):
        """Checkable action: pressed = street search window open and its pin on the map; released = both gone."""
        action = QAction(icon("icon_6_adreces.png"), tr("tb_addr"), self.iface.mainWindow())
        action.setCheckable(True)
        action.toggled.connect(self._toggle_address)
        self.toolbar.addAction(action)
        self.iface.addPluginToMenu(MENU, action)
        self.actions.append(action)
        self._address_action = action
        self._buttons.append((action, "tb_addr"))

    def _add_coordinate_action(self):
        """Checkable action that arms the click-on-map tool; it unchecks when another map tool is chosen."""
        self._coord_tool = geocoder_tools.CoordinateTool(self.iface, self._marker_info, self.add_pin_from)
        action = QAction(icon("icon_7_coordenades.png"), tr("tb_coords"), self.iface.mainWindow())
        action.setCheckable(True)
        action.toggled.connect(self._toggle_coordinate_tool)
        self._coord_tool.setAction(action)
        self.toolbar.addAction(action)
        self.iface.addPluginToMenu(MENU, action)
        self.actions.append(action)
        self._coord_action = action
        self._buttons.append((action, "tb_coords"))

    # -- one tool at a time ----------------------------------------------------
    def _start(self, tool):
        """A plugin tool starts: switch off the tools that must not stay on (see tool_modes)."""
        stops = {tool_modes.ADDRESS: self._stop_address, tool_modes.COORDS: self._stop_coords}
        for other in tool_modes.tools_to_stop(tool):
            stops[other]()

    def _stop_address(self):
        """End the street search: close its window, remove its pin, release its button.

        Only the button (released) or another plugin tool ends it; closing the window with the X does not."""
        dlg, self._address_dlg = self._address_dlg, None
        if dlg is not None:
            dlg.close()
            dlg.deleteLater()
        if self._marker_street is not None:
            self._marker_street.clear()
        self._release(self._address_action)

    def _stop_coords(self):
        if self._coord_action is not None and self._coord_action.isChecked():
            self._coord_action.setChecked(False)      # toggled(False) unsets the map tool, which removes its pin

    @staticmethod
    def _release(action):
        if action is not None and action.isChecked():
            action.blockSignals(True)
            action.setChecked(False)
            action.blockSignals(False)

    def _toggle_address(self, checked):
        if not checked:
            self._stop_address()
            return
        self._start(tool_modes.ADDRESS)
        self._address_dlg = geocoder_tools.AddressSearchDialog(
            self.iface, self._marker_street, self.iface.mainWindow(), on_add_pin=self.add_pin_from)
        self._address_dlg.show()
        self._address_dlg.raise_()
        self._address_dlg.activateWindow()

    # -- pins ------------------------------------------------------------------
    def add_pin_from(self, location):
        """"Add pin" pressed in the street search or in the map click result: open the manager with the place."""
        self.open_pin_manager(location, redirect=True)

    def open_pin_manager(self, location=None, redirect=False):
        if not redirect:    # from the toolbar it is a tool of its own; from "Add pin" it is a redirect
            self._start(tool_modes.PINS)
        self._show("pins", lambda: pin_manager.PinManagerDialog(
            self.iface, self._pin_store, self._redraw_pins, self._pin_saved, self.iface.mainWindow()))
        dlg = self._dialogs.get("pins")
        if dlg is not None:
            dlg.set_pending(location)

    def _pin_saved(self):
        """A pin was saved: the temporary pins would only sit on top of the saved one, so they are removed."""
        for marker in (self._marker_street, self._marker_info):
            if marker is not None:
                marker.clear()
        if self._address_dlg is not None:
            self._address_dlg.reset_located()

    def _redraw_pins(self, *_):
        if self._pin_layer is None or self._pin_store is None:
            return
        self._pin_layer.refresh(
            self._pin_store.pins,
            lambda pin: geocoder_tools.to_canvas_point(self.iface, pin.x, pin.y, pin.crs),
            pin_manager.pins_visible())

    def _toggle_coordinate_tool(self, checked):
        canvas = self.iface.mapCanvas()
        if checked:
            self._start(tool_modes.COORDS)
            canvas.setMapTool(self._coord_tool)
        elif canvas.mapTool() is self._coord_tool:
            canvas.unsetMapTool(self._coord_tool)

    def _retranslate(self):
        self._logo.setToolTip(tr("tb_logo"))
        for action, key in self._buttons:
            action.setText(tr(key))
            action.setToolTip(tr(key))
        self._menu_button.setToolTip(tr("tb_menu"))
        self._rebuild_menu()

    def _rebuild_menu(self):
        """category > product, and under each product its sheet index as a separate entry."""
        menu = QMenu(self.iface.mainWindow())
        for category in self.catalog.categories:
            sub = menu.addMenu(category.name)
            for product in category.products:
                self._add_item(sub, product.name, product)
                if product.sheet_cut:
                    cut = product.sheet_cut
                    self._add_item(sub, "      ↳ " + cut.short_name, cut, cut.name)
        old, self._menu = self._menu, menu
        self._menu_button.setMenu(menu)
        if old is not None:
            old.deleteLater()

    def _add_item(self, menu, label, item, tooltip=None):
        action = menu.addAction(label)
        action.setToolTip(tooltip or label)
        action.setEnabled(bool(item.loadable))
        action.triggered.connect(lambda _checked=False, it=item: self.load_item(it))

    def load_item(self, item):
        dialogs.load_and_report(self.iface, item, self.iface.mainWindow())

    def set_language(self, choice):
        """Save the language choice, apply it and discard the open dialogs (rebuilt on demand)."""
        QSettings().setValue(SETTING_LANG, choice)
        apply_language()
        self._retranslate()
        for dlg in list(self._dialogs.values()):
            dlg.close()
            dlg.deleteLater()
        self._dialogs.clear()

    def unload(self):
        # Undo everything initGui created, otherwise reloading duplicates toolbars and buttons.
        for dlg in list(self._dialogs.values()):
            dlg.close()
            dlg.deleteLater()
        self._dialogs.clear()
        canvas = self.iface.mapCanvas()
        if self._coord_tool is not None:
            if canvas.mapTool() is self._coord_tool:
                canvas.unsetMapTool(self._coord_tool)
            self._coord_tool = None
        self._coord_action = None
        self._stop_address()
        self._address_action = None
        try:
            canvas.destinationCrsChanged.disconnect(self._redraw_pins)
        except (AttributeError, TypeError):
            pass
        if self._pin_layer is not None:
            self._pin_layer.clear()
            self._pin_layer = None
        self._pin_store = None
        for name in ("_marker_info", "_marker_street"):
            marker = getattr(self, name)
            if marker is not None:
                marker.clear()
                setattr(self, name, None)
        for action in self.actions:
            self.iface.removePluginMenu(MENU, action)
            if self.toolbar is not None:
                self.toolbar.removeAction(action)
        self.actions = []
        if self.toolbar is not None and self._menu_widget_action is not None:
            self.toolbar.removeAction(self._menu_widget_action)
        self._menu_widget_action = None
        if self._menu_button is not None:
            self._menu_button.setMenu(None)
            self._menu_button.deleteLater()
            self._menu_button = None
        if self._menu is not None:
            self._menu.deleteLater()
            self._menu = None
        if self.toolbar is not None:
            self.iface.mainWindow().removeToolBar(self.toolbar)
            self.toolbar.deleteLater()
            self.toolbar = None

    # -- actions -------------------------------------------------------------
    def _show(self, key, factory):
        """Create a dialog once and reuse it afterwards."""
        dlg = self._dialogs.get(key)
        if dlg is None:
            dlg = factory()
            self._dialogs[key] = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def show_catalog(self):
        """Catalogue + search in one window."""
        self._start(tool_modes.CATALOG)
        self._show("catalog", lambda: dialogs.CatalogSearchDialog(self.iface, self.catalog, self.iface.mainWindow()))

    def show_help(self):
        # Not reused: it is cheap to create and is rebuilt when the language changes.
        dlg = dialogs.InfoDialog(tr("help_title"), dialogs.help_html(), self.iface.mainWindow())
        hint = QLabel(tr("diag_hint"))
        hint.setWordWrap(True)
        dlg.extra_row2.addWidget(hint)
        btn = QPushButton(tr("diag_btn"))
        btn.clicked.connect(lambda: self._open_diagnostics(dlg))
        dlg.extra_row.insertWidget(0, btn)
        # Language selector: "auto" follows the QGIS language.
        combo = QComboBox()
        combo.addItem(tr("lang_auto"), "auto")
        for code in i18n.LANGS:
            combo.addItem(i18n.LANG_NAMES[code], code)
        current = str(QSettings().value(SETTING_LANG, "auto") or "auto")
        combo.setCurrentIndex(max(0, combo.findData(current)))
        combo.activated.connect(lambda _i: self._on_language_chosen(combo.currentData()))
        dlg.extra_row.insertWidget(1, QLabel(tr("lang_label")))
        dlg.extra_row.insertWidget(2, combo)
        self._dialogs["help"] = dlg
        dlg.show()

    def open_geoportal(self, _checked=False):
        """Open the overview page of the AMB Cartography Geoportal in the system browser."""
        if links.is_allowed(links.GEOPORTAL_URL):
            QDesktopServices.openUrl(QUrl(links.GEOPORTAL_URL))

    def _on_language_chosen(self, choice):
        self.set_language(choice)
        self.show_help()      # reopen the help dialog already in the new language

    def _open_diagnostics(self, parent):
        diag = dialogs.DiagnosticsDialog(parent)
        self._dialogs["diag"] = diag
        diag.show()
