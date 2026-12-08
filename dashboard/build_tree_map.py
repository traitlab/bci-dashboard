"""Build the tree map page. It holds no tree data: after sign-in it reads the link to the map and shows it in a frame."""

import argparse
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import signin_assets


def build(output):
    template = runpy.run_path(str(Path(__file__).with_name("tree_map_assets.py")))["HTML"]
    site = runpy.run_path(str(Path(__file__).with_name("site_navigation.py")))
    page = (template.replace("__FAVICON__", site["FAVICON"]).replace("__SITE_CSS__", site["CSS"])
            .replace("__SITE_NAV__", site["navigation"]("tree-map.html"))
            .replace("__SIGNIN_CSS__", signin_assets.CSS).replace("__SIGNIN__", signin_assets.script("tree-map")))
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="docs/tree-map.html")
    build(parser.parse_args().output)
