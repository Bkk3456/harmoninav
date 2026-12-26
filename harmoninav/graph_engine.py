"""Weighted directed graph, pluggable cost functions, pathfinding (objectives O2, O3)."""
import math, random
import networkx as nx
import numpy as np
from .theory import NAMES, default_P
from .features import voice_leading, shared_notes, fifths_distance, jar_level

EPS = 1e-3            # smoothing so unseen transitions are possible but expensive
COSTS = ["combined", "prob", "vl2", "fifths"]
COST_LABELS = {
    "combined": "Combined (probability + voice leading)",
    "prob": "Probability only (-ln P)",
    "vl2": "Voice leading squared (semitone movement)",
    "fifths": "Circle-of-fifths distance squared",
}

def build_graph(P=None):
    """Complete directed graph on the 72 chords. Every edge stores raw features and one weight per cost function."""
    P = default_P() if P is None else P
    G = nx.DiGraph()
    G.add_nodes_from(NAMES)
    for i, a in enumerate(NAMES):
        for j, b in enumerate(NAMES):
            if i == j:
                continue
            p = float(P[i, j])
            G.add_edge(a, b, p=p, nll=-math.log(p + EPS), vl=voice_leading(a, b),
                       shared=shared_notes(a, b), fifths=fifths_distance(a, b))
    m_nll = np.mean([d["nll"] for _, _, d in G.edges(data=True)])
    m_vl = np.mean([1 + d["vl"] ** 2 for _, _, d in G.edges(data=True)])
    for _, _, d in G.edges(data=True):
        d["w_prob"] = d["nll"]
        d["w_vl2"] = 1 + d["vl"] ** 2
        d["w_fifths"] = 1 + d["fifths"] ** 2
        d["w_combined"] = d["nll"] / m_nll + (1 + d["vl"] ** 2) / m_vl
    return G

# ---------- cost helpers ----------
def path_cost(G, path, cost="combined"):
    return sum(G[u][v]["w_" + cost] for u, v in zip(path, path[1:]))

def steps_table(G, path):
    rows = []
    for u, v in zip(path, path[1:]):
        d = G[u][v]
        rows.append(dict(**{"from": u, "to": v}, p=d["p"], voice_leading=d["vl"], shared_notes=d["shared"],
                         fifths=d["fifths"], level=jar_level(d["vl"])))
    return rows

# ---------- path generators ----------
def shortest(G, start, end, cost="combined"):
    return nx.dijkstra_path(G, start, end, weight="w_" + cost)

def direct(start, end):
    return [start, end]

def random_path(G, start, end, steps, seed=None):
    """Baseline: uniformly random intermediate chords, `steps` hops in total."""
    rng = random.Random(seed)
    pool = [n for n in G.nodes if n not in (start, end)]
    return [start] + rng.sample(pool, max(steps - 1, 0)) + [end]

def markov_walk(G, start, end, K=8, min_steps=0, seed=None):
    """Probability-biased walk that ends on `end` within K steps (revisits are discouraged)."""
    rng = random.Random(seed)
    min_steps = min(min_steps, K)
    hop = dict(nx.single_target_shortest_path_length(G, end))
    if hop.get(start, math.inf) > K:
        raise ValueError(f"Target needs at least {hop.get(start)} steps; raise K.")
    path = [start]
    while True:
        cur, steps = path[-1], len(path) - 1
        if cur == end and steps >= min_steps:
            break
        remaining = K - steps
        if remaining <= 0:
            break
        cands = [n for n in G.successors(cur)
                 if n != cur and hop.get(n, math.inf) <= remaining - 1
                 and not (n == end and steps + 1 < min_steps)]
        if not cands:
            break
        w = [(G[cur][n]["p"] + 1e-3) * (0.05 if n in path else 1.0) for n in cands]
        path.append(rng.choices(cands, weights=w)[0])
    if path[-1] != end:
        raise ValueError("Walk could not reach the destination; raise K or widen the scale filter.")
    return path