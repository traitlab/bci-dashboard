"""Small, self-contained navigation shared by the published dashboards."""

import re
from html import escape, unescape

FAVICON = '''<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><circle cx='8' cy='8' r='8' fill='%23245743'/></svg>">'''

LINKS = (
    ("index.html", "Panama canopy"),
    ("tree-map.html", "Tree map"),
    ("input-data.html", "How the map is built"),
    ("label_queue_dashboard.html", "Labelling queue"),
    ("model_health_dashboard.html", "Model health"),
    ("embedding-atlas.html#view=photos", "Similar photos"),
    ("about.html", "About"),
)
# The menu opens simple: the other pages sit in two groups under "More".
MORE_GROUPS = (
    ("Tree map", ("input-data.html",)),
    ("Close-up photos", ("label_queue_dashboard.html", "model_health_dashboard.html", "embedding-atlas.html#view=photos")),
)
# Sub-pages highlight their parent section in the menu without taking a menu slot of their own.
PARENT = {
    "tree-map-workflow.html": "input-data.html",
    "embedding-atlas.html#view=locations": "embedding-atlas.html#view=photos",
}
MORE = tuple(destination for _, group in MORE_GROUPS for destination in group)

CSS = """
:root{--ink:#14201a;--navy:#245743;--green:#245743;--slate:#46544b;--line:#c4cbc3;--paper:#fff;--pale:#eaf1ec;--surface:#f3f6f3;--focus:#287752;--radius:6px;font:15px/1.5 "Avenir Next",Avenir,system-ui,sans-serif;color:var(--ink);background:var(--surface)}
body{font-family:inherit;color:var(--ink);background:var(--surface);margin:0;max-width:none;padding:0;line-height:1.5}
.site-shell{background:var(--paper);border-top:4px solid var(--green);border-bottom:1px solid var(--line);padding:18px max(24px,calc((100% - 1552px)/2)) 8px}
/* On the pages with a centred 1168px column the tabs start at the column's left edge. */
@media(min-width:641px){body[data-workspace=home] .site-shell,body[data-workspace=reports] .site-shell{padding-inline:max(24px,calc((100% - 1120px)/2))}}
.site-nav{display:flex;flex-wrap:wrap;align-items:center;gap:0 8px;margin:8px 0 0;padding:0;font-size:14px;line-height:1.5}
.site-nav a,.site-nav summary{box-sizing:border-box;display:inline-flex;align-items:center;min-height:48px;padding:10px 12px;color:var(--slate);text-decoration:none;border-bottom:3px solid transparent;white-space:nowrap}
.site-nav a:hover,.site-nav summary:hover{background:var(--pale);color:var(--green)}
.site-nav a[aria-current=page],.site-nav a[aria-current=true],.site-nav details:has([aria-current])>summary{background:var(--pale);border-bottom-color:var(--green);color:var(--green);font-weight:650}
.site-nav,.site-nav details{position:relative}.site-nav details{margin:0;padding:0;border:0;background:none}
.site-nav summary{gap:8px;cursor:pointer;list-style:none}.site-nav summary::-webkit-details-marker{display:none}
.site-nav summary:after{content:"";width:6px;height:6px;margin-top:-4px;border:solid currentColor;border-width:0 1.5px 1.5px 0;transform:rotate(45deg)}
.site-nav details[open]>summary:after{margin-top:3px;transform:rotate(225deg)}
.site-more{position:absolute;z-index:40;top:100%;left:0;min-width:225px;padding:6px;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);box-shadow:0 6px 18px rgb(20 32 26/.14)}
.site-more-group+.site-more-group{margin-top:6px;padding-top:6px;border-top:1px solid var(--line)}
.site-more-head{display:block;padding:4px 12px 2px;font-size:12px;font-weight:650;color:var(--slate)}
.site-nav .site-more a{display:flex;min-height:44px;padding:10px 12px;border-bottom:0;border-radius:4px}
.site-stamp{margin:0;padding:2px 0 10px;font-size:14px;color:var(--slate)}
.site-skip{position:absolute;top:8px;left:8px;z-index:30;transform:translateY(-180%);background:white;color:var(--green);padding:10px 14px}
.site-skip:focus{transform:none}
a{color:var(--green);text-underline-offset:3px}
/* Inline padding grows a link's tap area to 32px without moving the line. */
.subtitle a,.scope a{padding:7px 0}
:focus-visible{outline:3px solid var(--focus);outline-offset:3px}
main{min-width:0}
body>header{max-width:1600px;margin:auto;background:transparent;color:var(--ink);border:0;padding:24px 24px 0}
body>header h1{font-size:26px;line-height:1.25;font-weight:650;letter-spacing:-.6px;color:var(--ink);margin:0}
body h1,body[data-workspace]>header h1{font-size:26px;line-height:1.25;font-weight:650;letter-spacing:-.6px}
body>header p,body>header .subtitle{font-size:14px;color:var(--slate);margin:6px 0 0}
button,input,select,textarea{font-family:inherit;border-color:#a8bdb0;border-radius:var(--radius);accent-color:var(--green)}
button,select,input[type=search],input[type=number],input[type=email]{min-height:44px;box-sizing:border-box}
button:hover{background:var(--pale)}
button:disabled{cursor:default}
button[aria-pressed=true]{border-color:var(--green)}
body[data-workspace=reports] main{max-width:1168px;margin:auto;padding:28px 24px 64px}
body[data-workspace=reports] h1{color:var(--ink)}
body[data-workspace=reports] summary{color:var(--green)}
body[data-workspace=reports] h2{color:var(--ink)}
body[data-workspace=reports] th{background:var(--pale);color:var(--ink)}
body[data-workspace=reports] .hero .metric.first{background:var(--pale);border-color:#9ebca8}
body[data-workspace=reports] .hero .metric .e,body[data-workspace=reports] .hero .metric .src{color:var(--green)}
body[data-workspace=reports] .hero .metric .e{text-transform:none;letter-spacing:0;font-size:.82rem}
body[data-workspace=reports] details.panel>summary{color:var(--green)}
body[data-workspace=reports] th.sortable:focus-visible{outline:2px solid var(--focus);outline-offset:-2px}
body[data-workspace=reports] th.sortable.asc:after,body[data-workspace=reports] th.sortable.desc:after{color:var(--green)}
body[data-workspace=reports] details.panel:target>summary{background:var(--pale)}
body[data-workspace=reports] .hero .metric,body[data-workspace=reports] details.panel{box-shadow:none;border-color:var(--line);border-radius:var(--radius)}
@media(max-width:640px){:root{font-size:17.5px}.site-shell{padding:12px 12px 8px}.site-nav{gap:0}.site-nav details{position:static}.site-nav a:focus-visible,.site-nav summary:focus-visible{outline-offset:-3px}.site-nav a,.site-nav summary{font-size:14px;padding:8px 7px;min-height:44px}summary{padding:12px 0}td a{display:inline-block;padding:12px 0}input[type=number]{min-height:44px}body>header{padding:20px 14px 0}body h1,body[data-workspace]>header h1{font-size:23px}body[data-workspace=reports] main{padding:22px 14px 40px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{body{background:#fff;color:#000}.site-shell,.site-skip{display:none}
body[data-workspace=reports] main{padding:0;max-width:none}}
"""


DATE = r"\d{4}-\d{2}-\d{2}"
# The crown map and the tree map show data that arrives after sign-in, so no date can be stated for them.
# The two pages on how the map is built state the build they describe, which is not the day the labels were merged.
UNDATED = ("crown-map.html", "tree-map.html", "input-data.html", "tree-map-workflow.html")


def data_stamp(merged):
    """The one line every page states: the day the labels it shows were merged."""
    return f"Labelbox labels merged {merged} from the latest export; pages are rebuilt more often than labels are merged" if re.fullmatch(DATE, merged or "") else ""


def current_stamp():
    """The stamp for the ground truth in this checkout, read off its merge sidecar."""
    import core  # not at the top: this module is also run on its own
    try:
        on = re.search(rf"\bon ({DATE})", core.gt_provenance())
    except OSError:  # no ground truth here, so no date to state
        return ""
    return data_stamp(on.group(1) if on else "")


def recorded_stamp(page):
    """The stamp an already built page states, or one made from its subtitle's merge date, else ''."""
    found = re.search(r'<p class="site-stamp">(.*?)</p>', page)
    if found:
        return unescape(found.group(1))
    found = re.search(rf'class="subtitle">[^<]*Labelbox labels merged ({DATE})', page)
    return data_stamp(found.group(1)) if found else ""


def navigation(current, *, available=None, stamp=None):
    """Keep the same task labels and expose the current page to assistive tools.

    ``stamp`` is the data-date line under the links: None reads it off this
    checkout's ground truth, '' states no date (a recorded page that has none)."""
    if stamp is None:
        stamp = "" if current in UNDATED else current_stamp()
    if current == "embedding-atlas.html":  # a bare page opens on the map
        current += "#view=locations"
    photo_pages = ('' if available is None else ' data-photo-pages="'
                   + ' '.join(page for page in ('embedding-atlas.html',)
                              if page in available) + '"')
    links, more_map = [], {}
    for destination, label in LINKS:
        page, _, fragment = destination.partition("#")
        if available is not None and page not in available:
            continue
        view = fragment.removeprefix("view=") if fragment else "locations"
        active = current == destination
        ancestor = PARENT.get(current) == destination
        attributes = ' aria-current="page"' if active else (' aria-current="true"' if ancestor else "")
        if page == "embedding-atlas.html":
            task_id = {"photos": "similarPhotosTask", "locations": "cameraMapTask", "models": "compareModelsTask"}[view]
            attributes += f' data-atlas-view="{view}" data-site-task="{view}" id="{task_id}"'
        tag = f'<a href="{destination}"{attributes}>{escape(label)}</a>'
        if destination in MORE:
            more_map[destination] = tag
        else:
            links.append(tag)
    groups = [
        f'<div class="site-more-group" role="group" aria-label="{escape(heading)}">'
        f'<span class="site-more-head">{escape(heading)}</span>'
        + "".join(more_map[dest] for dest in items if dest in more_map) + '</div>'
        for heading, items in MORE_GROUPS if any(dest in more_map for dest in items)
    ]
    if groups:  # before About, the last link
        links.insert(-1, f'<details><summary>More</summary><div class="site-more">{"".join(groups)}</div></details>')
    return ('<a class="site-skip" onclick="event.preventDefault();'
            'document.getElementById(\'main-content\').focus()" '
            'href="#main-content">Skip to content</a>'
            '<div class="site-shell" role="region" aria-label="Site">'
            '<nav class="site-nav" aria-label="Dashboard pages"' + photo_pages + '>'
            + "".join(links) + '</nav>'
            + (f'<p class="site-stamp">{escape(stamp)}</p>' if stamp else '') + '</div>'
            # the menu closes like any other: Escape, or a click or focus elsewhere
            + '<script>(function(){var d=document.querySelector(".site-nav details");if(!d)return;'
            'function away(e){if(!d.contains(e.target))d.open=false}'
            'document.addEventListener("click",away);document.addEventListener("focusin",away);'
            'window.addEventListener("blur",function(){d.open=false});'
            'd.addEventListener("keydown",function(e){if(e.key==="Escape"&&d.open){d.open=false;d.firstChild.focus()}})})()</script>')
