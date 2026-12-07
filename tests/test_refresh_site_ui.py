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
    payload = json.dumps({"schema_version": 1, "photos": [], "taxa": [],
                          "provenance": {"source": "recorded"}})
    (folder / "explorer.html").write_text(
        '<script id="explorer-data" type="application/json">' + payload + '</script>')
    (folder / "evidence.csv").write_text("matched,total\n17,33\n")
    return report, payload


def refresh(source, output):
    return subprocess.run(
        [sys.executable, "-S", str(ROOT / "dashboard/refresh_site_ui.py"),
         "--site", str(source), "--out", str(output)],
        capture_output=True, text=True, check=False,
    )


def test_offline_ui_refresh_preserves_evidence_and_optional_page_boundaries(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    report, payload = recorded_site(source)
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
    explorer = (output / "explorer.html").read_text()
    assert f'<script id="explorer-data" type="application/json">{payload}</script>' in explorer
    home = (output / "index.html").read_text()
    assert "labels as of 2026-08-27" in home
    assert 'href="explorer.html"' in home
    assert 'href="crownfirst-atlas.html' not in home
    about = (output / "about.html").read_text()
    assert 'href="explorer.html' in about and "crownfirst" not in about
    assert re.findall(r'<a href="([^"]+)"', updated[:updated.index("<main")])[-1] == "about.html"
    assert (output / "evidence.csv").read_bytes() == (source / "evidence.csv").read_bytes()
    assert (source / "model_health_dashboard.html").read_text() == report
    # Updating already refreshed pages does not duplicate the masthead.
    again = refresh(output, output)
    assert again.returncode == 0, again.stderr
    assert (output / "model_health_dashboard.html").read_text().count('class="site-shell"') == 1


def test_every_refreshed_page_links_the_crown_map_when_the_site_holds_it(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    recorded_site(source)
    for name in ("model_health_dashboard.html", "explorer.html"):
        assert 'href="crown-map.html"' not in (refresh(source, output) and (output / name).read_text())
    (source / "crown-map.html").write_text("<html>built elsewhere</html>")
    assert refresh(source, output).returncode == 0
    for name in ("model_health_dashboard.html", "label_queue_dashboard.html", "explorer.html", "index.html"):
        assert 'href="crown-map.html"' in (output / name).read_text(), name


def test_invalid_payload_stops_before_any_output_is_overwritten(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    recorded_site(source)
    output.mkdir()
    (output / "index.html").write_text("Previous good home")
    (source / "explorer.html").write_text("No recorded population")
    result = refresh(source, output)
    assert result.returncode != 0
    assert "embedded explorer-data is missing" in result.stderr
    assert (output / "index.html").read_text() == "Previous good home"
    assert not (output / "model_health_dashboard.html").exists()


def atlas_site(folder):
    """A model subset and catalogue with deliberately different point ordering."""
    recorded_site(folder)
    inventory = {"file": "dataset_rows_combined.jsonl", "sha256": "a" * 64}
    catalogue = {
        "photos": [
            {"key": "no-model.JPG", "label": None, "lat": 9.2, "lon": -79.2},
            {"key": "a.JPG", "label": "Recorded", "lat": 9.1, "lon": -79.1},
        ],
        "taxa": [], "provenance": {"sources": [inventory]},
    }
    (folder / "explorer.html").write_text(
        '<script id="explorer-data" type="application/json">' + json.dumps(catalogue) + '</script>')
    atlas = {
        "points": [{"key": "a.JPG", "label": "Recorded", "lat": 9.1, "lon": -79.1,
                    "xy": [0.1, 0.2], "neighbours": [], "other_mission_neighbours": None}],
        "provenance": {"sources": [inventory], "encoder": "Pl@ntNet", "input_count": 1},
    }
    (folder / "embedding-atlas.html").write_text(
        '<script id="atlas-data" type="application/json">' + json.dumps(atlas) + '</script>')
    return atlas


def test_refresh_uses_shared_inventory_without_changing_model_support_or_retry_output(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    atlas_site(source)
    result = refresh(source, output)
    assert result.returncode == 0, result.stderr
    first = (output / "embedding-atlas.html").read_bytes()
    payload = json.loads(re.search(r'<script id="atlas-data" type="application/json">(.*?)</script>',
                                  first.decode(), re.DOTALL)[1])
    assert [point["key"] for point in payload["points"]] == ["no-model.JPG", "a.JPG"]
    assert payload["points"][0]["model_available"] is False
    assert "xy" not in payload["points"][0]
    assert payload["provenance"]["input_count"] == 1
    result = refresh(output, output)
    assert result.returncode == 0, result.stderr
    assert (output / "embedding-atlas.html").read_bytes() == first


def test_refresh_drops_recorded_full_resolution_links(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    atlas = atlas_site(source)
    atlas["points"][0]["image"] = "https://object-arbutus.cloud.computecanada.ca/m/a.JPG"
    (source / "crownfirst-atlas.html").write_text(
        '<script id="atlas-data" type="application/json">' + json.dumps(atlas) + '</script>')
    result = refresh(source, output)
    assert result.returncode == 0, result.stderr
    page = (output / "crownfirst-atlas.html").read_text()
    assert "computecanada" not in page and "Actual pixels" not in page
    assert '"key":"a.JPG"' in page


def test_refresh_rejects_cross_inventory_join_before_writing_any_page(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    atlas_site(source)
    path = source / "embedding-atlas.html"
    path.write_text(path.read_text().replace("a" * 64, "b" * 64))
    output.mkdir()
    (output / "index.html").write_text("Previous good home")
    result = refresh(source, output)
    assert result.returncode != 0
    assert "inventory source hash mismatch" in result.stderr
    assert (output / "index.html").read_text() == "Previous good home"
    assert not (output / "embedding-atlas.html").exists()


def test_zero_positioned_photos_retain_the_last_published_site(tmp_path):
    source, output = tmp_path / "recorded", tmp_path / "preview"
    recorded_site(source)
    output.mkdir()
    (output / "index.html").write_text("last verified public site")
    provenance = {"sources": [{"file": "dataset_rows_combined.jsonl", "sha256": "a" * 64}]}
    catalogue = {"photos": [], "taxa": [], "provenance": provenance}
    atlas = {"points": [], "provenance": provenance}
    for name, data_id, data in [("explorer.html", "explorer-data", catalogue),
                                ("embedding-atlas.html", "atlas-data", atlas)]:
        (source / name).write_text(f'<script id="{data_id}" type="application/json">' + json.dumps(data) + "</script>")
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
