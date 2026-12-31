// Reveals each score only when the live wheel reaches the point of failure.
const Scoreboard = (() => {
  const el = (id) => document.getElementById(id);
  let result = null;
  let done = false;

  function show(name, ly, units) {
    el(`${name}-ly`).textContent = ly;
    el(`${name}-units`).textContent = units;
  }

  function clear() {
    result = null;
    done = false;
    for (const name of ["sindy", "esn"]) show(name, "–", "–");
  }

  function start(forecast) {
    result = forecast;
    done = false;
  }

  function update(batch) {
    el("warmup").textContent = batch.warmup < 1
      ? `Warming up… ${Math.floor(batch.warmup * 100)}%`
      : "Warm-up complete.";
    if (batch.warmup < 1 && result) clear(); // a spin cancels the forecast
    el("forecast-now").disabled = batch.warmup < 1;
    if (!result || done) return;
    const elapsed = batch.t[batch.t.length - 1] - result.t0;
    done = true;
    for (const name of ["sindy", "esn"]) {
      const score = result[name];
      if (elapsed < score.valid) {
        done = false;
        show(name, "still holding…", elapsed.toFixed(1));
      } else {
        const more = score.held ? "more than " : "";
        show(name, more + score.lyapunov_times.toFixed(1), more + score.valid.toFixed(1));
      }
    }
  }

  return { update, start, clear };
})();
