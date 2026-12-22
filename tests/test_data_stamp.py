"""Every page says the date of the data it shows, in the same words, from one place."""
import pytest
from conftest import DASHBOARD, load

STAMP = "Labelbox labels merged 2026-08-27 from the latest export; pages are rebuilt more often than labels are merged"
# Pages that state no data date, and why: crown-map.html and tree-map.html, whose data arrives after
# sign-in (site_navigation.UNDATED), and about.html, which carries no data
# (build_about passes no stamp). Every other page gets one from navigation().


@pytest.fixture()
def site():
    return load("_site_navigation_stamp", DASHBOARD / "site_navigation.py")


def stamped(html):
    return f'<p class="site-stamp">{STAMP}</p>' in html


def test_the_nav_helper_writes_the_stamp_once_for_every_page_that_has_a_date(site, monkeypatch):
    monkeypatch.setattr(site, "current_stamp", lambda: STAMP)
    for destination, _ in site.LINKS:
        page = destination.partition("#")[0]
        assert stamped(site.navigation(page)) == (page not in site.UNDATED), page


def test_the_index_states_the_pages_date_and_about_states_none(tmp_path):
    index = load("_index_stamp", DASHBOARD / "build_index.py")
    for name in ("model_health_dashboard.html", "label_queue_dashboard.html"):
        (tmp_path / name).write_text(
            '<html><body><div class="subtitle">refreshed 2026-10-16 &middot; '
            'Labelbox labels merged 2026-08-27 &middot; Pl@ntNet model x</div></body></html>',
            encoding="utf-8")
    assert stamped(index.build(str(tmp_path)))
    assert '<p class="site-stamp"' not in index.build_about(index.available_names(str(tmp_path)))


def test_the_index_states_the_oldest_date_when_pages_differ(tmp_path):
    index = load("_index_stamp_mixed", DASHBOARD / "build_index.py")
    for name, day in (("model_health_dashboard.html", "2026-08-27"), ("label_queue_dashboard.html", "2026-07-01")):
        (tmp_path / name).write_text(f'<div class="subtitle">Labelbox labels merged {day}</div>', encoding="utf-8")
    assert '<p class="site-stamp">Labelbox labels merged 2026-07-01 from the latest export; pages are rebuilt more often than labels are merged</p>' in index.build(str(tmp_path))


def test_no_date_means_no_stamp(site):
    for merged in ("", None, "unknown", "2026-8-27"):
        assert site.data_stamp(merged) == ""
    assert '<p class="site-stamp"' not in site.navigation("index.html", stamp="")


def test_a_recorded_page_keeps_its_own_date_not_todays(site):
    page = site.navigation("tree-map.html", stamp=STAMP)
    assert site.recorded_stamp(page) == STAMP
    assert site.recorded_stamp('<div class="subtitle">refreshed 2026-10-16 &middot; Labelbox labels merged 2026-08-27</div>') == STAMP
    assert site.recorded_stamp("<html></html>") == ""


def test_a_report_page_states_the_date_it_was_given():
    page = load("_page_stamp", DASHBOARD / "page.py")
    assert stamped(page.document("T", "<p>x</p>", current="model_health_dashboard.html", merged="2026-08-27"))
    assert '<p class="site-stamp"' not in page.document("T", "<p>x</p>", merged="unknown")
