"""The explorer and crownfirst atlas are redirects: an old hash lands on the same species in the tree map."""

import json
import subprocess

import pytest
from conftest import DASHBOARD, REPO, load


@pytest.fixture(scope="module")
def retired():
    return load("_retired_pages_under_test", DASHBOARD / "retired_pages.py")


def translate(retired, fragment):
    script = (
        f"const to={retired.TRANSLATE};process.stdout.write(to({json.dumps(fragment)}))"
    )
    return subprocess.run(
        ["node", "-e", script], check=True, capture_output=True, text=True
    ).stdout


@pytest.mark.parametrize(
    "fragment, target",
    [
        (
            "#source=prediction&search=ficus%20maxima",
            "tree-map.html#species=Ficus%20maxima",
        ),
        (
            "#source=recorded&search=Ficus+insipida",
            "tree-map.html#species=Ficus%20insipida",
        ),
        ("#search=Ficus%20a%26b%2Fc", "tree-map.html#species=Ficus%20a%26b%2Fc"),
        ("#search=%20miconia%20", "tree-map.html#species=Miconia"),
        ("", "tree-map.html"),
        ("#", "tree-map.html"),
        ("#search=", "tree-map.html"),
        ("#source=mixed&frame=DJI_0001.JPG&page=3&layout=tree", "tree-map.html"),
        ("#taxon=gbif:123&unknown=1", "tree-map.html"),
    ],
)
def test_old_hash_lands_on_the_same_species(retired, fragment, target):
    assert translate(retired, fragment) == target


@pytest.mark.parametrize("name", ["explorer.html", "crownfirst-atlas.html"])
def test_published_redirect_is_the_generated_page(retired, name):
    page = (REPO / "docs" / name).read_text()
    assert page == retired.redirect_page()
    assert 'http-equiv="refresh"' in page and "tree-map.html" in page
