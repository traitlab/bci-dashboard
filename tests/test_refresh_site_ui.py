"""A UI-only rebuild preserves recorded populations, figures and dates."""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def recorded_site(folder):
    folder.mkdir()
    report = ('<!doctype html><html><head><title>Recorded</title><style>body{color:red}</style></head><body>'
              '<nav>Old navigation</nav><main id="main-content" tabindex="-1">'
              '<h1>Recorded report</h1><div class="subtitle">labels as of 2026-08-27</div>'
              '<p>17 of 33 reviewed frames</p><a href="evidence.csv">Evidence</a>'
              '</main><script>window.recorded=true</script></body></html>')
    for name in ("model_health_dashboard.html", "label_queue_dashboard.html"):
        (folder / name).write_text(report)
    (folder / "evidence.csv").write_text("matched,total\n17,33\n")
    return report


def refresh(source, output):
    return subprocess.run(
        [sys.executable, "-S", str(ROOT / "dashboard/refresh_site_ui.py"),
         "--site", str(source), "--out", str(output)],
        capture_output=True, text=True, check=False,
    )


def test_offline_ui_refresh_preserves_evidence_and_optional_page_boundaries(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    report = recorded_site(source)
    result = refresh(source, output)
    assert result.returncode == 0, result.stderr
    updated = (output / "model_health_dashboard.html").read_text()
    for tag in ("main", "script"):
        pattern = rf"<{tag}\b.*?</{tag}>"
        # From <main> on: the refreshed navigation carries its own small script before it.
        tail = lambda text: text[text.index("<main"):]
        assert re.search(pattern, tail(updated), re.DOTALL).group() == re.search(pattern, tail(report), re.DOTALL).group()
    assert 'data-workspace="reports"' in updated
    assert 'class="site-shell"' in updated
    assert "Old navigation" not in updated
    assert not (output / "explorer.html").exists()
    home = (output / "index.html").read_text()
    assert "labels as of 2026-08-27" in home
    assert 'href="tree-map.html"' in home and "explorer.html" not in home
    about = (output / "about.html").read_text()
    assert "explorer.html" not in about and "crownfirst" not in about
    assert re.findall(r'<a href="([^"]+)"', updated[:updated.index("<main")])[-1] == "about.html"
    assert (output / "evidence.csv").read_bytes() == (source / "evidence.csv").read_bytes()
    assert (source / "model_health_dashboard.html").read_text() == report
    # Updating already refreshed pages does not duplicate the masthead.
    again = refresh(output, output)
    assert again.returncode == 0, again.stderr
    assert (output / "model_health_dashboard.html").read_text().count('class="site-shell"') == 1


def test_every_refreshed_page_links_the_tree_map_when_the_site_holds_it(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    recorded_site(source)
    assert 'href="tree-map.html"' not in (refresh(source, output) and (output / "model_health_dashboard.html").read_text())
    (source / "tree-map.html").write_text("<html>built elsewhere</html>")
    assert refresh(source, output).returncode == 0
    for name in ("model_health_dashboard.html", "label_queue_dashboard.html", "index.html"):
        assert 'href="tree-map.html"' in (output / name).read_text(), name


def test_refreshed_home_keeps_the_crown_count(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    recorded_site(source)
    (source / "input-data.html").write_bytes((ROOT / "docs" / "input-data.html").read_bytes())
    assert refresh(source, output).returncode == 0
    assert re.search(r"<small>[\d,]+ crowns</small>", (output / "index.html").read_text())


def test_invalid_payload_stops_before_any_output_is_overwritten(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    recorded_site(source)
    output.mkdir()
    (output / "index.html").write_text("Previous good home")
    (source / "embedding-atlas.html").write_text("No recorded population")
    result = refresh(source, output)
    assert result.returncode != 0
    assert "embedded atlas-data is missing" in result.stderr
    assert (output / "index.html").read_text() == "Previous good home"
    assert not (output / "model_health_dashboard.html").exists()


def atlas_site(folder):
    """A recorded atlas page."""
    recorded_site(folder)
    inventory = {"file": "dataset_rows_combined.jsonl", "sha256": "a" * 64}
    atlas = {
        "points": [{"key": "a.JPG", "label": "Recorded", "lat": 9.1, "lon": -79.1,
                    "xy": [0.1, 0.2], "neighbours": [], "other_mission_neighbours": None}],
        "provenance": {"sources": [inventory], "encoder": "Pl@ntNet", "input_count": 1},
    }
    (folder / "embedding-atlas.html").write_text(
        '<script id="atlas-data" type="application/json">' + json.dumps(atlas) + '</script>')
    return atlas


def test_refresh_drops_recorded_full_resolution_links(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    atlas = atlas_site(source)
    atlas["points"][0]["image"] = "https://object-arbutus.cloud.computecanada.ca/m/a.JPG"
    (source / "embedding-atlas.html").write_text(
        '<script id="atlas-data" type="application/json">' + json.dumps(atlas) + '</script>')
    result = refresh(source, output)
    assert result.returncode == 0, result.stderr
    page = (output / "embedding-atlas.html").read_text()
    assert "computecanada" not in page and "Actual pixels" not in page
    assert '"key":"a.JPG"' in page


def test_zero_positioned_photos_retain_the_last_published_site(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    recorded_site(source)
    output.mkdir()
    (output / "index.html").write_text("last verified public site")
    provenance = {"sources": [{"file": "dataset_rows_combined.jsonl", "sha256": "a" * 64}]}
    atlas = {"points": [], "provenance": provenance}
    (source / "embedding-atlas.html").write_text('<script id="atlas-data" type="application/json">' + json.dumps(atlas) + "</script>")
    result = refresh(source, output)
    assert result.returncode != 0
    assert "at least one positioned photo" in result.stderr
    assert (output / "index.html").read_text() == "last verified public site"
    assert not (output / "model_health_dashboard.html").exists()


def test_recorded_report_pages_gain_the_site_icon_once(tmp_path):
    recorded_site(tmp_path / "site")
    refresh(tmp_path / "site", tmp_path / "out")
    for name in ("model_health_dashboard.html", "label_queue_dashboard.html"):
        assert (tmp_path / "out" / name).read_text().count('rel="icon"') == 1


def test_recorded_queue_hero_gains_the_figure_the_index_reads():
    sys.path.insert(0, str(ROOT / "dashboard"))
    from refresh_site_ui import tag_queue_figure
    hero = ('<div class="hero wide"><div class="metric"><div class="e">Queued</div><div class="row">'
            '<div class="v">3,875</div></div><div class="l">unlabelled photos</div></div></div>')
    tagged = tag_queue_figure(hero)
    assert tagged.startswith('<div class="hero wide" data-tile="3,875 unlabelled photos">')
    assert tag_queue_figure(tagged) == tagged
    assert tag_queue_figure("<p>no hero</p>") == "<p>no hero</p>"
