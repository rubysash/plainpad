"""Unit tests for TextNormalizer: what Normalize converts, keeps, and
removes."""

import pytest

from plainpad.text_normalize import TextNormalizer


@pytest.mark.parametrize(("raw", "clean"), [
    ("\u201chi\u201d", '"hi"'),
    ("it\u2019s", "it's"),
    ("wait\u2026", "wait..."),
    ("a\u2014b", "a - b"),
    ("a \u2014 b", "a - b"),
    ("a\u00a0\u2014\u00a0b", "a - b"),
    ("1\u20132", "1-2"),
    ("x\u2212y", "x-y"),
    ("a\u00a0b\u202fc\u2009d", "a b c d"),
    ("line\u2028two\vthree", "line\ntwo\nthree"),
], ids=repr)
def test_converts_to_plain_forms(raw: str, clean: str) -> None:
    assert TextNormalizer().normalize(raw).text == clean


@pytest.mark.parametrize("text", [
    "Plain ASCII: ~!@#$%^&*()_+{}|:<>?`-=[]\\;',./",
    "tab\there\r\nnext",
    "caf\u00e9 \u00fcber ni\u00f1o \u00e7a \u00f8 stra\u00dfe "
    "\u0142\u00f3d\u017a",
    "cafe\u0301",
    "\u0393\u03b5\u03b9\u03ac \u043f\u0440\u0438\u0432\u0435\u0442 "
    "\u65e5\u672c\u8a9e \u0645\u0631\u062d\u0628\u0627 "
    "\u0928\u092e\u0938\u094d\u0924\u0947",
    "\u00a9 \u00ae \u2122 \u20ac5 \u00a33 \u00a5 \u00a2 20\u00b0 \u00b12",
    "2\u00d73 6\u00f72 \u00a71 \u00b6 \u00bfs\u00ed? "
    "\u00a1s\u00ed! \u00aboui\u00bb",
    "digits 0123456789",
], ids=repr)
def test_keeps_real_text(text: str) -> None:
    result = TextNormalizer().normalize(text)
    assert result.text == text
    assert not result.changed


@pytest.mark.parametrize(("raw", "clean"), [
    ("zero\u200bwidth\u200c\u200d\ufeff", "zerowidth"),
    ("soft\u00adhyphen", "softhyphen"),
    ("\u202eltr\u202c\u2066x\u2069", "ltrx"),
    ("tag\U000e0041\U000e0042", "tag"),
    ("a\u3164b\u034fc", "abc"),
    ("bell\x07null\x00", "bellnull"),
    ("Great \U0001f389 job", "Great job"),
    ("Done \u2705", "Done"),
    ("\u2705 Done", "Done"),
    ("a \U0001f389b", "a b"),
    ("x\U0001f468\u200d\U0001f469\u200d\U0001f467y", "xy"),
    ("hi \U0001f44d\U0001f3fd there", "hi there"),
    ("flag \U0001f1fa\U0001f1f8 here", "flag here"),
    ("1\ufe0f\u20e3", "1"),
    ("one \U0001f389 \U0001f389 two", "one two"),
    ("\u2022 first item", "first item"),
    ("go \u2192 there", "go there"),
], ids=repr)
def test_removes_everything_else(raw: str, clean: str) -> None:
    assert TextNormalizer().normalize(raw).text == clean


@pytest.mark.parametrize(("raw", "clean"), [
    ("\u2014 Mark Twain", "-- Mark Twain"),
    ("x\n\u2014 quote", "x\n-- quote"),
    ("word\u2014", "word -"),
    ("end \u2014\nnext", "end -\nnext"),
    ("a\u2014\u2014\u2014b", "a - b"),
], ids=repr)
def test_long_dash_at_line_edges_makes_no_list_or_trailing_space(
    raw: str, clean: str
) -> None:
    assert TextNormalizer().normalize(raw).text == clean


@pytest.mark.parametrize(("raw", "clean"), [
    ("Done \u2705, next", "Done, next"),
    ("Let\u2019s go \U0001f680!", "Let's go!"),
    ("Shipped \U0001f680.", "Shipped."),
    ("(\U0001f389 yay)", "(yay)"),
    ('said \U0001f389 "hi"', 'said "hi"'),
], ids=repr)
def test_removal_leaves_no_space_inside_punctuation(
    raw: str, clean: str
) -> None:
    assert TextNormalizer().normalize(raw).text == clean


@pytest.mark.parametrize(("raw", "clean"), [
    ("a  \U0001f389  b", "a b"),
    ("a \U0001f389   b", "a b"),
], ids=repr)
def test_all_spaces_around_a_removal_collapse_to_one(
    raw: str, clean: str
) -> None:
    assert TextNormalizer().normalize(raw).text == clean


@pytest.mark.parametrize(("raw", "clean"), [
    ("Tasks:\n- \u2705\n- done", "Tasks:\n- done"),
    ("Tasks:\n* \u2705", "Tasks:"),
    ("- \u2705\nnext", "next"),
    ("1. \u2705\n2. ok", "2. ok"),
    ("- keep \u2705\n- x", "- keep\n- x"),
    ("a - \u2705 b", "a - b"),
    ("x\n3.\u2705", "x\n3."),
    ("-\u2705\nnext", "-\nnext"),
], ids=repr)
def test_emptied_list_item_is_dropped(raw: str, clean: str) -> None:
    assert TextNormalizer().normalize(raw).text == clean


def test_line_breaks_are_their_own_kind() -> None:
    result = TextNormalizer().normalize("a\u2028b\vc")
    assert result.counts == {"line_breaks": 2}
    assert result.summary() == "Normalized: 2 line breaks"


def test_removal_at_line_ends_leaves_no_stray_space() -> None:
    raw = "Done \u2705\n\u2705 Next"
    assert TextNormalizer().normalize(raw).text == "Done\nNext"


def test_counts_by_kind() -> None:
    result = TextNormalizer().normalize(
        "\u201ca\u201d\u2014\U0001f389\u200b"
    )
    assert result.counts == {"quotes": 2, "dashes": 1, "removed": 2}


def test_summary_lists_kinds_in_order_with_plurals() -> None:
    result = TextNormalizer().normalize("\u201ca\u201d\u2014\u00a0x\u2026")
    assert result.summary() == (
        "Normalized: 2 smart quotes, 1 dash, 1 ellipsis, 1 odd space"
    )


def test_summary_counts_removed_characters() -> None:
    result = TextNormalizer().normalize("a\U0001f389\u200bb")
    assert result.summary() == "Normalized: 2 removed characters"


def test_clean_text_is_unchanged() -> None:
    result = TextNormalizer().normalize("plain")
    assert result.text == "plain"
    assert result.changed is False
    assert result.counts == {}
    assert result.summary() == "Nothing to normalize"
