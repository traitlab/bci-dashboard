"""Build the crown map page. It embeds only the taxon tree and its colours; crowns load from #data=<link>."""

import argparse
import csv
import json
import runpy
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from taxon_colours import INPUT, tree_colours


def taxon_tree():
    """[[clade, [[order, [family, ...]], ...]], ...] in the clade file's order."""
    def rows(name):
        with open(INPUT / name, newline="") as handle:
            return list(csv.DictReader(handle))
    families = {}
    for row in rows("family_order.csv"):
        families.setdefault(row["order"], []).append(row["family"])
    orders = {}
    for row in rows("order_clade.csv"):
        orders.setdefault(row["clade"], []).append(row["order"])
    return [[clade, [[order, sorted(families.get(order, []))] for order in sorted(orders.get(clade, []))]]
            for clade in (row["clade"] for row in rows("clade_common.csv"))]


MIN_TEST_CROWNS = 10  # below this a per-species rate is noise, so only the counts are shown


def scores(path=INPUT / "crown_model_scores.csv"):
    """Per name, counts on the mosaic test crowns, most test crowns first. Fails if a count cannot be true."""
    with open(path, newline="") as handle:
        rows = [{"species": row["species"], **{key: int(row[key]) for key in ("test_crowns", "first_guess_right", "in_top5", "guessed")}}
                for row in csv.DictReader(handle)]
    if not rows:
        raise ValueError(f"{path} has no rows")
    for row in rows:
        if not 0 <= row["first_guess_right"] <= min(row["in_top5"], row["guessed"]) or row["in_top5"] > row["test_crowns"]:
            raise ValueError(f"impossible counts for {row['species']}: {row}")
    return sorted(rows, key=lambda row: (-row["test_crowns"], row["species"]))


def share(part, whole, rate=True):
    return f"{part / whole:.0%} <small>{part}/{whole}</small>" if rate and whole else f"{part}/{whole}"


def overall(part, whole):
    return f"{part / whole:.0%} ({part} of {whole})"


def score_row(row):
    rate = row["test_crowns"] >= MIN_TEST_CROWNS
    cells = (escape(row["species"]), share(row["first_guess_right"], row["test_crowns"], rate),
             share(row["in_top5"], row["test_crowns"], rate), share(row["first_guess_right"], row["guessed"], rate))
    return "<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"


def build(output, score_path=INPUT / "crown_model_scores.csv"):
    rows = scores(score_path)
    total = sum(row["test_crowns"] for row in rows)
    template = runpy.run_path(str(Path(__file__).with_name("crown_map_assets.py")))["HTML"]
    site = runpy.run_path(str(Path(__file__).with_name("site_navigation.py")))
    page = (template.replace("__FAVICON__", site["FAVICON"]).replace("__SITE_CSS__", site["CSS"])
            .replace("__SITE_NAV__", site["navigation"]("crown-map.html"))
            .replace("__COLOURS__", json.dumps(tree_colours(), separators=(",", ":")))
            .replace("__TREE__", json.dumps(taxon_tree(), separators=(",", ":")))
            .replace("__SCORE_N__", str(total)).replace("__SCORE_NAMES__", str(sum(row["test_crowns"] > 0 for row in rows)))
            .replace("__SCORE_TOP1__", overall(sum(row["first_guess_right"] for row in rows), total))
            .replace("__SCORE_TOP5__", overall(sum(row["in_top5"] for row in rows), total))
            .replace("__SCORE_MIN__", str(MIN_TEST_CROWNS)).replace("__SCORE_ROWS__", "".join(score_row(row) for row in rows)))
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="docs/crown-map.html")
    build(parser.parse_args().output)
