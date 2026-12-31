// Live charts. Incoming points are buffered and drawn about 10 times a second.
const Charts = (() => {
  // Time axis: the live point moves right until HEAD of the width, then the
  // axis compresses. After HISTORY time units it scrolls instead.
  const HEAD = 0.75;
  const MIN_SPAN = 12;
  const HISTORY = 30;
  const POINTS_X = 6500; // enough for HISTORY at dt = 0.005
  const POINTS_3D = 3000;
  const MAX_SEGMENTS = 12;

  const COLORS = ["#4f8cff", "#22d3ee", "#a78bfa", "#4ade80", "#e2e8f0"]; // one per spin
  const METHODS = {
    sindy: { name: "SINDy", color: "#ff9f1c", width: 3 },
    esn: { name: "Network", color: "#ff4d9d", width: 1.8 }, // thinner, so both show
  };
  const config = { responsive: true, displaylogo: false };
  const base = {
    paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: "#8b95b2", family: "Inter, sans-serif", size: 11 },
    showlegend: false, uirevision: "keep",
  };
  const axis = { gridcolor: "#222b44", zerolinecolor: "#3a4569" };
  const axis3d = (title) => ({ ...axis, title, showbackground: false });
  // Default view looks down the x axis: y runs left to right, z points up.
  const scene = (distance) => ({
    aspectmode: "cube",
    camera: { eye: { x: distance, y: 0.12, z: 0.18 }, up: { x: 0, y: 0, z: 1 } },
    xaxis: axis3d("x"), yaxis: axis3d("y"), zaxis: axis3d("z"),
  });
  const layout3d = (distance) => ({ ...base, margin: { l: 0, r: 0, t: 0, b: 0 }, scene: scene(distance) });

  let pending = null;
  let segment = null;
  let segments = 0; // live traces come first, forecast traces after them
  let holding3d = false;

  const emptyBuffer = () => ({ t: [], x: [], y: [], z: [] });

  function clear() {
    pending = emptyBuffer();
    segment = null;
    segments = 0;
    for (const key of Object.keys(METHODS)) Plotly.react(`chart-${key}`, [], layout3d(1.7), config);
    Plotly.react("chart-x", [], {
      ...base, margin: { l: 40, r: 10, t: 6, b: 28 },
      xaxis: { ...axis, title: { text: "time", standoff: 2 }, range: [0, MIN_SPAN] },
      yaxis: { ...axis, title: "x", range: [-32, 32] },
      shapes: [],
    }, config);
    Plotly.react("chart-3d", [], layout3d(1.6), config);
  }

  function removeForecasts() {
    for (const key of Object.keys(METHODS)) Plotly.react(`chart-${key}`, [], layout3d(1.7), config);
    const chart = document.getElementById("chart-x");
    while (chart.data.length > segments) Plotly.deleteTraces(chart, chart.data.length - 1);
  }

  function add(batch) {
    if (batch.segment !== segment) {
      flush();
      segment = batch.segment;
      const color = COLORS[segment % COLORS.length];
      removeForecasts();
      // The true line is a wide, soft band so forecasts stay visible on top of it.
      // It goes before the forecast traces, which were just removed.
      Plotly.addTraces("chart-x", {
        x: [], y: [], mode: "lines", name: "True", opacity: 0.65, line: { color, width: 6 },
      });
      if (segment > 0) {
        // Mark the moment of the spin.
        Plotly.relayout("chart-x", {
          shapes: [...(document.getElementById("chart-x").layout.shapes || []).slice(-10), {
            type: "line", x0: batch.t[0], x1: batch.t[0], y0: 0, y1: 1, yref: "paper",
            line: { color, width: 1, dash: "dot" },
          }],
        });
      }
      Plotly.addTraces("chart-3d", {
        type: "scatter3d", mode: "lines", x: [], y: [], z: [], line: { color, width: 4 },
      });
      segments += 1;
    }
    for (const key of ["t", "x", "y", "z"]) pending[key].push(...batch[key]);
  }

  function flush() {
    if (segment === null || pending.t.length === 0) return;
    const chartX = document.getElementById("chart-x");
    const chart3d = document.getElementById("chart-3d");
    const live = segments - 1;
    Plotly.extendTraces(chartX, { x: [pending.t], y: [pending.x] }, [live], POINTS_X);
    if (!holding3d) {
      Plotly.extendTraces(chart3d, { x: [pending.x], y: [pending.y], z: [pending.z] },
        [live], POINTS_3D);
    }
    const now = pending.t[pending.t.length - 1];
    const start = Math.max(0, now - HISTORY);
    Plotly.relayout(chartX, { "xaxis.range": [start, start + Math.max(MIN_SPAN, (now - start) / HEAD)] });
    // Drop old segments so the browser stays responsive.
    while (segments > MAX_SEGMENTS) {
      Plotly.deleteTraces(chartX, 0);
      Plotly.deleteTraces(chart3d, 0);
      segments -= 1;
    }
    pending = emptyBuffer();
  }

  // Overlay both forecasts on x, and draw each against the truth in 3D.
  function forecast(result) {
    flush();
    removeForecasts();
    const times = result.truth.x.map((_, i) => result.t0 + i * result.dt);
    for (const [key, style] of Object.entries(METHODS)) {
      const line = { color: style.color, width: style.width };
      Plotly.addTraces("chart-x", { x: times, y: result[key].x, mode: "lines", name: style.name, line });
      // Show a little past the point of failure; longer paths become a tangle.
      const end = Math.min(times.length, Math.round((result[key].valid + 3) / result.dt));
      const path = (data, look) => ({
        type: "scatter3d", mode: "lines", line: look,
        x: data.x.slice(0, end), y: data.y.slice(0, end), z: data.z.slice(0, end),
      });
      Plotly.react(`chart-${key}`,
        [path(result.truth, { color: "#7c88ad", width: 7 }), path(result[key], { color: style.color, width: 3 })],
        layout3d(1.7), config);
    }
  }

  // Stop redrawing the 3D chart while it is being rotated.
  const el3d = document.getElementById("chart-3d");
  el3d.addEventListener("pointerdown", () => { holding3d = true; }, true);
  window.addEventListener("pointerup", () => { holding3d = false; });
  window.addEventListener("pointercancel", () => { holding3d = false; });

  clear();
  // Keep every chart fitted to its panel.
  const fit = new ResizeObserver((entries) => {
    for (const { target } of entries) if (target.data) Plotly.Plots.resize(target);
  });
  document.querySelectorAll(".chart").forEach((el) => fit.observe(el));
  setInterval(flush, 100);
  return { add, clear, forecast, clearForecast: removeForecasts };
})();
