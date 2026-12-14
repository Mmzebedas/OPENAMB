# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""Web addresses the plugin opens in the user's browser. Only https and only the hosts listed here."""
from urllib.parse import urlsplit

GEOPORTAL_URL = "https://geoportalcartografia.amb.cat/"
HELP_URL = GEOPORTAL_URL + "AppGeoportalCartografia2/DadesAplicacio/Ajuda/ayuda_ca.htm"
ALLOWED_HOSTS = ("geoportalcartografia.amb.cat",)


def is_allowed(url):
    parts = urlsplit(url or "")
    return parts.scheme == "https" and (parts.hostname or "").lower() in ALLOWED_HOSTS


GEOPORTAL_APP = GEOPORTAL_URL + "AppGeoportalCartografia2/"


def product_url(category_id, product_id):
    """Address of a product in the Geoportal: ``...?Categoria=<category>&Producte=<number>``.

    The category is the part of the catalogue category id before the first "-" and the number is the one the
    product id starts with (the Geoportal product number). Returns ``""`` if either does not look right.
    """
    category = str(category_id or "").split("-")[0]
    digits = ""
    for ch in str(product_id or ""):
        if not ch.isdigit():
            break
        digits += ch
    if not category or not digits or not all(c.isalnum() or c == "_" for c in category):
        return ""
    return "%s?Categoria=%s&Producte=%d" % (GEOPORTAL_APP, category, int(digits))
