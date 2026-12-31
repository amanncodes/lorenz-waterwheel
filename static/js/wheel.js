// Draws the wheel and turns drags, buttons and arrow keys into spin values.
const Wheel = (() => {
  const canvas = document.getElementById("wheel");
  const ctx = canvas.getContext("2d");
  const SCALE = 0.35; // radians turned per unit of x per unit of simulated time
  const BUTTON_SPIN = 15;
  const CUPS = 12;
  let angle = 0;
  let state = { t: 0, x: 0, y: 0, z: 28 };
  let drag = null;
  let spinHandler = () => {};

  function draw() {
    const { width, height } = canvas;
    const cx = width / 2, cy = height / 2, radius = width * 0.4;
    ctx.clearRect(0, 0, width, height);
    ctx.strokeStyle = "#4b5779";
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, 2 * Math.PI);
    ctx.stroke();
    for (let i = 0; i < CUPS; i++) {
      const a = angle + (i * 2 * Math.PI) / CUPS; // measured clockwise from the top
      const px = cx + radius * Math.sin(a), py = cy - radius * Math.cos(a);
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(px, py);
      ctx.stroke();
      // Illustration only: y shifts water left or right, z shifts it up or down.
      const fill = Math.min(1, Math.max(0,
        0.45 + (state.y * Math.sin(a) + (28 - state.z) * Math.cos(a)) / 60));
      ctx.fillStyle = "#1a2238";
      ctx.fillRect(px - 14, py - 14, 28, 28);
      ctx.fillStyle = "#22d3ee";
      ctx.fillRect(px - 14, py + 14 - 28 * fill, 28, 28 * fill);
      ctx.strokeRect(px - 14, py - 14, 28, 28);
    }
    ctx.fillStyle = "#5eead4";
    ctx.beginPath();
    ctx.arc(cx, cy, 8, 0, 2 * Math.PI);
    ctx.fill();
  }

  function update(batch) {
    const last = batch.t.length - 1;
    const t = batch.t[last];
    if (!drag) angle += batch.x[last] * Math.max(0, t - state.t) * SCALE;
    state = { t, x: batch.x[last], y: batch.y[last], z: batch.z[last] };
    draw();
  }

  function reset() {
    angle = 0;
    state = { t: 0, x: 0, y: 0, z: 28 };
    draw();
  }

  function pointerAngle(event) {
    const box = canvas.getBoundingClientRect();
    return Math.atan2(event.clientX - box.left - box.width / 2,
      -(event.clientY - box.top - box.height / 2));
  }

  canvas.addEventListener("pointerdown", (event) => {
    canvas.setPointerCapture(event.pointerId);
    drag = { last: pointerAngle(event), samples: [] };
  });
  canvas.addEventListener("pointermove", (event) => {
    if (!drag) return;
    const now = pointerAngle(event);
    // Shortest turn between two angles, so crossing the bottom does not jump.
    const delta = Math.atan2(Math.sin(now - drag.last), Math.cos(now - drag.last));
    drag.last = now;
    angle += delta;
    drag.samples.push({ time: performance.now(), delta });
    draw();
  });
  canvas.addEventListener("pointerup", () => {
    if (!drag) return;
    // Release speed over the last 100 ms of the drag.
    const cutoff = performance.now() - 100;
    const turned = drag.samples.filter((s) => s.time >= cutoff)
      .reduce((sum, s) => sum + s.delta, 0);
    const moved = drag.samples.length > 0;
    drag = null;
    if (moved) spinHandler(Math.max(-30, Math.min(30, turned / 0.1 / SCALE / 0.6)));
  });
  canvas.addEventListener("pointercancel", () => { drag = null; });

  canvas.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      spinHandler(event.key === "ArrowLeft" ? -BUTTON_SPIN : BUTTON_SPIN);
    }
  });
  document.getElementById("spin-left").addEventListener("click", () => spinHandler(-BUTTON_SPIN));
  document.getElementById("spin-right").addEventListener("click", () => spinHandler(BUTTON_SPIN));

  draw();
  return { update, reset, onSpin: (handler) => { spinHandler = handler; } };
})();
