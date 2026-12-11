"""The WCVP lifeform to growth-form mapping: explicit, and unknown when unsure."""

import csv

import pytest
from conftest import REPO, load

gf = load("_growth_form_under_test", REPO / "bin" / "build_growth_form.py")


@pytest.mark.parametrize(
    "family, lifeform, expected",
    [
        ("Fabaceae", "tree", "tree"),
        ("Fabaceae", "shrub", "shrub"),
        ("Fabaceae", "liana", "liana"),
        ("Fabaceae", "climbing shrub", "liana"),
        ("Fabaceae", "climbing shrub or liana", "liana"),
        ("Rubiaceae", "scrambling shrub or tree", "liana"),
        ("Vitaceae", "vine", "liana"),
        ("Fabaceae", "shrub or tree", "tree"),
        ("Fabaceae", "Tree or shrub", "tree"),
        ("Fabaceae", "climbing shrub or tree", "liana"),
        ("Fabaceae", "hemiepiphytic shrub or tree", "unknown"),
        ("Fabaceae", "subshrub or shrub", "unknown"),
        ("Orchidaceae", "epiphyte", "unknown"),
        ("Fabaceae", "", "unknown"),
        ("Arecaceae", "", "palm"),
        ("Arecaceae", "climbing palm", "palm"),
    ],
)
def test_growth_form(family, lifeform, expected):
    assert gf.growth_form(family, lifeform) == expected


def test_source_keeps_raw_lifeform():
    assert gf.source("Fabaceae", "tree") == "WCVP:tree"
    assert gf.source("Fabaceae", "") == "WCVP:(none)"
    assert gf.source("Arecaceae", "tree") == "family:Arecaceae;WCVP:tree"


def test_unmatched_species_is_unknown():
    rows = gf.rows_for(["a b"], {})
    assert rows == [
        {"species": "a b", "growth_form": "unknown", "source": "no WCVP match",
         "wcvp_lifeform": "", "override_source": ""}
    ]


def test_a_variety_without_a_wcvp_match_takes_its_species_row():
    wcvp = {"swartzia simplex": {"family": "Fabaceae", "lifeform_description": "tree"}}
    (row,) = gf.rows_for(["swartzia simplex var. grandiflora"], wcvp)
    assert (row["growth_form"], row["source"]) == ("tree", "WCVP:tree;of swartzia simplex")
    assert gf.species_of("a b subsp. c") == "a b" and gf.species_of("a b") == "a b"


def test_overrides_win_after_the_wcvp_rule_and_reach_the_review_file(tmp_path):
    wcvp = {"a b": {"family": "Fabaceae", "lifeform_description": "scrambling shrub or tree"},
            "c d": {"family": "Fabaceae", "lifeform_description": "liana"}}
    rows = gf.rows_for(["a b", "c d"], wcvp)
    assert [r["growth_form"] for r in rows] == ["liana", "liana"]
    ov = tmp_path / "o.csv"
    ov.write_text("species,growth_form,source\na b,tree,canopy tree\n")
    gf.apply_overrides(rows, gf.read_overrides(ov, ["a b", "c d"]))
    assert [r["growth_form"] for r in rows] == ["tree", "liana"]
    assert rows[0]["source"] == "override;WCVP:scrambling shrub or tree"
    out = tmp_path / "review.csv"
    gf.write(out, [r for r in rows if r["growth_form"] == "liana"] + rows[:1], gf.REVIEW_FIELDS)
    got = list(csv.DictReader(out.open(encoding="utf-8")))
    assert tuple(got[0]) == gf.REVIEW_FIELDS
    assert (got[1]["wcvp_lifeform"], got[1]["override_source"]) == ("scrambling shrub or tree", "canopy tree")


@pytest.mark.parametrize("line, words", [
    ("zz zz,tree,x", "unknown species"),
    ("a b,bush,x", "not one of"),
    ("a b,tree,", "no source"),
])
def test_a_bad_override_stops_the_build(tmp_path, line, words):
    ov = tmp_path / "o.csv"
    ov.write_text("species,growth_form,source\n" + line + "\n")
    with pytest.raises(SystemExit, match=words):
        gf.read_overrides(ov, ["a b"])


def test_committed_overrides_are_applied_in_the_committed_csv():
    forms = {r["species"]: r["growth_form"]
             for r in csv.DictReader((REPO / "input" / "growth_form.csv").open(encoding="utf-8"))}
    ov = list(csv.DictReader((REPO / "input" / "growth_form_overrides.csv").open(encoding="utf-8")))
    assert {r["species"] for r in ov} >= {"dialium guianense", "entada polystachya", "passovia pedunculata"}
    assert all(r["source"] and forms[r["species"]] == r["growth_form"] for r in ov)
    assert forms["swartzia simplex var. grandiflora"] == "tree"


def test_committed_csv_covers_each_species_once():
    path = REPO / "input" / "growth_form.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert tuple(rows[0]) == gf.FIELDS
    names = [r["species"] for r in rows]
    assert len(names) == len(set(names))
    assert {r["growth_form"] for r in rows} <= {
        "tree",
        "liana",
        "palm",
        "shrub",
        "unknown",
    }


def test_seed_adds_queue_predicted_species_once(tmp_path):
    health = tmp_path / "h.csv"
    health.write_text("species\na b\nc d\n")
    queue = tmp_path / "q.csv"
    queue.write_text("predicted_species\nc d\ne f\ne f\n\n")
    assert gf.seed(health, queue) == ["a b", "c d", "e f"]
    assert gf.seed(health, None) == ["a b", "c d"]


def test_seed_keeps_every_species_the_file_already_has(tmp_path):
    """A build scored on fewer labels must not drop a species's row."""
    kept = tmp_path / "growth_form.csv"
    kept.write_text("species,growth_form,source\nx y,liana,WCVP:liana\nc d,tree,WCVP:tree\n")
    health = tmp_path / "h.csv"
    health.write_text("species\na b\nc d\n")
    assert gf.seed(health, None, kept) == ["x y", "c d", "a b"]


def test_liana_genera_a_botanist_named_are_lianas_in_the_committed_csv():
    """The genera a botanist named as lianas in tree-vs-liana disagreements."""
    path = REPO / "input" / "growth_form.csv"
    forms = {r["species"]: r["growth_form"] for r in csv.DictReader(path.open(encoding="utf-8"))}
    for genus in ("fridericia", "uncaria", "doliocarpus", "davilla"):
        found = {f for sp, f in forms.items() if sp.split()[0] == genus}
        assert found == {"liana"}, genus
