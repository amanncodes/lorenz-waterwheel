// Draws the board and the waterwheel die. The server owns the rules and results.
const socket = io("/ludo");
const $ = (id) => document.getElementById(id);
const START = [0, 26];
const SPIN_SECONDS = 3.5;

// The 52 track squares as [column, row], clockwise from red's start.
const range = (a, b) => Array.from({ length: Math.abs(b - a) + 1 }, (_, i) => a + i * Math.sign(b - a || 1));
const TRACK = [
  ...range(1, 5).map((c) => [c, 6]), ...range(5, 0).map((r) => [6, r]), [7, 0],
  ...range(0, 5).map((r) => [8, r]), ...range(9, 14).map((c) => [c, 6]), [14, 7],
  ...range(14, 9).map((c) => [c, 8]), ...range(9, 14).map((r) => [8, r]), [7, 14],
  ...range(14, 9).map((r) => [6, r]), ...range(5, 0).map((c) => [c, 8]), [0, 7], [0, 6],
];
const HOME_COLUMN = [range(1, 5).map((c) => [c, 7]), range(13, 9).map((c) => [c, 7])];
const BASE_SPOTS = [
  [[2, 2], [4, 2], [2, 4], [4, 4]],
  [[11, 11], [13, 11], [11, 13], [13, 13]],
];
const FINISHED = [[6.45, 7.5], [8.55, 7.5]];

// ---------- board ----------
const board = $("board");
function svg(tag, attrs, parent = board) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
  parent.appendChild(el);
  return el;
}

function square([c, r], cls) {
  svg("rect", { x: c, y: r, width: 1, height: 1, class: `square ${cls}` });
}

function drawBoard() {
  for (const [c, r, cls] of [[0, 0, "fill-p0"], [9, 9, "fill-p1"], [9, 0, "centre"], [0, 9, "centre"]]) {
    svg("rect", { x: c, y: r, width: 6, height: 6, class: cls, opacity: cls === "centre" ? 1 : 0.85 });
    svg("rect", { x: c + 1, y: r + 1, width: 4, height: 4, rx: 0.4, class: "centre" });
  }
  TRACK.forEach((cell, i) => {
    const owner = START.indexOf(i);
    const starred = [8, 13, 21, 34, 39, 47].includes(i);
    square(cell, owner >= 0 ? `fill-p${owner}` : starred ? "safe" : "");
    if (starred) {
      svg("text", { x: cell[0] + 0.5, y: cell[1] + 0.72, class: "star" }).textContent = "★";
    }
  });
  HOME_COLUMN.forEach((cells, p) => cells.forEach((cell) => square(cell, `fill-p${p}`)));
  svg("rect", { x: 6, y: 6, width: 3, height: 3, class: "centre" });
  svg("polygon", { points: "6,6 7.5,7.5 6,9", class: "fill-p0" });
  svg("polygon", { points: "9,6 7.5,7.5 9,9", class: "fill-p1" });
}
drawBoard();

const pieces = BASE_SPOTS.map((spots, player) => spots.map((_, token) => {
  const el = svg("circle", { r: 0.34, class: `token fill-p${player}` });
  const choose = () => {
    if (el.classList.contains("movable")) socket.emit("move", { token });
  };
  el.addEventListener("click", choose);
  el.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") { event.preventDefault(); choose(); }
  });
  return el;
}));

function position(player, token, progress) {
  if (progress < 0) return BASE_SPOTS[player][token];
  if (progress === 56) return FINISHED[player];
  const [c, r] = progress <= 50
    ? TRACK[(START[player] + progress) % 52]
    : HOME_COLUMN[player][progress - 51];
  return [c + 0.5, r + 0.5];
}

let game = null;
let spinning = false;

// Size every token from how many share its spot, so none spills over its tile.
function fit(count, index) {
  const columns = Math.ceil(Math.sqrt(count));
  const rows = Math.ceil(count / columns);
  const cell = 0.9 / columns;
  return {
    r: Math.min(0.34, cell * 0.4),
    dx: ((index % columns) - (columns - 1) / 2) * cell,
    dy: (Math.floor(index / columns) - (rows - 1) / 2) * cell,
  };
}

function render(state) {
  game = state;
  state.colors.forEach((color, player) => {
    const value = getComputedStyle(document.querySelector(`.swatch.${color}`)).getPropertyValue("--c");
    document.documentElement.style.setProperty(`--p${player}`, value);
    $(`name-${player}`).textContent = state.names[player];
  });
  const groups = new Map();
  state.tokens.forEach((list, player) => list.forEach((progress, token) => {
    const [x, y] = position(player, token, progress);
    const key = `${x},${y}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push({ player, token, x, y });
  }));
  for (const group of groups.values()) {
    group.forEach(({ player, token, x, y }, index) => {
      const { r, dx, dy } = fit(group.length, index);
      const el = pieces[player][token];
      el.setAttribute("cx", x + dx);
      el.setAttribute("cy", y + dy);
      el.setAttribute("r", r);
      el.style.strokeWidth = r * 0.3;
      const movable = player === state.turn && state.movable.includes(token);
      el.classList.toggle("movable", movable);
      el.classList.toggle("home", state.tokens[player][token] === 56);
      el.setAttribute("tabindex", movable ? "0" : "-1");
      el.setAttribute("aria-label",
        `${state.names[player]} token ${token + 1}${movable ? ", can move" : ""}`);
      if (!movable && document.activeElement === el) el.blur();
      if (movable) board.appendChild(el); // keep clickable tokens on top
    });
  }
  $("message").textContent = state.message;
  $("message").style.color = `var(--p${state.turn})`;
  $("spin").disabled = !state.canRoll || spinning;
}

// ---------- animations ----------
const reducedMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

function burst([x, y], player, rings) {
  if (reducedMotion()) return;
  for (let i = 0; i < rings; i++) {
    const ring = svg("circle", { cx: x, cy: y, r: 0.2, class: "burst" });
    ring.style.stroke = i % 2 ? "#fff" : `var(--p${player})`;
    ring.animate(
      [{ r: "0.2px", opacity: 1, strokeWidth: "0.25px" }, { r: "1.5px", opacity: 0, strokeWidth: "0.03px" }],
      { duration: 700, delay: i * 140, easing: "ease-out", fill: "both" },
    ).onfinish = () => ring.remove();
  }
}

function celebrate(events) {
  for (const event of events) {
    const el = event.token === undefined ? null : pieces[event.player][event.token];
    if (event.type === "capture") {
      // A burst where it was caught, then a slow slide back to base.
      const [c, r] = TRACK[event.square];
      burst([c + 0.5, r + 0.5], 1 - event.player, 3);
      el.classList.add("captured");
      setTimeout(() => el.classList.remove("captured"), 800);
    } else if (event.type === "home") {
      burst(FINISHED[event.player], event.player, 4);
    } else if (event.type === "win") {
      showVictory(event.player);
    }
  }
}

let confettiFrame = 0;
function showVictory(player) {
  $("victory").hidden = false;
  $("victory-text").textContent = `${game.names[player]} wins!`;
  $("victory-text").style.color = `var(--p${player})`;
  $("again").focus();
  if (reducedMotion()) return;
  const canvas = $("confetti");
  const paint = canvas.getContext("2d");
  canvas.width = innerWidth;
  canvas.height = innerHeight;
  const colors = [getComputedStyle(document.documentElement).getPropertyValue(`--p${player}`), "#5eead4", "#fff"];
  const bits = Array.from({ length: 160 }, (_, i) => ({
    x: Math.random() * canvas.width, y: -Math.random() * canvas.height,
    speed: 2 + Math.random() * 3, spin: Math.random() * 6, color: colors[i % colors.length],
  }));
  const fall = () => {
    paint.clearRect(0, 0, canvas.width, canvas.height);
    for (const bit of bits) {
      bit.y = (bit.y + bit.speed) % canvas.height;
      bit.spin += 0.1;
      paint.fillStyle = bit.color;
      paint.fillRect(bit.x + Math.sin(bit.spin) * 12, bit.y, 8, 4 + 4 * Math.abs(Math.sin(bit.spin)));
    }
    confettiFrame = requestAnimationFrame(fall);
  };
  fall();
}
function hideVictory() {
  cancelAnimationFrame(confettiFrame);
  $("victory").hidden = true;
}

// ---------- wheel die ----------
const wheel = $("wheel");
const ctx = wheel.getContext("2d");
let angle = 0;
let drag = null;

function drawWheel() {
  const c = wheel.width / 2, radius = c - 30;
  const slice = Math.PI / 3;
  ctx.clearRect(0, 0, wheel.width, wheel.height);
  for (let i = 0; i < 6; i++) {
    const from = angle + i * slice - Math.PI / 2;
    ctx.beginPath();
    ctx.moveTo(c, c);
    ctx.arc(c, c, radius, from, from + slice);
    ctx.fillStyle = i % 2 ? "#1a2238" : "#263154";
    ctx.fill();
    ctx.strokeStyle = "#5eead4";
    ctx.lineWidth = 2;
    ctx.stroke();
    const mid = from + slice / 2;
    ctx.fillStyle = "#e6ebf7";
    ctx.font = "700 44px 'Space Grotesk', sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(i + 1, c + Math.cos(mid) * radius * 0.65, c + Math.sin(mid) * radius * 0.65);
  }
  ctx.fillStyle = "#ff4d9d"; // pointer
  ctx.beginPath();
  ctx.moveTo(c - 16, 4);
  ctx.lineTo(c + 16, 4);
  ctx.lineTo(c, 40);
  ctx.fill();
}

// ---------- spin paths: current and previous for each player ----------
let paths = [[null, null], [null, null]];

function drawPath(player, age, path, upto) {
  const canvas = $(`path-${player}-${age}`);
  const pen = canvas.getContext("2d");
  pen.clearRect(0, 0, canvas.width, canvas.height);
  if (!path) return;
  // Each box scales to its own path, so big spins are never clipped.
  const reach = Math.max(...path.x.map(Math.abs), 1);
  const low = Math.min(...path.z), high = Math.max(...path.z);
  const px = (i) => canvas.width / 2 + (path.x[i] / reach) * (canvas.width / 2 - 10);
  const py = (i) => canvas.height - 10 - ((path.z[i] - low) / (high - low || 1)) * (canvas.height - 20);
  pen.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue(`--p${player}`);
  pen.globalAlpha = age ? 0.5 : 1;
  pen.lineWidth = 1.5;
  pen.beginPath();
  for (let i = 0; i <= upto; i++) pen[i ? "lineTo" : "moveTo"](px(i), py(i));
  pen.stroke();
  pen.fillStyle = "#fff";
  pen.beginPath();
  pen.arc(px(upto), py(upto), 4, 0, 2 * Math.PI);
  pen.fill();
}

function drawPaths() {
  paths.forEach((pair, player) => pair.forEach((path, age) => {
    drawPath(player, age, path, path ? path.x.length - 1 : 0);
  }));
}

const rolls = [];
function animate({ face, path, state }) {
  const player = game.turn; // `game` is still the state before this roll
  paths[player] = [path, paths[player][0]];
  drawPath(player, 1, paths[player][1], paths[player][1] ? paths[player][1].x.length - 1 : 0);
  const run = runId;
  const start = performance.now();
  const last = path.angle.length - 1;
  const frame = (now) => {
    if (run !== runId) return; // a new game or reconnect cancelled this spin
    const share = reducedMotion() ? 1 : Math.min(1, (now - start) / (SPIN_SECONDS * 1000));
    // Ease out: fast at first, slow enough at the end to read the pointer.
    const at = (1 - (1 - share) ** 2) * last;
    const i = Math.max(0, Math.min(last - 1, Math.floor(at)));
    angle = path.angle[i] + (path.angle[i + 1] - path.angle[i]) * (at - i);
    drawWheel();
    drawPath(player, 0, path, Math.max(0, Math.round(at)));
    if (share < 1) return requestAnimationFrame(frame);
    spinning = false;
    rolls.unshift(`${game.names[player]} ${face}`);
    $("history").textContent = rolls.slice(0, 6).join(", ");
    render(state);
    celebrate(state.events);
  };
  requestAnimationFrame(frame);
}

function spin(value) {
  if (!game || !game.canRoll || spinning) return;
  spinning = true;
  $("spin").disabled = true;
  $("message").textContent = "Spinning…";
  socket.emit("roll", { spin: value });
}

function pointerAngle(event) {
  const box = wheel.getBoundingClientRect();
  return Math.atan2(event.clientX - box.left - box.width / 2, -(event.clientY - box.top - box.height / 2));
}
wheel.addEventListener("pointerdown", (event) => {
  if (!game || !game.canRoll || spinning) return;
  wheel.setPointerCapture(event.pointerId);
  drag = { last: pointerAngle(event), samples: [] };
});
wheel.addEventListener("pointermove", (event) => {
  if (!drag) return;
  const now = pointerAngle(event);
  const delta = Math.atan2(Math.sin(now - drag.last), Math.cos(now - drag.last));
  drag.last = now;
  angle += delta;
  drag.samples.push({ time: performance.now(), delta });
  drawWheel();
});
wheel.addEventListener("pointerup", () => {
  if (!drag) return;
  const cutoff = performance.now() - 120;
  const turned = drag.samples.filter((s) => s.time >= cutoff).reduce((sum, s) => sum + s.delta, 0);
  drag = null;
  if (Math.abs(turned) > 0.05) spin(turned * 40);
});
wheel.addEventListener("pointercancel", () => { drag = null; });

const randomSpin = () => (Math.random() < 0.5 ? -1 : 1) * (10 + Math.random() * 15);
$("spin").addEventListener("click", () => spin(randomSpin()));
wheel.addEventListener("keydown", (event) => {
  if (event.key === "Enter" || event.key === " ") { event.preventDefault(); spin(randomSpin()); }
});
// ---------- names and colours ----------
const setup = $("setup");
let players = null; // chosen once, then reused after a reconnect
let runId = 0;

function stored() {
  try { return JSON.parse(localStorage.getItem("ludo-players")); } catch { return null; }
}

function chosen() {
  return [0, 1].map((i) => ({
    name: $(`input-name-${i}`).value,
    color: document.querySelector(`input[name="color-${i}"]:checked`).value,
  }));
}

// A colour taken by one player cannot be picked by the other.
function lockColors() {
  const taken = chosen().map((p) => p.color);
  for (const player of [0, 1]) {
    for (const input of document.querySelectorAll(`input[name="color-${player}"]`)) {
      input.disabled = input.value === taken[1 - player];
    }
  }
}

function openSetup() {
  const previous = players || stored() || [{ name: "", color: "red" }, { name: "", color: "yellow" }];
  previous.forEach(({ name, color }, i) => {
    $(`input-name-${i}`).value = name;
    const input = document.querySelector(`input[name="color-${i}"][value="${CSS.escape(color)}"]`)
      || document.querySelectorAll(`input[name="color-${i}"]`)[i];
    input.checked = true;
  });
  lockColors();
  $("cancel").hidden = !players;
  setup.showModal();
}

function newGame() {
  runId += 1;
  spinning = false;
  hideVictory();
  rolls.length = 0;
  paths = [[null, null], [null, null]];
  $("history").textContent = "none";
  drawPaths();
  socket.emit("new_game", { players });
}

setup.addEventListener("change", lockColors);
setup.addEventListener("cancel", (event) => { if (!players) event.preventDefault(); });
$("setup-form").addEventListener("submit", () => {
  players = chosen();
  try { localStorage.setItem("ludo-players", JSON.stringify(players)); } catch { /* not saved */ }
  newGame();
});
$("cancel").addEventListener("click", () => setup.close());
$("new-game").addEventListener("click", openSetup);
$("again").addEventListener("click", () => { hideVictory(); openSetup(); });

socket.on("connect", () => {
  $("status").textContent = "Live";
  // The server starts a blank game for each connection.
  if (players) newGame(); else if (!setup.open) openSetup();
});
socket.on("disconnect", () => { $("status").textContent = "Disconnected"; $("spin").disabled = true; });
socket.on("connect_error", () => { $("status").textContent = "Server busy or unreachable"; });
socket.on("state", (state) => {
  render(state);
  celebrate(state.events);
});
socket.on("rolled", animate);
drawWheel();
