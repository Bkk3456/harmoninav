"""Musical features: voice-leading distance, shared notes, fifths distance, jar level, voice-led voicings."""
from functools import lru_cache
from itertools import permutations, product
from .theory import NAME2NODE, INTERVALS, pitch_classes

# ---------- pairwise features ----------
def _four(pcs):
    return [tuple(pcs)] if len(pcs) == 4 else [tuple(pcs) + (x,) for x in pcs]

@lru_cache(maxsize=None)
def _vl(qa, qb, d):
    A = [i % 12 for i in INTERVALS[qa]]
    B = [(i + d) % 12 for i in INTERVALS[qb]]
    best = 99
    for a in _four(A):
        for b in _four(B):
            for p in permutations(b):
                s = sum(min((x - y) % 12, (y - x) % 12) for x, y in zip(a, p))
                best = min(best, s)
    return best

def voice_leading(a, b):
    """Minimum total semitone movement over 4 voices (best voice-to-voice assignment)."""
    (ra, qa), (rb, qb) = NAME2NODE[a], NAME2NODE[b]
    return _vl(qa, qb, (rb - ra) % 12)

def shared_notes(a, b):
    return len(set(pitch_classes(a)) & set(pitch_classes(b)))

def fifths_distance(a, b):
    pa, pb = (7 * NAME2NODE[a][0]) % 12, (7 * NAME2NODE[b][0]) % 12
    d = abs(pa - pb)
    return min(d, 12 - d)

def jar_level(vl):
    """Display category from total semitone movement."""
    return "smooth" if vl <= 3 else ("moderate" if vl <= 5 else "jarring")

LEVEL_COLOR = {"smooth": "#22c55e", "moderate": "#f59e0b", "jarring": "#ef4444"}

# ---------- voice-led voicings ----------
LOW, HIGH = 52, 76

def _options(name):
    pcs = pitch_classes(name)
    notes = pcs + [pcs[0]] if len(pcs) == 3 else pcs          # 4 voices always
    cands = [[n for n in range(LOW, HIGH + 1) if n % 12 == pc] for pc in notes]
    return [tuple(sorted(o)) for o in product(*cands) if len(set(o)) == len(o)]

def voice_lead(prev, name):
    opts = _options(name)
    if prev is None:
        key = lambda v: sum(abs(n - 62) for n in v)
    else:
        key = lambda v: sum(abs(x - y) for x, y in zip(v, prev))   # sorted matching is optimal in 1-D
    return min(opts, key=key)

def voice_sequence(chords):
    """List of MIDI-note lists (bass + 4 upper voices), each chord voiced closest to the previous one."""
    out, prev = [], None
    for c in chords:
        up = voice_lead(prev, c)
        out.append([36 + NAME2NODE[c][0]] + list(up))
        prev = up
    return out