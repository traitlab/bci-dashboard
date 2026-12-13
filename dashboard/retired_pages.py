"""The pages the tree map replaced, kept as redirects so old bookmarks and links still land."""

import sys
from pathlib import Path

# Old explorer hash to tree-map hash. The explorer's `search` was a species name; the map's `species` takes the
# name as the map lists it (genus capitalised). Other keys (source, taxon ids, frame) have no tree-map equivalent.
TRANSLATE = """function(h){var s=(new URLSearchParams(h.replace(/^#/,'')).get('search')||'').trim();
return'tree-map.html'+(s?'#species='+encodeURIComponent(s.charAt(0).toUpperCase()+s.slice(1)):'')}"""

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Moved to the tree map</title><meta http-equiv="refresh" content="3;url=tree-map.html">
<style>body{{font:15px/1.5 "Avenir Next",Avenir,system-ui,sans-serif;color:#14201a;margin:48px 24px}}a{{color:#245743}}</style></head>
<body><p>This page moved to the <a id="go" href="tree-map.html">tree map</a>.</p>
<script>var to={translate};document.getElementById('go').href=to(location.hash);location.replace(to(location.hash))</script></body></html>
"""

PAGES = ("explorer.html", "crownfirst-atlas.html")


def redirect_page() -> str:
    return PAGE.format(translate=TRANSLATE)


if __name__ == "__main__":
    out = Path(
        sys.argv[1]
        if len(sys.argv) > 1
        else Path(__file__).resolve().parent.parent / "docs"
    )
    for name in PAGES:
        (out / name).write_text(redirect_page())
