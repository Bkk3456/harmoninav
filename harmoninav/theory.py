"""Chords (graph vertices) and the transition matrix P (objective O1)."""
import numpy as np
from pathlib import Path

NOTES = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
QUALS = ["maj", "min", "dom7", "m7b5", "maj7", "min7"]
SUFFIX = {"maj": "", "min": "m", "dom7": "7", "m7b5": "m7b5", "maj7": "maj7", "min7": "m7"}
INTERVALS = {"maj": [0, 4, 7], "min": [0, 3, 7], "dom7": [0, 4, 7, 10],
             "m7b5": [0, 3, 6, 10], "maj7": [0, 4, 7, 11], "min7": [0, 3, 7, 10]}

NODES = [(r, q) for q in QUALS for r in range(12)]          # 72 vertices
NAMES = [NOTES[r] + SUFFIX[q] for r, q in NODES]
IDX = {n: i for i, n in enumerate(NODES)}
NAME2NODE = dict(zip(NAMES, NODES))

def pitch_classes(name):
    r, q = NAME2NODE[name]
    return [(r + i) % 12 for i in INTERVALS[q]]

# ---------- rule-based prior (functional harmony), as (semitone-from-tonic, quality) ----------
R_MAJ = {"I": (0, "maj"), "ii": (2, "min"), "iii": (4, "min"), "IV": (5, "maj"),
         "V": (7, "maj"), "V7": (7, "dom7"), "vi": (9, "min"), "vii": (11, "m7b5"),
         "V/ii": (9, "dom7"), "V/V": (2, "dom7"), "V/vi": (4, "dom7"), "V/IV": (0, "dom7")}
T_MAJ = [("I","IV",20),("I","V",18),("I","vi",16),("I","ii",12),("I","iii",6),("I","V7",8),("I","V/IV",6),
         ("ii","V",22),("ii","V7",18),("ii","vii",3),("ii","IV",4),
         ("iii","vi",14),("iii","IV",10),("iii","ii",4),
         ("IV","I",18),("IV","V",20),("IV","ii",10),("IV","V7",8),("IV","vii",2),
         ("V","I",35),("V","vi",10),("V","IV",5),
         ("V7","I",38),("V7","vi",9),
         ("vi","ii",16),("vi","IV",18),("vi","V",8),("vi","iii",6),("vi","V/ii",5),
         ("vii","I",10),("vii","iii",6),
         ("V/ii","ii",20),("V/V","V",20),("V/V","V7",8),("V/vi","vi",20),
         ("V/IV","IV",20),("V/IV","I",3)]
SEV_MAJ = {"I": "maj7", "IV": "maj7", "ii": "min7", "iii": "min7", "vi": "min7"}

R_MIN = {"i": (0, "min"), "ii0": (2, "m7b5"), "III": (3, "maj"), "iv": (5, "min"),
         "v": (7, "min"), "V7": (7, "dom7"), "VI": (8, "maj"), "VII": (10, "maj")}
T_MIN = [("i","iv",18),("i","V7",16),("i","VI",14),("i","VII",10),("i","III",8),("i","ii0",6),
         ("ii0","V7",30),("ii0","i",4),
         ("III","VI",14),("III","iv",10),("III","VII",8),
         ("iv","V7",20),("iv","i",12),("iv","ii0",6),("iv","VII",6),
         ("v","i",16),("v","iv",6),
         ("V7","i",40),("V7","VI",8),
         ("VI","iv",12),("VI","VII",14),("VI","III",8),("VI","V7",10),
         ("VII","III",18),("VII","i",14),("VII","VI",5)]
SEV_MIN = {"i": "min7", "iv": "min7", "VI": "maj7", "III": "maj7"}

def _variants(sym, R, SEV):
    r, q = R[sym]
    out = [(r, q, 1.0)]
    if sym in SEV:
        out.append((r, SEV[sym], 0.5))       # seventh-chord colouring, half the weight
    return out

def rule_counts():
    """Rule tables transposed into all 12 keys -> N x N count matrix."""
    C = np.zeros((len(NODES), len(NODES)))
    for T, R, SEV in ((T_MAJ, R_MAJ, SEV_MAJ), (T_MIN, R_MIN, SEV_MIN)):
        for a, b, c in T:
            for ra, qa, wa in _variants(a, R, SEV):
                for rb, qb, wb in _variants(b, R, SEV):
                    for key in range(12):
                        C[IDX[((ra + key) % 12, qa)], IDX[((rb + key) % 12, qb)]] += c * wa * wb
    return C

def rule_matrix():
    C = rule_counts()
    return C / C.sum(axis=1, keepdims=True)

def transition_matrix(real_counts=None, mix=0.3):
    """Row-stochastic P. With corpus counts: (1-mix)*data + mix*rules (rows with no data fall back to rules)."""
    Pr = rule_matrix()
    if real_counts is None:
        return Pr
    n = real_counts.sum(axis=1, keepdims=True)
    Pd = np.where(n > 0, real_counts / np.maximum(n, 1), Pr)
    return (1 - mix) * Pd + mix * Pr

def default_P():
    """Uses data/ corpus files if present, otherwise the rule-based prior."""
    d = Path(__file__).resolve().parent.parent / "data"
    if d.exists() and any(d.glob("*.txt")):
        from .corpus import load_counts
        counts = load_counts(d)
        if counts.sum() > 0:
            return transition_matrix(counts)
    return transition_matrix()