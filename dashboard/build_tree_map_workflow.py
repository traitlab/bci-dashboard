"""Build the page that shows how the tree map is built. Its text and counts are in tree_map_workflow_assets.py; it reads no file and makes no call."""

import argparse
import json
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import site_navigation as site
import tree_map_workflow_assets as assets

PAGE = "tree-map-workflow.html"
TITLES = {node[0]: node[4] for node in assets.NODES}


def _flow(label, ends):
    """The boxes one arrow away, as links, each with the note of its arrow."""
    links = "".join(f'<a href="#{key}">{escape(TITLES[key])}</a>' + (f" <small>({note})</small>" if note else "") for key, note in ends)
    return f'<p class="flow"><span>{label}</span>{links}</p>' if ends else ""


def _diagram():
    boxes = []
    for number, (stage, _) in enumerate(assets.STAGES, 1):
        boxes.append(f'<h2 style="--c:{number}">{stage}</h2>')
        for key, column, row, span, title, line, people, *_ in assets.NODES:
            if column != number:
                continue
            to = "".join(f'<span class="to">to {escape(TITLES[b])}{f" ({note})" if note else ""}</span>' for a, b, note in assets.EDGES if a == key)
            boxes.append(f'<a class="node{" people" if people else ""}" id="n-{key}" href="#{key}" style="--c:{column};--r:{row};--s:{span}">'
                         f'<b>{escape(title)}</b>' + "".join(f"<span>{escape(part)}</span>" for part in line.split("\n")).replace("date not recorded", '<i class="tag unknown">date not recorded</i>') + to + "</a>")
    return "".join(boxes)


def _reference():
    stages = []
    for number, (stage, intro) in enumerate(assets.STAGES, 1):
        boxes = []
        for key, column, _, _, title, _, people, what, facts, body in assets.NODES:
            if column != number:
                continue
            kind = stage.removesuffix("s") + (", crowns labelled by a person" if people else "")
            boxes.append(
                f'<article class="ref{" people" if people else ""}" id="{key}"><header><h3>{escape(title)}</h3><p>{kind}</p></header><div><p>{what}</p>'
                + ('<dl class="facts">' + "".join(f"<dt>{name}</dt><dd>{value}</dd>" for name, value in facts) + "</dl>" if facts else "") + body
                + (f'<p><a href="{assets.VIEWS[key][0]}">Open this view on the map</a> {assets.VIEWS[key][1]}</p>' if key in assets.VIEWS else "")
                + _flow("Comes from", [(a, note) for a, b, note in assets.EDGES if b == key])
                + _flow("Flows to", [(b, note) for a, b, note in assets.EDGES if a == key])
                + f'<a class="back" href="#n-{key}">Show in the diagram</a></div></article>')
        stages.append(f'<section class="stage"><h2>{stage}</h2><p>{intro}</p>{"".join(boxes)}</section>')
    return "".join(stages)


def _joins():
    """Which column joins which file. Every box is named by its key, so its title and link are those of the diagram."""
    def box(key):
        return f'<a href="#{key}">{escape(TITLES[key])}</a>'

    return assets._table(("File or layer", "Column", "File or layer", "Column", "Joined in", "Rule"),
                         [(box(a), escape(column_a), box(b), escape(column_b), box(where), rule) for a, column_a, b, column_b, where, rule in assets.JOINS])


def _items(lines):
    return "<ul>" + "".join(f"<li>{line}</li>" for line in lines) + "</ul>"


def build(output):
    page = (assets.HTML.replace("__FAVICON__", site.FAVICON).replace("__SITE_CSS__", site.CSS).replace("__SITE_NAV__", site.navigation(PAGE))
            .replace("__BUILD__", assets.BUILD).replace("__DIAGRAM__", _diagram()).replace("__REFERENCE__", _reference())
            .replace("__JOINS__", _joins()).replace("__EDGES__", json.dumps(assets.EDGES)).replace("__NOT_RECORDED__", _items(assets.NOT_RECORDED)))
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="docs/" + PAGE)
    build(parser.parse_args().output)
