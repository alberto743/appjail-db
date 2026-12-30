# SPDX-FileCopyrightText: 2026 Alberto P
# SPDX-License-Identifier: MPL-2.0

import pytest

from appjail_db import catalog, sanitize, textsafe
from appjail_db.catalog import App


@pytest.mark.parametrize("ch", ["\u0600", "\U0001d173", "\ue000", "\u0378", "\ud800"])
def test_what_textsafe_lets_through_is_stripped(ch):
    assert textsafe.clean(ch) == ch
    assert sanitize.remove(f"a{ch}b") == ("ab", {ch: 1})


def test_ordinary_text_stays():
    for text in ("\u2764\ufe0f", "café \u4e2d\u6587"):
        assert sanitize.remove(text) == (text, {})


def test_stripping_is_idempotent_and_leaves_clean_text_alone():
    once, _ = sanitize.remove("x\ue000\ue000y\u0378")
    assert once == "xy" and sanitize.remove(once) == ("xy", {})


def test_sanitize_cleans_description_and_note_and_reports_each():
    cat = catalog.Catalog((App("a", "one\ue000two\ue000", "github:o/a", "n\u0600"), App("b", "fine", "github:o/b")), "o", "r")
    clean, lines = sanitize.sanitize(cat)
    assert [(a.description, a.note) for a in clean.apps] == [("onetwo", "n"), ("fine", "")]
    assert lines == ["a: description: stripped U+E000 x2", "a: note: stripped U+0600"]
    assert (clean.origin, clean.revision) == ("o", "r")


def test_a_description_that_was_only_unwanted_characters_becomes_empty():
    clean, _ = sanitize.sanitize(catalog.Catalog((App("a", "\ue000 \ue000", "github:o/a"),)))
    assert clean.apps[0].description == ""


def test_a_description_that_is_a_copyright_notice_is_dropped_and_reported():
    cat = catalog.Catalog((App("a", "Copyright \u00a9 2018 X", "github:o/a"), App("b", "(c) 2020 Y", "github:o/b")))
    clean, lines = sanitize.sanitize(cat)
    assert [a.description for a in clean.apps] == ["", ""]
    assert lines == ["a: description: dropped copyright notice", "b: description: dropped copyright notice"]


def test_a_description_that_only_mentions_copyright_is_kept():
    text = "Tool to check copyright headers"
    clean, lines = sanitize.sanitize(catalog.Catalog((App("a", text, "github:o/a"),)))
    assert clean.apps[0].description == text and lines == []
