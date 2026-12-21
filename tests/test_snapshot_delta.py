"""The change log: what the last Labelbox export changed.

`dashboard/snapshot_delta.py` diffs the last two refresh-manifest lines and
`dashboard/history_panels.py` lays the diff out on the model-health page.

    .venv/bin/pytest tests/test_snapshot_delta.py
"""

from __future__ import annotations

import json
import re
from types import SimpleNamespace

import public_snapshot as fixture
import pytest
from conftest import REPO, _on_path


@pytest.fixture(scope="session")
def mods():
    with _on_path(REPO / "dashboard"):
        import history_panels
        import snapshot_delta
        yield SimpleNamespace(delta=snapshot_delta, panels=history_panels)


def line(export, counts, *, top1=0.7, n=100, version="2026-03-20 (7.5)", reference="labelbox",
         frames=None, correct=None):
    return {**({"species_correct": correct} if correct is not None else {}), **{"run_date": export, "export": export, "frames": frames or sum(counts.values()),
            "labelled": sum(counts.values()), "species": len(counts), "test_n": n,
            "test_correct": None if top1 is None else round(top1 * n), "test_top1": top1,
            "model_version": version, "reference": reference, "species_counts": counts}}


A = line("2026-10-01", {"hura": 20, "ceiba": 5, "old": 2}, top1=0.70)
B = line("2026-10-08", {"hura": 25, "ceiba": 5, "swartzia": 3}, top1=0.75)


def test_the_diff_names_new_labels_new_species_and_moved_counts(mods):
    d = mods.delta.diff(A, B)
    assert d["new_labelled"] == 33 - 27
    assert d["new_species"] == [("swartzia", 3)]
    assert d["lost_species"] == ["old"]
    assert d["moved"] == [("hura", 20, 25), ("swartzia", 0, 3), ("old", 2, 0)]
    assert d["top1_delta"] == pytest.approx(0.05)
    assert d["crossed"] is None


def test_no_change_between_two_lines_moves_nothing(mods):
    d = mods.delta.diff(A, {**A, "export": "2026-10-08"})
    assert d["moved"] == [] and d["new_species"] == [] and d["new_labelled"] == 0
    assert d["top1_delta"] == 0


def test_a_reference_break_withholds_the_top1_delta(mods):
    d = mods.delta.diff(A, {**B, "reference": "publication_reviewed"})
    assert d["crossed"] == ("labelbox", "publication_reviewed")
    assert d["top1_delta"] is None


def test_history_keeps_the_last_eight_lines_newest_first(mods):
    lines = [line(f"2026-10-{i:02d}", {"hura": i}) for i in range(1, 12)]
    got = mods.delta.compute(lines)
    assert [r["export"] for r in got["runs"]] == [f"2026-10-{i:02d}" for i in range(11, 3, -1)]
    assert got["diff"]["cur"]["export"] == "2026-10-11"


def test_zero_and_one_line_have_no_diff(mods):
    assert mods.delta.compute([]) == {"runs": [], "diff": None}
    assert mods.delta.compute([A])["diff"] is None


def render(mods, lines, built="2026-10-22"):
    return mods.panels.p_changes(
        SimpleNamespace(changes=mods.delta.compute(lines), generated=built))


def test_the_panel_carries_each_rate_with_its_frame_count(mods):
    html = render(mods, [A, B])
    assert 'id="since-the-last-update"' in html
    assert "70.0% of 100 test frames" in html and "75.0% of 100 test frames" in html
    assert "+5.0 points" in html
    assert "New species: <i>swartzia</i> (3 frames)." in html
    assert "No longer labelled: <i>old</i>." in html
    assert html.index("<i>hura</i></td>") < html.index("<i>swartzia</i></td>")
    assert "—" not in html


def rate_rows(html):
    """The per-species table's rows as lists of cell text."""
    part = html[html.index("Top prediction right per species"):]
    part = part[:part.index("</table>")]
    return [re.findall(r"<td[^>]*>(.*?)</td>", r) for r in part.split("</tr>") if "<td" in r]


def test_the_rates_table_lists_changed_species_biggest_first_with_support(mods):
    a = line("2026-10-01", {"hura": 10, "ceiba": 5, "same": 4}, correct={"hura": 5, "ceiba": 4, "same": 2})
    b = line("2026-10-08", {"hura": 20, "ceiba": 5, "same": 4}, correct={"hura": 18, "ceiba": 1, "same": 2})
    assert [r[0] for r in rate_rows(render(mods, [a, b]))] == ["<i>ceiba</i>", "<i>hura</i>"]
    hura = rate_rows(render(mods, [a, b]))[1]
    assert hura[1:] == ["10", "20", "50.0% (5 of 10)", "90.0% (18 of 20)", "+40.0 points"]


def test_a_count_change_with_the_same_rate_still_shows_with_no_change(mods):
    a = line("2026-10-01", {"hura": 10}, correct={"hura": 5})
    b = line("2026-10-08", {"hura": 20}, correct={"hura": 10})
    assert rate_rows(render(mods, [a, b]))[0][1:] == ["10", "20", "50.0% (5 of 10)", "50.0% (10 of 20)", "+0.0 points"]


def test_a_species_with_no_frames_has_no_rate_and_no_division(mods):
    a = line("2026-10-01", {"hura": 0, "ceiba": 2}, correct={"hura": 0, "ceiba": 1})
    b = line("2026-10-08", {"hura": 3, "ceiba": 2}, correct={"hura": 3, "ceiba": 1})
    assert rate_rows(render(mods, [a, b]))[0][1:] == ["0", "3", "-", "100.0% (3 of 3)", "-"]


def test_species_in_only_one_update_are_left_out_of_the_rates_table(mods):
    a = line("2026-10-01", {"hura": 4, "old": 2}, correct={"hura": 2, "old": 1})
    b = line("2026-10-08", {"hura": 4, "new": 3}, correct={"hura": 2, "new": 3})
    assert mods.delta.diff(a, b)["rate_changes"] == []
    html = render(mods, [a, b])
    assert "Between the exports of 2026-10-01 and 2026-10-08, no species in both has" in html


def test_one_species_alone_and_an_empty_earlier_update(mods):
    a = line("2026-10-01", {"hura": 4}, correct={"hura": 1})
    b = line("2026-10-08", {"hura": 5}, correct={"hura": 3})
    assert mods.delta.diff(a, b)["rate_changes"] == [("hura", 4, 1, 5, 3)]
    empty = line("2026-10-01", {}, correct={})
    assert mods.delta.diff(empty, b)["rate_changes"] == []


def test_without_recorded_right_guesses_or_across_a_reference_break_there_is_no_table(mods):
    a = line("2026-10-01", {"hura": 4}, correct={"hura": 1})
    b = line("2026-10-08", {"hura": 5}, correct={"hura": 3})
    assert mods.delta.diff(line("2026-10-01", {"hura": 4}), b)["rate_changes"] is None
    assert mods.delta.diff(a, {**b, "reference": "publication_reviewed"})["rate_changes"] is None
    assert "once two updates have recorded it" in render(mods, [A, B])


def labels_changed_cells(html):
    """The history table's Labels changed since baseline cells, newest first."""
    head = html[html.index("Refreshed"):]
    cols = re.findall(r"<th[^>]*>(.*?)</th>", head.split("</tr>")[0])
    i = cols.index("Labels changed since baseline")
    rows = head.split("</tr>")[1:]
    return [re.findall(r"<td[^>]*>(.*?)</td>", r)[i] for r in rows if "<td" in r]


def test_the_history_shows_labels_changed_with_a_dash_when_unknown(mods):
    first = line("2026-10-01", {"hura": 20})
    none = {**line("2026-10-08", {"hura": 20}), "relabels_vs_baseline": 0}
    some = {**line("2026-10-15", {"hura": 20}), "relabels_vs_baseline": 1234}
    # Newest first: a count, a real zero, then the first refresh as a dash.
    assert labels_changed_cells(render(mods, [first, none, some])) == ["1,234", "0", "-"]


def test_the_public_panel_carries_only_the_count(mods):
    html = render(mods, [A, {**B, "relabels_vs_baseline": 7}])
    assert ">7<" in html
    for leak in ("gt_species", "recorded_label", "labelbox.com", "global_key"):
        assert leak not in html


def test_the_panel_without_history_says_so_plainly(mods):
    assert "No update has been recorded yet." in render(mods, [])
    one = render(mods, [A])
    assert "The first recorded update is the export of 2026-10-01" in one
    assert "Export 2026-10-01" not in one


def test_the_panel_caps_the_moved_table(mods):
    big = line("2026-10-08", {f"sp{i:02d}": 1 for i in range(20)})
    html = render(mods, [line("2026-10-01", {}), big])
    assert "And 5 more species moved." in html


@pytest.mark.parametrize("version, built, words", [
    ("2026-03-20 (7.5)", "2026-10-22", "7 months old"),
    ("2026-03-20 (7.5)", "2026-10-19", "6 months old"),
    ("2026-03-20 (7.5)", "2026-04-20", "1 month old"),
    ("2026-03-20 (7.5)", "2026-04-19", "under a month old"),
    ("2026-03-20 (7.5)", "2026-03-01", None),
    ("2026-03-20 (7.5)", "not a date", None),
    ("2026-03-20 (7.5)", "2026-10-22-test", "7 months old"),
    ("unknown", "2026-10-22", None),
])
def test_the_model_age_is_whole_months_on_the_build_date(mods, version, built, words):
    assert mods.delta.model_age_words(version, built) == words


def test_the_panel_states_the_model_date_and_age(mods):
    html = render(mods, [A])
    assert "20 March 2026 (release 7.5), 7 months old on the day this page was built" in html


def test_a_model_version_change_is_flagged_in_the_summary_and_the_history(mods):
    new = {**B, "model_version": "2026-10-01 (8.0)"}
    d = mods.delta.diff(A, new)
    assert d["version_changed"] == ("2026-03-20 (7.5)", "2026-10-01 (8.0)")
    html = render(mods, [A, new])
    assert ">changed</td>" in html
    assert html.count("(new model)") == 1
    assert "2026-10-01 (8.0) (new model)" in html
    same = render(mods, [A, B])
    assert ">same</td>" in same and "(new model)" not in same


@pytest.fixture(scope="module")
def synthetic_root(tmp_path_factory):
    root = fixture.write_inputs(tmp_path_factory.mktemp("delta-snapshot"))
    proc = fixture.measure(root)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return root


def test_the_model_health_page_prints_the_panel_from_the_manifest(synthetic_root):
    path = synthetic_root / "history" / "manifest.jsonl"
    path.parent.mkdir(exist_ok=True)
    path.write_text("".join(json.dumps(e) + "\n" for e in (A, B)), encoding="utf-8")
    proc = fixture.build(synthetic_root, "build_external.py", "model_health_dashboard.html")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    html = (synthetic_root / "pages" / "model_health_dashboard.html").read_text(encoding="utf-8")
    assert "Since the last update" in html and "swartzia" in html
    # The old single line is gone, not printed beside the table.
    assert "Since the last snapshot" not in html
    path.unlink()
    proc = fixture.build(synthetic_root, "build_external.py", "model_health_dashboard.html")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    html = (synthetic_root / "pages" / "model_health_dashboard.html").read_text(encoding="utf-8")
    assert "No update has been recorded yet." in html


def test_the_diff_is_between_the_two_newest_exports_whatever_the_file_order(mods):
    c = mods.delta.compute([B, A])
    assert c["diff"]["prev"] is A and c["diff"]["cur"] is B
    assert [r["export"] for r in c["runs"]] == ["2026-10-08", "2026-10-01"]


def test_the_model_note_gives_the_version_and_the_date_it_was_checked(mods):
    html = render(mods, [A, B])
    assert "still what the endpoint reported on" in html
    assert "changes when the recorded model version is updated" in html
    assert "A new model would show" not in html


KEYS = ["DJI_20260301090000_0001_V_1zoom.JPG", "comb_DJI_20260310090000_0002_V_2zoom.JPG",
        "not-a-dji-name.JPG"]


def label_csv(tmp_path, *stamps):
    p = tmp_path / "gt_label_dates.csv"
    p.write_text("global_key,labelled_at\n" + "".join(
        f"k{i},{s}\n" for i, s in enumerate(stamps)), encoding="utf-8")
    return str(p)


def test_fresh_photos_and_labels_raise_no_warning(mods, tmp_path):
    rows = mods.delta.freshness(KEYS, label_csv(tmp_path, "2026-03-01T09:00:00.000Z",
                                                "2026-03-08T11:00:00.000Z"), "2026-03-15")
    assert [(r["what"], r["newest"], r["age"], r["stale"]) for r in rows] == [
        ("photo", "2026-03-10", 5, False), ("label", "2026-03-08", 7, False)]
    html = mods.panels._freshness_note(rows)
    assert "10 March 2026" in html and 'class="warn"' not in html


def test_a_stale_date_warns_past_fourteen_days_and_not_at_fourteen(mods, tmp_path):
    csv_ = label_csv(tmp_path, "2026-03-01T09:00:00.000Z")
    rows = mods.delta.freshness(KEYS, csv_, "2026-03-24")  # photo 14 days, label 23
    assert [r["stale"] for r in rows] == [False, True]
    html = mods.panels._freshness_note(rows)
    assert "The newest label is missing or more than 14 days old" in html


def test_missing_dates_are_a_warning_not_a_crash(mods, tmp_path):
    rows = mods.delta.freshness(["nothing.JPG"], str(tmp_path / "absent.csv"), "2026-03-15")
    assert [(r["newest"], r["age"], r["stale"]) for r in rows] == [(None, None, True)] * 2
    html = mods.panels._freshness_note(rows)
    assert "no photo date recorded" in html and "no label date recorded" in html
    assert "newest photo and newest label are missing" in html
    # An empty sidecar and an unreadable build date are missing too, never a crash.
    assert mods.delta.freshness([], label_csv(tmp_path), "soon")[1]["stale"] is True


def test_the_changes_panel_carries_the_freshness_note_when_given(mods):
    c = SimpleNamespace(changes=mods.delta.compute([A, B]), generated="2026-10-22",
                        freshness=mods.delta.freshness(KEYS, "absent.csv", "2026-03-15"))
    assert "Newest photo: 10 March 2026" in mods.panels.p_changes(c)
