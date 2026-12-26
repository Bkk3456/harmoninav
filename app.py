import pandas as pd
import streamlit as st
from harmoninav.theory import NAMES
from harmoninav.graph_engine import (build_graph, shortest, direct, markov_walk, path_cost,
                                     steps_table, COSTS, COST_LABELS)
from harmoninav.audio import synth_wav, to_midi_bytes
from harmoninav.player import player_html

st.set_page_config(page_title="HarmoniNav", layout="wide")
st.title("🧭 HarmoniNav: GPS for chord progressions")

def show_html(html, height):
    if hasattr(st, "iframe"):            # newer Streamlit
        st.iframe(html, height=height)
    else:                                # older Streamlit
        import streamlit.components.v1 as components
        components.html(html, height=height)

@st.cache_resource
def get_graph():
    return build_graph()
G = get_graph()

@st.cache_data
def wav_bytes(path, bpm):
    return synth_wav(list(path), bpm=bpm)

with st.sidebar:
    start = st.selectbox("Start chord", NAMES, index=NAMES.index("C"))
    end = st.selectbox("Destination chord", NAMES, index=NAMES.index("F#"))
    mode = st.radio("Mode", ["Dijkstra (smoothest)", "Markov walk (creative)"])
    cost = "combined"
    K, min_steps, seed = 8, 3, 1
    if mode.startswith("Dijkstra"):
        cost = st.selectbox("Cost function", COSTS, format_func=COST_LABELS.get)
    else:
        K = st.slider("Max steps K", 2, 16, 8)
        min_steps = st.slider("Minimum steps", 0, 12, 3)
        seed = st.number_input("Random seed", 0, 9999, 1)
    bpm = st.slider("Tempo (BPM)", 50, 160, 80)
    go = st.button("Navigate", type="primary")

if go:
    st.session_state.pop("res", None)
    if start == end:
        st.error("Start and destination are the same chord. Pick two different chords.")
    else:
        try:
            if mode.startswith("Dijkstra"):
                path = shortest(G, start, end, cost)
            else:
                path = markov_walk(G, start, end, K=K, min_steps=min_steps, seed=int(seed))
            st.session_state["res"] = dict(path=path, start=start, end=end, cost=cost, bpm=bpm)
        except Exception as e:
            st.error(f"No path found: {e}")

res = st.session_state.get("res")
if not res:
    st.info("Choose a start and destination in the sidebar, then press **Navigate**.")
    st.stop()

path, cost, bpm = res["path"], res["cost"], res["bpm"]
df = pd.DataFrame(steps_table(G, path))
c1, c2, c3 = st.columns(3)
c1.metric("Chords", len(path))
c2.metric(f"Cost ({cost})", f"{path_cost(G, path, cost):.2f}")
c3.metric("Avg semitones moved / step", f"{df.voice_leading.mean():.1f}")
st.markdown("### " + "  →  ".join(path))

tab1, tab2, tab3, tab4 = st.tabs(["▶ Listen & watch", "Jar meter", "Compare cost functions", "Method"])

with tab1:
    tracks = [("A: Direct jump", direct(res["start"], res["end"])), ("B: Bridge", path)]
    if len(path) == 2:
        st.warning("The best path is the direct jump itself, so A and B are identical for this pair and cost function. "
                   "Try another cost function or a more distant pair (e.g. C → F#).")
    st.caption("Pick a sound and a playing style, press a play button, and use Pause or Stop. Loop repeats until you stop it.")
    show_html(player_html(G, tracks, bpm=bpm), 900)
    st.caption("Static preview of the bridge (block chords, one fixed sound):")
    st.audio(wav_bytes(tuple(path), bpm), format="audio/wav")
    st.download_button("Download bridge as .mid", to_midi_bytes(path, bpm=bpm),
                       file_name="harmoninav.mid", mime="audio/midi")

with tab2:
    st.caption("Voice leading = total semitones the four voices must move (best assignment). Fewer is smoother.")
    st.dataframe(df, hide_index=True)
    st.bar_chart(pd.DataFrame({"semitones moved": df.voice_leading.values},
                              index=[f"{a}→{b}" for a, b in zip(df["from"], df["to"])]))

with tab3:
    st.caption("Same start and destination, four different definitions of 'cost'. Paths are shown with their musical stats.")
    out = []
    for c in COSTS:
        p = shortest(G, res["start"], res["end"], c)
        t = pd.DataFrame(steps_table(G, p))
        out.append({"Cost function": COST_LABELS[c], "Path": " → ".join(p), "Steps": len(p) - 1,
                    "Total semitones": int(t.voice_leading.sum()), "Worst leap": int(t.voice_leading.max()),
                    "Avg shared notes": round(t.shared_notes.mean(), 2)})
    st.dataframe(pd.DataFrame(out), hide_index=True)

with tab4:
    st.markdown("""
- **Graph:** 72 chords (12 roots × 6 qualities), complete directed graph, so every jump is possible but not equally cheap.
- **Probability weight:** w = −ln(P + ε). The transition matrix P comes from functional-harmony rules in all 12 keys (major and minor), or from a real corpus placed in `data/`.
- **Voice-leading weight:** 1 + (semitones moved)², so one big leap costs more than several small steps.
- **Fifths weight:** 1 + (circle-of-fifths distance)².
- **Combined weight:** probability and voice leading, each divided by its mean over all edges.
- **Markov walk:** probability-biased random walk that must reach the destination within K steps.
- **Playing styles and sounds** change only the audio. They do not change the routes or the costs.
""")
    st.write("Transition matrix source:", "real corpus in data/ + rules" if any(__import__("pathlib").Path("data").glob("*.txt")) else "rule-based prior")