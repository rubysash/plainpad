"""Tests for plainpad.image_references."""

from plainpad.image_references import rewrite_image_addresses


def swap(address: str) -> str | None:
    """Prefix png and svg addresses; leave everything else."""
    if address.endswith((".png", ".svg")):
        return "NEW/" + address
    return None


def test_markdown_image_keeps_alt_and_title():
    text = 'See ![A cat](cat.png "Kitty") here.\n'
    assert rewrite_image_addresses(text, swap) == (
        'See ![A cat](NEW/cat.png "Kitty") here.\n')


def test_angle_bracket_address():
    text = "![x](<my cat.png>)\n"
    assert rewrite_image_addresses(text, swap) == "![x](<NEW/my cat.png>)\n"


def test_reference_definition_used_by_image():
    text = "![x][pic]\n\n[pic]: a.png\n[other]: b.png\n"
    assert rewrite_image_addresses(text, swap) == (
        "![x][pic]\n\n[pic]: NEW/a.png\n[other]: b.png\n")


def test_reference_ids_ignore_case_and_shortcut_form():
    text = "![Pic]\n\n[pic]: a.png\n"
    assert rewrite_image_addresses(text, swap) == (
        "![Pic]\n\n[pic]: NEW/a.png\n")


def test_img_tag_and_shortcode():
    text = ('<img src="a.svg" alt="">\n'
            '{{< figure src="b.png" caption="c" >}}\n'
            "{{% figure src='c.png' %}}\n")
    assert rewrite_image_addresses(text, swap) == (
        '<img src="NEW/a.svg" alt="">\n'
        '{{< figure src="NEW/b.png" caption="c" >}}\n'
        "{{% figure src='NEW/c.png' %}}\n")


def test_code_is_never_touched():
    text = "```\n![](a.png)\n```\nand `![](b.png)`\n~~~\n![](c.png)\n~~~\n"
    assert rewrite_image_addresses(text, swap) == text


def test_text_after_code_is_still_rewritten():
    text = "`x` ![](a.png) ```![](b.png)``` ![](c.png)\n"
    assert rewrite_image_addresses(text, swap) == (
        "`x` ![](NEW/a.png) ```![](b.png)``` ![](NEW/c.png)\n")


def test_frontmatter_values():
    text = ("---\nimage: x.png\nimages:\n  - \"y.png\"\ncover:\n"
            "  image: z.png\ntitle: a.png-ish\n---\n![](w.png)\n")
    assert rewrite_image_addresses(text, swap) == (
        "---\nimage: NEW/x.png\nimages:\n  - \"NEW/y.png\"\ncover:\n"
        "  image: NEW/z.png\ntitle: a.png-ish\n---\n![](NEW/w.png)\n")


def test_toml_frontmatter_and_crlf_kept():
    text = '+++\r\nimage = "x.png"\r\n+++\r\nHi ![](a.png)\r\n'
    assert rewrite_image_addresses(text, swap) == (
        '+++\r\nimage = "NEW/x.png"\r\n+++\r\nHi ![](NEW/a.png)\r\n')


def test_frontmatter_extension_is_case_insensitive():
    seen = []
    text = "---\nimage: X.PNG\n---\n"
    rewrite_image_addresses(text, lambda a: seen.append(a))
    assert seen == ["X.PNG"]


def test_json_frontmatter_edited_in_place():
    text = '{\n  "image": "x.png",\n  "title": "t"\n}\nbody ![](a.png)\n'
    assert rewrite_image_addresses(text, swap) == (
        '{\n  "image": "NEW/x.png",\n  "title": "t"\n}\n'
        'body ![](NEW/a.png)\n')


def test_none_leaves_original():
    text = ("---\nimage: x.png\n---\n![a](b.png)\n[r]: c.png\n"
            '<img src="d.png">\n')
    assert rewrite_image_addresses(text, lambda a: None) == text


def test_each_address_offered_once_per_occurrence():
    seen = []
    text = "![](a.png) ![](a.png)\n<img src=\"b.png\">\n"
    rewrite_image_addresses(text, lambda a: seen.append(a))
    assert seen == ["a.png", "a.png", "b.png"]


def test_yaml_flow_array_quoted_and_bare():
    text = ('---\nimages: ["a.png", \'b.svg\', c.png]\n'
            'tags: [x, "d.txt"]\n---\n')
    assert rewrite_image_addresses(text, swap) == (
        '---\nimages: ["NEW/a.png", \'NEW/b.svg\', NEW/c.png]\n'
        'tags: [x, "d.txt"]\n---\n')


def test_toml_flow_array_with_crlf():
    text = '+++\r\nimages = ["a.png","b.png"]  # c\r\n+++\r\n'
    assert rewrite_image_addresses(text, swap) == (
        '+++\r\nimages = ["NEW/a.png","NEW/b.png"]  # c\r\n+++\r\n')


def test_inline_maps_change_values_not_keys():
    text = ('---\ncover: { image: a.png, "x.png": 1, alt: "t" }\n---\n'
            '+++\n')
    assert rewrite_image_addresses(text, swap) == (
        '---\ncover: { image: NEW/a.png, "x.png": 1, alt: "t" }\n---\n'
        '+++\n')
    toml = '+++\ncover = { image = "a.png", alt = "t" }\n+++\n'
    assert rewrite_image_addresses(toml, swap) == (
        '+++\ncover = { image = "NEW/a.png", alt = "t" }\n+++\n')


def test_mixed_array_only_image_item_changes():
    text = '---\nlist: [one, "two words", z.png, 3]\n---\n'
    assert rewrite_image_addresses(text, swap) == (
        '---\nlist: [one, "two words", NEW/z.png, 3]\n---\n')
