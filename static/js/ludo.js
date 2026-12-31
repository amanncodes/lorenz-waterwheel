// Draws the board and the waterwheel die. The server owns the rules and results.
const socket = io("/ludo");
const $ = (id) => document.getElementById(id);
const NAMES = ["red", "yellow"];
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
  for (const [c, r, cls] of [[0, 0, "red"], [9, 9, "yellow"], [9, 0, "centre"], [0, 9, "centre"]]) {
    svg("rect", { x: c, y: r, width: 6, height: 6, class: cls, opacity: cls === "centre" ? 1 : 0.85 });
    svg("rect", { x: c + 1, y: r + 1, width: 4, height: 4, rx: 0.4, class: "centre" });
  }
  TRACK.forEach((cell, i) => {
    const owner = START.indexOf(i);
    square(cell, owner >= 0 ? NAMES[owner] : [8, 13, 21, 34, 39, 47].includes(i) ? "safe" : "");
    if ([8, 13, 21, 34, 39, 47].includes(i)) {
      svg("text", { x: cell[0] + 0.5, y: cell[1] + 0.72, class: "star" }).textContent = "★";
    }
  });
  HOME_COLUMN.forEach((cells, p) => cells.forEach((cell) => square(cell, NAMES[p])));
  svg("rect", { x: 6, y: 6, width: 3, height: 3, class: "centre" });
  svg("polygon", { points: "6,6 7.5,7.5 6,9", class: "red" });
  svg("polygon", { points: "9,6 7.5,7.5 9,9", class: "yellow" });
}
drawBoard();

const pieces = NAMES.map((name, player) => BASE_SPOTS[player].map((_, token) => {
  const el = svg("circle", { r: 0.36, class: `token ${name}` });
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
  if (progress === 56) return [FINISHED[player][0], FINISHED[player][1] - 0.6 + token * 0.4];
  const [c, r] = progress <= 50
    ? TRACK[(START[player] + progress) % 52]
    : HOME_COLUMN[player][progress - 51];
  return [c + 0.5, r + 0.5];
}

let game = null;
let spinning = false;

function render(state) {
  game = state;
  // Tokens sharing a square are nudged apart so each can be clicked.
  const seen = {};
  state.tokens.forEach((list, player) => list.forEach((progress, token) => {
    let [x, y] = position(player, token, progress);
    const key = `${x},${y}`;
    const n = seen[key] = (seen[key] ?? -1) + 1;
    x += n * 0.18; y -= n * 0.18;
    const el = pieces[player][token];
    el.setAttribute("cx", x);
    el.setAttribute("cy", y);
    const movable = player === state.turn && state.movable.includes(token);
    el.classList.toggle("movable", movable);
    el.setAttribute("tabindex", movable ? "0" : "-1");
    el.setAttribute("aria-label", `${NAMES[player]} token ${token + 1}${movable ? ", can move" : ""}`);
    if (movable) board.appendChild(el); // keep clickable tokens on top
  }));
  $("message").textContent = state.message;
  $("message").style.color = state.turn === 0 ? "#ff5d6c" : "#ffc83d";
  $("spin").disabled = !state.canRoll || spinning;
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

// ---------- path of the spin ----------
const trace = $("trace");
const pen = trace.getContext("2d");

function drawTrace(path, upto) {
  const px = (i) => trace.width / 2 + path.x[i] * 7;
  const py = (i) => trace.height - path.z[i] * 5;
  pen.clearRect(0, 0, trace.width, trace.height);
  pen.strokeStyle = "#4f8cff";
  pen.lineWidth = 1.5;
  pen.beginPath();
  for (let i = 0; i <= upto; i++) pen[i ? "lineTo" : "moveTo"](px(i), py(i));
  pen.stroke();
  pen.fillStyle = "#5eead4";
  pen.beginPath();
  pen.arc(px(upto), py(upto), 5, 0, 2 * Math.PI);
  pen.fill();
}

const rolls = [];
function animate({ face, path, state }) {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const start = performance.now();
  const last = path.angle.length - 1;
  const frame = (now) => {
    const share = reduced ? 1 : Math.min(1, (now - start) / (SPIN_SECONDS * 1000));
    // Ease out: fast at first, slow enough at the end to read the pointer.
    const at = (1 - (1 - share) ** 2) * last;
    const i = Math.min(last - 1, Math.floor(at));
    angle = path.angle[i] + (path.angle[i + 1] - path.angle[i]) * (at - i);
    drawWheel();
    drawTrace(path, Math.round(at));
    if (share < 1) return requestAnimationFrame(frame);
    spinning = false;
    rolls.unshift(`${NAMES[game.turn]} ${face}`); // game is still the old state
    $("history").textContent = rolls.slice(0, 8).join(", ");
    render(state);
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
$("new-game").addEventListener("click", () => {
  if (spinning || !confirm("Start a new game? The current one will be lost.")) return;
  rolls.length = 0;
  $("history").textContent = "none";
  socket.emit("new_game");
});

socket.on("connect", () => { $("status").textContent = "Live"; spinning = false; });
socket.on("disconnect", () => { $("status").textContent = "Disconnected"; $("spin").disabled = true; });
socket.on("connect_error", () => { $("status").textContent = "Server busy or unreachable"; });
socket.on("state", render);
socket.on("rolled", animate);
drawWheel();
