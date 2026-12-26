"""HTML/CSS/JS frontend server (no extra installs): python web_app.py  ->  http://localhost:8000"""
import json, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from harmoninav.theory import NAMES
from harmoninav.graph_engine import (build_graph, shortest, direct, markov_walk, path_cost,
                                     steps_table, COSTS, COST_LABELS)
from harmoninav.player import _positions, _track, CORE_PATH

G = build_graph()
WEB = Path(__file__).parent / "web"
META = {"chords": NAMES, "costs": COST_LABELS, "pos": _positions()}

def navigate(q):
    start, end = q["start"], q["end"]
    if start == end:
        raise ValueError("Start and destination are the same chord.")
    cost = q.get("cost", "combined")
    if q["mode"] == "markov":
        path = markov_walk(G, start, end, K=int(q["K"]), min_steps=int(q["min_steps"]), seed=int(q["seed"]))
    else:
        path = shortest(G, start, end, cost)
    rows = steps_table(G, path)
    cmp_rows = []
    for c in COSTS:
        p = shortest(G, start, end, c)
        t = steps_table(G, p)
        cmp_rows.append({"cost": COST_LABELS[c], "path": p, "steps": len(p) - 1,
                         "total": sum(r["voice_leading"] for r in t), "worst": max(r["voice_leading"] for r in t)})
    return {"path": path, "rows": rows, "compare": cmp_rows,
            "tracks": [_track(G, "A: Direct jump", direct(start, end)), _track(G, "B: Bridge", path)],
            "stats": {"cost": round(path_cost(G, path, cost), 2), "cost_name": cost,
                      "avg_vl": round(sum(r["voice_leading"] for r in rows) / len(rows), 2), "n": len(path)}}

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/api/meta":
            return self._send(200, json.dumps(META))
        if self.path in ("/", "/index.html"):
            return self._send(200, (WEB / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/hn_core.js":
            return self._send(200, CORE_PATH.read_bytes(), "application/javascript; charset=utf-8")
        self._send(404, "not found", "text/plain")
    def do_POST(self):
        if self.path != "/api/navigate":
            return self._send(404, "{}")
        try:
            q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self._send(200, json.dumps(navigate(q)))
        except Exception as e:
            self._send(400, json.dumps({"error": str(e)}))
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", 8000), H)
    print("HarmoniNav web UI on http://localhost:8000  (Ctrl+C to stop)")
    try: webbrowser.open("http://localhost:8000")
    except Exception: pass
    srv.serve_forever()