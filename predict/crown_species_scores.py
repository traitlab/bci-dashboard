#!/usr/bin/env python3
"""
Scores of the crown map classifier on its mosaic test crowns, for the crown map page.

Runs on the cluster, next to the saved outputs of the five-model run: the logits of the
test crowns, the matched labels and the recorded results. It writes three small files
that ``dashboard/build_crown_map.py`` reads from ``input/``:

  crown_model_scores.csv      per name: test crowns, first guess right, in the five, times guessed
  crown_model_confusions.csv  per wrong first guess: the true name, the guessed name, the count
  crown_model_confidence.csv  per 10% step of first-guess confidence: test crowns, first guess right

It stops if it cannot reproduce the recorded accuracy, so a changed class or row order
cannot write wrong numbers.

  python predict/crown_species_scores.py RUN_DIR MANIFEST OUT_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch


def main(run_dir, manifest, out_dir):
    run_dir, out_dir = Path(run_dir), Path(out_dir)
    names = json.load(open(manifest))["class_names"]
    index = {name: i for i, name in enumerate(names)}
    matched = pd.read_parquet(run_dir / "matched.parquet")
    matched = matched[matched.label_name.isin(index)].reset_index(drop=True)
    logits = torch.load(run_dir / "logits_test_ens5.pt", weights_only=True)
    results = {row["tag"]: row for row in json.load(open(run_dir / "results.json"))}
    truth = matched.label_name.map(index).to_numpy()[np.where(matched.is_test.values)[0]]
    if len(truth) != len(logits):
        raise SystemExit(f"{len(truth)} test labels for {len(logits)} test crowns")

    def probabilities(temperature):
        return np.stack([(crown / temperature).softmax(-1).mean((0, 1)).numpy() for crown in logits])

    recorded = results["ens5_untempered_recomputed_fp32"]
    order = np.argsort(-probabilities(1.0), 1)
    if (abs((order[:, 0] == truth).mean() - recorded["top1"]) > 1e-9
            or abs((order[:, :5] == truth[:, None]).any(1).mean() - recorded["top5"]) > 1e-9):
        raise SystemExit("the class order or row order differs from the recorded run")

    # the map shows the probabilities at this temperature, so the scores use it too
    p = probabilities(results["ens5_T_final_all661_insample"]["T"])
    order = np.argsort(-p, 1)
    guess, confidence = order[:, 0], p.max(1)
    right = guess == truth

    scores = [dict(species=name, test_crowns=int((truth == c).sum()), first_guess_right=int((right & (truth == c)).sum()),
                   in_top5=int((order[truth == c][:, :5] == c).any(1).sum()), guessed=int((guess == c).sum()))
              for c, name in enumerate(names)]
    scores = pd.DataFrame([row for row in scores if row["test_crowns"] or row["guessed"]])
    scores.sort_values(["test_crowns", "species"], ascending=[False, True]).to_csv(out_dir / "crown_model_scores.csv", index=False)

    wrong = pd.DataFrame({"species": [names[c] for c in truth[~right]], "guessed_as": [names[c] for c in guess[~right]]})
    wrong = wrong.value_counts().reset_index(name="crowns").sort_values(["crowns", "species", "guessed_as"], ascending=[False, True, True])
    wrong.to_csv(out_dir / "crown_model_confusions.csv", index=False)

    step = np.minimum((confidence * 10).astype(int), 9)
    steps = pd.DataFrame([dict(confidence_from=f"{s / 10:.1f}", test_crowns=int((step == s).sum()), first_guess_right=int(right[step == s].sum()))
                          for s in range(10)])
    steps.to_csv(out_dir / "crown_model_confidence.csv", index=False)

    print("test crowns", len(truth), "first guess right", int(right.sum()), "in five", int(scores.in_top5.sum()),
          "wrong", int(wrong.crowns.sum()), "by step", steps.test_crowns.tolist(), steps.first_guess_right.tolist())


if __name__ == "__main__":
    main(*sys.argv[1:])
