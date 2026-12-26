"""Embeds the shared JavaScript player (hn_core.js) for the Streamlit app and prepares the data it needs."""
import json, math
from pathlib import Path
from .theory import NAMES, NAME2NODE, QUALS
from .features import voice_sequence, jar_level, LEVEL_COLOR

CORE_PATH = Path(__file__).parent / "hn_core.js"

def _positions(size=640):
    c, out = size / 2, {}
    for n in NAMES:
        r, q = NAME2NODE[n]
        ang = 2 * math.pi * ((7 * r) % 12) / 12 - math.pi / 2          # circle of fifths
        rad = 275 - QUALS.index(q) * 38                                # one ring per quality
        out[n] = (round(c + rad * math.cos(ang), 1), round(c + rad * math.sin(ang), 1))
    return out

def _track(G, label, chords):
    steps = []
    for k, ch in enumerate(chords):
        s = {"chord": ch}
        if k:
            d = G[chords[k - 1]][ch]
            s.update(vl=d["vl"], shared=d["shared"], col=LEVEL_COLOR[jar_level(d["vl"])], level=jar_level(d["vl"]))
        steps.append(s)
    return {"label": label, "steps": steps, "voicings": voice_sequence(chords)}

def player_data(G, tracks, bpm=80, beats=2):
    return {"pos": _positions(), "nodes": NAMES, "bpm": bpm, "beats": beats,
            "tracks": [_track(G, lab, ch) for lab, ch in tracks]}

TEMPLATE = """<div id="hn-root" style="--ink:#e5e7eb;--muted:#9ca3af;--node:#374151;--line:#4b5563;--a:#f59e0b;--onA:#111827;--b:#3b82f6;--smooth:#22c55e;--mid:#f59e0b;--jar:#ef4444;background:#0f172a;color:#e5e7eb;border-radius:10px;padding:10px"></div>
<script>__CORE__</script>
<script>HN.mount(document.getElementById("hn-root"), __DATA__);</script>"""

def player_html(G, tracks, bpm=80, beats=2):
    core = CORE_PATH.read_text(encoding="utf-8")
    data = json.dumps(player_data(G, tracks, bpm, beats))
    return TEMPLATE.replace("__CORE__", core).replace("__DATA__", data)