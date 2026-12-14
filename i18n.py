# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""Interface translations (English, Catalan, Spanish) WITHOUT any QGIS dependency.

Why a plain dictionary and not Qt .ts/.qm files: the texts are few, they must be testable
outside QGIS, and the user can switch language at run time from the Help dialog without
compiling anything. Every key MUST have the three languages (checked in tests/test_i18n.py).

Placeholders use ``str.format`` names (``{n}``) and must be identical in the three languages.
English is the fallback for any language that is not supported.
"""
LANGS = ("en", "ca", "es")
LANG_NAMES = {"en": "English", "ca": "Català", "es": "Español"}
DEFAULT = "en"

_current = DEFAULT


def resolve(code):
    """'ca_ES' / 'es-MX' / 'CA' -> 'ca' / 'es' / 'ca'; anything unsupported -> English."""
    base = (code or "").replace("-", "_").split("_")[0].lower()
    return base if base in LANGS else DEFAULT


def set_language(code):
    global _current
    _current = resolve(code)
    return _current


def get_language():
    return _current


def tr(key, **kw):
    entry = STRINGS[key]
    text = entry.get(_current) or entry[DEFAULT]
    return text.format(**kw) if kw else text


def pick(values, lang=None):
    """Choose a language from a ``{"ca": .., "en": .., "es": ..}`` dict; falls back to en, ca, es."""
    if isinstance(values, str):
        return values
    lang = lang or _current
    for code in (lang, "en", "ca", "es"):
        if values.get(code):
            return values[code]
    return ""


STRINGS = {
    # ---- toolbar -----------------------------------------------------------------------------
    "tb_logo": {
        "en": "Open the AMB Cartography Geoportal (the icon is a graphic proposal, not an official AMB logo)",
        "ca": "Obre el Geoportal de Cartografia de l'AMB (la icona és una proposta gràfica, no un logotip oficial)",
        "es": "Abre el Geoportal de Cartografía del AMB (el icono es una propuesta gráfica, no un logotipo oficial)",
    },
    "tb_catalog": {
        "en": "Catalogue of cartographic products",
        "ca": "Catàleg de productes cartogràfics",
        "es": "Catálogo de productos cartográficos",
    },
    "tb_catsearch": {
        "en": "Catalogue and search (details, documents)",
        "ca": "Catàleg i cercador (detalls, documents)",
        "es": "Catálogo y buscador (detalles, documentos)",
    },
    "tb_menu": {
        "en": "Cartographic products (menu)",
        "ca": "Productes cartogràfics (menú)",
        "es": "Productos cartográficos (menú)",
    },
    "sheet_cut": {"en": "Sheet index — {name}", "ca": "Tall de fulls — {name}", "es": "Corte de hojas — {name}"},
    "sheet_cut_short": {"en": "Sheet index", "ca": "Tall de fulls", "es": "Corte de hojas"},
    "tb_help": {"en": "Help", "ca": "Ajuda", "es": "Ayuda"},
    "catalog_invalid": {
        "en": "Invalid catalogue: {error}",
        "ca": "Catàleg no vàlid: {error}",
        "es": "Catálogo no válido: {error}",
    },
    "close": {"en": "Close", "ca": "Tanca", "es": "Cerrar"},
    "load": {"en": "Load in QGIS", "ca": "Carrega a QGIS", "es": "Cargar en QGIS"},
    # ---- statuses ----------------------------------------------------------------------------
    "st_verified": {"en": "Available", "ca": "Disponible", "es": "Disponible"},
    "st_candidate": {
        "en": "Candidate service, not verified",
        "ca": "Servei candidat, sense verificar",
        "es": "Servicio candidato, sin verificar",
    },
    "st_pending": {
        "en": "Pending (no usable geoservice)",
        "ca": "Pendent (cap geoservei utilitzable)",
        "es": "Pendiente (ningún geoservicio utilizable)",
    },
    "st_experimental": {
        "en": "Experimental: loads over https, not verified",
        "ca": "Experimental: es carrega per https, sense verificar",
        "es": "Experimental: se carga por https, sin verificar",
    },
    "tag_candidate": {"en": "candidate", "ca": "candidat", "es": "candidato"},
    "tag_experimental": {"en": "experimental", "ca": "experimental", "es": "experimental"},
    "tag_pending": {"en": "pending", "ca": "pendent", "es": "pendiente"},
    # ---- catalogue dialog ---------------------------------------------------------------------
    "cs_title": {
        "en": "Open AMB — Catalogue and search",
        "ca": "Open AMB — Catàleg i cercador",
        "es": "Open AMB — Catálogo y buscador",
    },
    "cs_placeholder": {
        "en": "Search the catalogue (e.g. “orthophoto 1965”, “gradient”, “1:1000”)…",
        "ca": "Cerca al catàleg (p. ex. «ortofoto 1965», «pendents», «1:1000»)…",
        "es": "Busca en el catálogo (p. ej. «ortofoto 1965», «pendientes», «1:1000»)…",
    },
    "cs_count": {"en": "{total} products", "ca": "{total} productes", "es": "{total} productos"},
    "cs_count_filtered": {
        "en": "{n} of {total} products",
        "ca": "{n} de {total} productes",
        "es": "{n} de {total} productos",
    },
    "cat_select": {
        "en": "Select a product to see its status.",
        "ca": "Selecciona un producte per veure'n l'estat.",
        "es": "Selecciona un producto para ver su estado.",
    },
    "cat_legend": {
        "en": "Products marked “Available” can be loaded. Pending ones cannot (their service is not public).",
        "ca": "Els productes «Disponible» es poden carregar. Els pendents no (el seu servei no és públic).",
        "es": "Los productos «Disponible» se pueden cargar. Los pendientes no (su servicio no es público).",
    },
    # ---- product details ----------------------------------------------------------------------
    "d_category": {"en": "Category", "ca": "Categoria", "es": "Categoría"},
    "d_status": {"en": "Status", "ca": "Estat", "es": "Estado"},
    "d_sources": {
        "en": "Sources (tried in this order)",
        "ca": "Fonts (per ordre de prova)",
        "es": "Fuentes (en orden de prueba)",
    },
    "d_listed": {
        "en": ("The Geoportal configuration lists this service (<code>{url}</code>) over plain http://. It has "
               "<b>not been verified</b> that it works over https or that it is authorised for a public plugin, so "
               "it is not loaded."),
        "ca": ("La configuració del Geoportal llista aquest servei (<code>{url}</code>) per http:// sense xifrar. "
               "<b>No s'ha verificat</b> que funcioni per https ni que estigui autoritzat per a un connector públic; "
               "per això no es carrega."),
        "es": ("La configuración del Geoportal lista este servicio (<code>{url}</code>) por http:// sin cifrar. "
               "<b>No se ha verificado</b> que funcione por https ni que esté autorizado para un conector público; "
               "por eso no se carga."),
    },
    "d_experimental": {
        "en": ("<b>Experimental load.</b> The Geoportal lists this service (<code>{url}</code>) over plain http://. "
               "Open AMB tries the <b>https</b> version of the same address and never falls back to http. If it does "
               "not answer, nothing is loaded and you are told why. It has not been verified that it works or that "
               "it is authorised for a public plugin."),
        "ca": ("<b>Càrrega experimental.</b> El Geoportal llista aquest servei (<code>{url}</code>) per http:// "
               "sense xifrar. Open AMB prova la versió <b>https</b> de la mateixa adreça i no cau mai a http. Si no "
               "respon, no es carrega res i se us n'explica el motiu. No s'ha verificat que funcioni ni que estigui "
               "autoritzat per a un connector públic."),
        "es": ("<b>Carga experimental.</b> El Geoportal lista este servicio (<code>{url}</code>) por http:// sin "
               "cifrar. Open AMB prueba la versión <b>https</b> de la misma dirección y nunca recurre a http. Si no "
               "responde, no se carga nada y se te explica el motivo. No se ha verificado que funcione ni que esté "
               "autorizado para un conector público."),
    },
    "d_internal": {
        "en": ("The Geoportal lists this product on an <b>internal AMB server</b> (<code>{url}</code>) that is not "
               "reachable from the Internet. It cannot be loaded until AMB provides a public address."),
        "ca": ("El Geoportal llista aquest producte en un <b>servidor intern de l'AMB</b> (<code>{url}</code>) que "
               "no és accessible des d'Internet. No es pot carregar fins que l'AMB en proporcioni una adreça pública."),
        "es": ("El Geoportal lista este producto en un <b>servidor interno del AMB</b> (<code>{url}</code>) que no "
               "es accesible desde Internet. No se puede cargar hasta que el AMB proporcione una dirección pública."),
    },
    "d_candidate_ide": {
        "en": ("An earlier look at the AMB service directory found a service with a matching name "
               "(<code>{service}</code>); the match is <b>not verified</b>."),
        "ca": ("Una consulta anterior al directori de serveis de l'AMB va trobar un servei amb un nom coincident "
               "(<code>{service}</code>); la coincidència <b>no està verificada</b>."),
        "es": ("Una consulta anterior al directorio de servicios del AMB encontró un servicio con un nombre "
               "coincidente (<code>{service}</code>); la coincidencia <b>no está verificada</b>."),
    },
    "d_verified_by": {
        "en": "Verified by the project team (manual check). Open AMB does not test services on its own.",
        "ca": "Verificat per l'equip del projecte (comprovació manual). Open AMB no prova els serveis pel seu compte.",
        "es": ("Verificado por el equipo del proyecto (comprobación manual). Open AMB no prueba los servicios por su "
               "cuenta."),
    },
    "d_documents": {"en": "Documents", "ca": "Documents", "es": "Documentos"},
    "d_geoportal": {
        "en": "View and download in the Geoportal",
        "ca": "Veure i descarregar al Geoportal",
        "es": "Ver y descargar en el Geoportal",
    },
    "d_specs": {"en": "Specifications (PDF)", "ca": "Especificacions (PDF)", "es": "Especificaciones (PDF)"},
    "d_legend": {"en": "Legend", "ca": "Llegenda", "es": "Leyenda"},
    "d_availability": {"en": "Availability (PDF)", "ca": "Disponibilitat (PDF)", "es": "Disponibilidad (PDF)"},
    "d_only_ca": {"en": "(Catalan only)", "ca": "(només en català)", "es": "(solo en catalán)"},
    "d_description": {"en": "Description", "ca": "Descripció", "es": "Descripción"},
    "d_attribution": {"en": "Attribution", "ca": "Atribució", "es": "Atribución"},
    # ---- loading ------------------------------------------------------------------------------
    "ld_not_verified": {
        "en": "“{name}” has no verified geoservice yet.",
        "ca": "«{name}» encara no té un geoservei verificat.",
        "es": "«{name}» todavía no tiene un geoservicio verificado.",
    },
    "ld_loaded": {
        "en": "“{name}” loaded ({source}).",
        "ca": "«{name}» carregat ({source}).",
        "es": "«{name}» cargado ({source}).",
    },
    "ld_invalid_layer": {
        "en": "The service answers but QGIS could not create the layer.",
        "ca": "El servei respon però QGIS no ha pogut crear la capa.",
        "es": "El servicio responde pero QGIS no ha podido crear la capa.",
    },
    "ld_details": {
        "en": "Technical details were saved to the QGIS message log (“Open AMB” tab).",
        "ca": "Els detalls tècnics s'han desat al registre de missatges de QGIS (pestanya «Open AMB»).",
        "es": "Los detalles técnicos se han guardado en el registro de mensajes de QGIS (pestaña «Open AMB»).",
    },
    "ld_not_png": {
        "en": "The tile response is not a PNG image.",
        "ca": "La resposta de la tessel·la no és una imatge PNG.",
        "es": "La respuesta de la tesela no es una imagen PNG.",
    },
    "src_wmts": {
        "en": "Tiled WMTS (EPSG:25831, cached)",
        "ca": "Teselat WMTS (EPSG:25831, memòria cau)",
        "es": "Teselado WMTS (EPSG:25831, caché)",
    },
    "src_arcgis": {
        "en": "ArcGIS MapServer (https)",
        "ca": "ArcGIS MapServer (https)",
        "es": "ArcGIS MapServer (https)",
    },
    "note_arcgis": {
        "en": "Service listed by the Geoportal, read as an ArcGIS MapServer.",
        "ca": "Servei llistat pel Geoportal, llegit com a ArcGIS MapServer.",
        "es": "Servicio listado por el Geoportal, leído como ArcGIS MapServer.",
    },
    "ld_experimental": {
        "en": "Experimental: check that the map looks right before relying on it.",
        "ca": "Experimental: comprova que el mapa es veu bé abans de fiar-te'n.",
        "es": "Experimental: comprueba que el mapa se ve bien antes de fiarte de él.",
    },
    "src_wms": {"en": "Dynamic WMS (EPSG:25831)", "ca": "WMS dinàmic (EPSG:25831)", "es": "WMS dinámico (EPSG:25831)"},
    "note_wmts": {
        "en": "Cached service: visible at every scale from 1:189,000 to 1:189.",
        "ca": "Servei cachejat: es veu a totes les escales de 1:189.000 a 1:189.",
        "es": "Servicio en caché: se ve en todas las escalas de 1:189.000 a 1:189.",
    },
    "note_wms": {
        "en": ("Service without cache. Features are only drawn at scales larger than ~1:4,700 (zoom in). The "
               "stacking order of the sublayers has not been checked visually."),
        "ca": ("Servei sense memòria cau. Els elements només es dibuixen a escales més grans que ~1:4.700 (cal "
               "apropar-se). L'ordre d'apilament de les subcapes no s'ha comprovat visualment."),
        "es": ("Servicio sin caché. Los elementos solo se dibujan a escalas mayores que ~1:4.700 (hay que "
               "acercarse). El orden de apilamiento de las subcapas no se ha comprobado visualmente."),
    },
    # ---- errors -------------------------------------------------------------------------------
    "err_cert": {
        "en": ("The server's HTTPS certificate could not be verified. Open AMB does NOT disable this check. Open the "
               "connection diagnostics to see the probable cause."),
        "ca": ("No s'ha pogut verificar el certificat HTTPS del servidor. Open AMB NO desactiva aquesta comprovació. "
               "Obre el diagnòstic de connexió per veure'n la causa probable."),
        "es": ("No se ha podido verificar el certificado HTTPS del servidor. Open AMB NO desactiva esta "
               "comprobación. Abre el diagnóstico de conexión para ver su causa probable."),
    },
    "err_dns": {
        "en": "The server name cannot be resolved. Check your Internet connection or DNS settings.",
        "ca": "No es pot resoldre el nom del servidor. Comprova la connexió a Internet o la configuració de DNS.",
        "es": ("No se puede resolver el nombre del servidor. Comprueba la conexión a Internet o la configuración de "
               "DNS."),
    },
    "err_timeout": {
        "en": "The server did not answer in time. Try again; if it persists it may be a network or proxy problem.",
        "ca": ("El servidor no ha respost a temps. Torna-ho a provar; si persisteix, pot ser un problema de xarxa o "
               "de proxy."),
        "es": ("El servidor no ha respondido a tiempo. Inténtalo de nuevo; si persiste, puede ser un problema de red "
               "o de proxy."),
    },
    "err_proxy": {
        "en": "The connection failed because of the proxy server. Check Settings > Options > Network.",
        "ca": ("La connexió ha fallat per culpa del servidor intermediari (proxy). Revisa Configuració > Opcions > "
               "Xarxa."),
        "es": ("La conexión ha fallado por culpa del servidor intermediario (proxy). Revisa Preferencias > Opciones "
               "> Red."),
    },
    "err_auth": {
        "en": "The service rejected the request (unauthorised). It may require permissions or a token.",
        "ca": "El servei ha rebutjat la petició (accés no autoritzat). Pot requerir permisos o un token.",
        "es": "El servicio ha rechazado la petición (acceso no autorizado). Puede requerir permisos o un token.",
    },
    "err_http": {
        "en": "The server answered with an HTTP error.",
        "ca": "El servidor ha respost amb un error HTTP.",
        "es": "El servidor ha respondido con un error HTTP.",
    },
    "err_unknown": {
        "en": "The service could not be reached.",
        "ca": "No s'ha pogut accedir al servei.",
        "es": "No se ha podido acceder al servicio.",
    },
    # ---- search -------------------------------------------------------------------------------
    "se_none": {
        "en": "No product matches “{query}”.",
        "ca": "Cap producte coincideix amb «{query}».",
        "es": "Ningún producto coincide con «{query}».",
    },
    "se_select": {"en": "Select a product.", "ca": "Selecciona un producte.", "es": "Selecciona un producto."},
    # ---- help ---------------------------------------------------------------------------------
    "help_title": {"en": "Open AMB — Help", "ca": "Open AMB — Ajuda", "es": "Open AMB — Ayuda"},
    "help_html": {
        "en": ("<p>Access to the cartographic products of the AMB Cartography Geoportal from QGIS. "
               "Data is loaded from the official AMB geoservices; the plugin does not copy it.</p>"
               "<h4>The Cartography Geoportal</h4><p>The <a href=\"{geoportal_url}\">Cartography Geoportal</a> of the "
               "Barcelona Metropolitan Area (AMB) is a free service to browse, view and download sets of "
               "cartographic information, grouped by category: the 1:1,000 metropolitan topographic map, historical "
               "flight photographs and the metropolitan street guide, among others. Besides the web viewer it offers "
               "geoservices (ESRI REST and OGC standards) that other applications can use. Open AMB brings these "
               "geoservices into QGIS so that you can load them with one click and work with them using your own "
               "tools.</p><p>Products are downloaded in the Geoportal itself, which asks you to register first.</p>"
               "<h4>How to use it</h4><ol><li><b>Products menu</b> (layers button): open a category, then click a "
               "product to load it. Under each product there is its <b>sheet index</b> as a separate "
               "entry.</li><li><b>Catalogue and search</b> (magnifier button): the whole catalogue with details, "
               "description, specification and legend links, and a link to <b>view and download</b> each product in "
               "the Geoportal. Type in the search box to filter it (part of a name, in any of the three "
               "languages).</li><li><b>Address search</b> and <b>coordinates</b> (pin buttons): AMB geocoder. Click "
               "the map with the second one to get the nearest address.</li><li><b>Pin manager</b>: save places of "
               "interest with a name (“Add pin” in the address search and in the map click result), go to them and "
               "delete them. Pins are drawn on the map with their name and stay only on your computer.</li>"
               "<li><b>Logo</b>: the logo in the toolbar opens the Geoportal in your browser.</li></ol>"
               "<h4>If the connection fails</h4><p>Look at the “Open AMB” tab of the QGIS message log panel. If the "
               "error is an HTTPS certificate error, use the <b>connection diagnostics</b> button; the plugin "
               "<b>never disables</b> certificate verification.</p><h4>Geoportal help</h4><p>To learn more about the "
               "Geoportal, see its <a href=\"{help_url}\">help page</a>.</p><h4>Authorship</h4><p>Open AMB is "
               "authored by the <b>Cartography Section</b> (Secció de Cartografia) of the Barcelona Metropolitan "
               "Area (AMB).</p>"),
        "ca": ("<p>Accés als productes cartogràfics del Geoportal de Cartografia de l'AMB des de "
               "QGIS. Les dades es carreguen dels geoserveis oficials de l'AMB; el plugin no les copia.</p>"
               "<h4>El Geoportal de Cartografia</h4><p>El <a href=\"{geoportal_url}\">Geoportal de Cartografia</a> de "
               "l'Àrea Metropolitana de Barcelona (AMB) és un servei gratuït de consulta, visualització i descàrrega "
               "de conjunts d'informació cartogràfica, agrupats per categories: el mapa topogràfic metropolità "
               "1:1.000, les fotografies de vols històrics i la guia de carrers metropolitana, entre d'altres. A més "
               "del visor web, ofereix geoserveis (protocols REST d'ESRI i estàndards OGC) que poden usar altres "
               "aplicacions. Open AMB porta aquests geoserveis a QGIS perquè els puguis carregar amb un clic i "
               "treballar-hi amb les teves pròpies eines.</p><p>Els productes es descarreguen al mateix Geoportal, "
               "que demana registre previ.</p><h4>Com s'usa</h4><ol><li><b>Menú de productes</b> (botó de capes): "
               "obre una categoria i fes clic en un producte per carregar-lo. Sota cada producte hi ha el seu "
               "<b>tall de fulls</b> com a entrada apart.</li><li><b>Catàleg i cercador</b> (botó de la lupa): tot "
               "el catàleg amb detalls, descripció, enllaços d'especificacions i llegendes, i un enllaç per "
               "<b>veure i descarregar</b> cada producte al Geoportal. Escriu al quadre de cerca per filtrar-lo "
               "(part d'un nom, en qualsevol dels tres idiomes).</li><li><b>Cercador d'adreces</b> i "
               "<b>coordenades</b> (botons de xinxeta): geocodificador de l'AMB. Amb el segon, fes clic al mapa per "
               "obtenir l'adreça més propera.</li><li><b>Gestor de pins</b>: desa llocs d'interès amb un nom "
               "(«Afegir pin» al cercador d'adreces i al resultat del clic al mapa), ves-hi i elimina'ls. Els pins "
               "es dibuixen al mapa amb el seu nom i es queden només al teu ordinador.</li><li><b>Logotip</b>: el "
               "logotip de la barra d'eines obre el Geoportal al navegador.</li></ol><h4>Si falla la connexió</h4>"
               "<p>Mira la pestanya «Open AMB» del panell de registre de missatges de QGIS. Si l'error és de "
               "certificat HTTPS, fes servir el botó de <b>diagnòstic de connexió</b>; el plugin <b>no desactiva "
               "mai</b> la verificació de certificats.</p><h4>Ajuda del Geoportal</h4><p>Per saber-ne més, consulta "
               "la seva <a href=\"{help_url}\">pàgina d'ajuda</a>.</p><h4>Autoria</h4><p>Open AMB és obra de la "
               "<b>Secció de Cartografia</b> de l'Àrea Metropolitana de Barcelona (AMB).</p>"),
        "es": ("<p>Acceso a los productos cartográficos del Geoportal de Cartografía del AMB desde "
               "QGIS. Los datos se cargan de los geoservicios oficiales del AMB; el plugin no los copia.</p>"
               "<h4>El Geoportal de Cartografía</h4><p>El <a href=\"{geoportal_url}\">Geoportal de Cartografía</a> del "
               "Área Metropolitana de Barcelona (AMB) es un servicio gratuito de consulta, visualización y descarga "
               "de conjuntos de información cartográfica, agrupados por categorías: el mapa topográfico "
               "metropolitano 1:1.000, las fotografías de vuelos históricos y la guía de calles metropolitana, entre "
               "otros. Además del visor web, ofrece geoservicios (protocolos REST de ESRI y estándares OGC) que "
               "pueden usar otras aplicaciones. Open AMB lleva estos geoservicios a QGIS para que puedas cargarlos "
               "con un clic y trabajar con ellos con tus propias herramientas.</p><p>Los productos se descargan en "
               "el propio Geoportal, que pide registro previo.</p><h4>Cómo se usa</h4><ol><li><b>Menú de "
               "productos</b> (botón de capas): abre una categoría y haz clic en un producto para cargarlo. Bajo "
               "cada producto está su <b>corte de hojas</b> como entrada aparte.</li><li><b>Catálogo y "
               "buscador</b> (botón de la lupa): todo el catálogo con detalles, descripción, enlaces de "
               "especificaciones y leyendas, y un enlace para <b>ver y descargar</b> cada producto en el "
               "Geoportal. Escribe en el cuadro de búsqueda para filtrarlo (parte de un nombre, en cualquiera de "
               "los tres idiomas).</li><li><b>Buscador de direcciones</b> y <b>coordenadas</b> (botones de "
               "chincheta): geocodificador del AMB. Con el segundo, haz clic en el mapa para obtener la dirección "
               "más cercana.</li><li><b>Gestor de pines</b>: guarda lugares de interés con un nombre («Añadir pin» "
               "en el buscador de direcciones y en el resultado del clic en el mapa), ve a ellos y elimínalos. Los "
               "pines se dibujan en el mapa con su nombre y se quedan solo en tu ordenador.</li><li><b>Logotipo</b>: "
               "el logotipo de la barra de herramientas abre el Geoportal en el navegador.</li></ol><h4>Si falla la "
               "conexión</h4><p>Mira la pestaña «Open AMB» del panel de registro de mensajes de QGIS. Si el error "
               "es de certificado HTTPS, usa el botón de <b>diagnóstico de conexión</b>; el plugin <b>nunca "
               "desactiva</b> la verificación de certificados.</p><h4>Ayuda del Geoportal</h4><p>Para saber más, "
               "consulta su <a href=\"{help_url}\">página de ayuda</a>.</p><h4>Autoría</h4><p>Open AMB es obra de "
               "la <b>Sección de Cartografía</b> (Secció de Cartografia) del Área Metropolitana de Barcelona "
               "(AMB).</p>"),
    },
    "help_version": {"en": "Version {version}", "ca": "Versió {version}", "es": "Versión {version}"},
    "help_catalogue": {
        "en": "Catalogue: revision {revision} · {date}",
        "ca": "Catàleg: revisió {revision} · {date}",
        "es": "Catálogo: revisión {revision} · {date}",
    },
    "diag_hint": {
        "en": ("The connection diagnostics check whether QGIS can reach the AMB servers and show a report you can "
               "copy. Use it if a layer does not load."),
        "ca": ("El diagnòstic de connexió comprova si QGIS pot arribar als servidors de l'AMB i mostra un informe "
               "que pots copiar. Fes-lo servir si una capa no es carrega."),
        "es": ("El diagnóstico de conexión comprueba si QGIS puede llegar a los servidores del AMB y muestra un "
               "informe que puedes copiar. Úsalo si una capa no se carga."),
    },
    "lang_label": {"en": "Language:", "ca": "Idioma:", "es": "Idioma:"},
    "lang_auto": {"en": "Automatic (follow QGIS)", "ca": "Automàtic (segueix QGIS)", "es": "Automático (seguir QGIS)"},
    "diag_btn": {"en": "Connection diagnostics…", "ca": "Diagnòstic de connexió…", "es": "Diagnóstico de conexión…"},
    # ---- diagnostics --------------------------------------------------------------------------
    "dg_title": {
        "en": "Open AMB — Connection diagnostics",
        "ca": "Open AMB — Diagnòstic de connexió",
        "es": "Open AMB — Diagnóstico de conexión",
    },
    "dg_press": {
        "en": "Press “Run” to check the connection with {host}",
        "ca": "Prem «Executa» per comprovar la connexió amb {host}",
        "es": "Pulsa «Ejecutar» para comprobar la conexión con {host}",
    },
    "dg_run": {"en": "Run", "ca": "Executa", "es": "Ejecutar"},
    "dg_copy": {"en": "Copy report", "ca": "Copia l'informe", "es": "Copiar informe"},
    "dg_report": {
        "en": "DIAGNOSTIC REPORT — Open AMB",
        "ca": "INFORME DE DIAGNÒSTIC — Open AMB",
        "es": "INFORME DE DIAGNÓSTICO — Open AMB",
    },
    "dg_env": {"en": "Environment", "ca": "Entorn", "es": "Entorno"},
    "dg_py_ssl": {"en": "Python OpenSSL", "ca": "OpenSSL de Python", "es": "OpenSSL de Python"},
    "dg_qt_ssl": {
        "en": "Qt SSL available: {ok} | library: {lib}",
        "ca": "Qt SSL disponible: {ok} | biblioteca: {lib}",
        "es": "Qt SSL disponible: {ok} | biblioteca: {lib}",
    },
    "dg_roots": {
        "en": "System root certificates seen by Qt: {n}",
        "ca": "Certificats d'arrel del sistema vistos per Qt: {n}",
        "es": "Certificados raíz del sistema vistos por Qt: {n}",
    },
    "dg_added": {
        "en": "Authorities added to QGIS: {n}",
        "ca": "Autoritats afegides a QGIS: {n}",
        "es": "Autoridades añadidas a QGIS: {n}",
    },
    "dg_t1": {
        "en": "Test 1 — request with the QGIS network stack (the one the layer uses)",
        "ca": "Prova 1 — petició amb la pila de xarxa de QGIS (la que usa la capa)",
        "es": "Prueba 1 — petición con la pila de red de QGIS (la que usa la capa)",
    },
    "dg_t2": {
        "en": "Test 2 — verified TLS handshake with Python (system store)",
        "ca": "Prova 2 — handshake TLS verificat amb Python (magatzem del sistema)",
        "es": "Prueba 2 — handshake TLS verificado con Python (almacén del sistema)",
    },
    "dg_result": {"en": "Result", "ca": "Resultat", "es": "Resultado"},
    "dg_interp": {
        "en": "Interpretation (indicative: hypotheses, not conclusions)",
        "ca": "Interpretació (orientativa; són hipòtesis, no conclusions)",
        "es": "Interpretación (orientativa; son hipótesis, no conclusiones)",
    },
    "dg_none": {
        "en": "No automatic interpretation; please send this report.",
        "ca": "Sense interpretació automàtica; envieu aquest informe.",
        "es": "Sin interpretación automática; envía este informe.",
    },
    "dg_footer": {
        "en": "None of these tests disables certificate verification.",
        "ca": "Cap d'aquestes proves desactiva la verificació de certificats.",
        "es": "Ninguna de estas pruebas desactiva la verificación de certificados.",
    },
    "in_py_ok": {
        "en": ("Python (system store) DOES verify the certificate but QGIS does NOT. The most likely cause is the "
               "QGIS environment: its TLS/OpenSSL stack lacks the necessary certification authority. Safe fix: "
               "import the CA into QGIS (Settings > Options > Authentication > Authorities)."),
        "ca": ("Python (magatzem del sistema) SÍ verifica el certificat, però QGIS NO. La causa més probable és "
               "l'entorn de QGIS: la seva pila TLS/OpenSSL no té l'autoritat de certificació necessària. Solució "
               "segura: importa la CA a QGIS (Configuració > Opcions > Autenticació > Autoritats)."),
        "es": ("Python (almacén del sistema) SÍ verifica el certificado, pero QGIS NO. La causa más probable es el "
               "entorno de QGIS: su pila TLS/OpenSSL no tiene la autoridad de certificación necesaria. Solución "
               "segura: importa la CA en QGIS (Preferencias > Opciones > Autenticación > Autoridades)."),
    },
    "in_both_fail": {
        "en": ("Neither QGIS nor Python verifies the certificate. This points to the chain reaching the client: (a) "
               "the server does not send the intermediate certificate, or (b) a network intermediary (corporate TLS "
               "inspection) re-issues the certificate with a CA your computer does not have."),
        "ca": ("Ni QGIS ni Python verifiquen el certificat. Això apunta a la cadena que arriba al client: (a) el "
               "servidor no envia el certificat intermedi, o (b) hi ha un intermediari de xarxa (inspecció TLS "
               "corporativa) que reemet el certificat amb una CA que el vostre ordinador no té."),
        "es": ("Ni QGIS ni Python verifican el certificado. Esto apunta a la cadena que llega al cliente: (a) el "
               "servidor no envía el certificado intermedio, o (b) hay un intermediario de red (inspección TLS "
               "corporativa) que reemite el certificado con una CA que tu ordenador no tiene."),
    },
    "in_tool": {
        "en": ("To see who issued the certificate that arrives, run tools/diagnose_tls.py (it is in the repository; "
               "it is not part of the plugin)."),
        "ca": ("Per veure qui ha emès el certificat que arriba, executeu tools/diagnose_tls.py (és al repositori; no "
               "forma part del plugin)."),
        "es": ("Para ver quién ha emitido el certificado que llega, ejecuta tools/diagnose_tls.py (está en el "
               "repositorio; no forma parte del plugin)."),
    },
    "in_issuer": {
        "en": ("Issuer of the received certificate: {issuer}. If it is NOT a well-known public CA (e.g. an "
               "organisation or firewall-vendor name), TLS inspection is very likely: ask IT for the root "
               "certificate and install it as an authority in QGIS."),
        "ca": ("Emissor del certificat rebut: {issuer}. Si NO és una CA pública coneguda (p. ex. un nom de "
               "l'organització o d'un fabricant de tallafocs), és molt probable que hi hagi inspecció TLS: demaneu "
               "al servei informàtic el certificat arrel i instal·leu-lo com a autoritat a QGIS."),
        "es": ("Emisor del certificado recibido: {issuer}. Si NO es una CA pública conocida (p. ej. un nombre de la "
               "organización o de un fabricante de cortafuegos), es muy probable que haya inspección TLS: pide al "
               "servicio informático el certificado raíz e instálalo como autoridad en QGIS."),
    },
    "in_intermediate": {
        "en": ("The certificate says where to download its intermediate issuer ({urls}) and the server sent only one "
               "certificate: a sign of an incomplete chain on the server."),
        "ca": ("El certificat indica on descarregar el seu emissor intermedi ({urls}) i el servidor només n'ha "
               "enviat un: indici d'una cadena incompleta al servidor."),
        "es": ("El certificado indica dónde descargar su emisor intermedio ({urls}) y el servidor solo ha enviado "
               "uno: indicio de una cadena incompleta en el servidor."),
    },
    "in_not_cert": {
        "en": "The error does not look like a certificate error (category: {kind}).",
        "ca": "L'error no sembla de certificat (categoria: {kind}).",
        "es": "El error no parece de certificado (categoría: {kind}).",
    },
    "in_all_ok": {
        "en": "All correct: QGIS and Python verify the certificate and the service answers.",
        "ca": "Tot correcte: QGIS i Python verifiquen el certificat i el servei respon.",
        "es": "Todo correcto: QGIS y Python verifican el certificado y el servicio responde.",
    },
    # ---- geocoder (address search + coordinates by clicking on the map) ----------------------
    "tb_addr": {
        "en": "Address search (AMB geocoder)",
        "ca": "Cercador d'adreces (geocodificador de l'AMB)",
        "es": "Buscador de direcciones (geocodificador del AMB)",
    },
    "tb_coords": {
        "en": "Coordinates by clicking on the map (AMB geocoder)",
        "ca": "Coordenades fent clic al mapa (geocodificador de l'AMB)",
        "es": "Coordenadas haciendo clic en el mapa (geocodificador del AMB)",
    },
    "copy": {"en": "Copy", "ca": "Copia", "es": "Copiar"},
    "addr_title": {"en": "Address search", "ca": "Cercador d'adreces", "es": "Buscador de direcciones"},
    "addr_placeholder": {
        "en": "Type an address, e.g. Gran Via…",
        "ca": "Escriu una adreça, p. ex. Gran Via…",
        "es": "Escribe una dirección, p. ej. Gran Via…",
    },
    "addr_hint": {
        "en": "Type at least {n} characters to see suggestions.",
        "ca": "Escriu almenys {n} caràcters per veure suggeriments.",
        "es": "Escribe al menos {n} caracteres para ver sugerencias.",
    },
    "addr_count": {
        "en": "{n} suggestions. Click one to locate it.",
        "ca": "{n} suggeriments. Fes clic en un per localitzar-lo.",
        "es": "{n} sugerencias. Haz clic en una para localizarla.",
    },
    "addr_none": {
        "en": "No suggestions for this text.",
        "ca": "Cap suggeriment per a aquest text.",
        "es": "Ninguna sugerencia para este texto.",
    },
    "addr_located": {"en": "Located: {label}", "ca": "Localitzat: {label}", "es": "Localizado: {label}"},
    "addr_no_coords": {
        "en": "This suggestion has no coordinates, so it cannot be placed on the map.",
        "ca": "Aquest suggeriment no té coordenades, així que no es pot situar al mapa.",
        "es": "Esta sugerencia no tiene coordenadas, así que no se puede situar en el mapa.",
    },
    "addr_error": {
        "en": "The suggestions could not be read: {error}",
        "ca": "No s'han pogut llegir els suggeriments: {error}",
        "es": "No se han podido leer las sugerencias: {error}",
    },
    "coords_hint": {
        "en": "Click on the map to get the nearest address (AMB geocoder).",
        "ca": "Fes clic al mapa per obtenir l'adreça més propera (geocodificador de l'AMB).",
        "es": "Haz clic en el mapa para obtener la dirección más cercana (geocodificador del AMB).",
    },
    "coords_title": {
        "en": "Address at the clicked point",
        "ca": "Adreça al punt clicat",
        "es": "Dirección en el punto pulsado",
    },
    "coords_result": {
        "en": ("Address: {address}\nLongitude / latitude (EPSG:4326): {lon}, {lat}\nX / Y (EPSG:{epsg}): {x}, {y}\n"
               "Match type: {match}"),
        "ca": ("Adreça: {address}\nLongitud / latitud (EPSG:4326): {lon}, {lat}\nX / Y (EPSG:{epsg}): {x}, {y}\n"
               "Tipus de coincidència: {match}"),
        "es": ("Dirección: {address}\nLongitud / latitud (EPSG:4326): {lon}, {lat}\nX / Y (EPSG:{epsg}): {x}, {y}\n"
               "Tipo de coincidencia: {match}"),
    },
    "coords_error": {
        "en": "No address for that point: {error}",
        "ca": "No hi ha adreça per a aquest punt: {error}",
        "es": "No hay dirección para ese punto: {error}",
    },
    "geo_blocked": {
        "en": "The geocoder URL was refused: it must be https and on an allowed AMB host.",
        "ca": "S'ha rebutjat l'URL del geocodificador: ha de ser https i d'un servidor de l'AMB permès.",
        "es": "Se ha rechazado la URL del geocodificador: debe ser https y de un servidor del AMB permitido.",
    },
    "geo_net_error": {
        "en": "The geocoder did not answer: {error}",
        "ca": "El geocodificador no ha respost: {error}",
        "es": "El geocodificador no ha respondido: {error}",
    },
    "geo_unauth": {
        "en": ("The AMB address service did not authorise this client (a valid client key is required)."),
        "ca": ("El servei d'adreces de l'AMB no ha autoritzat aquest client (cal una clau de client vàlida)."),
        "es": ("El servicio de direcciones del AMB no ha autorizado a este cliente (hace falta una clave de cliente "
               "válida)."),
    },
    "tb_pins": {"en": "Pin manager", "ca": "Gestor de pins", "es": "Gestor de pines"},
    "pin_add": {"en": "Add pin", "ca": "Afegir pin", "es": "Añadir pin"},
    "pm_title": {"en": "Open AMB — Pin manager", "ca": "Open AMB — Gestor de pins", "es": "Open AMB — Gestor de pines"},
    "pm_hint": {
        "en": ("To add a pin, find an address or click on the map and press “Add pin”. Here you can go to your pins "
               "or delete them."),
        "ca": ("Per afegir un pin, cerca una adreça o fes clic al mapa i prem «Afegir pin». Aquí pots anar als teus "
               "pins o eliminar-los."),
        "es": ("Para añadir un pin, busca una dirección o haz clic en el mapa y pulsa «Añadir pin». Aquí puedes ir a "
               "tus pines o eliminarlos."),
    },
    "pm_new": {"en": "New pin", "ca": "Nou pin", "es": "Nuevo pin"},
    "pm_name_ph": {"en": "Name of the pin", "ca": "Nom del pin", "es": "Nombre del pin"},
    "pm_save": {"en": "Save", "ca": "Desa", "es": "Guardar"},
    "pm_discard": {"en": "Discard", "ca": "Descarta", "es": "Descartar"},
    "pm_list": {"en": "Saved pins ({n})", "ca": "Pins desats ({n})", "es": "Pines guardados ({n})"},
    "pm_empty": {
        "en": "There are no saved pins yet.",
        "ca": "Encara no hi ha cap pin desat.",
        "es": "Todavía no hay ningún pin guardado.",
    },
    "pm_goto": {"en": "Go to pin", "ca": "Vés al pin", "es": "Ir al pin"},
    "pm_delete": {"en": "Delete", "ca": "Elimina", "es": "Eliminar"},
    "pm_delete_q": {
        "en": "Delete the pin “{name}”?",
        "ca": "Vols eliminar el pin «{name}»?",
        "es": "¿Eliminar el pin «{name}»?",
    },
    "pm_show": {
        "en": "Show the pins on the map",
        "ca": "Mostra els pins al mapa",
        "es": "Mostrar los pines en el mapa",
    },
    "pm_saved": {"en": "Pin “{name}” saved.", "ca": "Pin «{name}» desat.", "es": "Pin «{name}» guardado."},
    "pm_recovered": {
        "en": "The pins file could not be read; a copy was kept next to it (.bad) and the list starts empty.",
        "ca": ("No s'ha pogut llegir el fitxer de pins; se n'ha conservat una còpia al costat (.bad) i la llista "
               "comença buida."),
        "es": "No se pudo leer el archivo de pines; se guardó una copia al lado (.bad) y la lista empieza vacía.",
    },
    "pin_err_name": {
        "en": "Write a name (up to 60 characters).",
        "ca": "Escriu un nom (fins a 60 caràcters).",
        "es": "Escribe un nombre (hasta 60 caracteres).",
    },
    "pin_err_limit": {
        "en": "The limit of 500 pins was reached: delete some first.",
        "ca": "S'ha arribat al límit de 500 pins: n'has d'eliminar algun.",
        "es": "Se alcanzó el límite de 500 pines: elimina alguno antes.",
    },
    "pin_err_point": {
        "en": "This place has no valid coordinates.",
        "ca": "Aquest lloc no té coordenades vàlides.",
        "es": "Este lugar no tiene coordenadas válidas.",
    },
    "pin_err_save": {
        "en": "The pin could not be saved in your QGIS profile folder.",
        "ca": "No s'ha pogut desar el pin a la carpeta del perfil de QGIS.",
        "es": "No se pudo guardar el pin en la carpeta del perfil de QGIS.",
    },
}
