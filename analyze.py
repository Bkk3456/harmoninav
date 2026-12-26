"""After collecting ratings: python analyze.py"""
import pandas as pd
from harmoninav.graph_engine import build_graph, path_cost, COSTS

G = build_graph()
key = pd.read_csv("study/key.csv")
rat = pd.read_csv("study/ratings.csv").set_index("clip")
key["rating"] = key["clip"].map(rat.mean(axis=1, skipna=True))
key = key.dropna(subset=["rating"]).copy()
if len(key) < 8:
    raise SystemExit("Fill in study/ratings.csv first (need at least 8 rated clips).")

paths = key.path.str.split()
key["steps"] = paths.map(lambda p: len(p) - 1)
for c in COSTS:                                    # per-step cost removes the path-length confound
    key["per_step_" + c] = [path_cost(G, p, c) / (len(p) - 1) for p in paths]
key["total_semitones"] = [sum(G[u][v]["vl"] for u, v in zip(p, p[1:])) for p in paths]
key["worst_leap"] = [max(G[u][v]["vl"] for u, v in zip(p, p[1:])) for p in paths]

preds = ["per_step_" + c for c in COSTS] + ["worst_leap", "total_semitones", "steps"]
corr = key[["rating"] + preds].corr(method="spearman")["rating"].drop("rating").sort_values()
print("\nSpearman correlation with mean rating (more negative = better predictor of smoothness):\n")
print(corr.round(3).to_string())
key["gen"] = key.generator.str.split("+").str[0]
print("\nMean rating by generator:\n")
print(key.groupby("gen").rating.agg(["mean", "count"]).round(2).sort_values("mean", ascending=False).to_string())
raters = rat.dropna(how="all", axis=1)
print(f"\nRaters: {raters.shape[1]}   Clips rated: {len(key)}")