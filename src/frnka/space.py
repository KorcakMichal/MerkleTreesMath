"""3D pohled: vrchol (d, j, h) je bod v prostoru, stromy sdílejí jeden prostor.

x = pozice j, y = úroveň d (kořen nahoře), z = hodnota h.
Dva vrcholy se stejným (d, j, h) jsou jeden bod, takže spojení stromů je vidět
jako body, kde se stromy potkají (červený kroužek). Bez externích knihoven.
"""

import html
import json
import tempfile
import webbrowser
from pathlib import Path

from frnka.combine import walk
from frnka.vizual import _CSS

_PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><title>frnka 3D</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>__CSS__
canvas{display:block;width:100%;height:72vh;border:1px solid var(--line);
border-radius:10px;background:var(--card);cursor:grab;touch-action:none}
canvas.drag{cursor:grabbing}
.bar{display:flex;gap:12px;align-items:center;margin:0 0 12px;flex-wrap:wrap}
.bar button{font:inherit;padding:4px 14px;border-radius:8px;cursor:pointer;
border:1px solid var(--line);background:var(--card);color:var(--fg)}
#tip{position:fixed;pointer-events:none;padding:4px 8px;border-radius:6px;font-size:12px;
background:var(--fg);color:var(--bg);display:none;white-space:pre}
.legend i{display:inline-block;width:12px;height:12px;border-radius:50%;vertical-align:-1px}
</style></head><body>
<p class="legend" id="legend"></p>
<div class="bar"><button id="prev">&#9664;</button><b id="title"></b>
<button id="next">&#9654;</button>
<span class="legend" style="margin:0">šipky &larr; &rarr; = listování, tažení = otáčení,
kolečko = zoom, dvojklik = reset pohledu</span></div>
<canvas id="c"></canvas><div id="tip"></div>
<script>
const DATA = __DATA__;
const T = DATA.trees, n = T.length, D = DATA.D, H = DATA.H, W = 2 ** D, YS = 4, DIST = 60;
const cv = document.getElementById('c'), ctx = cv.getContext('2d');
const tip = document.getElementById('tip');
let active = 0, yaw = -0.55, pitch = 0.3, zoom = 1, view = null, drawn = [];
const color = i => `hsl(${Math.round(140 + 360 * i / n) % 360},70%,55%)`;
document.getElementById('legend').innerHTML = T.map((t, i) =>
  `<span><i style="background:${color(i)}"></i> ${t.name}</span>`).join(' &nbsp; ') +
  '<br>Osy: x = pozice <b>j</b>, y = úroveň <b>d</b>, z = hodnota <b>h</b> (λ = ' + DATA.lam +
  ', tedy ' + H + ' míst). Červený kroužek = vrchol, který mají víc stromů společný.' +
  (DATA.links ? '<br><b style="color:var(--hot)">Oblouky</b> = dvojice vrcholů z různých stromů na stejné pozici (d, j): ' +
    'tam může dojít ke kolizi (stejné h s p = 1/' + 2 ** DATA.lam + '). Dvojic: <b>' + DATA.pairs +
    '</b> (z toho už splynulo ' + DATA.merged + '), očekávaný počet kolizí = ' + DATA.pairs + '/' + 2 ** DATA.lam +
    ' = <b>' + (DATA.pairs / 2 ** DATA.lam).toFixed(3) + '</b>' +
    (DATA.leaf != null ? '. Listy (d=' + DATA.leaf + ') se nepočítají, symboly ze Σ volí útočník.' : '.') : '');

// kde který vrchol leží a kolik stromů ho sdílí
const keyOf = (d, j, h) => d + ',' + j + ',' + h;
const owners = new Map(), used = new Set();
T.forEach((t, i) => t.nodes.forEach(([d, j, h]) => {
  const k = keyOf(d, j, h);
  if (!owners.has(k)) owners.set(k, new Set());
  owners.get(k).add(i);
  used.add(d + ',' + j);
}));

const P = (d, j, h) => [(j - 0.5) / 2 ** d * W - W / 2, (D / 2 - d) * YS, h - (H - 1) / 2];
function proj(p) {
  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const x1 = p[0] * cy + p[2] * sy, z1 = -p[0] * sy + p[2] * cy;
  const y2 = p[1] * cp - z1 * sp, z2 = p[1] * sp + z1 * cp;
  const k = DIST / (DIST - z2);
  return [view.cx + view.S * k * x1, view.cy - view.S * k * y2, z2, k];
}
const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

function draw() {
  const dpr = window.devicePixelRatio || 1, w = cv.clientWidth, h = cv.clientHeight;
  if (cv.width !== w * dpr || cv.height !== h * dpr) { cv.width = w * dpr; cv.height = h * dpr; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  view = { cx: w / 2, cy: h / 2, S: zoom * Math.min(w / (W * 1.5), h / (D * YS * 1.9)) };
  const fg = css('--fg'), muted = css('--muted'), line = css('--line');
  ctx.font = '12px system-ui'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';

  // rámeček (kvádr) a popisky os
  const x0 = -W / 2, x1 = W / 2, y0 = -D * YS / 2, y1 = D * YS / 2, z0 = -(H - 1) / 2, z1 = (H - 1) / 2;
  const c = [];
  for (const x of [x0, x1]) for (const y of [y0, y1]) for (const z of [z0, z1]) c.push([x, y, z]);
  const edgesBox = [[0,1],[2,3],[4,5],[6,7],[0,2],[1,3],[4,6],[5,7],[0,4],[1,5],[2,6],[3,7]];
  ctx.strokeStyle = line; ctx.lineWidth = 1;
  for (const [a, b] of edgesBox) {
    const A = proj(c[a]), B = proj(c[b]);
    ctx.beginPath(); ctx.moveTo(A[0], A[1]); ctx.lineTo(B[0], B[1]); ctx.stroke();
  }
  ctx.fillStyle = muted;
  const lab = (p, s) => { const q = proj(p); ctx.fillText(s, q[0], q[1]); };
  lab([x1 + 1.2, y0, z0], 'j →'); lab([x0 - 1.2, y1 + 0.8, z0], 'd ↓'); lab([x0, y0 - 1, z1 + 1], 'h →');
  lab([x0, y0 - 1, z0 - 0.8], 'h=0'); lab([x0, y0 - 1, z1 + 2.2], 'h=' + (H - 1));
  for (let d = 0; d <= D; d++) lab([x0 - 1.5, (D / 2 - d) * YS, z0], 'd=' + d);

  // svazky: pro každou použitou pozici čára přes všech H míst
  ctx.strokeStyle = line;
  used.forEach(k => {
    const [d, j] = k.split(',').map(Number);
    const A = proj(P(d, j, 0)), B = proj(P(d, j, H - 1));
    ctx.beginPath(); ctx.moveTo(A[0], A[1]); ctx.lineTo(B[0], B[1]); ctx.stroke();
    for (let hh = 0; hh < H; hh++) {
      const q = proj(P(d, j, hh));
      ctx.fillStyle = line; ctx.fillRect(q[0] - 1, q[1] - 1, 2, 2);
    }
  });

  // kolizní oblouky: dvojice vrcholů různých stromů na stejné pozici (d, j)
  if (DATA.links) {
    ctx.strokeStyle = css('--hot');
    DATA.links.forEach(([ia, ka, ib, kb], m) => {
      const A = P(...T[ia].nodes[ka]), B = P(...T[ib].nodes[kb]);
      const dh = Math.abs(A[2] - B[2]), side = m % 2 ? 1 : -1;
      const C = [(A[0] + B[0]) / 2 + side * (0.25 + 0.12 * dh), (A[1] + B[1]) / 2, (A[2] + B[2]) / 2];
      const hit = ia === active || ib === active;
      ctx.globalAlpha = hit ? 0.8 : 0.15; ctx.lineWidth = hit ? 1.5 : 1;
      ctx.beginPath();
      for (let s = 0; s <= 16; s++) {
        const t = s / 16, u = 1 - t, q = proj([0, 1, 2].map(a => u * u * A[a] + 2 * u * t * C[a] + t * t * B[a]));
        s ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]);
      }
      ctx.stroke();
    });
    ctx.globalAlpha = 1;
  }

  // hrany: nejdřív neaktivní stromy, nakonec aktivní
  const pc = T.map(t => t.nodes.map(([d, j, h]) => proj(P(d, j, h))));
  const order = [...T.keys()].filter(i => i !== active).concat([active]);
  for (const i of order) {
    ctx.strokeStyle = color(i); ctx.globalAlpha = i === active ? 0.95 : 0.22;
    ctx.lineWidth = i === active ? 2 : 1;
    ctx.beginPath();
    for (const [a, b] of T[i].edges) { ctx.moveTo(pc[i][a][0], pc[i][a][1]); ctx.lineTo(pc[i][b][0], pc[i][b][1]); }
    ctx.stroke();
  }
  ctx.globalAlpha = 1;

  // vrcholy od nejvzdálenějších
  const nodes = [];
  T.forEach((t, i) => t.nodes.forEach((nd, k) => nodes.push({ i, nd, p: pc[i][k] })));
  nodes.sort((a, b) => a.p[2] - b.p[2]);
  drawn = [];
  for (const o of nodes) {
    const r = Math.max(4, Math.min(13, 0.4 * view.S * o.p[3]));
    const own = owners.get(keyOf(...o.nd));
    ctx.globalAlpha = o.i === active ? 1 : 0.3;
    ctx.fillStyle = color(o.i);
    ctx.beginPath(); ctx.arc(o.p[0], o.p[1], r, 0, 7); ctx.fill();
    ctx.strokeStyle = fg; ctx.lineWidth = 1; ctx.stroke();
    if (own.size > 1) {
      ctx.globalAlpha = own.has(active) ? 1 : 0.35;
      ctx.strokeStyle = css('--hot'); ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(o.p[0], o.p[1], r + 3, 0, 7); ctx.stroke();
    }
    ctx.globalAlpha = o.i === active ? 1 : 0.5;
    if (r >= 7) { ctx.fillStyle = fg; ctx.font = Math.round(r * 1.1) + 'px system-ui'; ctx.fillText(o.nd[1], o.p[0], o.p[1]); }
    drawn.push({ x: o.p[0], y: o.p[1], r, nd: o.nd, i: o.i });
  }
  ctx.globalAlpha = 1;
  document.getElementById('title').textContent = (active + 1) + '/' + n + ': ' + T[active].name + ' (zvýrazněný)';
}
function setActive(k) { active = (k + n) % n; draw(); }
document.getElementById('prev').onclick = () => setActive(active - 1);
document.getElementById('next').onclick = () => setActive(active + 1);
addEventListener('keydown', e => {
  if (e.key === 'ArrowRight' || e.key === 'ArrowDown') setActive(active + 1);
  if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') setActive(active - 1);
});
let drag = null;
cv.addEventListener('pointerdown', e => { drag = [e.clientX, e.clientY]; cv.setPointerCapture(e.pointerId); cv.classList.add('drag'); });
cv.addEventListener('pointerup', () => { drag = null; cv.classList.remove('drag'); });
cv.addEventListener('pointermove', e => {
  if (drag) {
    yaw += (e.clientX - drag[0]) * 0.008;
    pitch = Math.max(-1.45, Math.min(1.45, pitch + (e.clientY - drag[1]) * 0.008));
    drag = [e.clientX, e.clientY]; tip.style.display = 'none'; draw(); return;
  }
  const rect = cv.getBoundingClientRect(), mx = e.clientX - rect.left, my = e.clientY - rect.top;
  let best = null, bd = 1e9;
  for (const o of drawn) {
    const d = Math.hypot(o.x - mx, o.y - my);
    if (d < o.r + 4 && d <= bd) { bd = d; best = o; }   // při shodě vyhrává bližší k divákovi
  }
  if (!best) { tip.style.display = 'none'; return; }
  const own = [...owners.get(keyOf(...best.nd))].map(i => T[i].name);
  tip.textContent = 'd=' + best.nd[0] + ', j=' + best.nd[1] + ', h=' + best.nd[2] +
    '\nstromy: ' + own.join(', ') + (own.length > 1 ? '\n(společný vrchol)' : '');
  tip.style.left = e.clientX + 12 + 'px'; tip.style.top = e.clientY + 12 + 'px'; tip.style.display = 'block';
});
cv.addEventListener('wheel', e => { e.preventDefault(); zoom *= Math.exp(-e.deltaY * 0.001); draw(); }, { passive: false });
cv.addEventListener('dblclick', () => { yaw = -0.55; pitch = 0.3; zoom = 1; draw(); });
addEventListener('resize', draw);
draw();
</script></body></html>"""


def _collision_links(trees, leaf_depth=None):
    """Všechny dvojice vrcholů z různých stromů na stejné pozici (d, j).

    Jen ty se můžou srazit: stejné h mají s pravděpodobností 1/2^lam. Uvnitř
    jednoho stromu mají vrcholy na stejné pozici různá h, takže se nepárují.
    Vrací oblouky [strom_a, vrchol_a, strom_b, vrchol_b] (bez dvojic, které už
    mají stejné h a jsou jeden bod), počet všech dvojic a kolik už splynulo.
    """
    by_pos = {}
    for i, t in enumerate(trees):
        for k, (d, j, h) in enumerate(t["nodes"]):
            if d != leaf_depth:
                by_pos.setdefault((d, j), []).append((i, k, h))
    links, pairs, merged = [], 0, 0
    for group in by_pos.values():
        for a in range(len(group)):
            for b in range(a + 1, len(group)):
                (ia, ka, ha), (ib, kb, hb) = group[a], group[b]
                if ia == ib:
                    continue
                pairs += 1
                if ha == hb:
                    merged += 1
                else:
                    links.append([ia, ka, ib, kb])
    return {"links": links, "pairs": pairs, "merged": merged, "leaf": leaf_depth}


def show_collisions(trees, lam, names=None, leaf_depth=None, path=None, open_browser=True) -> str:
    """3D pohled jako show_space, navíc oblouky mezi všemi vrcholy, kde může
    dojít ke kolizi (různé stromy, stejná pozice (d, j)). Listy na úrovni
    leaf_depth se vynechají."""
    return show_space(trees, lam, names, path, open_browser,
                      collisions=True, leaf_depth=leaf_depth)


def show_space(trees, lam, names=None, path=None, open_browser=True,
               collisions=False, leaf_depth=None) -> str:
    """Uloží interaktivní 3D HTML (x=j, y=d, z=h) a otevře ho v prohlížeči.

    Stromy musí mít v poli h hodnoty z rozsahu 0 .. max(2^lam, |Σ|) - 1,
    viz combine.assign_h. collisions=True přidá kolizní oblouky.
    """
    n = len(trees)
    names = names or [f"strom {k}" for k in range(n)]
    data = {"lam": lam, "trees": []}
    top_h = 0
    top_d = 0
    for t, name in zip(trees, names):
        nodes = list(walk(t))
        idx = {id(v): i for i, v in enumerate(nodes)}
        edges = [[idx[id(v)], idx[id(c)]] for v in nodes for c in v.L + v.R]
        top_h = max(top_h, max(v.h for v in nodes))
        top_d = max(top_d, max(v.depth for v in nodes))
        data["trees"].append({
            "name": html.escape(name),
            "nodes": [[v.depth, v.index, v.h] for v in nodes],
            "edges": edges,
        })
    data["H"] = max(2**lam, top_h + 1)
    data["D"] = top_d
    if collisions:
        data.update(_collision_links(data["trees"], leaf_depth))
    page = _PAGE.replace("__CSS__", _CSS).replace("__DATA__", json.dumps(data))
    default = "frnka_collisions.html" if collisions else "frnka_space.html"
    target = Path(path) if path else Path(tempfile.gettempdir()) / default
    target.write_text(page, encoding="utf-8")
    if open_browser:
        webbrowser.open(target.resolve().as_uri())
    return str(target)
