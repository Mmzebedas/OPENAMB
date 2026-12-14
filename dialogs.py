# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""Open AMB dialogs: catalogue with search, help and connection diagnostics.

User-facing texts come from ``i18n.tr`` (English, Catalan, Spanish); code and comments are in English.
"""
import platform
import ssl
import sys
from html import escape

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QBrush, QColor, QGuiApplication
from qgis.PyQt.QtNetwork import QSslSocket
from qgis.PyQt.QtWidgets import (
    QApplication, QDialog, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPlainTextEdit, QPushButton, QSplitter, QTextBrowser, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout,
)
from qgis.core import Qgis, QgsApplication

from . import catalog as cat
from . import layer_loader, links, services, version_info
from .i18n import tr
from .compat import msg_success, msg_warning

ROLE = Qt.ItemDataRole.UserRole

_STATUS_KEY = {cat.VERIFIED: "st_verified", cat.CANDIDATE: "st_candidate", cat.PENDING: "st_pending"}
_TAG_KEY = {cat.CANDIDATE: "tag_candidate", cat.PENDING: "tag_pending"}


def status_key(p):
    return "st_experimental" if p.experimental else _STATUS_KEY[p.status]


def tag_key(p):
    return "tag_experimental" if p.experimental else _TAG_KEY[p.status]


_GREY = QBrush(QColor(130, 130, 130))


# --------------------------------------------------------------------------
# Shared helpers
# --------------------------------------------------------------------------

def _link(url, label):
    return '<a href="%s">%s</a>' % (escape(url, quote=True), escape(label))


def _documents_html(p):
    """Geoportal page, specification, legend and availability links in the active language."""
    rows = []
    if p.geoportal_url:
        rows.append("<li>%s</li>" % _link(p.geoportal_url, tr("d_geoportal")))
    for kind, key in (("specs", "d_specs"), ("legends", "d_legend")):
        url, fallback = p.document_url(kind)
        if url:
            note = " <small>%s</small>" % tr("d_only_ca") if fallback else ""
            rows.append("<li>%s%s</li>" % (_link(url, tr(key)), note))
    if p.availability:
        rows.append("<li>%s</li>" % _link(p.availability, tr("d_availability")))
    if not rows:
        return ""
    return "<p><b>%s</b></p><ul>%s</ul>" % (tr("d_documents"), "".join(rows))


def describe_product(p):
    """HTML with the status and details of a product."""
    h = ["<h3>%s</h3>" % escape(p.name),
         "<p><b>%s:</b> %s<br><b>%s:</b> %s</p>" % (
             tr("d_category"), escape(p.category.name), tr("d_status"), tr(status_key(p)))]
    if p.description:
        h.append("<h4>%s</h4>%s" % (tr("d_description"), p.description))     # already cleaned (descriptions.py)
    if p.attribution:
        h.append("<p><b>%s:</b> %s</p>" % (tr("d_attribution"), escape(p.attribution)))
    if p.verified:
        h.append("<p><b>%s:</b></p><ul>" % tr("d_sources"))
        for s_ in p.sources:
            target = s_.get("capabilities_url") or s_.get("url")
            note = "<br><i>%s</i>" % escape(tr(s_["note_key"])) if s_.get("note_key") else ""
            label = escape(layer_loader.source_label(s_))
            h.append("<li>%s<br><small>%s</small>%s</li>" % (label, escape(target), note))
        h.append("</ul>")
    else:
        listed = (p.listed or {}).get("service_url")
        if listed:
            if p.note_key == "internal_service":
                key = "d_internal"
            else:
                key = "d_experimental" if p.experimental else "d_listed"
            h.append("<p>%s</p>" % tr(key, url=escape(listed)))
        if p.candidate:
            h.append("<p>%s</p>" % tr("d_candidate_ide", service=escape(p.candidate["service"])))
            h.append("<p><small>%s</small></p>" % escape(p.candidate["rest_url"]))
    if p.verified_by:
        h.append("<p><small>%s</small></p>" % tr("d_verified_by"))
    h.append(_documents_html(p))
    return "".join(h)


def load_and_report(iface, product, parent):
    """Load the product and report the result to the user in an understandable way."""
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        outcome = layer_loader.load_product(iface, product)
    finally:
        QApplication.restoreOverrideCursor()

    if outcome.success:
        iface.messageBar().pushMessage("Open AMB", outcome.user_message, level=msg_success(), duration=12)
        return outcome

    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle("Open AMB")
    box.setText(outcome.user_message)
    box.setInformativeText(tr("ld_details"))
    box.setDetailedText("\n".join(outcome.technical))
    diag_btn = None
    if outcome.kind == services.CERT:
        diag_btn = box.addButton(tr("diag_btn"), QMessageBox.ButtonRole.ActionRole)
    box.addButton(QMessageBox.StandardButton.Close)
    box.exec() if hasattr(box, "exec") else box.exec_()
    if diag_btn is not None and box.clickedButton() is diag_btn:
        dlg = DiagnosticsDialog(parent, outcome.failed_url)
        dlg.show()
        dlg.run()
    iface.messageBar().pushMessage("Open AMB", outcome.user_message, level=msg_warning(), duration=8)
    return outcome


# --------------------------------------------------------------------------
# Catalog
# --------------------------------------------------------------------------

class CatalogSearchDialog(QDialog):
    """The full catalogue (category > product > sheet index) with a search box that filters it.

    Empty search: the whole catalogue. Typing: only the matching products (in any of the three languages), each under
    its category, with every category expanded and the first result selected. Details, documents and the load button
    are on the right.
    """

    def __init__(self, iface, catalog, parent=None):
        super().__init__(parent)
        self.iface, self.catalog = iface, catalog
        self.setWindowTitle(tr("cs_title"))
        self.resize(940, 640)
        self.setMinimumSize(700, 460)

        self.edit = QLineEdit()
        self.edit.setPlaceholderText(tr("cs_placeholder"))
        self.edit.setClearButtonEnabled(True)
        self.count = QLabel()
        self.count.setStyleSheet("color: #666;")
        top = QHBoxLayout()
        top.addWidget(self.edit, 1)
        top.addWidget(self.count)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setAlternatingRowColors(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setIndentation(18)
        self.detail = QTextBrowser()
        self.detail.setOpenExternalLinks(True)
        self.load_btn = QPushButton(tr("load"))
        self.load_btn.setEnabled(False)
        self.load_btn.setDefault(True)
        close_btn = QPushButton(tr("close"))

        split = QSplitter()
        split.addWidget(self.tree)
        split.addWidget(self.detail)
        split.setStretchFactor(0, 2)
        split.setStretchFactor(1, 3)
        split.setChildrenCollapsible(False)
        legend = QLabel("<small>%s</small>" % tr("cat_legend"))
        legend.setWordWrap(True)
        legend.setStyleSheet("color: #666;")
        buttons = QHBoxLayout()
        buttons.addWidget(legend, 1)
        buttons.addWidget(self.load_btn)
        buttons.addWidget(close_btn)
        lay = QVBoxLayout(self)
        lay.setSpacing(8)
        lay.addLayout(top)
        lay.addWidget(split, 1)
        lay.addLayout(buttons)

        self._total = sum(1 for _ in catalog.all_products())
        self._populate("")
        self.edit.textChanged.connect(self._populate)
        self.tree.currentItemChanged.connect(self._on_select)
        self.tree.itemDoubleClicked.connect(self._on_double_click)
        self.load_btn.clicked.connect(self._load)
        close_btn.clicked.connect(self.close)

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        self.edit.setFocus()

    def _populate(self, text):
        text = (text or "").strip()
        groups = self.catalog.group_by_category(text)
        self.tree.blockSignals(True)
        self.tree.clear()
        first_product = None
        shown = 0
        for category, products in groups:
            ci = QTreeWidgetItem(["%s  (%d)" % (category.name, len(products))])
            font = ci.font(0)
            font.setBold(True)
            ci.setFont(0, font)
            for p in products:
                label = p.name if p.verified else "%s  (%s)" % (p.name, tr(tag_key(p)))
                pi = QTreeWidgetItem([label])
                pi.setData(0, ROLE, p.id)
                pi.setToolTip(0, tr(status_key(p)))
                if not p.verified:
                    pi.setForeground(0, _GREY)
                ci.addChild(pi)
                if p.sheet_cut:       # the sheet index, as a separate sub-entry under its product
                    si = QTreeWidgetItem(["↳ " + p.sheet_cut.short_name])
                    si.setData(0, ROLE, p.sheet_cut.id)
                    si.setToolTip(0, p.sheet_cut.name)
                    pi.addChild(si)
                if first_product is None:
                    first_product = pi
                shown += 1
            self.tree.addTopLevelItem(ci)
        self.tree.blockSignals(False)

        if text:
            self.tree.expandAll() if shown <= 60 else self.tree.expandToDepth(0)
            self.count.setText(tr("cs_count_filtered", n=shown, total=self._total))
        else:
            self.tree.collapseAll()
            if self.tree.topLevelItemCount():
                self.tree.topLevelItem(0).setExpanded(True)     # the user immediately sees an available product
            self.count.setText(tr("cs_count", total=self._total))

        self.load_btn.setEnabled(False)
        if first_product is not None and text:
            self.tree.setCurrentItem(first_product)           # fires _on_select
        elif not shown:
            self.detail.setHtml("<p>%s</p>" % tr("se_none", query=escape(text)))
        else:
            self.detail.setHtml("<p>%s</p>" % tr("cat_select"))

    def _current_product(self):
        item = self.tree.currentItem()
        pid = item.data(0, ROLE) if item else None
        return self.catalog.get(pid) if pid else None

    def _on_select(self, *_):
        p = self._current_product()
        self.load_btn.setEnabled(bool(p and p.loadable))
        self.detail.setHtml(describe_product(p) if p else "<p>%s</p>" % tr("cat_select"))

    def _on_double_click(self, item, _column):
        if item.data(0, ROLE):
            self._load()
        else:
            item.setExpanded(not item.isExpanded())

    def _load(self):
        p = self._current_product()
        if p and p.loadable:
            load_and_report(self.iface, p, self)


# --------------------------------------------------------------------------
# Help
# --------------------------------------------------------------------------

class InfoDialog(QDialog):
    def __init__(self, title, html, parent=None, size=(640, 520)):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(*size)
        view = QTextBrowser()
        view.setOpenExternalLinks(True)
        view.setHtml(html)
        close_btn = QPushButton(tr("close"))
        close_btn.clicked.connect(self.close)
        lay = QVBoxLayout(self)
        lay.addWidget(view)
        row2 = QHBoxLayout()
        self.extra_row2 = row2          # second row of extra widgets (help dialog)
        lay.addLayout(row2)
        row = QHBoxLayout()
        row.addStretch(1)
        self.extra_row = row
        row.addWidget(close_btn)
        lay.addLayout(row)


def version_block():
    """Large version heading for the top of the Help window (plugin version and catalogue revision/date)."""
    info = version_info.read()
    if not info["plugin_version"]:
        return ""
    html = ('<p align="center"><span style="font-size:30px; font-weight:bold">Open AMB</span><br>'
            '<span style="font-size:22px">%s</span>' % escape(tr("help_version", version=info["plugin_version"])))
    if info["catalogue_revision"]:
        date = version_info.short_date(info["catalogue_updated"])
        html += '<br><span style="font-size:15px">%s</span>' % escape(
            tr("help_catalogue", revision=info["catalogue_revision"], date=date))
    return html + "</p><hr>"


def help_html():
    return version_block() + tr("help_html", geoportal_url=links.GEOPORTAL_URL, help_url=links.HELP_URL)


# --------------------------------------------------------------------------
# Connection diagnostics
# --------------------------------------------------------------------------

class DiagnosticsDialog(QDialog):
    def __init__(self, parent=None, url=None):
        super().__init__(parent)
        self.setWindowTitle(tr("dg_title"))
        self.resize(760, 560)
        self.url = url or ("https://ide.amb.cat/geoserveis/rest/services/topografia_1000_25831/"
                           "MapServer/WMTS/1.0.0/WMTSCapabilities.xml")
        self.out = QPlainTextEdit()
        self.out.setReadOnly(True)
        self.out.setPlainText(tr("dg_press", host=services.host_of(self.url)))
        run_btn = QPushButton(tr("dg_run"))
        copy_btn = QPushButton(tr("dg_copy"))
        close_btn = QPushButton(tr("close"))
        row = QHBoxLayout()
        row.addWidget(run_btn)
        row.addWidget(copy_btn)
        row.addStretch(1)
        row.addWidget(close_btn)
        lay = QVBoxLayout(self)
        lay.addWidget(self.out)
        lay.addLayout(row)
        run_btn.clicked.connect(self.run)
        copy_btn.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.out.toPlainText()))
        close_btn.clicked.connect(self.close)

    def run(self):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.out.setPlainText(self.build_report())
        finally:
            QApplication.restoreOverrideCursor()

    def build_report(self):
        host = services.host_of(self.url)
        L = [tr("dg_report"), "=" * 40, "", tr("dg_env"),
             "  QGIS: %s" % Qgis.QGIS_VERSION,
             "  Python: %s (%s)" % (sys.version.split()[0], platform.platform()),
             "  %s: %s" % (tr("dg_py_ssl"), ssl.OPENSSL_VERSION),
             "  " + tr("dg_qt_ssl", ok=QSslSocket.supportsSsl(), lib=QSslSocket.sslLibraryVersionString())]
        try:
            from qgis.PyQt.QtNetwork import QSslConfiguration
            L.append("  " + tr("dg_roots", n=len(QSslConfiguration.systemCaCertificates())))
        except Exception:  # noqa: BLE001
            pass
        try:
            L.append("  " + tr("dg_added", n=len(QgsApplication.authManager().trustedCaCerts())))
        except Exception:  # noqa: BLE001
            pass
        L += ["", tr("dg_t1"), "  URL: %s" % self.url]
        res = layer_loader.fetch(self.url)
        if res.ok:
            L.append("  %s: OK (HTTP %s, %d bytes)" % (tr("dg_result"), res.http_status, len(res.content)))
            qkind = None
        else:
            L.append("  %s: ERROR [%s] %s" % (tr("dg_result"), res.kind, res.message))
            qkind = res.kind

        L += ["", tr("dg_t2")]
        py = services.python_tls_check(host)
        if py["ok"]:
            result = "OK (%s)" % py.get("version")
        else:
            result = "ERROR %s (code %s)" % (py["error"], py["verify_code"])
        L.append("  %s: %s" % (tr("dg_result"), result))

        chain = None  # reading the presented chain needs an unverified handshake: only in tools/diagnose_tls.py
        L += ["", tr("dg_interp")]
        lines = services.interpret(qkind, py, chain) or [tr("dg_none")]
        L += ["  - " + s_ for s_ in lines]
        L += ["", tr("dg_footer")]
        return "\n".join(L)
