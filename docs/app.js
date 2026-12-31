(async () => {
const $ = i => document.getElementById(i), M = window.MOON.meta;
const { nx, ny, cell, hours: H } = M, N = nx * ny, half = Math.ceil(H / 2);
const say = t => { $("say").textContent = t; };

// ---- load -------------------------------------------------------------------
const load = name => new Promise((ok, no) => {
  const s = document.createElement("script");
  s.src = `data/${name}.js`; s.onload = ok; s.onerror = () => no(new Error(name)); document.head.append(s);
}).then(async () => {
  const raw = Uint8Array.from(atob(window.MOON[name]), c => c.charCodeAt(0));
  delete window.MOON[name];
  return new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
});
const read = (all, site, h) => { const b = all[site * half + (h >> 1)]; return (h & 1 ? b >> 4 : b & 15) / 15; };
let height, slope, hits, now;                 // now: sunlight at the panel height on show
const made = {};                               // panel heights loaded so far
try {
  if (!window.THREE) throw new Error("the 3D library");
  height = new Uint16Array((await load("height")).buffer); slope = await load("slope"); hits = await load("hits");
  now = await sunlight("sun", p => say(`Loading ${H} hours of sunlight: ${p}%`));
} catch (e) { say(`Couldn’t load ${e.message}. Check your connection and reload the page.`); return; }
const sunAt = (site, h) => read(now.all, site, h);

// Fetch one panel height and total up every site. Only the first height loads with the page;
// the other waits until someone asks for it.
async function sunlight(id, progress) {
  if (made[id]) return made[id];
  const all = new Uint8Array(N * half), share = new Float32Array(N), dark = new Uint16Array(N);
  for (let i = 0, at = 0; i < M.parts; i++) {
    progress(Math.round(100 * i / M.parts));
    const p = await load(id + i); all.set(p, at); at += p.length;
  }
  for (let s = 0; s < N; s++) {
    let sum = 0, run = 0, best = 0;
    for (let h = 0; h < H; h++) {
      const v = read(all, s, h); sum += v;
      run = v < DARK_BELOW ? run + 1 : 0; if (run > best) best = run;
    }
    share[s] = sum / H; dark[s] = best;
  }
  return made[id] = { id, all, share, dark, m: M.panels[id] };
}
const info = (s, d = now) => ({ sun: d.share[s], dark: d.dark[s], slope: slope[s] / 4, hits: hits[s] });

// ---- 3D ridge -------------------------------------------------------------------
const stage = $("stage"), W = nx * cell, D = ny * cell;
const gl = new THREE.WebGLRenderer({ antialias: true });
gl.setPixelRatio(Math.min(devicePixelRatio, 2)); gl.outputColorSpace = THREE.LinearSRGBColorSpace;
gl.domElement.tabIndex = 0; gl.domElement.setAttribute("aria-label", "3D view of the ridge. Arrow keys move the panels.");
stage.prepend(gl.domElement);
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(38, 1, 50, 60000);
scene.background = new THREE.Color(0x071f27);
const geo = new THREE.PlaneGeometry(W - cell, D - cell, nx - 1, ny - 1); geo.rotateX(-Math.PI / 2);
const pos = geo.attributes.position;
for (let s = 0; s < N; s++) pos.setY(s, height[s] / 10);
geo.computeVertexNormals(); geo.computeBoundingSphere();
const px = new Uint8Array(N * 4), tex = new THREE.DataTexture(px, nx, ny);
tex.magFilter = tex.minFilter = THREE.LinearFilter; tex.flipY = false;
const uv = geo.attributes.uv; for (let s = 0; s < N; s++) uv.setXY(s, (s % nx + .5) / nx, ((s / nx | 0) + .5) / ny);
const ground = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: tex })); scene.add(ground);
const pin = new THREE.Group(), blue = new THREE.MeshBasicMaterial({ color: 0x7cc0ff, side: THREE.DoubleSide });
const pole = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 230), blue); pole.position.y = 115;
const sail = new THREE.Mesh(new THREE.PlaneGeometry(210, 130), blue); sail.position.y = 270; pin.add(pole, sail); pin.visible = false; scene.add(pin);
const star = new THREE.Mesh(new THREE.SphereGeometry(150, 24, 16), new THREE.MeshBasicMaterial({ color: 0xfffaf0 })); scene.add(star);
const rad = Math.PI / 180, dir = (a, r) => [Math.sin(a * rad) * r, -Math.cos(a * rad) * r];   // grid bearing to x,z
const labels = [["Toward Shackleton crater", 73], ["Toward de Gerlache crater", 292]].map(([t, a]) => {
  const e = document.createElement("div"); e.className = "lab"; e.textContent = t; stage.append(e);
  const [x, z] = dir(a, 3700); return [e, new THREE.Vector3(x, 1100, z)];
});
const clock = Object.assign(document.createElement("p"), { id: "clock" }); stage.append(clock);
const views = Object.assign(document.createElement("div"), { id: "views" });
views.innerHTML = '<button id="vNow" aria-pressed="true">Shadows now</button><button id="vSum" aria-pressed="false">Month total</button>'; stage.append(views);

let hour = 0, site = -1, total = false, playing = false, tries = [], turn = 205, tilt = 32, dist = 7700, dirty = true;
// plain arrays: reading them is far quicker than asking the geometry point by point
const nor = geo.attributes.normal.array;
function paint() {
  const [lx, lz] = dir(M.az[hour], 1), top = 0.75;
  for (let s = 0; s < N; s++) {
    const rise = nor[s * 3 + 1], form = 0.7 + 0.3 * Math.max(-1, Math.min(1, (nor[s * 3] * lx + nor[s * 3 + 2] * lz) * 2.2));
    const i = s * 4;
    if (total) {                                   // dark brown to pale cream by share of the month
      const v = Math.min(1, now.share[s] / top), g = 0.7 + 0.3 * (nor[s * 3] * -.7 + nor[s * 3 + 2] * -.7 + rise);
      px[i] = Math.min(255, (40 + 235 * v) * g); px[i + 1] = Math.min(255, (34 + 222 * v ** 1.15) * g); px[i + 2] = Math.min(255, (34 + 172 * v ** 1.5) * g);
    } else {
      const v = 50 + 75 * (nor[s * 3] * -.7 + nor[s * 3 + 2] * -.7) + sunAt(s, hour) * 205 * form;   // faint fixed relief in shadow, for reading the map
      const c = Math.max(16, Math.min(255, v)); px[i] = c; px[i + 1] = c * .975; px[i + 2] = c * .94;
    }
    px[i + 3] = 255;
  }
  tex.needsUpdate = true;
  const [x, z] = dir(M.az[hour], 7600); star.position.set(x, 1000 + 7600 * Math.tan(M.el[hour] * rad), z);
  sail.rotation.y = Math.atan2(lx, lz);
  const when = new Date(Date.parse(M.start) + hour * 36e5);
  clock.textContent = `Day ${(hour / 24 | 0) + 1} of 30, ${when.toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" })}`;
  $("hour").setAttribute("aria-valuetext", clock.textContent); dirty = true;
}
function draw() {
  const w = stage.clientWidth, h = stage.clientHeight;
  const c = gl.domElement; if (c.dataset.s !== w + "," + h) { gl.setSize(w, h); c.dataset.s = w + "," + h; cam.aspect = w / h; cam.updateProjectionMatrix(); }
  const d = dist * Math.max(1, 1.25 / Math.sqrt(cam.aspect)), t = tilt * rad, a = turn * rad;
  cam.position.set(Math.sin(a) * Math.cos(t) * d, 700 + Math.sin(t) * d, -Math.cos(a) * Math.cos(t) * d); cam.lookAt(0, 700, 0);
  gl.render(scene, cam);
  for (const [e, p] of labels) {
    const q = p.clone().project(cam), x = (q.x + 1) / 2 * w, y = (1 - q.y) / 2 * h, lw = e.offsetWidth;
    e.hidden = q.z > 1 || y < 44 || y > h - 70;
    e.style.transform = `translate(${Math.max(8, Math.min(w - lw - 8, x - lw / 2))}px,${y}px)`;
  }
}
// ---- hour strip -----------------------------------------------------------------
function strip() {
  const c = $("bars"), w = c.clientWidth, h = 56, r = devicePixelRatio; c.width = w * r; c.height = h * r;
  const g = c.getContext("2d"); g.scale(r, r); g.fillStyle = "#0a3642"; g.fillRect(0, 0, w, h);
  if (site >= 0) { g.fillStyle = "#efd595"; for (let i = 0; i < H; i++) { const v = sunAt(site, i); if (v) g.fillRect(i / H * w, h - v * h, w / H + .4, v * h); } }
  g.fillStyle = "#7cc0ff"; g.fillRect(Math.min(w - 3, hour / (H - 1) * w - 1), 0, 3, h);
}
// ---- choosing a site --------------------------------------------------------------
const pct = v => Math.round(v * 100) + "%", days = h => (h / 24).toFixed(1) + " days";
function show(s) {
  site = s; const i = info(s);
  const put = (id, big, small) => { $(id).textContent = big; $(id).append(Object.assign(document.createElement("small"), { textContent: small })); };
  put("nSun", pct(i.sun), `${Math.round(i.sun * H)} of ${H} hours' worth`);
  put("nDark", days(i.dark), `${i.dark} hours in a row`);
  put("nSlope", i.slope.toFixed(0) + "°", i.slope <= MAX_SLOPE ? `Within the ${MAX_SLOPE}° limit` : `Too steep for the ${MAX_SLOPE}° limit`);
  put("nHits", `${i.hits} of 16`, "5 m squares here with a laser reading");
  pin.position.set(pos.getX(s), pos.getY(s), pos.getZ(s)); pin.visible = true; strip(); dirty = true;
}
function place(s, name) {
  show(s); $("reveal").disabled = false;
  if (!tries.some(t => t.s === s && t.at === now)) {
    const same = tries.find(t => t.s === s);                    // same spot at the other height keeps its name
    tries.push({ s, at: now, mine: same ? same.mine : !name, name: name || same?.name || "Site " + (new Set(tries.filter(t => t.mine).map(t => t.name)).size + 1) });
  }
  list();
}
function list() {
  $("tries").innerHTML = `<table><thead><tr><th>Site</th><th>Panels</th><th>Sun</th><th>Longest dark</th><th>Slope</th></tr></thead><tbody>${tries.slice(-6).map(t => { const i = info(t.s, t.at);
    return `<tr><td><button data-n="${tries.indexOf(t)}">${t.name}</button></td><td>${t.at.m} m</td><td>${pct(i.sun)}</td><td>${days(i.dark)}</td><td>${i.slope.toFixed(0)}°</td></tr>`; }).join("")}</tbody></table>`;
}
$("tries").onclick = e => { const b = e.target.closest("button"); if (!b) return; const t = tries[+b.dataset.n]; use(t.at); show(t.s); };
$("reveal").onclick = () => {
  const mine = info(site); let b = -1, B;
  for (let s = 0; s < N; s++) { const i = info(s); if (i.slope <= MAX_SLOPE && (b < 0 || better(i, B))) { b = s; B = i; } }
  const from = site; place(b, "Computer’s pick");
  const km = Math.hypot(b % nx - from % nx, (b / nx | 0) - (from / nx | 0)) * cell / 1000;
  $("answer").textContent = from === b ? !tries.find(t => t.s === b).mine ? `This is still the computer’s pick with panels at ${now.m} m.` : "You found it. No buildable site here ranks higher under the current rule."
    : `The computer’s pick is ${km.toFixed(1)} km from yours. Its longest dark stretch is ${days(B.dark)}, against your ${days(mine.dark)}, and it gets ${pct(B.sun)} of the month’s sunlight, against your ${pct(mine.sun)}.`;
};
const ray = new THREE.Raycaster();
function hit(e) {
  const r = gl.domElement.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2), cam);
  const p = ray.intersectObject(ground)[0]?.point; if (!p) return;
  const c = Math.round((p.x + (W - cell) / 2) / cell), q = Math.round((p.z + (D - cell) / 2) / cell);
  place(Math.max(0, Math.min(ny - 1, q)) * nx + Math.max(0, Math.min(nx - 1, c)));
}
// ---- looking around ------------------------------------------------------------------
const el = gl.domElement, ptr = new Map(); let moved = 0, pinch = 0;
const zoom = f => { dist = Math.max(1800, Math.min(16000, dist * f)); dirty = true; };
el.onpointerdown = e => { if (!ptr.size) moved = 0; ptr.set(e.pointerId, e); el.setPointerCapture(e.pointerId); pinch = 0; };
el.onpointermove = e => {
  const p = ptr.get(e.pointerId); if (!p) return;
  const dx = e.clientX - p.clientX, dy = e.clientY - p.clientY; ptr.set(e.pointerId, e); moved += Math.abs(dx) + Math.abs(dy);
  if (ptr.size === 2) { const [a, b] = [...ptr.values()], g = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY); if (pinch) zoom(pinch / g); pinch = g; moved = 99; return; }
  if (moved > 6) { turn -= dx * .3; tilt = Math.max(8, Math.min(85, tilt + dy * .25)); dirty = true; }
};
el.onpointerup = e => { const one = ptr.size === 1; ptr.delete(e.pointerId); if (one && moved <= 6) hit(e); };
el.onpointercancel = e => ptr.delete(e.pointerId);
el.addEventListener("wheel", e => { e.preventDefault(); zoom(Math.exp(e.deltaY * .001)); }, { passive: false });
el.onkeydown = e => {
  const m = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (!m) return; e.preventDefault();
  if (site < 0) return place((ny >> 1) * nx + (nx >> 1));
  // turn the key press into the grid direction nearest to it on screen
  const a = turn * rad, x = -m[0] * Math.cos(a) + m[1] * Math.sin(a), z = -m[0] * Math.sin(a) - m[1] * Math.cos(a);
  const c = site % nx + (Math.abs(x) >= Math.abs(z) ? Math.sign(x) : 0), q = (site / nx | 0) + (Math.abs(z) > Math.abs(x) ? Math.sign(z) : 0);
  if (c >= 0 && c < nx && q >= 0 && q < ny) { const last = tries.at(-1); if (last?.mine && last.s === site && last.at === now) tries.pop(); place(q * nx + c); }
};
// ---- time ------------------------------------------------------------------------------
const setHour = h => { hour = h; $("hour").value = h; paint(); strip(); };
const run = on => { playing = on; $("play").textContent = on ? "Pause" : "Play"; };
$("play").onclick = () => { if (!playing && hour >= H - 1) setHour(0); if (total) mode(false); last = performance.now(); run(!playing); };
$("hour").oninput = e => { run(false); setHour(+e.target.value); };
const mode = t => { total = t; $("vNow").setAttribute("aria-pressed", !t); $("vSum").setAttribute("aria-pressed", t); if (t) run(false); paint(); };
$("vNow").onclick = () => mode(false); $("vSum").onclick = () => mode(true);
// ---- panel height ------------------------------------------------------------------------
function use(d) {
  now = d; $("h2m").setAttribute("aria-pressed", d.id === "sun"); $("h10m").setAttribute("aria-pressed", d.id === "tall");
  $("aH").textContent = d.m; $("answer").textContent = ""; pole.scale.y = d.id === "tall" ? 1.8 : 1;
  pole.position.y = 115 * pole.scale.y; sail.position.y = 230 * pole.scale.y + 40; paint(); strip();
}
let busy = false;
async function raise(id) {
  if (busy || now.id === id) return;
  busy = true; run(false);
  try {
    const d = await sunlight(id, p => { $("hsay").textContent = `Loading: ${p}%`; });
    $("hsay").textContent = ""; use(d); if (site >= 0) place(site);
  } catch { $("hsay").textContent = "Couldn’t load that height. Check your connection and try again."; }
  busy = false;
}
$("h2m").onclick = () => raise("sun"); $("h10m").onclick = () => raise("tall");
let last = 0;
function tick(t) {
  if (playing && t - last > 50) {                  // 20 hours a second; skip hours rather than slow down
    const n = Math.min(12, Math.round((t - last) / 50)); last = t;
    if (hour >= H - 1) run(false); else setHour(Math.min(H - 1, hour + n));
  }
  if (dirty) { dirty = false; draw(); }
  requestAnimationFrame(tick);
}
const sized = new ResizeObserver(() => { dirty = true; strip(); }); sized.observe(stage);
$("aH").textContent = now.m; $("yr").textContent = M.start.slice(0, 4);
$("aD").textContent = DARK_BELOW === .5 ? "half" : pct(DARK_BELOW);
$("say").remove(); $("play").disabled = $("h2m").disabled = $("h10m").disabled = false; setHour(0); requestAnimationFrame(tick);
})();
