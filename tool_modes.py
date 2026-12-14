# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""Which plugin tools must be switched off when another one starts (no QGIS dependency, testable anywhere).

The street search is a "mode": its window is open, its button is pressed and its pin is on the map. Starting any
other plugin tool ends that mode (button released, window closed, pin removed). The click-on-map tool is a map tool
and is ended when the street search starts. Opening the pin manager from an "Add pin" button is NOT starting a tool:
it is a redirect and keeps the state.
"""

ADDRESS = "address"
COORDS = "coords"
CATALOG = "catalog"
PINS = "pins"

STOPS = {
    ADDRESS: (COORDS,),
    COORDS: (ADDRESS,),
    CATALOG: (ADDRESS,),
    PINS: (ADDRESS,),
}


def tools_to_stop(starting):
    """Names of the tools that have to be switched off when ``starting`` starts."""
    return STOPS.get(starting, ())
