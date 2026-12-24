"""Tests for plainpad.frontmatter and plainpad.file_times."""

import json
from datetime import datetime, timedelta, timezone

from plainpad.file_times import time_from_timestamp_name
from plainpad.frontmatter import (
    body_of, field_line, field_value, find_block, format_time,
    has_frontmatter, new_block)
from plainpad.frontmatter_edit import (
    with_lastmod, with_missing_fields, with_title_renamed)

TZ = timezone(timedelta(hours=-6))
WHEN = datetime(2026, 11, 29, 17, 27, 46, tzinfo=TZ)
LATER = datetime(2026, 12, 18, 9, 14, 3, tzinfo=TZ)


def test_new_block_is_hugo_yaml() -> None:
    assert new_block("Chili", WHEN, LATER) == (
        '---\ntitle: "Chili"\ndate: 2026-11-29T17:27:46-06:00\n'
        "lastmod: 2026-12-18T09:14:03-06:00\ndraft: false\ntags: []\n"
        "---\n\n"
    )


def test_body_of_strips_block() -> None:
    assert body_of(new_block("A", WHEN, WHEN) + "# Hi\n") == "\n# Hi\n"


def test_horizontal_rule_is_not_frontmatter() -> None:
    text = "---\n\nJust a rule above.\n"
    assert not has_frontmatter(text)
    out = with_missing_fields(text, "n", WHEN, WHEN)
    assert out.endswith(text) and has_frontmatter(out)


def test_crlf_block_is_found_and_kept_crlf() -> None:
    text = '---\r\ntitle: "x"\r\n---\r\nbody\r\n'
    assert has_frontmatter(text)
    out = with_lastmod(text, LATER)
    assert "lastmod: 2026-12-18T09:14:03-06:00\r\n" in out
    assert "\n" not in out.replace("\r\n", "")


def test_bom_and_trailing_spaces_are_allowed() -> None:
    text = '\ufeff---  \ntitle: "x"\n--- \nbody\n'
    assert has_frontmatter(text)
    assert body_of(text) == "body\n"
    assert with_lastmod(text, LATER).startswith("\ufeff---  \nlastmod")


def test_missing_fields_keep_existing_lines_and_values() -> None:
    text = ("---\ntitle: Mine\n# a comment\nlastmod: 2020-01-01\n"
            "tags:\n  - a\ncustom: 1\n---\nbody\n")
    out = with_missing_fields(text, "ignored", WHEN, LATER)
    assert "title: Mine\n# a comment\nlastmod: 2020-01-01\n" in out
    assert "tags:\n  - a\ncustom: 1\n" in out
    assert "date: 2026-11-29T17:27:46-06:00\n" in out
    assert "draft: false\n" in out and out.count("tags") == 1


def test_missing_fields_go_in_field_order() -> None:
    out = with_missing_fields("---\ncustom: 1\n---\n", "T", WHEN, LATER)
    keys = [line.split(":")[0] for line in out.splitlines()[1:-1]]
    assert keys == ["title", "date", "lastmod", "draft", "tags", "custom"]


def test_toml_block_gets_toml_lines() -> None:
    text = '+++\ntitle = "T"\n[params]\nx = 1\n+++\nbody\n'
    out = with_missing_fields(text, "T", WHEN, WHEN)
    assert out.startswith('+++\ndate = 2026-11-29T17:27:46-06:00\n')
    assert "draft = false\n" in out and '[params]\nx = 1\n' in out


def test_json_block_gets_missing_keys_in_order() -> None:
    text = '{\n  "title": "J",\n  "z": 1\n}\nbody\n'
    out = with_missing_fields(text, "J", WHEN, WHEN)
    block = json.loads(out[: find_block(out)[1]])
    assert list(block)[:2] == ["title", "z"] and block["draft"] is False
    assert block["tags"] == [] and block["date"].startswith("2026-11-29")
    assert out.endswith("body\n")


def test_with_lastmod_replaces_existing() -> None:
    out = with_lastmod(new_block("A", WHEN, WHEN), LATER)
    assert out.count("lastmod:") == 1 and "09:14:03" in out


def test_with_lastmod_adds_when_absent() -> None:
    out = with_lastmod("---\ntitle: a\n---\n", LATER)
    assert out == "---\nlastmod: 2026-12-18T09:14:03-06:00\ntitle: a\n---\n"


def test_with_lastmod_leaves_blockless_text() -> None:
    assert with_lastmod("plain\n", LATER) == "plain\n"


def test_with_lastmod_in_json_and_toml() -> None:
    out = with_lastmod('{"title": "a"}\nbody\n', LATER)
    block = json.loads(out[: find_block(out)[1]])
    assert block["lastmod"].startswith("2026-12")
    out = with_lastmod("+++\nlastmod = 2020-01-01\n+++\n", LATER)
    assert out == "+++\nlastmod = 2026-12-18T09:14:03-06:00\n+++\n"


def test_title_renamed_only_when_unchanged() -> None:
    text = new_block("Old", WHEN, WHEN)
    renamed = with_title_renamed(text, "Old", "New")
    assert field_value(renamed, "title") == "New"
    mine = text.replace('"Old"', '"Mine"')
    assert with_title_renamed(mine, "Old", "New") == mine


def test_title_renamed_in_toml_and_json() -> None:
    toml = '+++\ntitle = "Old"\n+++\n'
    assert field_value(with_title_renamed(toml, "Old", "New"), "title") == (
        "New")
    data = '{"title": "Old"}\nbody\n'
    assert field_value(with_title_renamed(data, "Old", "New"), "title") == (
        "New")


def test_field_value_unquotes_scalars() -> None:
    text = "---\na: \"x y\"\nb: 'z'\nc: bare  \n---\n"
    assert field_value(text, "a") == "x y"
    assert field_value(text, "b") == "z"
    assert field_value(text, "c") == "bare"
    assert field_value(text, "d") is None
    assert field_value("no block", "a") is None


def test_field_line_reports_index() -> None:
    assert field_line(new_block("A", WHEN, LATER), "lastmod") == (
        3, "lastmod: 2026-12-18T09:14:03-06:00")


def test_timestamp_names_parse() -> None:
    assert time_from_timestamp_name("2026-11-29_172746-2").hour == 17
    assert time_from_timestamp_name("2026-11-29_172746").minute == 27
    assert time_from_timestamp_name("Chili") is None


def test_format_time_makes_naive_local() -> None:
    assert format_time(datetime(2026, 1, 2, 3, 4, 5))[:19] == (
        "2026-01-02T03:04:05")
