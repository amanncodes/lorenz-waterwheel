// Live charts. Incoming points are buffered and drawn about 10 times a second.
const Charts = (() => {
  const MAX_POINTS = 3000;
  const COLORS = ["#2563eb", "#059669", "#7c3aed", "#0891b2", "#4d7c0f", "#be185d"];
  const config = { responsive: true, displaylogo: false };
  const margin = { l: 40, r: 10, t: 10, b: 36 };
  let pending = null;
  let segment = null;
  let holding3d = false;

  const emptyBuffer = () => ({ t: [], x: [], y: [], z: [] });

  function clear() {
    pending = emptyBuffer();
    segment = null;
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
    }
    for (const key of ["t", "x", "y", "z"]) pending[key].push(...batch[key]);
  }

  function flush() {
    if (segment === null || pending.t.length === 0) return;
    const chartX = document.getElementById("chart-x");
    const chart3d = document.getElementById("chart-3d");
    const last = (chart) => chart.data.length - 1;
    Plotly.extendTraces(chartX, { x: [pending.t], y: [pending.x] }, [last(chartX)], MAX_POINTS);
    if (!holding3d) {
      Plotly.extendTraces(chart3d, { x: [pending.x], y: [pending.y], z: [pending.z] },
        [last(chart3d)], MAX_POINTS);
    }
    const now = pending.t[pending.t.length - 1];
    Plotly.relayout(chartX, { "xaxis.range": [Math.max(0, now - 15), Math.max(20, now + 5)] });
    // Drop old segments so the browser stays responsive.
    for (const chart of [chartX, chart3d]) {
      while (chart.data.length > 4) Plotly.deleteTraces(chart, 0);
    }
    pending = emptyBuffer();
  }

  // Stop redrawing the 3D chart while it is being rotated.
  const el3d = document.getElementById("chart-3d");
  el3d.addEventListener("pointerdown", () => { holding3d = true; }, true);
  window.addEventListener("pointerup", () => { holding3d = false; });
  window.addEventListener("pointercancel", () => { holding3d = false; });

  clear();
  setInterval(flush, 100);
  return { add, clear };
})();
