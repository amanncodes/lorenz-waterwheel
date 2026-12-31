// Live charts. Incoming points are buffered and drawn about 10 times a second.
const Charts = (() => {
  const MAX_POINTS = 3000;
  const COLORS = ["#2563eb", "#059669", "#7c3aed", "#0891b2", "#4d7c0f"]; // one per spin
  const METHODS = {
    sindy: { name: "SINDy", color: "#ea580c", dash: "dash" },
    esn: { name: "Network", color: "#dc2626", dash: "dot" },
  };
  const config = { responsive: true, displaylogo: false };
  const margin = { l: 40, r: 10, t: 10, b: 36 };
  let pending = null;
  let segment = null;
  let segments = 0; // live traces come first, forecast traces after them
  let holding3d = false;

  const emptyBuffer = () => ({ t: [], x: [], y: [], z: [] });

  function clear() {
    pending = emptyBuffer();
    segment = null;
    segments = 0;
    for (const key of Object.keys(METHODS)) Plotly.purge(`chart-${key}`);
    Plotly.react("chart-x", [], {
      margin, showlegend: false, uirevision: "keep",
      xaxis: { title: "time" }, yaxis: { title: "x", range: [-32, 32] },
    }, config);
    Plotly.react("chart-3d", [], {
      margin: { l: 0, r: 0, t: 0, b: 0 }, showlegend: false, uirevision: "keep",
      scene: {
        aspectmode: "cube",
        xaxis: { title: "x" }, yaxis: { title: "y" }, zaxis: { title: "z" },
      },
    }, config);
  }

  function add(batch) {
    if (batch.segment !== segment) {
      flush();
      segment = batch.segment;
      const color = COLORS[segment % COLORS.length];
      removeForecasts();
      Plotly.addTraces("chart-x", {
        x: [], y: [], mode: "lines", name: "true", line: { color, width: 2 },
      });
      if (segment > 0) {
        // Mark the moment of the spin.
        Plotly.relayout("chart-x", {
          shapes: [...(document.getElementById("chart-x").layout.shapes || []).slice(-10), {
            type: "line", x0: batch.t[0], x1: batch.t[0], y0: 0, y1: 1, yref: "paper",
            line: { color, width: 2, dash: "dash" },
          }],
        });
      }
      Plotly.addTraces("chart-3d", {
        type: "scatter3d", mode: "lines", x: [], y: [], z: [], line: { color, width: 3 },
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
    Plotly.extendTraces(chartX, { x: [pending.t], y: [pending.x] }, [live], MAX_POINTS);
    if (!holding3d) {
      Plotly.extendTraces(chart3d, { x: [pending.x], y: [pending.y], z: [pending.z] },
        [live], MAX_POINTS);
    }
    const now = pending.t[pending.t.length - 1];
    Plotly.relayout(chartX, { "xaxis.range": [Math.max(0, now - 8), Math.max(22, now + 14)] });
    // Drop old segments so the browser stays responsive.
    while (segments > 4) {
      Plotly.deleteTraces(chartX, 0);
      Plotly.deleteTraces(chart3d, 0);
      segments -= 1;
    }
    pending = emptyBuffer();
  }

  function removeForecasts() {
    for (const key of Object.keys(METHODS)) Plotly.purge(`chart-${key}`);
    const chart = document.getElementById("chart-x");
    while (chart.data.length > segments) Plotly.deleteTraces(chart, chart.data.length - 1);
  }

  // Overlay both forecasts on x, and draw each against the truth in 3D.
  function forecast(result) {
    flush();
    removeForecasts();
    const times = result.truth.x.map((_, i) => result.t0 + i * result.dt);
    for (const [key, style] of Object.entries(METHODS)) {
      const line = { color: style.color, dash: style.dash, width: 2 };
      Plotly.addTraces("chart-x", { x: times, y: result[key].x, mode: "lines", name: style.name, line });
      // Show a little past the point of failure; longer paths become a tangle.
      const end = Math.min(times.length, Math.round((result[key].valid + 3) / result.dt));
      const path = (data, look) => ({
        type: "scatter3d", mode: "lines", line: look,
        x: data.x.slice(0, end), y: data.y.slice(0, end), z: data.z.slice(0, end),
      });
      Plotly.react(`chart-${key}`,
        [path(result.truth, { color: "#94a3b8", width: 6 }), path(result[key], { color: style.color, width: 3 })],
        { margin: { l: 0, r: 0, t: 0, b: 0 }, showlegend: false, uirevision: "keep",
          scene: { aspectmode: "cube" } }, config);
    }
  }

  // Stop redrawing the 3D chart while it is being rotated.
  const el3d = document.getElementById("chart-3d");
  el3d.addEventListener("pointerdown", () => { holding3d = true; }, true);
  window.addEventListener("pointerup", () => { holding3d = false; });
  window.addEventListener("pointercancel", () => { holding3d = false; });

  clear();
  setInterval(flush, 100);
  return { add, clear, forecast, clearForecast: removeForecasts };
})();
