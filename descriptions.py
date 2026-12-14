# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-2.0-or-later
"""Product descriptions: a safe subset of HTML. No QGIS dependency (testable anywhere).

The texts come from the Geoportal (Word-style HTML) and, later, from a catalog published by a server. Whatever the
source, ``clean_html`` rewrites them with a fixed list of harmless tags and NO attributes (except the size of table
cells), so a description can never load an image, follow a link, run a script or change the look of the dialog.
"""
import html
import re

LANGS = ("ca", "en", "es")
MAX_CHARS = 20000          # per description
MAX_DEPTH = 8

# tag -> tag written in the result (None: the tag is dropped, its text is kept)
_ALLOWED = {
    "p": "p", "br": "br", "b": "b", "strong": "b", "i": "i", "em": "i", "u": "u", "sub": "sub", "sup": "sup",
    "ul": "ul", "ol": "ol", "li": "li",
    "table": "table", "thead": "thead", "tbody": "tbody", "tr": "tr", "td": "td", "th": "th",
}
_VOID = {"br"}
_DROP_WITH_CONTENT = {"script", "style", "head", "title", "iframe", "object", "embed", "svg", "template", "xml"}
_TAG_RE = re.compile(r"(<[^<>]*>)")
_NAME_RE = re.compile(r"^<\s*(/?)\s*([A-Za-z][A-Za-z0-9:]*)")
_SPAN_RE = re.compile(r"\b(colspan|rowspan)\s*=\s*[\"']?\s*([0-9]{1,2})\b", re.I)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
_CONDITIONAL_RE = re.compile(r"<!\[.*?\]>", re.S)
_TABLE_OPEN = '<table border="1" cellspacing="0" cellpadding="4">'
_TEXT_BLOCKS = ("p", "td", "th", "li")


def _open_tag(name, raw):
    if name == "table":
        return _TABLE_OPEN
    if name in ("td", "th"):
        spans = "".join(' %s="%s"' % (k.lower(), v) for k, v in _SPAN_RE.findall(raw) if 1 <= int(v) <= 20)
        return "<%s%s>" % (name, spans)
    return "<%s>" % name


def clean_html(text):
    """Return ``text`` rewritten as safe HTML (see the module docstring). Never raises; ``""`` if nothing is left."""
    if not isinstance(text, str):
        return ""
    text = _COMMENT_RE.sub("", text.replace("\x00", ""))
    text = _CONDITIONAL_RE.sub("", text)
    if "<p" not in text.lower():
        # plain text with blank lines between paragraphs
        parts = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
        text = "".join("<p>%s</p>" % part for part in parts)
    out, stack, skip = [], [], None
    for token in _TAG_RE.split(text):
        if not token:
            continue
        if token.startswith("<") and token.endswith(">"):
            m = _NAME_RE.match(token)
            if not m:
                continue
            closing, name = bool(m.group(1)), m.group(2).lower()
            if skip:
                if closing and name == skip:
                    skip = None
                continue
            if not closing and name in _DROP_WITH_CONTENT and not token.rstrip().endswith("/>"):
                skip = name
                continue
            tag = _ALLOWED.get(name)
            if not tag:
                continue                    # span, div, font, a, img, o:p ... : the text inside stays
            if closing:
                if tag in stack:
                    while stack:
                        top = stack.pop()
                        out.append("</%s>" % top)
                        if top == tag:
                            break
                continue
            if tag == "br":
                out.append("<br>")
                continue
            if tag == "p" and stack and stack[-1] == "p":
                out.append("</p>")
                stack.pop()
            if tag in ("table", "ul", "ol") and "p" in stack and stack[-1] == "p":
                out.append("</p>")           # a table or list cannot live inside a paragraph
                stack.pop()
            if len(stack) >= MAX_DEPTH:
                continue
            out.append(_open_tag(tag, token))
            stack.append(tag)
        elif not skip:
            piece = re.sub(r"\s+", " ", html.unescape(token).replace("\xa0", " "))
            if piece.strip() or (out and not out[-1].startswith("<t") and piece):
                out.append(html.escape(piece, quote=False))
    while stack:
        out.append("</%s>" % stack.pop())
    result = "".join(out).strip()
    result = re.sub(r"<(p|li|td|th)>\s*</\1>", lambda m: m.group(0) if m.group(1) in ("td", "th") else "", result)
    result = re.sub(r"<p>\s+", "<p>", result)
    result = re.sub(r"\s+</p>", "</p>", result)
    if not re.sub(r"<[^>]*>", "", result).strip():
        return ""
    return _truncate(result) if len(result) > MAX_CHARS else result


def _truncate(result):
    """Too long: keep whole paragraphs until the limit is reached."""
    kept, size = [], 0
    for chunk in re.findall(r"<p>.*?</p>", result, re.S):
        if size + len(chunk) > MAX_CHARS:
            break
        kept.append(chunk)
        size += len(chunk)
    return "".join(kept)


def clean_descriptions(value):
    """``{"ca": html, "en": html, "es": html}`` -> same shape, every text cleaned, empty ones removed."""
    if not isinstance(value, dict):
        return {}
    result = {}
    for lang in LANGS:
        cleaned = clean_html(value.get(lang))
        if cleaned:
            result[lang] = cleaned
    return result
