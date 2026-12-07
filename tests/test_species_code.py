"""A label names its species by its code, never by the text in front of it."""
import csv

from conftest import REPO, load

gfe = load("_gt_from_export_species_code_under_test", REPO / "labelling" / "gt_from_export.py")

LISTED = [
    {"current_name": "Quararibea stenophylla", "code_6": "QUARAS", "code_4": "QUA1"},
    {"current_name": "Alseis blackiana", "code_6": "ALSEBL", "code_4": "ALSB"},
    {"current_name": "Ficus", "code_6": "", "code_4": "FICU"},
]


def codes(tmp_path, rows=LISTED):
    path = tmp_path / "list.csv"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["current_name", "code_6", "code_4"])
        w.writeheader()
        w.writerows(rows)
    return gfe.species_list(path)


def test_the_six_letter_code_decides_then_the_four_letter_and_never_the_name(tmp_path):
    listed = codes(tmp_path)

    def name(label):
        return gfe.species_name(label, listed)

    assert name("Quararibea asterolepis-QUARAS-QUA1") == "Quararibea stenophylla"
    assert name("Quararibea asterolepis-QUARAS") == "Quararibea stenophylla"
    # a six-letter code the list has retired falls back on the four-letter one
    assert name("Quararibea asterolepis-QUA2AS-QUA1") == "Quararibea stenophylla"
    # the six-letter code wins over a four-letter code of another species
    assert name("Something else-ALSEBL-QUA1") == "Alseis blackiana"
    # a code the list lacks keeps the label's own name
    assert name("Alseis nigra-XXXXXX-XXXX") == "Alseis nigra"
    assert name("Alseis blackiana-XXXXXX-XXXX") == "Alseis blackiana"
    assert name("Quararibea stenophylla") == "Quararibea stenophylla"
    assert name("Quararibea") == "Quararibea"
    assert name("") == ""
    # a row without a six-letter code is no species to link to
    assert name("Ficus insipida-FICUIN-FICU") == "Ficus insipida"


def test_a_name_stored_without_its_code_gets_the_code_back(tmp_path):
    assert gfe.species_name("Quararibea asterolepis", codes(tmp_path)) == "Quararibea stenophylla"


def test_without_the_list_a_label_keeps_its_own_name(tmp_path):
    assert gfe.species_list(tmp_path / "absent.csv") == ({}, {})
    assert gfe.species_name("Quararibea asterolepis-QUARAS-QUA1", ({}, {})) == "Quararibea asterolepis"


def test_a_crown_box_is_named_by_its_code_like_the_label(tmp_path, crop_overlap, monkeypatch):
    listed = codes(tmp_path)
    monkeypatch.setattr(crop_overlap, "species_name", lambda label: gfe.species_name(label, listed))
    boxes = tmp_path / "boxes.csv"
    boxes.write_text("base_image,x_min,y_min,x_max,y_max,lb_label\n"
                     "a,0,0,10,10,Quararibea asterolepis-QUARAS-QUA1\n"
                     "a,0,0,10,10,Unlisted tree-UNLIST-UNLI\n")
    assert [b[4] for b in crop_overlap.load_boxes(boxes, None)["a"]] == [
        "quararibea stenophylla", "unlisted tree"]
