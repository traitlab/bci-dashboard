"""Public offline page contracts, run with synthetic inputs on every clone."""

from __future__ import annotations

import csv
import html as html_lib
import json
import re
from urllib.parse import urlsplit

import public_snapshot as fixture
import pytest
import test_pages as contracts
from conftest import DASHBOARD, PAGES, _on_path, species_rows
from test_refresh_snapshot import refresh


@pytest.fixture(scope="module")
def public_snapshot(tmp_path_factory):
    root = fixture.write_inputs(tmp_path_factory.mktemp("public-snapshot"))
    proc = fixture.measure(root)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return root


@pytest.fixture(scope="module", params=sorted(PAGES))
def synthetic_page(request, public_snapshot):
    script, name, carries, _ = PAGES[request.param]
    proc = fixture.build(public_snapshot, script, name)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    html = (public_snapshot / "pages" / name).read_text(encoding="utf-8")
    return html, proc.stdout, carries


# Reuse the page-shape contracts against both independent input populations.
# The original suite still checks the actual private snapshot when selected.
STRUCTURAL = (
    contracts.test_no_page_shows_interval_notation,
    contracts.test_the_byline_distinguishes_refresh_from_label_merge_date,
    contracts.test_build_verifies_clean_against_the_snapshot,
    contracts.test_a_page_gates_on_exactly_the_send_queue_it_reports,
    contracts.test_page_has_no_external_asset_references,
    contracts.test_tags_balance,
    contracts.test_a_page_opens_only_the_panels_that_are_its_deliverable,
    contracts.test_every_row_status_has_a_matching_legend_entry,
    contracts.test_the_floor_correction_matches_the_frozen_result_file,
    contracts.test_the_level_the_gap_came_from_stays_off_the_page,
    contracts.test_no_unrendered_template_residue,
    contracts.test_only_the_internal_page_renders_the_queue,
    contracts.test_a_page_styles_every_class_it_renders,
    contracts.test_a_page_counting_the_field_sites_counts_the_ones_the_frame_list_holds,
)


@pytest.mark.parametrize("contract", STRUCTURAL, ids=lambda fn: fn.__name__)
def test_public_page_structure(synthetic_page, contract):
    contract(synthetic_page)


def test_public_page_numbers_have_an_independent_oracle(synthetic_page):
    html, _, carries = synthetic_page
    assert re.search(
        r"33 (?:drone )?frames[^<]*?scored against the reviewed publication labels",
        html,
    )
    if "species_status" not in carries:
        assert not species_rows(html)
        first_batch = re.search(
            r'<div class="metric first">(.*?)</div></div>', html, re.DOTALL
        )
        assert first_batch is not None
        assert '<div class="e">First saved batch</div>' in first_batch.group(1)
        assert '<div class="v">3</div>' in first_batch.group(1)
        assert 'href="send_batches.csv"' in first_batch.group(1)
        assert "photos in batch 1" in first_batch.group(1)
        assert re.findall(r'<code class="key">([^<]+)</code>', html) == [
            "queued_rare_tele.JPG",
            "queued_low_zoom.JPG",
            "queued_normal_tele.JPG",
        ]
        assert "2 of the queue frames (66.7%)" in html
        assert "1 unlabelled photos got no answer at all" in html
        assert "1 frames are kept out of this queue" in html
        return
    # 22 + 2 + 0 correct over 28 + 4 + 1 reviewed species-level frames.
    # These literals are derived from the observations described in the fixture,
    # never from the implementation's own tables or computed figure namespace.
    expected_headlines = {
        "Top-1 accuracy, per species": "42.9%",
        "Top-1 accuracy, per frame": "72.7%",
        "Top-5 accuracy, per species": "66.7%",
        "Top-5 accuracy, per frame": "97.0%",
    }
    for label, expected in expected_headlines.items():
        values = re.findall(
            rf'<div class="e">{re.escape(label)}</div><div class="row"><div class="v">([^<]+)</div>',
            html,
        )
        assert values == [expected], f"{label}: expected {expected}, got {values}"
    rows = species_rows(html)
    assert len(rows) == 3
    for row, name, n, rate in zip(
        rows, fixture.SPECIES, (28, 4, 1), ("78.6%", "50.0%", "0.0%"), strict=True
    ):
        assert f"<td>{name}</td>" in row
        assert f"<td>{n}</td>" in row
        assert f">{rate}</td>" in row
    assert "right on 69.2% of the 13 test frames" in html
    assert "9 confident disagreements" in html
    assert "9 of 9 frames link to their row in Labelbox" in html


def test_an_incorrect_headline_is_rejected_even_when_other_rates_are_correct(
    synthetic_page,
):
    html, stdout, carries = synthetic_page
    if "species_status" not in carries:
        return
    needle = (
        '<div class="e">Top-1 accuracy, per frame</div>'
        '<div class="row"><div class="v">72.7%</div>'
    )
    assert html.count(needle) == 1
    mutated = html.replace(needle, needle.replace("72.7%", "99.9%"))
    assert (
        "72.7%" in mutated
    )  # Other correct mentions must not mask the wrong headline.
    with pytest.raises(AssertionError):
        test_public_page_numbers_have_an_independent_oracle((mutated, stdout, carries))


def test_linked_tables_travel_with_each_public_page(public_snapshot, synthetic_page):
    html, _, _ = synthetic_page
    linked = set(re.findall(r'href="([\w.-]+\.csv)"', html))
    assert linked
    for name in linked:
        assert (public_snapshot / "pages" / name).read_bytes() == (
            public_snapshot / "tables" / name
        ).read_bytes()


def test_measurement_matches_independent_observation_counts(public_snapshot):
    with (public_snapshot / "tables" / "per_species_health.csv").open(
        newline="", encoding="utf-8"
    ) as stream:
        rows = list(csv.DictReader(stream))
    assert [
        (r["species"], int(r["n_labelled_frames"]), int(r["n_correct_top1"]))
        for r in rows
    ] == [
        ("hura crepitans", 28, 22),
        ("ceiba pentandra", 4, 2),
        ("swartzia simplex", 1, 0),
    ]


@pytest.mark.parametrize(
    "script,name",
    [("build_external.py", "bad-health.html"), ("build_internal.py", "bad-queue.html")],
)
def test_changed_measurement_aborts_the_actual_build(tmp_path, script, name):
    root = fixture.write_inputs(tmp_path)
    measured = fixture.measure(root)
    assert measured.returncode == 0, measured.stdout + measured.stderr
    table = root / "tables" / "per_species_health.csv"
    table.write_text(
        table.read_text(encoding="utf-8").replace("0.7857", "0.1000"), encoding="utf-8"
    )
    proc = fixture.build(root, script, name)
    assert proc.returncode != 0
    assert "VERIFY FAIL" in proc.stderr + proc.stdout
    assert "top1_accuracy for 'hura crepitans'" in proc.stderr + proc.stdout
    assert not (root / "pages" / name).exists()


@pytest.mark.parametrize(
    "optional_pages",
    [
        (),
        ("explorer.html",),
        ("explorer.html", "embedding-atlas.html", "crownfirst-atlas.html"),
    ],
)
def test_assembled_pages_link_only_to_available_html(tmp_path, optional_pages):
    root = fixture.write_inputs(tmp_path)
    measured = fixture.measure(root)
    assert measured.returncode == 0, measured.stdout + measured.stderr
    output = root / "pages"
    images = {
        json.loads(line)["row_data"]
        for line in (root / "data" / "dataset_rows_combined.jsonl")
        .read_text()
        .splitlines()
    }
    # Measurement inputs do not establish whether a photo tool is published.
    (root / "tables" / "explorer.html").write_text("<html>Not published</html>")
    for name in optional_pages:
        (output / name).write_text("<!doctype html><title>Optional photo tool</title>")
    # Published from docs/, never built, so the refresh copies them in beside the build.
    (output / "crown-map.html").write_text("<!doctype html><title>Crown map</title>")
    (output / "tree-map.html").write_text("<!doctype html><title>Tree map</title>")
    operational = ("model_health_dashboard.html", "label_queue_dashboard.html")
    for script, name in zip(("build_external.py", "build_internal.py"), operational):
        built = fixture.build(root, script, name)
        assert built.returncode == 0, built.stdout + built.stderr
    index = fixture.command(
        root,
        "build_index.py",
        "--build",
        str(output),
        "--out",
        str(output / "index.html"),
        "--about-out",
        str(output / "about.html"),
    )
    assert index.returncode == 0, index.stdout + index.stderr
    for name in (*operational, "index.html", "about.html"):
        page = (output / name).read_text(encoding="utf-8")
        local = {
            url.path
            for href in re.findall(r'href="([^"]+)"', page)
            if not (url := urlsplit(html_lib.unescape(href))).scheme
            and not url.netloc
            and url.path.endswith(".html")
        }
        for target in local:
            assert (output / target).is_file(), f"{name} links missing {target}"
        outbound = {
            html_lib.unescape(href)
            for href in re.findall(r'href="(https?://[^"]+)"', page)
        }
        assert all(
            url.startswith("https://app.labelbox.com/projects/") or url in images
            for url in outbound
        )
        assert ("explorer.html" in local) == ("explorer.html" in optional_pages)
        assert ("embedding-atlas.html" in local) == (
            "embedding-atlas.html" in optional_pages
        )


def test_both_data_pages_carry_the_scope_sentence_after_the_stamp(synthetic_page):
    html, _, _ = synthetic_page
    subtitles = re.findall(r'<div class="subtitle">(.*?)</div>', html)
    if "What to label next" in html or "How well does Pl@ntNet" in html:
        assert any(
            re.sub(r"<[^>]+>", "", s).startswith("Drone-photographed crowns only.")
            and 'href="about.html#scope"' in s
            for s in subtitles
        )
        assert subtitles[0].startswith("refreshed")


def test_each_glossary_term_is_defined_once_at_its_first_use(synthetic_page):
    html, _, _ = synthetic_page
    if "What to label next" not in html and "How well does Pl@ntNet" not in html:
        return
    with _on_path(DASHBOARD):
        from build_index import GLOSSARY
        from page import FIRST_USE
    main = html.split('<main id="main-content" tabindex="-1">', 1)[1]
    # The text mark_first_use reads: no script, style, chart or option text.
    opaque = r"<(script|style|svg|option)\b.*?</\1>"
    visible = re.sub(
        r"<[^>]+>", " ", re.sub(opaque, " ", main, flags=re.DOTALL | re.IGNORECASE)
    )
    for term, words in FIRST_USE:
        meaning = re.escape(html_lib.escape(dict(GLOSSARY)[term]))
        marked = re.findall(rf'<abbr title="{meaning}">([^<]*)</abbr>', main)
        first = re.search(rf"\b(?:{words})\b", visible, re.IGNORECASE)
        assert len(marked) == (1 if first else 0), (term, marked)
        assert first is None or first.group(0) == marked[0]


@pytest.fixture(scope="module")
def public_site(public_snapshot):
    """Every public page built over the synthetic tables: both data pages, the
    three photo tools, the index and About."""
    root, pages = public_snapshot, public_snapshot / "pages"
    explorer = root / "explorer.json"
    explorer.write_text(json.dumps({"schema_version": 1, "photos": [], "taxa": []}))
    atlas = root / "atlas.json"
    atlas.write_text(json.dumps({"points": [{"key": "a.JPG"}]}))
    scope = ["--scope-dir", str(root / "tables")]
    for script, source, name in (
        ("build_embedding_atlas.py", atlas, "embedding-atlas.html"),
        ("build_explorer.py", explorer, "explorer.html"),
    ):
        proc = fixture.command(
            root, script, "--input", str(source), "--output", str(pages / name), *scope
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
    # The crown-first atlas is the same builder; its encoder names the page.
    crown = root / "crown.json"
    crown.write_text(
        json.dumps(
            {"points": [{"key": "a.JPG"}], "provenance": {"encoder": "Crownfirst"}}
        )
    )
    proc = fixture.command(
        root,
        "build_embedding_atlas.py",
        "--input",
        str(crown),
        "--output",
        str(pages / "crownfirst-atlas.html"),
        *scope,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    for script, name in (
        ("build_external.py", "model_health_dashboard.html"),
        ("build_internal.py", "label_queue_dashboard.html"),
    ):
        proc = fixture.build(root, script, name)
        assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = fixture.command(
        root,
        "build_index.py",
        "--build",
        str(pages),
        "--out",
        str(pages / "index.html"),
        "--about-out",
        str(pages / "about.html"),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return {
        path.name: path.read_text(encoding="utf-8") for path in pages.glob("*.html")
    }


PUBLIC_PAGES = {
    "index.html",
    "about.html",
    "explorer.html",
    "embedding-atlas.html",
    "crownfirst-atlas.html",
    "model_health_dashboard.html",
    "label_queue_dashboard.html",
}


def test_every_public_page_states_the_scope_from_the_scope_table(public_site):
    assert PUBLIC_PAGES <= set(public_site)
    for name in PUBLIC_PAGES - {"about.html"}:
        page = public_site[name]
        visible = re.sub(r"<[^>]+>", "", page)
        assert (
            "Drone-photographed crowns only. 40 frames in the evaluation: 35 labelled"
            in visible
        ), name
        assert '<a href="scope.csv">' in page and 'href="about.html#scope"' in page, (
            name
        )
        # The atlas is built first, as in a refresh, so every page can link the map.
        assert 'href="embedding-atlas.html#view=locations">See the map' in page, name
    # About holds the full sentence the byline links to.
    assert '<h2 id="scope">Data scope</h2>' in public_site["about.html"]


def test_every_public_page_defines_each_glossary_term_at_its_first_use(public_site):
    with _on_path(DASHBOARD):
        from build_index import GLOSSARY
        from page import FIRST_USE
    for name in PUBLIC_PAGES - {"about.html"}:  # About is the glossary itself
        page = public_site[name]
        # From where a reader meets text: the header of a photo tool, else <main>.
        main = page[re.search(r"<header>|<main\b", page).start() :]
        opaque = r"<(script|style|svg|option)\b.*?</\1>"
        visible = re.sub(
            r"<[^>]+>", " ", re.sub(opaque, " ", main, flags=re.DOTALL | re.IGNORECASE)
        )
        for term, words in FIRST_USE:
            meaning = re.escape(html_lib.escape(dict(GLOSSARY)[term]))
            marked = re.findall(rf'<abbr title="{meaning}">([^<]*)</abbr>', main)
            first = re.search(rf"\b(?:{words})\b", visible, re.IGNORECASE)
            assert len(marked) == (1 if first else 0), (name, term, marked)
            assert first is None or first.group(0) == marked[0], (name, term)
        # The byline is the one place every page uses crown and frame.
        assert "<abbr" in main, name


def test_every_csv_a_page_links_is_allowed_on_the_public_site(synthetic_page):
    # publish_pages.sh copies each linked CSV into docs/, and the refresh then
    # refuses a docs/ holding any name outside PUBLIC_FILES.
    html, _, _ = synthetic_page
    linked = set(re.findall(r'href="([A-Za-z0-9_]+\.csv)"', html))
    assert linked - refresh.PUBLIC_FILES == set()


def test_the_model_health_build_checks_the_mixed_up_pairs(synthetic_page):
    html, stdout, _ = synthetic_page
    if "How well does Pl@ntNet" in html:
        assert re.search(r"confused_pairs\.csv: \d+ species pairs match", stdout)
        assert 'href="confused_pairs.csv"' in html


def test_the_scope_byline_counts_every_frame_the_fixture_holds(synthetic_page):
    # 35 labelled frames and 5 without a label, all from one mission folder.
    html, stdout, _ = synthetic_page
    if "What to label next" not in html and "How well does Pl@ntNet" not in html:
        return
    visible = re.sub(r"<[^>]+>", "", html)
    assert (
        "Drone-photographed crowns only. 40 frames in the evaluation: 35 labelled"
        in visible
    )
    assert '<a href="scope.csv">' in html
    assert "scope.csv: 1 mission and site rows match" in stdout
    if "How well does Pl@ntNet" in html:
        # The headline's 24 right of 33 species-level frames, all at one site.
        sites = html.split('id="by-site-and-mission"')[1].split("</details>")[0]
        assert "72.7% of 33" in sites


def _shut(html: str) -> str:
    """The page with every closed <details> body removed, innermost first."""
    closed = re.compile(
        r"<details(?![^>]*\bopen\b)[^>]*>(?:(?!<details).)*?</details>", re.DOTALL
    )
    prev = None
    while prev != html:
        prev, html = html, closed.sub("", html)
    return html


def test_first_screen_keeps_the_main_number_and_action_and_shuts_the_rest(
    synthetic_page,
):
    html, _, carries = synthetic_page
    shown = _shut(html)
    if "species_status" in carries:
        # One card open, the other five numbers and the label table closed.
        assert shown.count('class="metric') == 1
        assert (
            "Top-1 accuracy, per species" in shown
            and "Precision, per species" not in shown
        )
        assert "Precision, per species" in html and "change of reference" in html
        assert "change of reference" not in shown
    else:
        # The download and the dry-run command stay open; the filter shuts.
        assert 'id="f-next"' in shown and "--dry-run" in shown
        assert 'id="f-download"' in html and 'id="f-download"' not in shown
        assert (
            "This is a saved queue." in html and "This is a saved queue." not in shown
        )
