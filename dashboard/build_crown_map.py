"""Build the crown map page. It embeds only the taxon tree and its colours; crowns load from #data=<link>."""

import argparse
import csv
import json
import math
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


def likely_range(part, whole):
    """The 95% Wilson range of a rate, in whole percent. A few crowns give a wide range."""
    z = 1.96
    rate, spread = part / whole, z * z / whole
    half = z * math.sqrt(rate * (1 - rate) / whole + spread / (4 * whole))
    return round(100 * max(0, rate + spread / 2 - half) / (1 + spread)), round(100 * min(1 + spread, rate + spread / 2 + half) / (1 + spread))


def found(part, whole):
    """The test crowns of a name or group, and the likely range of the share the classifier found. No range without test crowns."""
    return [whole, *likely_range(part, whole)] if whole else [0, 0, 0]


# the word a name or group gets on the page and its map colour; the last one is drawn faint
VERDICTS = (("Reliable", "#fcfdbf"), ("Misses some", "#fe9f6d"), ("Some wrong", "#de4968"), ("Unsure", "#8c2981"), ("Too few", ""))
ENOUGH, FEW = 60, 5


def verdict(right, guessed, crowns):
    """The index in VERDICTS: both rates are judged on the low end of their likely range, so few crowns never look good."""
    if guessed < FEW or crowns < FEW:
        return 4
    sure, finds = likely_range(right, guessed)[0] >= ENOUGH, likely_range(right, crowns)[0] >= ENOUGH
    return 0 if sure and finds else 1 if sure else 2 if finds else 3


def share(part, whole):
    return "{}-{}% <small>{}/{}</small>".format(*likely_range(part, whole), part, whole) if whole else "none"


def overall(part, whole):
    return f"{part / whole:.0%} ({part} of {whole})"


def f1(row):
    """The harmonic mean of found and guess right. Zero for a name that was never guessed right."""
    return 2 * row["first_guess_right"] / (row["guessed"] + row["test_crowns"])


def score_row(row):
    word, colour = VERDICTS[verdict(row["first_guess_right"], row["guessed"], row["test_crowns"])]
    cells = (f'{escape(row["species"])}<small><i style="--c:{colour or "transparent"}"></i>{word if row["guessed"] else "Never guessed"}</small>', share(row["first_guess_right"], row["test_crowns"]),
             share(row["in_top5"], row["test_crowns"]), share(row["first_guess_right"], row["guessed"]),
             f"{f1(row):.2f}" if row["test_crowns"] else "none")
    return "<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"


def confusions(path, rows):
    """Per guessed name, the true name it most often was when the guess was wrong. Fails if the counts do not add up."""
    with open(path, newline="") as handle:
        wrong = [(row["guessed_as"], row["species"], int(row["crowns"])) for row in csv.DictReader(handle)]
    missed = sum(row["test_crowns"] - row["first_guess_right"] for row in rows)
    if sum(count for _, _, count in wrong) != missed or any(guess == true or count < 1 for guess, true, count in wrong):
        raise ValueError(f"{path} does not hold the {missed} wrong first guesses of the scores")
    most = {}
    for guess, true, count in sorted(wrong, key=lambda item: (-item[2], item[1])):
        most.setdefault(guess, true)
    return most


def by_confidence(path, rows):
    """Per slider step, [right, crowns, low, high] for the test crowns at that confidence or more."""
    with open(path, newline="") as handle:
        steps = [(int(row["first_guess_right"]), int(row["test_crowns"])) for row in csv.DictReader(handle)]
    totals = (sum(row["first_guess_right"] for row in rows), sum(row["test_crowns"] for row in rows))
    if len(steps) != 10 or tuple(map(sum, zip(*steps))) != totals or any(not 0 <= right <= crowns for right, crowns in steps):
        raise ValueError(f"{path} does not hold the test crowns of the scores in ten steps")
    above = [tuple(map(sum, zip(*steps[step:]))) for step in range(10)]
    return [[right, crowns, *likely_range(right, crowns)] if crowns else [0, 0, 0, 0] for right, crowns in above]


def group_scores(source, rows):
    """Per family, order and clade, [right, guessed, low, high, test crowns, found low, found high, verdict]: a guess is right when the true name is in the same group."""
    with open(source / "crown_name_family.csv", newline="") as handle:
        family = {row["species"]: row["family"] for row in csv.DictReader(handle)}
    above = {name: (name, order, clade) for clade, orders in taxon_tree() for order, families in orders for name in families}

    def groups(name):
        if family.get(name) not in above:
            raise ValueError(f"{name} has no family of the taxon tree in crown_name_family.csv")
        return above[family[name]]
    counts = {}
    for row in rows:
        for group in groups(row["species"]):
            tally = counts.setdefault(group, [0, 0, 0])
            tally[0] += row["first_guess_right"]
            tally[1] += row["guessed"]
            tally[2] += row["test_crowns"]
    with open(source / "crown_model_confusions.csv", newline="") as handle:
        for row in csv.DictReader(handle):
            for true, guess in zip(groups(row["species"]), groups(row["guessed_as"])):
                if true == guess:
                    counts[guess][0] += int(row["crowns"])
    return {group: [right, guessed, *likely_range(right, guessed), *found(right, crowns), verdict(right, guessed, crowns)] for group, (right, guessed, crowns) in counts.items() if guessed}


def build(output, source=INPUT):
    rows = scores(source / "crown_model_scores.csv")
    total = sum(row["test_crowns"] for row in rows)
    most = confusions(source / "crown_model_confusions.csv", rows)
    guesses = {row["species"]: [row["first_guess_right"], row["guessed"], *likely_range(row["first_guess_right"], row["guessed"]), most.get(row["species"], ""), *found(row["first_guess_right"], row["test_crowns"]), verdict(row["first_guess_right"], row["guessed"], row["test_crowns"])]
               for row in rows if row["guessed"]}
    template = runpy.run_path(str(Path(__file__).with_name("crown_map_assets.py")))["HTML"]
    site = runpy.run_path(str(Path(__file__).with_name("site_navigation.py")))
    page = (template.replace("__FAVICON__", site["FAVICON"]).replace("__SITE_CSS__", site["CSS"])
            .replace("__SITE_NAV__", site["navigation"]("crown-map.html"))
            .replace("__COLOURS__", json.dumps(tree_colours(), separators=(",", ":")))
            .replace("__TREE__", json.dumps(taxon_tree(), separators=(",", ":")))
            .replace("__SCORE_N__", str(total)).replace("__SCORE_NAMES__", str(sum(row["test_crowns"] > 0 for row in rows)))
            .replace("__SCORE_TOP1__", overall(sum(row["first_guess_right"] for row in rows), total))
            .replace("__SCORE_TOP5__", overall(sum(row["in_top5"] for row in rows), total))
            .replace("__SCORE_ROWS__", "".join(score_row(row) for row in rows))
            .replace("__SCORE_F1__", f"{sum(f1(row) for row in rows if row['test_crowns']) / sum(row['test_crowns'] > 0 for row in rows):.2f}")
            .replace("__VERDICTS__", json.dumps(VERDICTS, separators=(",", ":")))
            .replace("__SCORE_MISSED__", str(sum(row["test_crowns"] > 0 and not row["guessed"] for row in rows)))
            .replace("__SCORES__", json.dumps(guesses, separators=(",", ":")))
            .replace("__GROUPS__", json.dumps(group_scores(source, rows), separators=(",", ":")))
            .replace("__CONFIDENCE__", json.dumps(by_confidence(source / "crown_model_confidence.csv", rows), separators=(",", ":"))))
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="docs/crown-map.html")
    build(parser.parse_args().output)
