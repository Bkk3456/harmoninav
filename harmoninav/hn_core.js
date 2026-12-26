/* HarmoniNav player core: circle-of-fifths map + Web Audio playback with loop, pause, playing styles and sounds.
   Used by both frontends (Streamlit widget and the standalone HTML page).
   HN.mount(rootElement, data, options)
     data    = {pos:{chord:[x,y]}, nodes:[chord names], tracks:[{label, steps:[{chord,vl,shared,level}], voicings:[[midi...]]}], bpm, beats}
     options = {getBpm: function() -> number}   (optional; lets the page tempo slider apply live) */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var CSS = ".hn{font-family:system-ui,'Segoe UI',sans-serif}" +
    ".hn-bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:8px}" +
    ".hn-bar label{font-size:12px;color:var(--muted,#9ca3af);display:flex;align-items:center;gap:5px}" +
    ".hn select{padding:5px 8px;border-radius:8px;border:1px solid var(--line,#4b5563);background:var(--node,#1f2937);color:var(--ink,#e5e7eb);font-size:13px}" +
    ".hn-btn{padding:7px 13px;border:0;border-radius:8px;cursor:pointer;font-weight:600;font-size:14px;background:var(--a,#f59e0b);color:var(--onA,#111827)}" +
    ".hn-btn.sec{background:var(--node,#1f2937);color:var(--ink,#e5e7eb);border:1px solid var(--line,#4b5563)}" +
    ".hn-btn:disabled{opacity:.45;cursor:default}" +
    ".hn-cap{min-height:46px;font-size:15px;margin:6px 0}" +
    ".hn svg{width:100%;max-width:640px;display:block;margin:auto}" +
    ".hn-n{fill:var(--node,#374151);stroke:var(--line,#4b5563);stroke-width:1.5}" +
    ".hn-t{font-size:7.5px;text-anchor:middle;fill:var(--ink,#e5e7eb);pointer-events:none}" +
    ".hn-leg{font-size:12px;color:var(--muted,#9ca3af);margin-top:6px}";

  var LEVEL = {smooth: "var(--smooth,#22c55e)", moderate: "var(--mid,#f59e0b)", jarring: "var(--jar,#ef4444)"};

  /* ---- sounds: oscillator shapes + volume envelope (all synthesised in the browser) ---- */
  var SOUNDS = {
    piano: {label: "Soft piano-like", gain: 0.22, partials: [["sine", 1, 0.5], ["sine", 2, 0.18], ["sine", 3, 0.08]], attack: 0.02, decay: 0.6, sustain: 0.55, release: 0.05},
    organ: {label: "Organ", gain: 0.13, partials: [["sine", 1, 0.5], ["sine", 2, 0.35], ["sine", 3, 0.25], ["sine", 4, 0.15], ["sine", 6, 0.1]], attack: 0.03, decay: 0, sustain: 1, release: 0.08},
    pad: {label: "Pad", gain: 0.26, partials: [["triangle", 1, 0.5], ["triangle", 2, 0.12]], attack: 0.4, decay: 0, sustain: 1, release: 0.5},
    pluck: {label: "Pluck / guitar-like", gain: 0.24, partials: [["triangle", 1, 0.5], ["triangle", 2, 0.25], ["triangle", 3, 0.12]], attack: 0.004, decay: 0.22, sustain: 0.04, release: 0.05},
    synth: {label: "Bright synth", gain: 0.07, partials: [["sawtooth", 1, 0.8], ["sawtooth", 2, 0.3]], attack: 0.01, decay: 0.5, sustain: 0.7, release: 0.06, filter: 2400}
  };

  /* ---- playing styles: how one chord (bass + 4 upper notes, ascending) is laid out in time ----
     each note: m = MIDI note, s = start offset (s), l = length (s), v = loudness 0..1 ; d = chord length (s) */
  function arpStep(v, d) { return Math.min(0.18, d / (v.length + 2)); }
  var STYLES = {
    block: {label: "Block chord", f: function (v, d) {
      return v.map(function (m, i) { return {m: m, s: 0, l: d, v: i ? 0.71 : 1}; }); }},
    arp_up: {label: "Arpeggio up", f: function (v, d) {
      var st = arpStep(v, d);
      return v.map(function (m, i) { return {m: m, s: i * st, l: d - i * st, v: i ? 0.8 : 1}; }); }},
    arp_down: {label: "Arpeggio down", f: function (v, d) {
      var st = arpStep(v, d);
      return v.slice().reverse().map(function (m, i) { return {m: m, s: i * st, l: d - i * st, v: m === v[0] ? 1 : 0.8}; }); }},
    broken: {label: "Broken pattern", f: function (v, d) {
      var P = [0, 4, 2, 4, 1, 4, 3, 4], st = d / P.length;
      return P.map(function (ix, i) { return {m: v[ix], s: i * st, l: st * 1.7, v: ix ? 0.8 : 1}; }); }},
    strum: {label: "Strum", f: function (v, d) {
      return v.map(function (m, i) { return {m: m, s: i * 0.035, l: d - i * 0.035, v: i ? 0.71 : 1}; }); }},
    stabs: {label: "Bass + stabs", f: function (v, d) {
      var out = [{m: v[0], s: 0, l: d * 0.45, v: 1}];
      [0.5, 0.75].forEach(function (p) { v.slice(1).forEach(function (m) { out.push({m: m, s: p * d, l: d * 0.2, v: 0.8}); }); });
      return out; }}
  };

  var current = null;   // only one player plays at a time

  function el(tag, attrs, parent) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function h(tag, cls, parent, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }

  function mount(root, D, opts) {
    if (current) current.stop();
    if (!document.getElementById("hn-core-style")) {
      var st = document.createElement("style"); st.id = "hn-core-style"; st.textContent = CSS; document.head.appendChild(st);
    }
    root.innerHTML = ""; root.className = (root.className ? root.className + " " : "") + "hn";
    var bpm = function () { return opts && opts.getBpm ? +opts.getBpm() : D.bpm; };

    /* ---- controls ---- */
    var bar1 = h("div", "hn-bar", root);
    var lblS = h("label", "", bar1, "Sound "); var sndEl = h("select", "", lblS);
    Object.keys(SOUNDS).forEach(function (k) { var o = h("option", "", sndEl, SOUNDS[k].label); o.value = k; });
    var lblP = h("label", "", bar1, "Style "); var styEl = h("select", "", lblP);
    Object.keys(STYLES).forEach(function (k) { var o = h("option", "", styEl, STYLES[k].label); o.value = k; });
    var lblL = h("label", "", bar1); var loopEl = h("input", "", lblL); loopEl.type = "checkbox"; loopEl.checked = true;
    lblL.appendChild(document.createTextNode(" Loop"));
    var bar2 = h("div", "hn-bar", root);
    D.tracks.forEach(function (tr, i) { var b = h("button", "hn-btn", bar2, "\u25B6 " + tr.label); b.onclick = function () { play([i]); }; });
    if (D.tracks.length > 1) {
      var ab = h("button", "hn-btn", bar2, "\u25B6 Compare: A then B");
      ab.onclick = function () { play(D.tracks.map(function (_, i) { return i; })); };
    }
    var pauseBtn = h("button", "hn-btn sec", bar2, "\u23F8 Pause"); pauseBtn.disabled = true;
    var stopBtn = h("button", "hn-btn sec", bar2, "\u25A0 Stop");
    var cap = h("div", "hn-cap", root, "Press a play button. Sound, style and loop changes apply from the next repeat.");

    /* ---- map ---- */
    var svg = el("svg", {viewBox: "0 0 640 640"}); root.appendChild(svg);
    var edgeG = el("g", {}, svg), nodes = {};
    D.nodes.forEach(function (n) {
      var p = D.pos[n];
      var c = el("circle", {cx: p[0], cy: p[1], r: 14, "class": "hn-n"}, svg);
      var t = el("text", {x: p[0], y: p[1] + 3, "class": "hn-t"}, svg); t.textContent = n;
      nodes[n] = {c: c, t: t};
    });
    el("defs", {}, svg).innerHTML = '<marker id="hnar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0L10,5L0,10z" fill="context-stroke"/></marker>';
    h("div", "hn-leg", root, "Rings (outer to inner): major, minor, dom7, m7b5, maj7, min7. Angle = circle of fifths. Edge colour = how far the voices move: green smooth, amber moderate, red jarring.");

    function reset() { for (var n in nodes) { nodes[n].c.style.fill = ""; nodes[n].c.setAttribute("r", 14); nodes[n].t.style.fill = ""; } }
    function show(ti, active) {
      reset(); edgeG.innerHTML = "";
      var st = D.tracks[ti].steps;
      for (var k = 1; k < st.length; k++) {
        var a = D.pos[st[k - 1].chord], b = D.pos[st[k].chord], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1;
        var ln = el("line", {x1: a[0] + dx / L * 14, y1: a[1] + dy / L * 14, x2: b[0] - dx / L * 17, y2: b[1] - dy / L * 17,
                             "stroke-width": 3, "marker-end": "url(#hnar)", opacity: k <= active ? 1 : 0.4}, edgeG);
        ln.style.stroke = LEVEL[st[k].level];
      }
      st.forEach(function (s, k) {
        var n = nodes[s.chord];
        n.c.style.fill = k === 0 ? "var(--smooth,#22c55e)" : (k === st.length - 1 ? "var(--b,#3b82f6)" : "var(--mid,#f59e0b)");
        n.t.style.fill = "#fff";
        n.c.parentNode.appendChild(n.c); n.c.parentNode.appendChild(n.t);
      });
      if (active >= 0) { var an = nodes[st[active].chord]; an.c.style.fill = "var(--a,#f59e0b)"; an.c.setAttribute("r", 19); an.t.style.fill = "var(--onA,#111827)"; }
    }

    /* ---- audio ---- */
    var ctx = null, master = null, raf = null, events = [], ptr = 0, cycleEnd = 0, list = [], paused = false;

    function setPauseUI() { pauseBtn.textContent = paused ? "\u25B6 Resume" : "\u23F8 Pause"; pauseBtn.disabled = !ctx; }

    function note(m, t, len, vel, snd) {
      var f = 440 * Math.pow(2, (m - 69) / 12), peak = snd.gain * vel;
      var endT = Math.max(t + len, t + snd.attack + 0.005);
      var env = ctx.createGain();
      if (snd.filter) { var bq = ctx.createBiquadFilter(); bq.type = "lowpass"; bq.frequency.value = snd.filter; env.connect(bq); bq.connect(master); }
      else env.connect(master);
      env.gain.setValueAtTime(0, t);
      env.gain.linearRampToValueAtTime(peak, t + snd.attack);
      if (snd.decay) env.gain.setTargetAtTime(peak * snd.sustain, t + snd.attack, snd.decay);
      var te = endT - t, lvl = snd.decay ? peak * (snd.sustain + (1 - snd.sustain) * Math.exp(-(te - snd.attack) / snd.decay)) : peak;
      env.gain.setValueAtTime(lvl, endT);
      env.gain.linearRampToValueAtTime(0, endT + snd.release);
      snd.partials.forEach(function (p) {
        var o = ctx.createOscillator(), g = ctx.createGain();
        o.type = p[0]; o.frequency.value = f * p[1]; g.gain.value = p[2];
        o.connect(g); g.connect(env); o.start(t); o.stop(endT + snd.release + 0.05);
      });
    }

    function schedCycle(T) {                       // schedules one pass through the chosen tracks, returns its end time
      var beat = 60 / bpm() * D.beats, snd = SOUNDS[sndEl.value], sty = STYLES[styEl.value];
      list.forEach(function (ti) {
        D.tracks[ti].voicings.forEach(function (v, k) {
          events.push({t: T, ti: ti, k: k});
          sty.f(v, beat).forEach(function (n) { note(n.m, T + n.s, n.l, n.v, snd); });
          T += beat;
        });
        events.push({t: T, ti: ti, k: -1});
        T += 0.8;                                  // short silence between tracks and between repeats
      });
      return T;
    }

    function apply(e) {
      if (e.k < 0) { cap.innerHTML = "&nbsp;"; return; }
      var tr = D.tracks[e.ti], s = tr.steps[e.k];
      var info = e.k === 0 ? "start" : '<b style="color:' + LEVEL[s.level] + '">' + s.level + "</b>: voices moved " + s.vl + " semitones, " + s.shared + " shared notes";
      cap.innerHTML = "<b>" + tr.label + "</b> &middot; step " + (e.k + 1) + "/" + tr.steps.length + ': <b style="font-size:20px">' + s.chord + "</b> &nbsp; " + info;
      show(e.ti, e.k);
    }

    function tick() {
      if (!ctx) return;
      var now = ctx.currentTime;
      if (loopEl.checked && cycleEnd - now < 2) cycleEnd = schedCycle(cycleEnd);
      while (ptr < events.length && events[ptr].t <= now) { apply(events[ptr]); ptr++; }
      if (!loopEl.checked && now >= cycleEnd) { cap.textContent = "Done."; reset(); stopAll(); return; }
      raf = requestAnimationFrame(tick);
    }

    function stopAll() {
      if (raf) cancelAnimationFrame(raf);
      raf = null;
      if (ctx) { try { ctx.close(); } catch (e) {} }
      ctx = null; master = null; events = []; ptr = 0; paused = false; setPauseUI();
    }

    function play(l) {
      stopAll();
      list = l;
      var AC = window.AudioContext || window.webkitAudioContext;
      ctx = new AC();
      master = ctx.createDynamicsCompressor(); master.connect(ctx.destination);
      events = []; ptr = 0; paused = false;
      cycleEnd = schedCycle(ctx.currentTime + 0.15);
      setPauseUI();
      tick();
    }

    pauseBtn.onclick = function () {
      if (!ctx) return;
      if (paused) { ctx.resume(); paused = false; } else { ctx.suspend(); paused = true; }
      setPauseUI();
    };
    stopBtn.onclick = function () { stopAll(); cap.textContent = "Stopped."; };

    show(D.tracks.length - 1, -1);
    current = {stop: function () { stopAll(); }};
    return current;
  }

  window.HN = {mount: mount, SOUNDS: SOUNDS, STYLES: STYLES};
})();