// Connects the server's messages to the charts and buttons.
const socket = io();
const statusEl = document.getElementById("status");
const pauseButton = document.getElementById("pause");
let paused = false;

function setPaused(value) {
  paused = value;
  pauseButton.textContent = paused ? "Resume" : "Pause";
  socket.emit("control", { action: paused ? "pause" : "resume" });
}

socket.on("connect", () => {
  statusEl.textContent = "Live";
  paused = false;
  pauseButton.textContent = "Pause";
  Charts.clear();
  Scoreboard.clear();
  // A new connection starts at 0% on the server, so restore the choice.
  noiseSelect.dispatchEvent(new Event("change"));
});
socket.on("disconnect", () => { statusEl.textContent = "Disconnected"; });
socket.on("connect_error", () => { statusEl.textContent = "Server busy or unreachable"; });
socket.on("state", (batch) => {
  Charts.add(batch);
  Wheel.update(batch);
  Scoreboard.update(batch);
});
socket.on("forecast", (result) => {
  Charts.forecast(result);
  Scoreboard.start(result);
});
socket.on("cleared", () => {
  Charts.clear();
  Wheel.reset();
  Scoreboard.clear();
});

Wheel.onSpin((value) => socket.emit("spin", { value }));

const noiseSelect = document.getElementById("noise");
noiseSelect.addEventListener("change", () => {
  Charts.clearForecast();
  Scoreboard.clear();
  socket.emit("noise", { level: Number(noiseSelect.value) });
});
function renderMath(el) {
  katex.render(el.dataset.tex, el, {
    displayMode: !("inline" in el.dataset), throwOnError: false,
  });
}
document.querySelectorAll(".math").forEach((el) => { if (el.dataset.tex) renderMath(el); });
socket.on("equations", ({ tex }) => {
  const found = document.getElementById("found");
  found.dataset.tex = tex;
  renderMath(found);
});

document.getElementById("forecast-now").addEventListener("click", () => {
  socket.emit("forecast_now");
});
pauseButton.addEventListener("click", () => setPaused(!paused));
document.getElementById("reset").addEventListener("click", () => {
  socket.emit("control", { action: "reset" });
});

// Pause while the tab is hidden, and resume only if we were the ones who paused.
let autoPaused = false;
document.addEventListener("visibilitychange", () => {
  if (document.hidden && !paused) {
    autoPaused = true;
    setPaused(true);
  } else if (!document.hidden && autoPaused) {
    autoPaused = false;
    setPaused(false);
  }
});
