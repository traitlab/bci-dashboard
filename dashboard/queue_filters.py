"""The queue page's filter-and-download block: the send rows embedded as JSON,
a few client-side filters, and a button that downloads the filtered rows in
``send_batches.csv``'s own columns and order.

The rows are read back from the file the page links, not rebuilt, so with no
filter the download is that file byte for byte. Confidence is not a column of
that file, so it rides beside each row for filtering only and never reaches
the download. Vanilla JS, inline, like the other pages.
"""

from __future__ import annotations

import csv
import json
import os
from collections import Counter

import core as hc
import queues
from assets import esc, more, pctf, scroll_region
from catalog_queue import batch_rule

SEND_FILE = "send_batches.csv"
QUEUE_FILE = "send_first_queue.csv"

# Queue name -> (what it is, which frames land in it). The second half is the
# rule `queues.queue_of_prediction` applies, written from the same constants it
# reads, in the order it tries them: first match wins. Shown in the order
# queues.QUEUE_ORDER gives, which is the order the CSV is sorted in.
QL = {"long_tail": ("Species with few labelled frames, or often wrong",
                    f"Fewer than {hc.WELL_SAMPLED_MIN_N} labelled frames, or right less "
                    f"than {pctf(hc.HARD_MAX_TOP1, 0)} of the time"),
      "low_conf_known": ("A usually-right species, predicted weakly",
                         f"Right at least {pctf(hc.RELIABLE_MIN_TOP1, 0)} of the time "
                         f"overall, but confidence under {hc.LOW_CONF:.2f} here"),
      # Named by its WAIT_CONF threshold: this queue is everything the wait
      # rule (`can_wait` below) does not catch.
      "normal": (f"Worth a look, confidence under {hc.WAIT_CONF:.2f}",
                 "Not in the two queues above, and Pl@ntNet is under "
                 f"{hc.WAIT_CONF:.2f} confident here"),
      "can_wait": ("Confident on a well-covered species",
                   f"Confidence {hc.WAIT_CONF:.2f} or more, and {hc.WELL_SAMPLED_MIN_N} or "
                   f"more labelled frames already")}

# Same quoting as Python's csv.writer: quote a cell holding a comma, a quote or
# a line break, double the quotes, end every line with CRLF. Standalone so the
# test can run it under node against the real file.
CSV_JS = """function cell(v){return /[",\\r\\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v}
function toCsv(header,rows){return [header].concat(rows).map(function(r){
  return r.map(cell).join(',')}).join('\\r\\n')+'\\r\\n'}"""

# The embedded rows leave out what their own columns already say: an s3_uri ends
# in its row's global_key and holds its row's mission. _pack writes {key} and
# {mission} for those and sets "packed"; UNPACK_JS puts them back before
# anything reads a row.
UNPACK_JS = """function unpack(d){var H=d.header,R=d.rows;if(!d.packed)return R;
  var s=H.indexOf('s3_uri'),k=H.indexOf('global_key'),m=H.indexOf('mission');
  return R.map(function(r){r=r.slice();
    r[s]=r[s].replace('{key}',function(){return r[k]}).replace('{mission}',function(){return r[m]});
    return r})}"""


def _pack(data):
    h, rows = data["header"], data["rows"]
    if "s3_uri" not in h or "global_key" not in h or "mission" not in h or any("{" in r[h.index("s3_uri")] for r in rows):
        return data
    s, k, m = h.index("s3_uri"), h.index("global_key"), h.index("mission")

    def short(r):
        u = r[s]
        if r[k] and u.endswith("/" + r[k]):
            u = u[:-len(r[k])] + "{key}"
        if r[m] and "/" + r[m] + "/" in u:
            u = u.replace("/" + r[m] + "/", "/{mission}/", 1)
        return r[:s] + [u] + r[s + 1:]
    return {**data, "packed": 1, "rows": [short(r) for r in rows]}


_JS = UNPACK_JS + """
(function(){
var d=JSON.parse(document.getElementById('send-data').textContent);
var H=d.header,R=unpack(d),C=d.conf;
var F={queue:H.indexOf('queue'),species:H.indexOf('species_group'),
  mission:H.indexOf('mission'),site:H.indexOf('site'),form:H.indexOf('growth_form')};
var el=function(id){return document.getElementById(id)};
function pick(){var lo=parseFloat(el('f-lo').value),hi=parseFloat(el('f-hi').value);
  if(isNaN(lo))lo=0;if(isNaN(hi))hi=1;
  var narrowed=lo>0||hi<1;
  var q=el('f-queue').value,s=el('f-species').value,m=el('f-mission').value,
    t=el('f-site').value,g=el('f-form').value,out=[];
  for(var i=0;i<R.length;i++){var r=R[i];
    if(q&&r[F.queue]!==q)continue;if(s&&r[F.species]!==s)continue;
    if(m&&r[F.mission]!==m)continue;if(t&&r[F.site]!==t)continue;
    if(g&&r[F.form]!==g)continue;
    if(C[i]===''?narrowed:(+C[i]<lo||+C[i]>hi))continue;out.push(r)}
  return out}
function show(){var rows=pick(),by={};
  el('f-count').textContent=rows.length.toLocaleString('en-US')+' of '+
    R.length.toLocaleString('en-US')+' photos';
  rows.forEach(function(r){var k=r[F.mission]||'(no mission recorded)';by[k]=(by[k]||0)+1});
  var tb=el('f-missions');tb.textContent='';
  Object.keys(by).sort().forEach(function(k){var tr=document.createElement('tr'),
    a=document.createElement('td'),b=document.createElement('td');
    a.textContent=k;b.textContent=by[k].toLocaleString('en-US');b.className='num';
    tr.appendChild(a);tr.appendChild(b);tb.appendChild(tr)})}
['f-queue','f-species','f-mission','f-site','f-form','f-lo','f-hi'].forEach(function(id){
  el(id).addEventListener('input',show)});
function save(text,name){
  var u=URL.createObjectURL(new Blob([text],{type:'text/csv;charset=utf-8'})),
    a=document.createElement('a');a.href=u;a.download=name;
  document.body.appendChild(a);a.click();a.remove();URL.revokeObjectURL(u)}
el('f-download').addEventListener('click',function(){
  save(toCsv(H,pick()),'send_batches_filtered.csv')});
var nb=el('f-next');
if(nb)nb.addEventListener('click',function(){var b=nb.getAttribute('data-batch'),
  at=H.indexOf('batch_id');
  save(toCsv(H,R.filter(function(r){return r[at]===b})),'send_batch_'+b+'.csv')});
show()})();"""

# The one-line hand-off, named once: the page shows it first and the labelling
# team block repeats it. The file is the one the download button gives
# (`send_batch_<n>.csv`); the script picks the round after the last ledger.
DISPATCH_CMD = "python3 labelling/dispatch_round.py ~/Downloads/send_batch_{batch}.csv --dry-run"


def _read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def send_data(verify_dir):
    """``{"header", "rows", "conf"}`` for the filter block, or None when the
    send file is absent. ``rows`` are the file's cells, as strings; ``conf[i]``
    is row i's confidence off the queue file, or "" for a frame it lacks."""
    path = os.path.join(verify_dir, SEND_FILE)
    if not os.path.exists(path):
        return None
    header, *rows = _read(path)
    conf_of = {}
    qpath = os.path.join(verify_dir, QUEUE_FILE)
    if os.path.exists(qpath):
        q_header, *q_rows = _read(qpath)
        k, v = q_header.index("global_key"), q_header.index("confidence")
        conf_of = {r[k]: r[v] for r in q_rows}
    key_at = header.index("global_key")
    return {"header": header, "rows": rows, "conf": [conf_of.get(r[key_at], "") for r in rows]}


def next_batch_block(c):
    """The first thing on the page: which batch to send next, its size, a
    download, and the dry-run command that follows. Batch 1 is the lowest batch
    in the file; sending status is not recorded, so the page does not claim it."""
    verify_dir = getattr(c, "verify_dir", None)
    data = send_data(verify_dir) if verify_dir else None
    if not data or not data["rows"]:
        return ""
    h = data["header"]
    at = {n: h.index(n) for n in ("batch_id", "species_group", "picked_by")}
    first = str(min(int(r[at["batch_id"]]) for r in data["rows"]))
    rows = [r for r in data["rows"] if r[at["batch_id"]] == first]
    n_control = sum(1 for r in rows if r[at["picked_by"]] == "control")
    n_groups = len({r[at["species_group"]] for r in rows if r[at["picked_by"]] != "control"})
    control = f", {n_control} of them random control photos" if n_control else ""
    # The file's own column, so the page describes the packing that was run.
    mode = rows[0][h.index("group_by")] if "group_by" in h else "species"
    how = "grouped by species" if mode == "species" else "in strict rank order"
    spread = (f'{n_groups:,} species group{"" if n_groups == 1 else "s"}' if mode == "species"
              else f"{n_groups:,} species")
    n_batches = max(int(r[at["batch_id"]]) for r in data["rows"])
    # Say why a batch is short of the cap. The packer fills every batch to its room,
    # so a short batch before the last means every species still waiting already
    # holds its per-species cap in this one.
    later = [r for r in data["rows"] if int(r[at["batch_id"]]) > int(first) and r[at["picked_by"]] != "control"]
    short = ""
    # A short catalog batch is a priority batch, split evenly; the rule says so.
    cat = getattr(c, "catalog", None)
    if later and len(rows) < queues.BATCH_SIZE and not cat:
        held = Counter(r[at["species_group"]] for r in rows if r[at["picked_by"]] != "control")
        if all(held[r[at["species_group"]]] >= queues.SPECIES_CAP for r in later):
            short = (f'It stops at {len(rows):,} because every species still waiting already has '
                     f'{queues.SPECIES_CAP} photos in it, the most one batch takes, so the rest '
                     f'start the next batch. ')
    return (
        '<div class="rec" id="next-batch">'
        f'<h2>Next batch: {len(rows):,} photos, {how}</h2>'
        f'<p>Batch {first} holds {len(rows):,} photos in {spread}{control}. '
        f'The file has {len(data["rows"]):,} photos in {n_batches:,} batches of at most '
        f'{queues.BATCH_SIZE}. {short}'
        + (batch_rule(cat) + ' ' if cat else
           f'About {queues.CONTROL_FRACTION:.0%} of every batch is random control. ') +
        '</p>'
        f'<p><button type="button" class="primary" id="f-next" data-batch="{first}">'
        f'Download batch {first} as CSV</button></p>'
        '<p class="note">Then check the batch in Labelbox and run the check below on the downloaded file first. '
        '<code>--dry-run</code> writes nothing and calls no API; drop it to send. '
        'Annotators find the batch in the Labelbox labelling project as one batch named '
        '"batch&lt;nnnn&gt;_&lt;yyyy-mm&gt;", its round number and the month it is sent.</p>'
        f'<pre class="cmd">{esc(DISPATCH_CMD.format(batch=first))}</pre></div>')


def _select(id_, label, values, names=None):
    opts = "".join(f'<option value="{esc(v)}">{esc(names[v][0] if names and v in names else v)}</option>'
                   for v in values)
    return (f'<label>{label} <select id="{id_}"><option value="">all</option>{opts}</select>'
            '</label>')


def send_filters(c):
    """The filter controls, the live count, and the download button."""
    verify_dir = getattr(c, "verify_dir", None)
    data = send_data(verify_dir) if verify_dir else None
    if not data or not data["rows"]:
        return ""
    h = data["header"]
    # A send file written before a column existed gives no options; the JS skips that filter.
    uniq = lambda col: sorted({r[h.index(col)] for r in data["rows"] if r[h.index(col)]}) if col in h else []
    blob = json.dumps(_pack(data), separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    return more(
        "Choose what to send: filter the file and download a subset",
        f'<p class="note">Filter <a href="{SEND_FILE}">{SEND_FILE}</a> and download the '
        'matching rows in its columns. Confidence is the top prediction, 0 to 1.</p>'
        '<div class="controls">'
        + _select("f-queue", "Queue", uniq("queue"), QL)
        + _select("f-species", "Species", [v for v in uniq("species_group") if v != queues.CONTROL_GROUP])
        + _select("f-mission", "Mission", uniq("mission"))
        + _select("f-site", "Site", uniq("site"))
        + _select("f-form", "Growth form", uniq("growth_form"))
        + '<label>Confidence from <input id="f-lo" type="number" min="0" max="1" '
          'step="0.01" value="0" style="width:5em"></label>'
        + '<label>to <input id="f-hi" type="number" min="0" max="1" step="0.01" '
          'value="1" style="width:5em"></label>'
        + '<span class="count" id="f-count" aria-live="polite"></span>'
        + '<button type="button" id="f-download">Download filtered CSV</button></div>'
        + scroll_region('<table><thead><tr><th>mission</th><th class="num">photos chosen</th></tr></thead>'
                        '<tbody id="f-missions"></tbody></table>', [("mission", False), ("photos chosen", True)])
        + f'<script type="application/json" id="send-data">{blob}</script>'
        + f'<script>{CSV_JS}\n{_JS}</script>')
