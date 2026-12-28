"""The page on the four inputs of the tree map."""

import json
import re

from conftest import DASHBOARD, load


def test_the_page_is_built_from_the_recorded_map_build(tmp_path):
    builder = load("_build_input_data_under_test", DASHBOARD / "build_input_data.py")
    builder.build(tmp_path / builder.PAGE)
    page = (tmp_path / builder.PAGE).read_text(encoding="utf-8")
    assert (DASHBOARD.parent / "docs" / builder.PAGE).read_text(encoding="utf-8") == page, "run dashboard/build_input_data.py and commit docs/"
    body = page.split("</style>")[1]
    assert not re.search(r"__[A-Z_]+__|\{\w+\}", body)
    counts = json.loads(builder.BUILD_FILE.read_text(encoding="utf-8"))["counts"]
    # every crown is in one row of the species list, so the list adds up to the layer
    listed = [int(n.replace(",", "")) for n in re.findall(r"<dd>([\d,]+)</dd>", body)]
    assert re.findall(r'href="tree-map\.html#only=(\w+)"', body) == [row[0] for row in builder.SPECIES]
    assert set(counts["known_by"]) <= {row[0] for row in builder.SPECIES}
    assert sum(listed) == counts["crowns"] and f"<strong>{counts['crowns']:,}</strong>" in body
    assert 'class="sw"' in body and "Island mosaic" in body and "Labelbox export" in body
