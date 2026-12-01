# Crown map

`docs/crown-map.html` is a map of Barro Colorado Island (BCI), Panama. It shows every tree crown that a detection model found on one drone mosaic of the island. Each crown has a species guess from a classifier. The map lets you see where the classifier puts each species and how sure it is.

A guess is not a label. No botanist checked these crowns. Use a guess as a reason to go and look.

## What you need

- A browser.
- A team account: GitHub, Google, or a university or institute email that the team has added. The public site at `traitlab.github.io` holds no crowns and does not show the Crown map link.

## Open the map

1. Open <https://bci-dashboard.pages.dev/crown-map.html> and sign in. The map shows the whole island. If the sign-in page says you have no access, ask the team to add you.

Without an account, a data link from the team still works:

1. Open the crown map on the site, or run `python3 -m http.server 8000 -d docs` and open `http://localhost:8000/crown-map.html`.
2. Add `#data=` and the data link to the end of the address.
3. Press Enter. The map shows the whole island.

If the map says that the data link did not open, the link is out of date. Ask the team for a new link.

### Optional: the drone mosaic

The usual background is a satellite image. It is not sharp when you zoom in. The team also has a link to the drone mosaic of 16 June 2025, which is the image that the outlines come from.

1. Add `&img=` and the mosaic link to the end of the address.
2. Press Enter. From zoom 15, the map shows the drone mosaic below the crowns.

The mosaic link is private, as the data link is.

## Read the map

- **One shape is one crown.** A detection model drew the outline. A botanist did not.
- **The colour is the family** of the first guess. Families in the same order or clade have similar colours.
- **A fainter crown is a less sure guess.** Confidence is the score that the classifier gives to its first guess. It is not a measured accuracy.
- **Far out, crowns are filled. Close in, crowns are outlines**, so that you can see the canopy below them. Closer still, each crown shows the name of its first guess.

## Do a task

| You want to | Do this |
|---|---|
| See the first guess for a crown | Point at the crown. |
| See the five guesses for a crown | Click the crown. |
| Close the five guesses | Press Escape. |
| Read a crown without a mouse | Press Tab until the map has the focus. A white cross shows at the centre. Move the map with the arrow keys. Press Enter to read the crown under the cross. |
| Find more candidates for one species | Show only that species. Then select "Also where it is a lower guess". The map adds the crowns that have the species as guess two to five. |
| See where one species is | Type its name in **Show only one species**, or open its family in **Crowns in view** and click its name, or click a crown and then **Show only this species**. |
| See all species again | Click **Show all** next to the species box. |
| Hide the unsure guesses | Move the slider below the chart. The grey bars are the crowns that you hide. |
| Hide or show a family, order or clade | Click its name in **Crowns in view**. |
| See where the names are reliable | Under **Colour the crowns by**, choose **Status**. Each crown gets the colour of the status of its name on the test crowns: Usually right, Mixed, Right name in the list, not first, or Often wrong on labelled frames. Faint grey crowns have too few test crowns or no score. |
| Make the side panel wider | Drag its left edge, or select the edge with Tab and press the left arrow key. The page remembers the width in your browser. |
| Send someone the same map | Copy the address. It keeps the view, the confidence level, the species and the colour choice. It also holds the data link, so send it only to the team. |

## Read the numbers

- The numbers in **The whole map in numbers**, under **About this map**, count **every crown in the file**.
- **Crowns in view** has two columns. The first, **Status**, is the status of the name on the test crowns, with the same names and the same rule as the Model health page, counting test crowns where that page counts labelled frames. **Usually right**: 10 or more test crowns and top-1 accuracy of 90% or more. **Right name in the list, not first**: top-5 accuracy of 60% or more, and 20 points or more above top-1. **Too few labels to judge**: under 10 test crowns. **Often wrong on labelled frames**: top-1 accuracy under 70%. **Mixed**: the rest. Point at the status for the counts, the ranges and the F1. Click the status of a species to open its row in the score table under **About this map**. That table has top-1 accuracy (recall), top-5 accuracy, precision and F1 for every species in the test, and the macro F1. For a family, order or clade, the group has to match, not the species, and there is no top-5, so a group is never Right name in the list, not first. **Hide explanations** hides the help texts, and the browser remembers it. Click the **Crowns in view** heading to fold the list away, the browser remembers that too. Under the list, one line says how many species with test crowns were never guessed.
- **Crowns in view** counts only the crowns on screen, after the confidence level and the species that you set. Each crown counts one time. When you are far out, the map does not draw all crowns, so the count is lower than the total in the file. Zoom in for a full count.
- The chart counts crowns in each 10% step of confidence.
- **How this map was made** gives the accuracy on test crowns, and **How often is it right, per species?** gives it for each species. These are crowns with a label that the classifier did not see in training.

## Versions

The data link can point to a small index of model versions instead of a map file. The page reads it when its address ends in `.json`, and shows a **Version** list when the index holds two or more versions. The newest version opens by default. The list adds `v=<id>` to the address and reloads the page. When an older version is open, a line says so and **Back to latest** removes `v=`.

```json
{"versions":[{"id":"v1.0","label":"v1.0","date":"2026-12-01","url":"v1.0.pmtiles","scores":true,"about":"Plain text, one or two sentences on the model, its score and its limits."}]}
```

- Newest first. `id`, `label` and `url` are required. `date`, `about` and `scores` are optional.
- `url` is read relative to the index, so it can be a file name or a full signed link.
- `scores` is `true` only for the version that the scores in the page were measured on. Any other version shows its `about` text in place of the scores, the status words and the method text.
- On the signed-in copy the page tries `crowns/versions.json` first and falls back to `crowns/crowns.pmtiles`. A link ending in `.pmtiles` works as before, with no list.

To publish a new version:

1. Upload the map file, for example `npx wrangler r2 object put bci-crowns/v1.1.pmtiles --file <file> --remote`.
2. Add an entry at the top of `versions.json`.
3. Upload `versions.json` the same way. The shared link does not change.

## Do not conclude these things

- A common first guess does not show that a species is common.
- High confidence does not show that a guess is right.
- The accuracy on test crowns is not the accuracy of the whole map. Test crowns are easier than a typical crown outside the plots.
- A guess does not show that the tree is one of the species that the classifier knows. The classifier knows 77 names, and the island has many more species. A crown of a different species gets one of the 77 names.
- A name is not always a species. Nine of the 77 names are a genus or a family, because some labels do not go down to species.
- One outline is not always one tree. Two crowns that touch can be one outline. One large tree can be two outlines. Trees below the canopy do not show.

## Change the page

The page is built. Do not edit `docs/crown-map.html` by hand.

1. Edit the template in `dashboard/crown_map_assets.py`.
2. Run `.venv/bin/python dashboard/build_crown_map.py`.
3. Run `.venv/bin/pytest -q tests/test_crown_map.py`.

The build makes no network call. It puts only the taxon tree and its colours in the page. The summary numbers come from the crown file when the page opens.

## Set up sign-in

The signed-in copy is the same site on Cloudflare Pages, with Cloudflare Access in front of `/crown-map*` and `/crowns/*`. Access decides who gets in. The repo holds no list of people.

One time, in the Cloudflare dashboard:

1. **R2**: create the bucket `bci-crowns` and upload the crown file as `crowns.pmtiles` (`npx wrangler r2 object put bci-crowns/crowns.pmtiles --file <file> --remote`).
2. **Workers & Pages**: create the Pages project `bci-dashboard` with direct upload. If Cloudflare gives it another name, change `name` in `cloudflare/wrangler.toml` and `SIGNED_IN` in `dashboard/crown_map_assets.py`.
3. **Zero Trust > Settings > Authentication**: add the login methods GitHub, Google and Azure AD (Microsoft Entra, multi-tenant), and keep One-time PIN for anyone whose organisation blocks the app.
4. **Zero Trust > Access > Access groups**: for example `bci-team` with *Emails ending in* `@mila.quebec`, `@umontreal.ca`, `@si.edu`, and *GitHub organization* `traitlab`. Add single people with *Emails*.
5. **Zero Trust > Access > Applications**: add a self-hosted application with the paths `bci-dashboard.pages.dev/crown-map*`, `bci-dashboard.pages.dev/crowns/*` and the preview hostname `*.bci-dashboard.pages.dev`, and one Allow policy that includes the group. Put the team domain and the application's AUD tag in `[vars]` in `cloudflare/wrangler.toml`: the function checks the sign-in token against them and refuses everything until they are set.
6. **GitHub repo settings**: add the variable `CLOUDFLARE_ACCOUNT_ID` and the secret `CLOUDFLARE_API_TOKEN` (a token with *Cloudflare Pages: Edit*). The weekly refresh then deploys both copies. Until the variable is set, the step is skipped.

To grant or remove someone, change the group. No rebuild is needed.

Check it in a private window: `/crown-map.html` must ask you to sign in, and `curl -I https://bci-dashboard.pages.dev/crowns/crowns.pmtiles` must not return 200.

## Words

| Word | Meaning |
|---|---|
| crown | The top of one tree, seen from above. On this map, a detection model drew each crown. |
| mosaic | One image of the whole island, made from many drone photos. |
| classifier | The model that gives each crown five species guesses. |
| first guess | The guess with the highest confidence. |
| confidence | The score from 0% to 100% that the classifier gives to a guess. |
| test crowns | Crowns with a label that the classifier did not see in training. Accuracy is measured on them. |
| data link | The private address of the crown file. |
| mosaic link | The private address of the drone mosaic tiles. Optional. |
