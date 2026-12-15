"""The page that shows how the tree map is built: one box and one text per file, layer, rule and output, and no link out of the site."""

import re

import pytest
from conftest import DASHBOARD, load


@pytest.fixture(scope="module")
def builder():
    return load("_build_tree_map_workflow_under_test", DASHBOARD / "build_tree_map_workflow.py")


@pytest.fixture(scope="module")
def page(builder, tmp_path_factory):
    out = tmp_path_factory.mktemp("site") / builder.PAGE
    builder.build(out)
    return out.read_text(encoding="utf-8")


def test_the_page_has_the_nav_and_every_placeholder_is_filled(page):
    assert "__" not in page and "\u2014" not in page
    assert 'aria-current="page">How the map is built</a>' in page and "site-stamp" not in page
    assert '<main id="main-content" tabindex="-1">' in page and "build final21e" in page


def test_every_box_has_a_link_in_the_diagram_and_its_text_below(builder, page):
    nodes = [node[0] for node in builder.assets.NODES]
    assert len(nodes) == len(set(nodes)) == 17
    for key in nodes:
        assert f'id="n-{key}" href="#{key}"' in page and '<article class="ref' in page and f'id="{key}"><header>' in page, key
    assert set(re.findall(r'href="#([a-z0-9-]+)"', page)) <= set(nodes) | {"n-" + key for key in nodes} | {"main-content"}


def test_every_arrow_joins_two_boxes_and_every_input_file_reaches_the_map(builder):
    assets = builder.assets
    stage = {node[0]: node[1] for node in assets.NODES}
    assert all(a in stage and b in stage for a, b, _ in assets.EDGES)

    def reaches(key):
        return key == "map-files" or any(reaches(b) for a, b, _ in assets.EDGES if a == key)

    inputs = [key for key, number in stage.items() if number == 1]
    assert len(inputs) == 9 and all(reaches(key) for key in inputs)


def test_the_counts_of_the_build_are_on_the_page(page):
    for count in ("220,744", "73,876", "27,858", "641,101", "623,588", "266,066", "322,478", "266,064", "3,590", "37,473"):
        assert count in page, count


def test_the_page_calls_nothing_and_links_no_map_or_bucket(page):
    assert set(re.findall(r"https?://([a-z0-9.]+)", page)) == {"www.w3.org"}
    assert "fetch(" not in page and "<iframe" not in page and "<img" not in page
