"""Generate the blind listening study: python study.py  ->  study/clip_XX.wav, study/key.csv, study/ratings.csv"""
import csv, random, sys
from pathlib import Path
from harmoninav.theory import NAMES
from harmoninav.features import voice_leading
from harmoninav.graph_engine import build_graph, shortest, direct, markov_walk, random_path, COSTS
from harmoninav.audio import synth_wav

N_PAIRS = int(sys.argv[1]) if len(sys.argv) > 1 else 4
N_RATERS = 8
rng = random.Random(42)
G = build_graph()
out = Path("study"); out.mkdir(exist_ok=True)

pairs = []
while len(pairs) < N_PAIRS:                       # far-apart pairs only, so bridging actually matters
    s, e = rng.sample(NAMES, 2)
    if G[s][e]["fifths"] >= 4 and (s, e) not in pairs:
        pairs.append((s, e))

items = []
for s, e in pairs:
    gens = {"direct": direct(s, e)}
    for c in COSTS:
        gens["dijkstra_" + c] = shortest(G, s, e, c)
    L = max(len(gens["dijkstra_combined"]) - 1, 3)
    try:
        gens["markov"] = markov_walk(G, s, e, K=L + 2, min_steps=L - 1, seed=rng.randint(0, 9999))
    except ValueError:
        pass
    gens["random"] = random_path(G, s, e, L, seed=rng.randint(0, 9999))
    seen = {}
    for g, p in gens.items():
        seen.setdefault(tuple(p), []).append(g)          # identical paths become one clip
    for p, names in seen.items():
        items.append(dict(pair=f"{s}->{e}", generator="+".join(names), path=" ".join(p)))

rng.shuffle(items)
with open(out / "key.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["clip", "pair", "generator", "path"]); w.writeheader()
    for i, it in enumerate(items, 1):
        clip = f"clip_{i:02d}"
        (out / f"{clip}.wav").write_bytes(synth_wav(it["path"].split(), bpm=90))
        w.writerow({"clip": clip, **it})
with open(out / "ratings.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["clip"] + [f"rater{i}" for i in range(1, N_RATERS + 1)])
    for i in range(1, len(items) + 1):
        w.writerow([f"clip_{i:02d}"])
print(f"{len(items)} clips in study/. Give raters the .wav files ONLY (not key.csv). "
      "Ask: 'How smooth/natural does this chord journey sound? 1 = jarring, 5 = very smooth.'")