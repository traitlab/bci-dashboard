"""Keyboard skip navigation must not replace hash-based photo state."""

import json
import re
import subprocess
from html.parser import HTMLParser

import pytest
from conftest import DASHBOARD, load


class SkipLink(HTMLParser):
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("class") == "site-skip":
            self.attributes = attrs


@pytest.mark.parametrize("fragment", [
    "#source=recorded&status=compare&frame=photo%20one.JPG",
    "#frame=photo.JPG&view=locations",
    "#frame=photo.JPG&view=models",
])
def test_keyboard_skip_preserves_photo_task_and_filters(fragment):
    site = load("_site_navigation_under_test", DASHBOARD / "site_navigation.py")
    link = SkipLink()
    link.feed(site.navigation("explorer.html"))
    attributes = link.attributes
    script = """
const assert=require('node:assert/strict');
const original=__FRAGMENT__,location={hash:original};let prevented=false,focused=null;
const event={preventDefault(){prevented=true}};
const document={getElementById(id){return {focus(){focused=id}}}};
new Function('event','document',__HANDLER__)(event,document);
if(!prevented)location.hash=__DESTINATION__;
assert.equal(location.hash,original,'skip navigation discarded the saved photo state');
assert.equal(focused,'main-content','skip navigation did not focus the main content');
"""
    script = (script.replace("__FRAGMENT__", json.dumps(fragment))
              .replace("__HANDLER__", json.dumps(attributes.get("onclick", "")))
              .replace("__DESTINATION__", json.dumps(attributes["href"])))
    subprocess.run(["node", "-e", script], check=True)


class TaskLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a" and attributes.get("data-site-task"):
            self.links.append(attributes)


@pytest.mark.parametrize("available, views", [
    ({"index.html"}, set()),
    ({"embedding-atlas.html"}, {"photos"}),
    (None, {"photos"}),
])
def test_task_links_keep_distinct_destinations_and_respect_built_pages(available, views):
    site = load("_site_navigation_tasks", DASHBOARD / "site_navigation.py")
    parser = TaskLinks()
    parser.feed(site.navigation("index.html", available=available))
    assert {link["data-atlas-view"] for link in parser.links} == views
    for link in parser.links:
        view = link["data-atlas-view"]
        assert link["data-site-task"] == view
        assert link["href"] == "embedding-atlas.html#view=" + view


@pytest.mark.parametrize("current, active", [
    ("embedding-atlas.html", None),
    ("embedding-atlas.html#view=photos", "photos"),
    ("embedding-atlas.html#view=locations", None),
])
def test_initial_atlas_task_is_unique(current, active):
    site = load("_site_navigation_active_task", DASHBOARD / "site_navigation.py")
    parser = TaskLinks()
    parser.feed(site.navigation(current))
    assert [link["data-site-task"] for link in parser.links
            if link.get("aria-current") == "page"] == ([active] if active else [])


def test_experimental_comparison_is_not_a_primary_navigation_task():
    site = load("_site_navigation_experimental", DASHBOARD / "site_navigation.py")
    markup = site.navigation("index.html")
    assert "Compare models" not in markup
    assert "crownfirst-atlas.html" not in markup


def test_nav_leads_with_the_home_page_and_names_no_retired_page():
    site = load("_site_navigation_brand", DASHBOARD / "site_navigation.py")
    markup = site.navigation("index.html")
    nav = markup[markup.index('<nav class="site-nav"'):]
    assert re.findall(r'<a href="([^"#]+)', nav) == [
        "index.html", "tree-map.html", "tree-map.html", "tree-map.html", "input-data.html",
        "label_queue_dashboard.html", "model_health_dashboard.html", "embedding-atlas.html", "about.html"]
    assert ">Similar photos<" in nav and ">Labelling queue<" in nav
    assert "explorer.html" not in markup and "crownfirst" not in markup
    assert "site-brand" not in markup


@pytest.mark.parametrize("available", [None, {"index.html", "about.html", "tree-map.html"}])
@pytest.mark.parametrize("current", ["index.html", "tree-map.html", "about.html"])
def test_about_is_the_last_nav_link(available, current):
    site = load("_site_navigation_about", DASHBOARD / "site_navigation.py")
    nav = site.navigation(current, available=available)
    links = re.findall(r'<a href="([^"]+)"[^>]*>([^<]+)</a>', nav[nav.index('<nav class="site-nav"'):])
    assert links[-1] == ("about.html", "About")


def test_the_pages_of_the_map_are_links_of_their_own_in_the_row():
    site = load("_site_navigation_row", DASHBOARD / "site_navigation.py")
    row = site.navigation("tree-map.html").split("<details")[0]
    assert re.findall(r'href="([^"]+)"', row)[1:] == ["index.html", "tree-map.html", "tree-map.html#explore", "tree-map.html#quality"]
    assert ">Predictions</a>" in row and ">Quality</a>" in row
    assert re.findall(r'href="([^"]+)" aria-current', row) == ["tree-map.html"]


def test_a_narrow_screen_keeps_the_other_pages_in_groups_under_more():
    site = load("_site_navigation_more", DASHBOARD / "site_navigation.py")
    nav = site.navigation("model_health_dashboard.html")
    more = re.search(r"<details open><summary>More</summary>(.*?)</details>", nav).group(1)
    assert re.findall(r'href="([^"]+)"', more) == [*site.MORE, "about.html"]
    assert re.findall(r'<span class="site-more-head">([^<]+)</span>', more) == ["Tree map", "Close-up photos"]
    assert 'href="model_health_dashboard.html" aria-current="page"' in more
    # sub-pages highlight their parent section without adding a second menu entry
    wf_nav = site.navigation("tree-map-workflow.html")
    assert 'href="input-data.html" aria-current="true"' in wf_nav
    assert "tree-map-workflow.html" not in wf_nav
    loc_nav = site.navigation("embedding-atlas.html")
    assert 'href="embedding-atlas.html#view=photos" aria-current="true"' in loc_nav
    assert "<details" not in site.navigation("index.html", available={"index.html", "tree-map.html", "about.html"})
