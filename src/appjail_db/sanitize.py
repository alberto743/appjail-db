# SPDX-FileCopyrightText: 2026 Alberto P
# SPDX-License-Identifier: MPL-2.0

"""Strip from the texts of a catalog what `textsafe.clean` (a copy of appjail's) lets through.

`textsafe.clean` removes escape sequences, control characters and the known invisible or spoofing characters; this goes
further, for what is published here: any character of the Unicode categories Cf (format), Zl and Zp (line and paragraph
separators), Co (private use), Cs (surrogates) and Cn (unassigned). The categories decide, not a list of code points,
so what Unicode adds later is covered. A description that is only a copyright notice is dropped. Stripping never fails
the build; what is stripped or dropped here is reported.
"""

import re
import unicodedata
from collections import Counter

from . import catalog

CATEGORIES = {"Cf", "Zl", "Zp", "Co", "Cs", "Cn"}
FIELDS = ("description", "note")
NOTICE = re.compile(r"\s*(copyright\b|\(c\)|©)", re.IGNORECASE)


def unwanted(ch):
    return unicodedata.category(ch) in CATEGORIES


def remove(text):
    """(text without the unwanted characters, Counter of what was removed)."""
    found = Counter(ch for ch in text if unwanted(ch))
    if not found:
        return text, found
    return "".join(ch for ch in text if ch not in found), found


def sanitize(cat):
    """(the Catalog without the unwanted characters, report lines naming what was stripped, per app and field)."""
    apps, lines = [], []
    for app in cat.apps:
        values = {}
        for field in FIELDS:
            values[field], found = remove(getattr(app, field))
            if found:
                chars = ", ".join(f"U+{ord(c):04X}" + (f" x{n}" if n > 1 else "") for c, n in sorted(found.items()))
                lines.append(f"{app.name}: {field}: stripped {chars}")
        if NOTICE.match(values["description"]):
            values["description"] = ""
            lines.append(f"{app.name}: description: dropped copyright notice")
        apps.append(catalog.App(app.name, values["description"].strip(), app.source, values["note"].strip()))
    return catalog.Catalog(tuple(apps), cat.origin, cat.revision), lines
