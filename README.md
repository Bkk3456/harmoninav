# HarmoniNav

**HarmoniNav** is a chord-progression navigation tool: choose a starting chord and a destination, and it finds a path between them. Explore the results with interactive playback, voice-leading measurements, and alternative route-cost comparisons.

## Features

- Navigate among 72 chords: 12 pitch classes and 6 chord qualities.
- Find routes with Dijkstra’s algorithm or generate a probability-weighted Markov walk.
- Compare routes using transition probability, voice leading, circle-of-fifths distance, or a combined cost.
- Inspect each chord transition’s semitone movement, shared notes, and “jar” level.
- Listen to routes in the browser; the Streamlit app also offers WAV playback and MIDI downloads.
- Optionally build transition probabilities from chord-annotation files.

## Requirements

- Python 3.10 or newer
- Packages listed in [`requirements.txt`](requirements.txt)
- A modern browser for the web interfaces; Chrome is recommended for audio playback.

## Installation

Create and activate a virtual environment from the project folder.

**Windows PowerShell:**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks virtual-environment activation, run this once and activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

Activate the virtual environment again whenever you open a new terminal.

## Run the app

Choose either interface:

**Streamlit interface**

```bash
streamlit run app.py
```

Open the URL printed in the terminal, usually <http://localhost:8501>.

**HTML/CSS/JavaScript interface**

```bash
python web_app.py
```

This serves the app at <http://localhost:8000> and usually opens it in your browser.

To stop either server, press `Ctrl+C` in its terminal.

## Try a route

In the app, choose a start chord and destination, then select **Navigate**. For example, try **C** to **F#**. The app displays a route and its measurements; use the playback controls to listen.

The Dijkstra mode finds the lowest-cost route for the selected cost function. The Markov walk mode generates a probability-weighted route; its maximum steps, minimum steps, and random seed can be adjusted.

## Optional: use real chord data

By default, HarmoniNav uses a rule-based harmony model. To incorporate chord annotations, create a `data` folder in the project root and add `.txt` files. The app loads these files when it starts.

Supported chord names include `Am7`, `G7`, and `F#m7b5`, as well as Harte-style tokens such as `A:min7`, `G:7`, and `F#:hdim7`. Lines beginning with `#` are ignored, and a line containing `---` starts a new sequence.

## Optional: listening study

Generate listening-study clips and rating templates with:

```bash
python study.py
```

The script writes WAV clips, `key.csv`, and `ratings.csv` to `study/`. You can optionally specify the number of chord pairs:

```bash
python study.py 6
```

Give raters **only the WAV files**—do not share `key.csv`, which contains the clip identities and paths. Enter each clip’s smoothness rating (1 = jarring, 5 = very smooth) in `ratings.csv`.

After at least eight clips have ratings, summarize the results with:

```bash
python analyze.py
```

## Project files

- `app.py` — Streamlit interface
- `web_app.py` — local server for the HTML/CSS/JavaScript interface
- `web/` — web interface
- `harmoninav/` — harmony theory, graph, pathfinding, audio, and playback modules
- `study.py` — listening-study clip and template generator
- `analyze.py` — listening-study results analysis
- `requirements.txt` — Python dependencies
