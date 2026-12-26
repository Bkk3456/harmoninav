"""Turn real chord-annotation text files into an N x N count matrix (upgrade for O1).
Accepted tokens: our names (Am7, G7, F#m7b5) or Harte syntax (A:min7, G:7, Bb:maj, F#:hdim7)."""
import re
from pathlib import Path
import numpy as np
from .theory import NODES, IDX, NAME2NODE

_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_HARTE = re.compile(r"^([A-G])([#b]*):([^/\s]*)(?:/\S*)?$")
_QMAP = [("hdim7", "m7b5"), ("minmaj7", "min"), ("min7", "min7"), ("min9", "min7"), ("min11", "min7"),
         ("min13", "min7"), ("min", "min"), ("maj7", "maj7"), ("maj9", "maj7"), ("maj6", "maj"),
         ("maj", "maj"), ("7", "dom7"), ("9", "dom7"), ("11", "dom7"), ("13", "dom7"),
         ("sus4", "maj"), ("sus2", "maj")]

def parse_token(tok):
    if tok in NAME2NODE:
        return NAME2NODE[tok]
    m = _HARTE.match(tok)
    if not m:
        return None
    root = (_PC[m.group(1)] + m.group(2).count("#") - m.group(2).count("b")) % 12
    qual = m.group(3)
    for prefix, q in _QMAP:
        if qual.startswith(prefix):
            return (root, q)
    return None            # dim7, aug, N, etc. are skipped

def sequences(path):
    """Each file = one sequence; lines starting with '#' are ignored; a line '---' starts a new sequence."""
    seq, out = [], []
    for line in Path(path).read_text(errors="ignore").splitlines():
        line = line.strip()
        if line.startswith("#"):
            continue
        if line == "---":
            out.append(seq); seq = []
            continue
        for tok in line.replace("|", " ").split():
            node = parse_token(tok)
            if node is not None and (not seq or seq[-1] != node):
                seq.append(node)
    out.append(seq)
    return [s for s in out if len(s) > 1]

def load_counts(folder_or_file):
    p = Path(folder_or_file)
    files = sorted(p.glob("*.txt")) if p.is_dir() else [p]
    C = np.zeros((len(NODES), len(NODES)))
    for f in files:
        for seq in sequences(f):
            for (ra, qa), (rb, qb) in zip(seq, seq[1:]):
                for k in range(12):                 # key-invariant: count every transposition
                    C[IDX[((ra + k) % 12, qa)], IDX[((rb + k) % 12, qb)]] += 1
    return C