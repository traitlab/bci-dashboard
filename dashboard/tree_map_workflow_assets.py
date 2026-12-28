"""Content and template of the page that shows how the tree map is built: every input file, layer, rule and output of one build, and what flows where.

The counts are those of the map build in input/tree_map_build.json, typed here from that build's log and tables. The builder replaces each count that the map publishes with that of the live build and names the build; the other counts stay as typed until this file is read against a new build."""

JOIN, DROP, REFUSE = ('<b class="tag join">join</b>', '<b class="tag drop">drop</b>', '<b class="tag drop">refuse</b>')
UNKNOWN = '<b class="tag unknown">date not recorded</b>'
# The build file names the finished crown table only, so the exports behind it carry no date of their own.
NO_EXPORT = "File name and export " + UNKNOWN + " in the build"
# The flights behind the plot-mosaic segmentation, as stated by the person who made its file (22 Dec 2026).
PLOT_FLIGHTS = ", ".join(f"<code>{m}</code>" for m in (
    "20240909_bcifairchild_m3e 20240910_knightlangbci_m3e 20241029_bcitbarbour3n_m3e 20241121_bci50haplot_m3e "
    "20241122_bcifairchildn_m3m 20241124_bcicommtower_m3e 20241125_bci10haplot_m3e 20241125_bci25haplot_m3e "
    "20241125_bcidraytontower_m3e 20241125_bcizetektower_m3e 20241126_bcitbarbour3o_m3e 20250717_bciarmour_m3e").split())

# (stage, intro). A node names its stage by position in this list, counted from 1.
STAGES = (
    ("Input files", "Nine inputs. The key column is what the build uses to recognise a row; nothing is matched by position in the file."),
    ("Layers", "Every input lands in one of three outline layers or in the table of names."),
    ("Rules", "Outlines are linked into trees by overlap and tag, then one name is picked per tree."),
    ("Output", "The tree database, and the map files written from it."),
)

# What each labelled source brings to the crown table: (species taken from, what is dropped or changed). Shown on the source and in the crown table.
ENTRY = {
    "plot-census": ("SpeciesName and Sp6", DROP + " plots gigante and sherman. A code that is not six characters is left empty."),
    "trail-2025": ("First filled of: especie_arbol_nueva, tree_specie_bcnm, tree_specie", "No row is dropped. The 6,551 crowns without a species stay as outlines."),
    "trail-2026": ("First filled of: especie_arbol_nueva, tree_specie_bcnm, tree_specie", "No row is dropped. The 3,793 crowns without a species stay as outlines."),
    "closeup": ("The Labelbox label at the centre of the close-up photo", "No polygon is dropped. The 562 crowns without a species stay as outlines. 2,945 are marked as benchmark crowns (they have a train, valid or test split), 2,473 are the rest. The run notes of the 1 Dec model give the split as 1,757 train, 432 valid and 756 test crowns."),
    "labelbox": ("The species of the close-up crowns", "Also adds the photo link, the photo day and the label days, matched on the photo file name. A crown whose photos sit on two Labelbox rows gets no link, and one whose photos are from two days gets no photo day."),
}


def _source(key, file, version, column, rows, imagery):
    species, change = ENTRY[key]
    return (("File", file), ("Version", version), ("Key column", column), ("Rows", rows), ("Imagery", imagery), ("Species taken from", species), ("Dropped or changed", change))


def _table(head, rows):
    return ('<div class="tbl"><table><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>"
            + "".join("<tr>" + "".join(f'<td data-h="{h}">{c}</td>' for h, c in zip(head, row)) + "</tr>" for row in rows) + "</table></div>")


def _list(*items):
    return "<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>"


# One box of the diagram: id, stage, first row and rows spanned in the diagram, title, the lines under it (one per \n), labelled by a person, what it is, facts, body.
NODES = (
    ("island-seg", 1, 1, 1, "Island segmentation", "16 Jun 2025 mosaic · 220,744", False,
     "Crown outlines a model drew on the mosaic of the whole island.",
     (("File", "<code>bci_whole_20250616.gpkg</code>"), ("Version", "<code>bci_whole_20250616.gpkg</code>, dated 16 June 2025 in the build file"), ("Key column", "canopyrs_object_id"), ("Rows", "220,744"), ("Imagery", "Whole-island mosaic, 16 June 2025")), ""),
    ("plot-seg", 1, 2, 1, "Plot-mosaic segmentation", "12 flights, Sep 2024 to Jul 2025 · 73,876", False,
     "Crown outlines a model drew on the plot mosaics.",
     (("File", "<code>v1/island_preds.gpkg</code>"), ("Version", "<code>v1/island_preds.gpkg</code>, " + UNKNOWN), ("Key column", "canopyrs_object_id"), ("Rows", "73,876"), ("Imagery", "The outlines were taken from <code>BCI_wpt_segmentations_joined_20260224_220319_final.gpkg</code>. The person who made that file states that the model drew them on one image that combines 12 drone flights over the plots, flown from 9 September 2024 to 17 July 2025: " + PLOT_FLIGHTS + ". The stamp in the file name, 24 Feb 2026, is not a flight day, and the flight of each crown is " + UNKNOWN + ". That file does name one close-up photo for 6,198 of the 73,876 outlines. 5,418 of these are the close-up crowns. The other 780 are not in the species table, so the map shows no photo for them.")), ""),
    ("plot-census", 1, 3, 1, "Plot census crown maps", "field checked · 5,266", True,
     "Crowns a model drew on the island mosaic of 16 July 2024. Field crews checked each one in the census plots and redrew the wrong ones.",
     _source("plot-census", "<code>AVUELO_combined_crownmaps_2025.gpkg</code>", "<code>AVUELO_combined_crownmaps_2025.gpkg</code>, " + UNKNOWN + ". The year is in the file name only. Described by the dataset AVUELO: Tropical Forest Crown Maps with Tree Species Names, Panama, version 1 (doi 10.3334/ORNLDAAC/2517).", "Global_id, Plot_tag", "5,266", "Island mosaic of 16 July 2024, 3.93 cm per pixel, for all seven plots on the island, as the dataset states")
     + (("Label date", "Census_date_2025, the day of the field check. When an outline was drawn is not recorded."),), ""),
    ("trail-2025", 1, 4, 1, "Trail crowns, 2025 layer", "10,985, of which 4,434 named", True,
     "Crowns from the trail census, the layer with RTK positions.",
     _source("trail-2025", "trail census layer (RTK)", "Export of the layer <code>crowns_20m_cleaned</code>, one row per crown. " + NO_EXPORT + ".", "globalid, tag", "10,985, of which 4,434 named", "Day read from the tile path: 14 Oct 2024 on 9,191, none on 1,794. The team that keeps the layer states that all its outlines were drawn on the island mosaic of 16 June 2025, <code>20250616_bciwhole_rx1rii</code>. The map still shows the day from the tile path.")
     + (("Label date", "The column <code>dated</code>, filled on 4,453 of the 10,985 crowns and taken as the day of the field visit. <code>CreationDate</code> and <code>EditDate</code> are not used. ArcGIS sets them: the first is the day a row was added to the layer, 7 Oct 2025 for 9,250 of them, and the second changes with any edit of a row. The layer was exported on 9 Dec 2026."),), ""),
    ("trail-2026", 1, 5, 1, "Trail crowns, 2026 layer", "6,189, of which 2,396 named", True,
     "Crowns from the trail census, the layer without RTK positions.",
     _source("trail-2026", "trail census layer (no RTK)", "Export of the layer <code>no-rtk_polygons-2026</code>, one row per crown. " + NO_EXPORT + ".", "globalid, tag", "6,189, of which 2,396 named", "23 June 2026 on 5,552, none on 637. The team that keeps the layer states that all its outlines were drawn on the island mosaic of 23 June 2026, <code>20260623_bciwhole_rx1rii</code>, so the 637 belong to that day too. The map does not show it on them yet.")
     + (("Label date", "The column <code>census_date</code>, filled on 2,474 of the 6,189 crowns and taken as the day of the field visit. <code>CreationDate</code> and <code>EditDate</code> are not used. ArcGIS sets them: the first is the day a row was added to the layer, 6 Jul 2026 for 5,552 of them, and the second changes with any edit of a row. The layer was exported on 9 Dec 2026."),), ""),
    ("closeup", 1, 6, 1, "Close-up crowns + species table", "5,418 polygons, 4,856 with a species", True,
     "Crowns that have a species from a close-up photo, a drone photo of one crown.",
     _source("closeup", "CanopyRS polygons, a table of object id and species, a list of object id and photo address, and a table of object id and benchmark split",
             "Four files. " + NO_EXPORT + ". The photo list is taken from the file of the plot-mosaic segmentation, <code>BCI_wpt_segmentations_joined_20260224_220319_final.gpkg</code>, which names one photo per crown.", "canopyrs_object_id", "5,418", "No mosaic: the species was read from a close-up photo. The day of that photo is known for all 5,418 crowns, from its file name: 52 days between 11 Sep 2024 and 14 Jan 2026")
     + (("Label date", "Shown as a list of days. The close-up label has no date of its own in the crown table, so the days come from Labelbox. For each close-up photo, the Labelbox exports of all projects are read. Each day on which a label of that photo was recorded is listed (<code>created_at</code>). Where a row was imported with its labels, <code>original_datetime</code> is listed too. All 5,418 close-up crowns have at least one day and 4,714 have more than one. The first day lies between 3 Feb 2025 and 12 Mar 2026 and is never before the photo day. Each day is shown with the Labelbox project that holds the label, so that two days on one row can be told apart. A day in a newer project can be the day a label was copied into it. 29 Mar 2026 is in the list of 4,613 crowns, always in the same project and as one day for whole flights. That pattern points to a copy. The list is not the full history of labelling and review."),), ""),
    ("labelbox", 1, 7, 1, "Labelbox export", "photo link for all 5,418 close-up crowns", False,
     "The export of the botanist labelling project.",
     _source("labelbox", "a folder of export files, one record per photo on each line",
             "Export folder named for 9 Dec 2026. That folder is recorded for the two builds before this one. The close-up species were read from the export of 20 Dec 2026 for the main project and of 17 Dec 2026 for the seven others. No close-up name differs between the two days. The build does not record which export it read.",
             "photo file name", "5,418 linked", "Photo day from the file name"),
     "<h4>What the build reads from the export</h4>"
     + _list("Each line of an export file is one photo. Labelbox calls this a data row.",
             "<code>data_row.id</code>: the id of the row. It is copied to the crown as <code>lb_data_row_id</code>.",
             "<code>data_row.row_data</code>: the address of the photo. Only the file name at its end is used, because the rest of the address differs between the export and the photo list.",
             "<code>projects</code>: one entry per Labelbox project the photo is in, with the project id, its name and its labels. The project id is copied to the crown as <code>lb_project_id</code>.",
             "The species of a close-up crown is read from the export: the label on the box or mask at the centre of its photo. No outline is read from it.")
     + "<h4>How a photo finds its crown</h4>"
     + _list(JOIN + " The photo file name in the export equals the file name at the end of <code>zoom_url</code> in the close-up photo list. That list gives the <code>canopyrs_object_id</code> of the crown.",
             "Only photos that are in the botanist labelling project are kept. When such a photo is also in another project, the crown gets the project that holds a label, and the botanist project when both or neither do.",
             DROP + " A photo file name that sits on two rows of the export, because there is no single row to open.",
             DROP + " A row whose row id or project id holds anything other than letters, digits, <code>_</code> and <code>-</code>.",
             "A crown whose photos sit on two different rows gets no row id and no project id.",
             "The photo day is read from the photo file name in the photo list (<code>DJI_</code> followed by year, month, day), not from the export. A crown with photos from two days gets no photo day.",
             "The mission name of a photo is not used for the day. For 1,975 of the 10,429 photos in the export it gives another day than the file name, up to 236 days apart, because one mission can hold photos of several flights.",
             "The label days are read from the exports of all projects, taken on 16 Dec 2026. A photo is found in another project by its file name, which a copy keeps after a prefix.",
             "All 5,418 close-up crowns get a link, a photo day and label days. No other source is linked.")
     + "<h4>How the link was checked</h4>"
     + _list("The photo list comes from the file of the plot-mosaic segmentation, <code>BCI_wpt_segmentations_joined_20260224_220319_final.gpkg</code>. It names one close-up photo for each of the 5,418 crowns, by <code>canopyrs_object_id</code>.",
             "The build before this one had a shorter list, with a photo for 3,103 crowns. It linked 2,293 more by where the photo was taken: a photo inside the outline of the crown, in a file of 10,376 photo positions.",
             "The two ways agree. For all 2,293 crowns the list names the photo that the position gave, and for the 3,103 the link and the photo day are unchanged.",
             "22 crowns had several photos inside their outline and no link. They now have the one photo the list names.",
             "No Labelbox link comes from a position. A separate file, <code>waypoint_obs.csv</code>, places 531 close-up photos in an island outline by where they were taken, on 526 trees, with photo days from 11 Sep 2024 to 4 Apr 2026. They show in a tree's history as names from photos. They are never counted as a label and never set the name on the map.")),
    ("predictions", 1, 9, 1, "Model prediction files", "5 runs · 623,588 predictions", False,
     "The species each model run predicted for each outline.",
     (("File", "3 files on island outlines, 2 on plot outlines"), ("Species a run can name", "77 for the two single June runs, 65 for Release 2 and v1.0-kd"),
      ("Version", "Run dates from the build file: <code>whole_preds.parquet</code>, <code>whole_ft_preds.parquet</code> and <code>whole_ft5T_preds.parquet</code> 24 Nov 2026, <code>r2/island_preds.gpkg</code> 27 Nov 2026, <code>v1/island_preds.gpkg</code> 1 Dec 2026"),
      ("Key column", "canopyrs_object_id"), ("Rows", "623,588"), ("Imagery", "Same as the outlines they name")),
     "<p>A run can only name the species in its own list. A tree of a species outside that list cannot be predicted right by that run. The two single June runs name 77 species. The five runs combined are built on the same base model, and their run notes do not state a count. Release 2 and v1.0-kd name 65.</p><p>In the build of 22 Dec 2026, 116 of the 210 species on the map table have at least 10 test crowns, the labelled crowns that no run trained on, and 209 have at least one, so a score of their own. Taking species from the largest island canopy share down, 80 species add up to 90% of the canopy. Of those 80, 53 are among the 65 species that Release 2 and v1.0-kd name, and none reaches 90% on the F1 on labelled crowns that the map table shows. The best of the 80 is 85%.</p>"),
    ("name-lists", 1, 10, 1, "Name lists", "species codes, synonyms, families", False,
     "The lists that turn a written name into a species code.",
     (("File", "<code>bci_species.csv</code>, <code>bci_names.csv</code>, <code>tax_all.csv</code>"), ("Version", "Three files, " + UNKNOWN), ("Key column", "name, six-letter code")), "<p>No map view: these lists hold names, not trees.</p>"),

    ("island-outlines", 2, 1, 1, "Island outlines", "the one dated layer", False,
     "The island segmentation as a layer of outlines. It is the one layer with a single known date.", (("Rows", "220,744"),), ""),
    ("plot-outlines", 2, 2, 1, "Plot outlines", "second model segmentation", False,
     "The plot-mosaic segmentation as a second layer of model outlines.", (("Rows", "73,876"),), ""),
    ("crown-table", 2, 3, 5, "Crown table", "27,858 labelled-source crowns\nOne row per crown, with source, tag, species, date, mosaic, photo link\nFirst join: crowns of different sources into one tree", True,
     "All crowns that come from people. The four labelled sources are put in one table, one row per crown. This is where the first joins and the first drops happen. No source holds exactly 7,000 labels, a figure used in meetings. The nearest count is the 6,830 named trail crowns: 4,434 in the 2025 layer and 2,396 in the 2026 layer.",
     (("Rows", "27,858"), ("Columns", "source, tag, species, date, mosaic, photo link")),
     _table(("Source", "Species taken from", "What is dropped or changed"),
            [(name, *ENTRY[key]) for name, key in (("Plot census", "plot-census"), ("Trail, 2025 layer", "trail-2025"), ("Trail, 2026 layer", "trail-2026"), ("Close-up", "closeup"), ("Labelbox", "labelbox"))])
     + "<h4>First join, inside the crown table</h4>"
     + _list(JOIN + " A trail crown joins the plot crown with the same tag number when they are within 30 m.",
             JOIN + " Crowns from different sources join when they overlap by half or more. Overlap is measured against the smaller crown, or against the combined area when one of them is a close-up.",
             REFUSE + " A join that would put a plot tag and a different trail tag in one tree. 32 pairs were refused.",
             REFUSE + " A join that would put two crowns of the same source in one tree, unless they share a plot tag.")),
    ("names", 2, 9, 2, "Names per outline", "641,070 observations: prediction (model), label (person) or name from a photo placed by position. No-name rows dropped.", False,
     "Every name given to an outline, one row per name: a prediction from a model or a label from a person.",
     (("Rows", "641,070"),),
     _list("Every name is turned into a six-letter code: plot census names first, then the species list, then synonyms. A synonym with an unknown code stops the build.",
           DROP + " \"Unknown\" and \"Sin_Identificar\" count as no name, and rows with no name are left out.")
     + _table(("Name source", "Kind", "Attached to", "Rows"), (
         ("Plot census", "label", "crown table", "5,265"), ("Close-up photo", "label", "crown table", "4,856"), ("Close-up photo placed by position", "name from a photo", "island outlines", "531"),
         ("Trail census 2025", "label", "crown table", "4,434"), ("Trail census 2026", "label", "crown table", "2,396"),
         ("June model, from drone photos (24 Nov)", "prediction", "island outlines", "34,348"),
         ("June model, retrained on the island mosaic (24 Nov)", "prediction", "island outlines", "220,744"),
         ("June model, five retrained runs combined (24 Nov)", "prediction", "island outlines", "220,744"),
         ("Release 2 (27 Nov)", "prediction", "plot outlines", "73,876"), ("v1.0-kd (1 Dec)", "prediction", "plot outlines", "73,876")))),

    ("link", 3, 1, 4, "Link outlines into trees", "1. Same tree in crown table\n2. Same tag, within 30 m\n3. Overlap of half or more between different layers\nRefused when it would put a plot tag and a different trail tag, or two crowns of one label source, in a tree\n2,623 cases listed for review", False,
     "Three layers go in: island outlines, plot outlines and the crown table. A tree is a group of outlines that the rules say are the same crown.", (),
     _list(JOIN + " Outlines already in one tree in the crown table stay together.",
           JOIN + " Outlines with the same tag join, whatever the overlap, if within 30 m of the most central one.",
           JOIN + " Outlines from different layers join at an overlap (intersection over union) of 0.5 or more, best match first. The order of the layers does not matter.",
           REFUSE + " Same refusals as in the crown table, plus: a close-up crown only joins a labelled crown at 0.5 or more.",
           "Tree ids are kept from the previous build where a crown still matches, so a link to a tree stays valid. Crowns that drift over 30 m are split. Two trees were merged into another by hand (<code>merges.csv</code>), so the map draws 2 trees fewer than the database holds.",
           "Status is alive for 265,564 trees and \"possibly dead\" for 500 (a later layer covers the spot and does not show the tree). Death is never inferred.",
           "2,623 cases are listed for a person to review. They all stay on the map.",
           "The tree count is a count of outline groups, not of distinct trees. The overlap rule compares the overlap with the combined area of both outlines, so a small outline inside a large one stays below half and becomes its own tree. About 22,000 plot outlines sit on canopy that an island outline already covers. Whether such a pair is one tree or several is not known: 10,448 of them share their island outline with another plot outline.")
     + _table(("Tree is made of", "Trees", "What it means"), (
         ("Island outline only", "177,178", "Model crown, no label"),
         ("Plot outline only", "37,473", "Second model crown that found no island partner. 19,548 lie at least half inside one island outline, 2,580 are at least half covered by several, 10,893 overlap island outlines by less than half and 4,452 touch none."),
         ("Island + plot outline", "25,633", "Both segmentations agree"), ("Island + labelled crown", "9,171", ""),
         ("Island + plot + labelled crown", "8,760", ""), ("Labelled crown only", "5,840", "Label that found no model crown at half overlap. 2,084 lie at least half inside one island outline and 711 touch none."),
         ("Plot + labelled crown", "2,011", ""), ("<strong>All trees</strong>", "<strong>266,066</strong>", "220,742 of them have an island outline")))),
    ("pick", 3, 5, 2, "One name per tree", "Label beats prediction. Latest dated label wins. Close-up labels count as undated. Lianas kept apart.", False,
     "Of all the names on a tree's outlines, one is shown on the map.", (),
     _list("Label on a tree: the latest dated label that is not a liana. There is no ranking between plot census and trail. A close-up label is not dated for this pick (its Labelbox days are listed, not used), so it only names a tree that has no dated label.",
           "Prediction on a tree: from the newest run that has one.",
           "Name on the map: the label if there is one, otherwise the prediction.",
           "Lianas are not dropped. A liana name is kept on the tree in its own field and does not compete with the tree's species.")),

    ("tree-db", 4, 1, 4, "Tree database", "266,066 trees, 322,478 outlines, each with full history", False,
     "Trees, outlines, observations and a history of id changes, as parquet files.", (("Rows", "266,066 trees, 322,478 outlines"),), ""),
    ("map-files", 4, 5, 2, "Map files", "266,064 trees drawn: tiles, search index, history per tree, counts", False,
     "What the map reads: vector tiles of 266,064 trees, a search index by tag and tree id, one history file per group of trees, species list and counts.",
     (("Rows", "266,064 trees drawn"),), '<p>The dashboard shows the tree map to signed-in members.</p>'
     "<p>The count at the bottom left of the map is the trees with a dated outline in the months chosen on the date slider. With all months chosen it is 222,797: the 220,742 trees with an island outline, plus 2,055 trees that have a dated plot or trail label and no island crown. That is why it is above the 220,744 island outlines. The 43,267 trees with no date are drawn but not in that count.</p>"
     "<p>Signed-in members can export the trees in view as CSV or GeoPackage, under \"Export the trees in view\". The data has no licence for reuse yet. Ask the team before reusing it.</p>"
     "<p>A training set can also be exported from the tree database: one file per split, one row per crown. The export carries no version id of the database it came from.</p>"),

    ("disagree", 3, 7, 1, "Label sources disagree", "288 trees", False,
     "288 trees carry two or more labels that give different names, mostly from two sources. The map draws these trees with a dashed outline. 26 more trees have one label that gives only the genus of the other. The map shows those in a view of their own and does not count them as disagreement.", (("Trees", "288"), ("Genus beside species", "26")), ""),
    ("held", 3, 9, 2, "Held out of the 16 June 2025 view", "351 trees", False,
     "The 16 June 2025 view leaves out 351 trees, a list fixed on 15 Dec 2026: 281 trees whose labels then disagreed and 70 close-up labels that then named only a genus or family. Of the 288 trees whose labels disagree now, 200 are on that list and 88 are not. Of the 26 where one label gives only the genus, 24 are on it. They stay on the map in every other view.", (("Trees", "351"),),
     "<p>On 15 Dec the 281 split by crown overlap and tag number, not by eye: 235 are two different names on one crown, 33 are a genus on one side and a species of that genus on the other, and 13 look like two trees joined by mistake. The 33 are not real disagreements. Since the build of 22 Dec the map counts such trees apart: 26 now.</p>"),
)

# Box key -> (page of the map in that view, name of the view on the map, note beside the link). The map opens in the view named by the hash.
VIEWS = {
    "map-files": ("tree-map.html#view=all", "Every known tree", "266,064 trees. A tree is a group of outlines that the build joined, so canopy that two segmentations outline differently is counted twice. The numbers are under <a href=\"#link\">Link outlines into trees</a>."),
    "island-seg": ("tree-map.html#view=one-date", "Island segmentation of 16 June 2025", "220,420 trees. The 220,744 outlines make 220,742 trees, because two trees hold two island outlines each. 322 of these trees are held out. The 2,639 trees that a person named and that have no island outline are not in this view."),
    "crown-table": ("tree-map.html#view=labelled", "Trees a person named", "15,190 trees. Of the 27,858 crowns in this table, 16,951 carry a species, and they sit on 15,190 trees."),
    "disagree": ("tree-map.html#view=disagree", "Trees that label sources name differently", "288 trees."),
    "held": ("tree-map.html#view=held", "Held out of the 16 June 2025 view", "351 trees. 322 of them have an island outline."),
}

# (from, to, note). An edge with a note adds information to a crown but never creates or moves one, and is drawn dashed.
# Input box, or a view that starts at one (see STEPS) -> (tile field the map filters on, ids in that field, trees in the view, what the view holds). The view takes the id and the title of its box.
INPUT_VIEWS = {
    "plot-seg": ("layers", ["plots"], "73,876", "Only trees with an outline from the plot-mosaic segmentation. Each of its outlines is one tree."),
    "plot-census": ("sources", ["labels/avuelo"], "5,264", "Only trees with a crown from the plot census crown maps."),
    "trail-2025": ("sources", ["labels/trail_rtk_2025"], "10,984", "Only trees with a crown from the 2025 trail layer, named or not."),
    "trail-2026": ("sources", ["labels/trail_no_rtk_2026"], "6,170", "Only trees with a crown from the 2026 trail layer, named or not."),
    "closeup": ("sources", ["labels/closeup", "labels/closeup_benchmark"], "5,418", "Only trees with a close-up crown."),
    "predictions": ("layers", ["island-20250616", "plots"], "260,225", "Only trees with a prediction, which is every tree with an island or a plot outline. On the map, \"Show the predictions of\" narrows this to one run."),
}

# A view with no box of its own: the box it starts at, where the map links to the page.
STEPS: dict[str, str] = {}
# A view is named after its box, except where the box names a file and not the trees the map then shows.
VIEW_NAMES = {"plot-census": "Plot census crown maps, drawn on the 16 July 2024 mosaic", "closeup": "Close-up crowns", "predictions": "Trees with a model prediction"}
# Map view -> the boxes it passes through, in order, each with its count there. The map shows this under the view and adds the view itself as the last line.
PATHS = {
    "": (("island-outlines", "220,744 outlines"), ("plot-outlines", "73,876 outlines"), ("crown-table", "27,858 crowns"), ("link", "266,066 trees"), ("map-files", "266,064 trees drawn")),
    "one-date": (("island-seg", "220,744 outlines"), ("island-outlines", ""), ("link", "220,742 trees with an island outline"), ("held", "322 of them held out")),
    "labelled": (("crown-table", "27,858 crowns, 16,951 with a species"), ("link", "")),
    "disagree": (("crown-table", "27,858 crowns"), ("names", ""), ("pick", ""), ("disagree", "")),
    "held": (("disagree", "288 trees"), ("held", "")),
    "plot-seg": (("plot-seg", "73,876 outlines"), ("plot-outlines", ""), ("link", "")),
    "plot-census": (("plot-census", "5,266 crowns"), ("crown-table", ""), ("link", "")),
    "trail-2025": (("trail-2025", "10,985 crowns"), ("crown-table", ""), ("link", "")),
    "trail-2026": (("trail-2026", "6,189 crowns"), ("crown-table", ""), ("link", "")),
    "closeup": (("closeup", "5,418 crowns"), ("crown-table", ""), ("link", "")),
    "predictions": (("predictions", "623,588 predictions"), ("names", ""), ("pick", "")),
}

EDGES = (
    ("island-seg", "island-outlines", ""), ("plot-seg", "plot-outlines", ""),
    ("plot-census", "crown-table", ""), ("trail-2025", "crown-table", ""), ("trail-2026", "crown-table", ""), ("closeup", "crown-table", ""),
    ("labelbox", "crown-table", "photo link only"), ("predictions", "names", ""), ("name-lists", "names", ""),
    ("island-outlines", "link", ""), ("plot-outlines", "link", ""), ("crown-table", "link", ""), ("crown-table", "names", "species per crown"),
    ("names", "pick", ""), ("pick", "disagree", ""), ("disagree", "held", ""), ("link", "tree-db", ""), ("pick", "tree-db", ""), ("tree-db", "map-files", ""),
)

# Which column joins which file: (box A, column, box B, column, box where they meet, rule). The boxes are those of NODES, and both must flow into the meeting box in EDGES.
JOINS = (
    ("closeup", "canopyrs_object_id, polygons", "closeup", "canopyrs_object_id, species table", "crown-table", "Same id. A polygon without a species stays as an outline."),
    ("closeup", "canopyrs_object_id, polygons", "closeup", "canopyrs_object_id, benchmark split table", "crown-table", "Same id. The 2,945 crowns with a train, valid or test split are marked as benchmark crowns."),
    ("labelbox", "file name at the end of data_row.row_data", "closeup", "file name at the end of zoom_url, photo list", "crown-table", "Same file name, one Labelbox row per photo. All 5,418 crowns get a link."),
    ("trail-2025", "tag", "plot-census", "Plot_tag", "crown-table", "Same tag number, within 30 m."),
    ("trail-2026", "tag", "plot-census", "Plot_tag", "crown-table", "Same tag number, within 30 m."),
    ("predictions", "canopyrs_object_id, 3 files", "island-seg", "canopyrs_object_id", "tree-db", "Same id. Each prediction stays on the outline it was made for."),
    ("predictions", "canopyrs_object_id, 2 files", "plot-seg", "canopyrs_object_id", "tree-db", "Same id. Each prediction stays on the outline it was made for."),
    ("predictions", "top1_name", "name-lists", "name", "names", "Same written name, after synonyms, gives the six-letter code and the family."),
    ("crown-table", "species_raw, sp6", "name-lists", "name, six-letter code", "names", "Plot census names first, then the species list, then synonyms."),
    ("island-outlines", "no column: the outline itself", "plot-outlines", "no column: the outline itself", "link", "Overlap of half or more, best match first."),
    ("crown-table", "no column: the outline itself", "island-outlines", "no column: the outline itself", "link", "Overlap of half or more, best match first."),
    ("crown-table", "no column: the outline itself", "plot-outlines", "no column: the outline itself", "link", "Overlap of half or more, best match first."),
)

NOT_RECORDED = (
    "The date of the plot mosaics behind the plot-mosaic segmentation.",
    "Which mosaic each close-up crown polygon was drawn on.",
    "Where the benchmark split table comes from. The benchmark labels and polygons are published as a Hugging Face dataset. The build does not read that dataset. It reads a table of object id and split, so the link between the two is not verified.",
    "Which export of the trail layers, the close-up files and the Labelbox project went into the crown table. The build file names the finished crown table only.",
    "Which photo wins when a close-up crown has several. The species were re-read from the Labelbox labels on 22 Dec, in a step outside the build that the build does not record.",
    "Which Labelbox export date the 27 Nov model trained on, and the code version of both December runs.",
    "What wrote the list of 32 refused tag joins.",
)

HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Every file that goes into the tree map of Barro Colorado Island, every rule that drops or joins something, and what comes out.">
<title>How the full map is built</title>__FAVICON__
<style>__SITE_CSS__
:root{--label:#7a4a12;--label-soft:#f6ecdc;--label-line:#9a6c2f;--drop:#96301f;--drop-soft:#f8e6e1;--edge:#6d7d73}
::selection{background:#cfe3d6}
.site-nav a{box-sizing:border-box}
#main-content{padding:28px max(24px,calc((100% - 1552px)/2)) 64px}#main-content:focus{outline:0}
h1{margin:0;text-wrap:balance}h2{font-size:22px;line-height:1.3;font-weight:650;letter-spacing:-.3px;margin:56px 0 6px;text-wrap:balance}h3{font-size:18px;line-height:1.3;font-weight:650;margin:0}h4{font-size:14px;margin:16px 0 6px}
p{margin:0 0 10px;max-width:70ch;text-wrap:pretty}.lede{color:var(--slate);margin:6px 0 0}.build{display:inline-block;max-width:none;color:var(--ink);font-size:14px;margin:8px 0 14px;padding:3px 10px;background:var(--label-soft);border:1px solid var(--label-line);border-radius:var(--radius)}
code{font:13px ui-monospace,Menlo,monospace;background:var(--pale);padding:1px 5px;border-radius:3px;overflow-wrap:anywhere}
ul,ol{margin:0 0 10px;padding-left:20px;max-width:74ch}li{margin-bottom:5px}
.tag{display:inline-block;font-size:12px;font-weight:650;line-height:1.5;padding:0 7px;border-radius:10px;white-space:nowrap}.join{background:var(--pale);color:var(--green)}.drop{background:var(--drop-soft);color:var(--drop)}.unknown{background:var(--label-soft);color:var(--label)}
.tbl{overflow-x:auto;margin:8px 0 12px}
table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}th{font-size:13px;font-weight:650;color:var(--slate)}
td:last-child:not(:first-child),th:last-child{min-width:9ch}

.work{display:grid;gap:24px;margin-top:28px}
#diagram{position:relative;display:grid;gap:6px}
#diagram h2{font-size:13px;font-weight:650;color:var(--slate);margin:14px 0 0}#diagram h2:first-child{margin-top:0}
.node{display:block;padding:5px 12px;min-height:44px;box-sizing:border-box;background:var(--paper);border:1px solid #7a8d82;border-radius:var(--radius);color:var(--ink);text-decoration:none;line-height:1.35;transition:opacity .2s,border-color .2s,background-color .2s}
.node b{display:block;font-weight:650}.node span{display:block;font-size:13px;color:var(--slate);margin-top:2px}.node span+span{margin-top:6px}.node .to,.node .to+.to{margin-top:2px}.node .to{color:var(--green)}.node i{font-style:normal}
.node.people{background:var(--label-soft);border-color:var(--label-line)}.node.people span{color:#5f4a2c}.node.people .to{color:#3d5a2a}
.node:hover{border-color:var(--green);background:var(--pale)}.node.people:hover{background:#f1e2c8}
.node[aria-current]{border-color:var(--green);box-shadow:0 0 0 2px var(--green)}
#diagram svg{display:none;position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}
#diagram svg>path{fill:none;stroke:var(--edge);stroke-width:1.3;marker-end:url(#tip);transition:opacity .2s}#diagram svg>path.note{stroke-dasharray:5 4}
#diagram svg>path.on{stroke:var(--green);stroke-width:2.2;marker-end:url(#tip-on)}
.key{color:var(--slate);font-size:13px;margin:12px 0 0;max-width:86ch}.key i{display:inline-block;width:12px;height:12px;border-radius:3px;background:var(--label-soft);border:1px solid var(--label-line);vertical-align:-1px}.key .wide{display:none}
#inspector{display:none}
@media(min-width:760px){
 #diagram{grid-template-columns:1.2fr 1fr 1fr .9fr;gap:12px 46px;grid-template-rows:auto repeat(7,auto) 14px auto auto auto auto}
 #diagram h2{grid-row:1;grid-column:var(--c);margin:0}.node{grid-column:var(--c);grid-row:calc(var(--r) + 1)/span var(--s)}.node .to{display:none}
 #diagram svg{display:block}.key .wide{display:inline}}
@media(min-width:1200px){
 #diagram.tracing .node:not(.on){opacity:.8}#diagram.tracing .node:not(.on):hover,#diagram.tracing .node:not(.on):focus-visible{opacity:1}#diagram.tracing svg>path:not(.on){opacity:.16}
 .work{grid-template-columns:minmax(0,1fr) 360px;align-items:start}
 #inspector{display:block;position:sticky;top:16px;max-height:calc(100vh - 32px);overflow:auto;box-sizing:border-box;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px;scrollbar-width:thin;scrollbar-color:#a8bdb0 transparent}
 #inspector:focus-visible{outline-offset:-3px}#inspector .facts{grid-template-columns:minmax(0,1fr);row-gap:2px}#inspector .facts dt{padding-top:10px}#inspector h3{font-size:16px}#inspector .ref{display:block;border:0;padding:0;margin:0}#inspector .back{display:none}#inspector .flow{padding-left:0}#inspector .flow>span:first-child{flex-basis:100%;margin-left:0;padding-top:6px}#inspector .flow a{padding:3px 0}#inspector header{margin-bottom:10px}#inspector table{font-size:13px;table-layout:fixed}#inspector td,#inspector th{padding:6px 8px 6px 0;overflow-wrap:anywhere}
 #inspector th{display:none}#inspector tr{display:block;padding:6px 0;border-bottom:1px solid var(--line)}#inspector td{display:block;padding:0;border:0}#inspector td:first-child{font-weight:650}#inspector td:not(:first-child):not(:empty)::before{content:attr(data-h);display:block;margin-top:6px;color:var(--slate);font-size:12px}
 #inspector button{min-height:36px;margin-bottom:12px;padding:4px 12px;border:1px solid var(--green);background:var(--paper);color:var(--green);font-size:14px;cursor:pointer}}
@media(pointer:coarse){#inspector button{min-height:44px}}

.stage{max-width:1080px}.stage>p{color:var(--slate)}
.ref{border-top:1px solid var(--line);padding:24px 0 14px;scroll-margin-top:12px}.stage,.gaps{scroll-margin-top:12px}.ref:target h3{color:var(--green)}
.ref header p{color:var(--slate);font-size:13px;margin:2px 0 10px}.ref.people header p{color:var(--label)}
.facts{display:grid;grid-template-columns:150px minmax(0,68ch);gap:10px 16px;margin:14px 0 16px;font-variant-numeric:tabular-nums}.facts dt{color:var(--slate);font-size:13px;padding-top:2px}.facts dd{margin:0}
.flow{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 14px;margin:0}.flow{padding-left:166px}.flow>span:first-child{color:var(--slate);font-size:13px;width:152px;margin-left:-166px}.flow a,.back{display:inline-block;padding:6px 0}.flow small{color:var(--slate);font-size:13px}
.back{font-size:13px}
.view{margin:0 0 6px;color:var(--slate);font-size:14px}.view a{display:block;padding:6px 0 2px;font-size:16px;font-weight:650}
.more{margin:8px 0 4px}.more summary{padding:6px 0;cursor:pointer;font-weight:650;font-size:14px}.more>p:first-of-type,.more>h4:first-of-type{margin-top:6px}
#read h2{font-size:18px;letter-spacing:0;margin-top:28px}
.rail{margin-top:36px;font-size:14px}.rail ul{list-style:none;margin:0;padding:0;max-width:none}.rail li{margin:0}
.rail a{display:block;padding:8px 12px;border-radius:var(--radius);text-decoration:none}
@media(max-width:1199px){.rail>ul{display:flex;flex-wrap:wrap;gap:8px}.rail ul ul{display:none}.rail a{border:1px solid var(--line);background:var(--paper);color:var(--ink);font-weight:650}}
@media(min-width:1200px){
 #read h2{margin-top:4px}.top{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 56px;align-items:start}
 .doc{display:grid;grid-template-columns:208px minmax(0,1fr);gap:0 48px;align-items:start}
 .rail{position:sticky;top:16px;max-height:calc(100vh - 32px);overflow:auto;margin-top:56px;font-size:13px;scrollbar-width:thin;scrollbar-color:#a8bdb0 transparent}
 .rail>ul>li{margin-bottom:10px}
 .rail a{padding:4px 10px;color:var(--slate);line-height:1.35}.rail>ul>li>a{color:var(--ink);font-weight:650}
 .rail a:hover,.rail a[aria-current]{background:var(--pale);color:var(--green)}.rail a:focus-visible{outline-offset:-3px}}
@media(pointer:coarse){.rail a{padding:12px 10px}.flow a{padding:11px 0}.back,.view a,.more summary{padding:12px 0}}
.gaps{max-width:1080px;box-sizing:border-box;margin-top:44px;padding:16px 20px 8px;background:var(--label-soft);border:1px solid var(--label-line);border-radius:var(--radius)}.gaps h2{margin-top:0}
.banner{margin:14px 0 0;padding:10px 14px;background:var(--pale);border:1px solid var(--line);border-radius:var(--radius);font-size:14px;color:var(--ink)}
@media(max-width:640px){#main-content{padding:22px 14px 40px}.facts{grid-template-columns:minmax(0,1fr);row-gap:2px}.facts dt{padding-top:10px}.flow{padding-left:0}.flow>span:first-child{margin-left:0;flex-basis:100%}.tbl th{display:none}.tbl tr{display:block;padding:8px 0;border-bottom:1px solid var(--line)}.tbl td{display:block;padding:0;border:0}.tbl td:first-child{font-weight:650}.tbl td:not(:first-child):not(:empty)::before{content:attr(data-h);display:block;margin-top:6px;color:var(--slate);font-size:12px}}
@media(prefers-reduced-motion:reduce){.node,#diagram svg>path{transition:none}}
@media print{#inspector,.back,.rail,.site-nav,.site-skip{display:none}.work{display:block}.ref,.node,tr{break-inside:avoid}}
</style></head>
<body>__SITE_NAV__
<main id="main-content" tabindex="-1">
<div class="top"><div><h1>How the full map is built</h1>
<p class="lede">Every file that goes in, every rule that drops or joins something, and what comes out. Counts are from one build, named below. A later build can differ.</p>
<p class="build">__BUILD__</p>
<p class="banner">Part of <a href="input-data.html">How the map is built</a>. The default <a href="tree-map.html">Tree map</a> shows verified inputs only; this diagram documents the <a href="tree-map.html#view=all">full map with crown-classifier predictions</a>.</p></div>
<section class="stage" id="read"><h2>How to read the map</h2>
<p>The map has many controls. Go through them in this order.</p>
<ol>
<li>Pick a view in <b>View</b>. It sets which trees are on the map.</li>
<li>Under <b>More filters</b>, choose whose predictions to show in <b>Show the predictions of</b>. The default is the latest prediction on each tree.</li>
<li>Choose a colour in <b>Colour and filter by</b> (<b>Family</b> or <b>Label vs prediction</b>), or in <b>More ways to colour</b> (<b>Score</b>, <b>Agreement</b>).</li>
<li>Narrow the months in <b>Filter by image or label date</b>. The date is the day of the image or of the field record, not of a prediction.</li>
<li>Click a crown. The <b>Tree</b> tab lists everything said about it, newest first.</li>
</ol></section></div>
<div class="work">
<section aria-label="Diagram, from input files to the map">
<div id="diagram">__DIAGRAM__
<svg aria-hidden="true"><defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--edge)"/></marker><marker id="tip-on" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="10" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--green)"/></marker></defs></svg></div>
<p class="key"><i></i> Brown boxes are crowns that carry a label from a person. Everything else is drawn or named by a model.<span class="wide"> Dashed arrows add information to a crown but never create or move one.</span> Choose a box to trace what feeds it and where it goes.</p>
</section>
<aside id="inspector" tabindex="-1" aria-label="The chosen box"></aside>
</div>
<div class="doc">__RAIL__<div>__REFERENCE__
<section class="stage" id="joins"><h2>Which column joins which file</h2>
<p>Every place where rows of two files or layers are matched. Where no column is named, the match is on the shape of the outline.</p>__JOINS__</section>
<section class="gaps" id="gaps"><h2>Not recorded, or not in the code</h2>__NOT_RECORDED__</section></div></div>
</main>
<script>
'use strict';
const D=document.getElementById('diagram'),S=D.querySelector('svg'),I=document.getElementById('inspector'),E=__EDGES__;
const node=id=>document.getElementById('n-'+id),beside=matchMedia('(min-width:1200px)'),NS='http://www.w3.org/2000/svg';
const REST='<h3>Nothing chosen</h3><p>Choose a box in the diagram to see its file, key column, row count, what is dropped or joined there, and where it flows next. Everything is also written out below the diagram.</p>';
const paths=E.map(([a,b,note])=>{const p=S.appendChild(document.createElementNS(NS,'path'));if(note)p.classList.add('note');return p;});
// arrows are measured off the boxes, so they follow any wrap of the text; several arrows into one box land spread along its side
function draw(){if(!S.clientWidth)return;const o=D.getBoundingClientRect(),box=id=>{const r=node(id).getBoundingClientRect();return{l:r.left-o.left,r:r.right-o.left,t:r.top-o.top,b:r.bottom-o.top,m:(r.left+r.right)/2-o.left};};
 E.forEach(([a,b],i)=>{const f=box(a),t=box(b);
  if(Math.abs(f.l-t.l)<2)return paths[i].setAttribute('d',`M${f.m} ${f.b}V${t.t-1}`);
  const into=E.filter(e=>e[1]===b&&Math.abs(box(e[0]).l-t.l)>=2),k=into.findIndex(e=>e[0]===a),y1=(f.t+f.b)/2,y2=t.t+(t.b-t.t)*(k+1)/(into.length+1),x=(f.r+t.l)/2;
  paths[i].setAttribute('d',`M${f.r} ${y1}C${x} ${y1} ${x} ${y2} ${t.l-1} ${y2}`);});}
// everything upstream and downstream of a box
function lineage(id){const s=new Set([id]);for(const d of[0,1]){const q=[id];while(q.length){const n=q.pop();for(const e of E)if(e[d]===n&&!s.has(e[1-d])){s.add(e[1-d]);q.push(e[1-d]);}}}return s;}
let chosen='';
function choose(id){if(!node(id))id='';chosen=id;const s=id?lineage(id):new Set();D.classList.toggle('tracing',!!id);
 for(const n of D.querySelectorAll('.node')){const k=n.id.slice(2);n.classList.toggle('on',s.has(k));k===id?n.setAttribute('aria-current','true'):n.removeAttribute('aria-current');}
 E.forEach(([a,b],i)=>paths[i].classList.toggle('on',s.has(a)&&s.has(b)));
 I.innerHTML=id?'<button type="button">Show all boxes</button>'+document.getElementById(id).outerHTML.replace(/ id="[^"]*"/,'').replace(/(<details class="more") open(="")?/,'$1'):REST;}
const go=(id,focus)=>{history.replaceState(null,'',id?'#'+id:location.pathname);choose(id);if(focus)I.focus();};
// with the inspector beside the diagram a box opens there; without it the link jumps to the same text further down
D.addEventListener('click',e=>{const n=e.target.closest('.node');if(n&&beside.matches){e.preventDefault();go(n.id.slice(2),e.detail===0);}});
I.addEventListener('click',e=>{const a=e.target.closest('.flow a');if(a){e.preventDefault();go(a.hash.slice(1),true);}else if(e.target.closest('button'))leave();});
// a reader further down the page keeps their place: focus goes back to the box only when it was in the diagram or the panel
function leave(){const was=node(chosen),near=D.contains(document.activeElement)||I.contains(document.activeElement);go('');if(was&&near)was.focus();}
addEventListener('keydown',e=>{if(e.key==='Escape'&&chosen)leave();});
const fromHash=()=>choose(location.hash.slice(1).replace(/^n-/,''));addEventListener('hashchange',fromHash);fromHash();
new ResizeObserver(draw).observe(D);draw();
// the list beside the text marks the last heading that has passed the top of the window
const marks=[...document.querySelectorAll('.rail a')].map(a=>[a,document.getElementById(a.hash.slice(1))]);
function spy(){let on;for(const[a,t]of marks)if(t.getBoundingClientRect().top<140)on=a;if(innerHeight+scrollY>=document.documentElement.scrollHeight-2)on=marks[marks.length-1][0];for(const[a]of marks)a===on?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current');}
addEventListener('scroll',spy,{passive:true});spy();
</script></body></html>
'''
