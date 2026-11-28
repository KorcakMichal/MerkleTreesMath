"""Textová vizualizace stromu z Node (bez závislostí).

Použití v graph.py:

    from frnka.vizual import show
    show(root)
"""


def _label(node) -> str:
    return f"[d={node.depth} j={node.index} h={node.h}]"


def render(node, label=_label) -> str:
    """Vrátí strom jako text. Děti jsou označené větví L / R."""
    lines = [label(node)]

    def walk(n, prefix: str) -> None:
        children = [("L", c) for c in n.L] + [("R", c) for c in n.R]
        for pos, (side, child) in enumerate(children):
            last = pos == len(children) - 1
            lines.append(f"{prefix}{'└── ' if last else '├── '}{side} {label(child)}")
            walk(child, prefix + ("    " if last else "│   "))

    walk(node, "")
    return "\n".join(lines)


def show(node, label=_label) -> None:
    import sys

    try:  # Windows konzole často není UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print(render(node, label))


# --- grafická vizualizace (SVG v HTML, bez závislostí) ----------------------

_XS, _YS, _R, _PAD, _GUTTER = 46, 76, 18, 24, 44

_CSS = """
:root{color-scheme:light dark;--bg:#fafaf9;--card:#fff;--fg:#1c1917;--muted:#78716c;
--line:#e7e5e4;--L:#2563eb;--R:#ea580c;--node:#f5f5f4;--A:#86efac;--B:#c4b5fd;--hot:#ef4444}
@media (prefers-color-scheme:dark){:root{--bg:#1c1917;--card:#292524;--fg:#fafaf9;
--muted:#a8a29e;--line:#44403c;--L:#60a5fa;--R:#fb923c;--node:#3a3532;--A:#166534;--B:#5b21b6;--hot:#f87171}}
body{margin:0;padding:16px;background:var(--bg);color:var(--fg);
font:14px system-ui,sans-serif}
.legend{color:var(--muted);margin:0 0 16px}
.legend b.L{color:var(--L)}.legend b.R{color:var(--R)}
.grid{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(320px,1fr))}
figure{margin:0;background:var(--card);border:1px solid var(--line);
border-radius:10px;padding:12px;overflow-x:auto}
figcaption{font-weight:600;margin-bottom:8px}
figcaption span{color:var(--muted);font-weight:400}
svg{display:block;margin:auto;max-width:100%;height:auto}
.e.L{stroke:var(--L)}.e.R{stroke:var(--R)}.e{stroke-width:2;fill:none}
.n{fill:var(--node);stroke:var(--fg);stroke-width:1.5}
text{fill:var(--fg);text-anchor:middle;dominant-baseline:central;font-size:13px}
.lvl{fill:var(--muted);font-size:12px;text-anchor:start}
.hv{fill:var(--muted);font-size:10px}
.guide{stroke:var(--line);stroke-dasharray:3 4}
.stem{stroke:var(--fg);stroke-width:2;fill:none}
.junc{fill:var(--fg)}.junc.hot{fill:var(--hot)}
.junc.part{fill:var(--card);stroke:var(--fg);stroke-width:1.5}
.n.a{fill:var(--A)}.n.b{fill:var(--B)}.e.b{stroke-dasharray:6 3}
.heat{fill:var(--hot)}
.legend i{display:inline-block;width:12px;height:12px;border-radius:50%;
border:1px solid var(--fg);vertical-align:-1px}
.legend i.a{background:var(--A)}.legend i.b{background:var(--B)}
.legend i.hot{background:var(--hot);border-radius:3px}
"""


def _layout(roots):
    """Vodorovná poloha podle pozice j jako v dokonalém binárním stromu.

    Pozice j na úrovni d zabírá sloupec stejně široký jako v plném stromu;
    vrcholy se stejným (d, j) (duplicity) stojí v tom sloupci vedle sebe.
    `roots` je seznam stromů se stejnou pozicí kořene (víc stromů = překrytí).
    Vrací (uzly, hrany, x podle id(uzlu), celková šířka, ctx).
    """
    root = roots[0]
    nodes, edges, owner = [], [], {}

    def walk(n, t):
        nodes.append(n)
        owner[id(n)] = t  # kterému stromu vrchol patří
        for c in n.L:
            edges.append((n, c, "L"))
            walk(c, t)
        for c in n.R:
            edges.append((n, c, "R"))
            walk(c, t)

    for t, r in enumerate(roots):
        walk(r, t)
    d0, maxd = root.depth, max(n.depth for n in nodes)
    groups: dict = {}
    for n in nodes:
        groups.setdefault((n.depth, n.index), []).append(n)

    def span(d):  # kolik "listových" sloupců pokrývá jedna pozice na úrovni d
        return 2 ** (maxd - d)

    unit = max([_XS] + [len(g) * _XS / span(d) for (d, _), g in groups.items()])
    xs, centers = {}, {}
    for (d, j), g in groups.items():
        slot = j - (root.index - 1) * 2 ** (d - d0) - 1  # 0-based pozice pod kořenem
        center = (slot + 0.5) * span(d) * unit
        centers[(d, j)] = center
        for k, n in enumerate(g):
            xs[id(n)] = center + (k - (len(g) - 1) / 2) * _XS
    ctx = {"owner": owner, "centers": centers, "colw": lambda d: span(d) * unit}
    return nodes, edges, xs, 2 ** (maxd - d0) * unit, ctx


def to_svg(root, forks: bool = False) -> str:
    """Strom jako <svg>. Řádky = úroveň d, sloupce = pozice j, v kruhu je j.

    forks=True: hyperhrana (dotaz) je rozvidlení - kmen z báze do čtverečku a
    z něj větve do levého a pravého dítěte. Čtvereček je červený, pokud má báze
    víc hyperhran (kolize), a prázdný, pokud hyperhraně chybí jedno dítě.
    """
    nodes, edges, xs, span, _ = _layout([root])
    pos = {id(n): (round(_GUTTER + _PAD + xs[id(n)], 1), _PAD + (n.depth - root.depth) * _YS)
           for n in nodes}
    levels = {n.depth for n in nodes}
    width = round(_GUTTER + 2 * _PAD + span)
    height = 2 * _PAD + (max(levels) - root.depth) * _YS

    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}">']
    for d in sorted(levels):
        y = _PAD + (d - root.depth) * _YS
        out.append(f'<line class="guide" x1="{_GUTTER}" x2="{width}" y1="{y}" y2="{y}"/>')
        out.append(f'<text class="lvl" x="2" y="{y}">d={d}</text>')
    if not forks:
        for p, c, side in edges:
            (x1, y1), (x2, y2) = pos[id(p)], pos[id(c)]
            out.append(f'<line class="e {side}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')
    else:
        for p in nodes:
            pairs = p.edges()
            (px, py) = pos[id(p)]
            for k, (l, r) in enumerate(pairs, 1):
                kids = [(c, s) for c, s in ((l, "L"), (r, "R")) if c is not None]
                mx = sum(pos[id(c)][0] for c, _ in kids) / len(kids)
                my = sum(pos[id(c)][1] for c, _ in kids) / len(kids)
                jx, jy = round(px + 0.62 * (mx - px), 1), round(py + 0.62 * (my - py), 1)
                out.append(f'<line class="stem" x1="{px}" y1="{py}" x2="{jx}" y2="{jy}"/>')
                for c, s in kids:
                    cx, cy = pos[id(c)]
                    out.append(f'<line class="e {s}" x1="{jx}" y1="{jy}" x2="{cx}" y2="{cy}"/>')
                cls = "junc" + (" hot" if len(pairs) > 1 else "") + (" part" if len(kids) < 2 else "")
                what = "neúplná hyperhrana" if len(kids) < 2 else "hyperhrana"
                out.append(
                    f'<rect class="{cls}" x="{jx - 4}" y="{jy - 4}" width="8" height="8">'
                    f'<title>{what} {k}/{len(pairs)} báze (d={p.depth}, j={p.index}, h={p.h})'
                    f'{" - KOLIZE" if len(pairs) > 1 else ""}</title></rect>'
                )
    for n in nodes:
        x, y = pos[id(n)]
        out.append(
            f'<g><title>d={n.depth}, j={n.index}, h={n.h}</title>'
            f'<circle class="n" cx="{x}" cy="{y}" r="{_R}"/>'
            f'<text x="{x}" y="{y}">{n.index}</text>'
            f'<text class="hv" x="{x}" y="{y + _R + 9}">h={n.h}</text></g>'
        )
    out.append("</svg>")
    return "".join(out)


def _count(n) -> int:
    return 1 + sum(_count(c) for c in n.L + n.R)


def _page(trees: dict, title: str, forks: bool = False) -> str:
    import html

    figs = "".join(
        f"<figure><figcaption>{html.escape(name)} "
        f"<span>d={t.depth} j={t.index} · {_count(t)} uzlů</span></figcaption>"
        f"{to_svg(t, forks)}</figure>"
        for name, t in trees.items()
    )
    note = (' Čtvereček = jedna hyperhrana (dotaz): kmen z báze a větve do obou dětí. '
            '<b style="color:var(--hot)">Červený</b> = báze má víc hyperhran (kolize), '
            'prázdný = chybí jedno dítě.') if forks else ""
    return (
        f'<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<style>{_CSS}"
        + (".grid{grid-template-columns:repeat(auto-fit,minmax(640px,1fr))}" if forks else "")
        + "</style></head><body>"
        '<p class="legend">Číslo v kruhu = pozice <b>j</b>, pod ním hodnota <b>h</b>, řádek = úroveň <b>d</b>. '
        f'Hrana <b class="L">L</b> modrá, <b class="R">R</b> oranžová.{note}</p>'
        f'<div class="grid">{figs}</div></body></html>'
    )


def show_all(trees: dict, path=None, open_browser: bool = True, forks: bool = False) -> str:
    """Uloží HTML se všemi stromy (dict jméno -> Node) a otevře ho v prohlížeči.

    forks=True kreslí hyperhrany jako rozvidlení (viz to_svg)."""
    import tempfile
    import webbrowser
    from pathlib import Path

    target = Path(path) if path else Path(tempfile.gettempdir()) / "frnka_trees.html"
    target.write_text(_page(trees, "frnka trees", forks), encoding="utf-8")
    if open_browser:
        webbrowser.open(target.resolve().as_uri())
    return str(target)


def show_svg(node, path=None, open_browser: bool = True, forks: bool = False) -> str:
    """Totéž pro jediný strom."""
    import tempfile
    from pathlib import Path

    path = path or Path(tempfile.gettempdir()) / "frnka_tree.html"
    return show_all({"tree": node}, path, open_browser, forks)


# --- překrytí dvou stromů: kde se mohou navázat ------------------------------

def to_svg_overlay(a, b, lam, leaf_depth=None) -> str:
    """Strom A a B na jedné mřížce (sloupec = pozice j).

    Červený podklad sloupce = očekávaný počet spojení na pozici (d, j),
    tmavost je úměrná hodnotě, číslo nahoře je ta hodnota.
    """
    from frnka.combine import expected_joins

    if (a.depth, a.index) != (b.depth, b.index):
        raise ValueError("stromy musí mít kořen na stejné pozici (d, j)")
    rows, _ = expected_joins(a, b, lam, leaf_depth)
    heat = {pos: e for pos, _, _, e in rows}
    emax = max(heat.values(), default=0) or 1

    nodes, edges, xs, span, ctx = _layout([a, b])
    owner, d0 = ctx["owner"], a.depth
    levels = {n.depth for n in nodes}
    width = round(_GUTTER + 2 * _PAD + span)
    height = 2 * _PAD + (max(levels) - d0) * _YS

    def Y(d):
        return _PAD + (d - d0) * _YS

    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}">']
    for d in sorted(levels):
        out.append(f'<line class="guide" x1="{_GUTTER}" x2="{width}" y1="{Y(d)}" y2="{Y(d)}"/>')
        out.append(f'<text class="lvl" x="2" y="{Y(d)}">d={d}</text>')
    for (d, j), e in heat.items():
        w = ctx["colw"](d)
        cx = _GUTTER + _PAD + ctx["centers"][(d, j)]
        top = Y(d) - 0.45 * _YS
        out.append(
            f'<rect class="heat" x="{cx - w / 2:.1f}" y="{top:.1f}" width="{w:.1f}" '
            f'height="{0.9 * _YS:.1f}" rx="6" opacity="{0.12 + 0.6 * e / emax:.2f}">'
            f'<title>pozice (d={d}, j={j}): očekávaných spojení {e:.6f}</title></rect>'
        )
        out.append(f'<text class="hv" x="{cx:.1f}" y="{top + 8:.1f}">{e:.4f}</text>')
    for p, c, side in edges:
        x1, y1 = round(_GUTTER + _PAD + xs[id(p)], 1), Y(p.depth)
        x2, y2 = round(_GUTTER + _PAD + xs[id(c)], 1), Y(c.depth)
        out.append(f'<line class="e {side} {"ab"[owner[id(p)]]}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')
    for n in nodes:
        x, y = round(_GUTTER + _PAD + xs[id(n)], 1), Y(n.depth)
        t = "ab"[owner[id(n)]]
        out.append(
            f'<g><title>strom {t.upper()}: d={n.depth}, j={n.index}</title>'
            f'<circle class="n {t}" cx="{x}" cy="{y}" r="{_R}"/>'
            f'<text x="{x}" y="{y}">{n.index}</text></g>'
        )
    out.append("</svg>")
    return "".join(out)


def show_overlay(a, b, lam, leaf_depth=None, names=("A", "B"), path=None, open_browser=True) -> str:
    """Uloží HTML s překrytím stromů a otevře ho v prohlížeči."""
    import html
    import tempfile
    import webbrowser
    from pathlib import Path

    from frnka.combine import expected_joins

    _, total = expected_joins(a, b, lam, leaf_depth)
    page = (
        '<!doctype html><html><head><meta charset="utf-8"><title>frnka overlay</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<style>{_CSS}</style></head><body>"
        f'<p class="legend"><i class="a"></i> {html.escape(names[0])} (plná hrana) &nbsp; '
        f'<i class="b"></i> {html.escape(names[1])} (čárkovaná hrana) &nbsp; '
        '<i class="hot"></i> očekávaná spojení na pozici (číslo nahoře, tmavší = víc). '
        f"Číslo v kruhu = pozice <b>j</b>. λ={lam}, p = 1/2^λ.</p>"
        f"<figure><figcaption>{html.escape(names[0])} × {html.escape(names[1])} "
        f"<span>celkem očekávaných spojení: {total:.4f}</span></figcaption>"
        f"{to_svg_overlay(a, b, lam, leaf_depth)}</figure></body></html>"
    )
    target = Path(path) if path else Path(tempfile.gettempdir()) / "frnka_overlay.html"
    target.write_text(page, encoding="utf-8")
    if open_browser:
        webbrowser.open(target.resolve().as_uri())
    return str(target)


# --- vrstvy: každý strom jedna vrstva nad společným binárním stromem ---------

def _layer_color(i, n):
    return f"hsl({round(140 + i * 360 / max(n, 1)) % 360},65%,var(--lum))"


def to_svg_stack(trees, lam, leaf_depth=None, names=None, links=False, ids=None) -> str:
    """Stromy jako zešikmené vrstvy; stejná pozice (d, j) = stejný bod roviny.

    Vrstva 0 je vpředu, další jsou posunuté šikmo nahoru-doprava. Čárkovaná
    čára spojuje vrcholy na stejné pozici v různých vrstvách (kde se mohou
    stromy spojit); v tooltipu je očekávaný počet spojení na té pozici.
    """
    from collections import Counter

    from frnka.combine import walk

    n = len(trees)
    names = names or [f"strom {k}" for k in range(n)]
    ids = ids or list(range(n))  # původní čísla stromů (barva se při listování nemění)
    D = max(v.depth for t in trees for v in walk(t))
    DX, DY, R = 36, 28, 11
    W = 2**D * _XS
    left = _GUTTER + _PAD
    front_top = _PAD + (n - 1) * DY  # y úrovně 0 na přední vrstvě
    width = round(_GUTTER + 2 * _PAD + W + (n - 1) * DX)
    height = round(2 * _PAD + D * _YS + (n - 1) * DY)

    def xy(d, j, k):
        return (round(left + (j - 0.5) * W / 2**d + k * DX, 1),
                round(front_top + d * _YS - k * DY, 1))

    def color(k):
        return _layer_color(ids[k], n)

    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}">']

    counts = []  # počet vrcholů na pozici pro každou vrstvu
    for k, t in enumerate(trees):
        counts.append(Counter((v.depth, v.index) for v in walk(t)))

    for k in reversed(range(n)):  # od nejzadnější po přední
        out.append(
            f'<rect x="{_GUTTER + k * DX}" y="{front_top - k * DY - _PAD // 2}" '
            f'width="{W + 2 * _PAD}" height="{D * _YS + _PAD * 2}" rx="8" '
            f'class="plate"><title>{names[k]}</title></rect>'
        )
        if k == 0:  # kostra dokonalého stromu jen na přední rovině
            for d in range(D + 1):
                out.append(f'<text class="lvl" x="2" y="{xy(d, 1, 0)[1]}">d={d}</text>')
                for j in range(1, 2**d + 1):
                    x, y = xy(d, j, 0)
                    if d:
                        px, py = xy(d - 1, (j + 1) // 2, 0)
                        out.append(f'<line class="skel" x1="{px}" y1="{py}" x2="{x}" y2="{y}"/>')
                    out.append(f'<circle class="skel" cx="{x}" cy="{y}" r="2.5"/>')
        seen = Counter()
        place = {}
        for v in walk(trees[k]):
            c = counts[k][(v.depth, v.index)]
            i = seen[(v.depth, v.index)]
            seen[(v.depth, v.index)] += 1
            x, y = xy(v.depth, v.index, k)
            place[id(v)] = (round(x + (i - (c - 1) / 2) * (2 * R + 2), 1), y)
        for v in walk(trees[k]):
            for c in v.L + v.R:
                (x1, y1), (x2, y2) = place[id(v)], place[id(c)]
                out.append(f'<line class="e" style="stroke:{color(k)}" '
                           f'x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')
        for v in walk(trees[k]):
            x, y = place[id(v)]
            out.append(
                f'<g><title>{names[k]}: d={v.depth}, j={v.index}</title>'
                f'<circle class="n" style="fill:{color(k)}" cx="{x}" cy="{y}" r="{R}"/>'
                f'<text class="sj" x="{x}" y="{y}">{v.index}</text></g>'
            )

    # svislé spoje: stejná pozice ve více vrstvách
    total = 0.0
    positions = set().union(*counts)
    for d, j in sorted(positions):
        if d == leaf_depth:
            continue
        ns = [c.get((d, j), 0) for c in counts]
        present = [k for k in range(n) if ns[k]]
        if len(present) < 2:
            continue
        e = (sum(ns) ** 2 - sum(x * x for x in ns)) / 2 / 2**lam
        total += e
        if links:
            pts = " ".join(f"{xy(d, j, k)[0]},{xy(d, j, k)[1]}" for k in present)
            out.append(
                f'<polyline class="link" points="{pts}">'
                f'<title>pozice (d={d}, j={j}): vrstvy {present}, počty {ns}, '
                f'očekávaných spojení {e:.6f}</title></polyline>'
            )
    out.append("</svg>")
    svg = "".join(out)
    to_svg_stack.last_total = total  # pro popisek stránky
    to_svg_stack.last_colors = [color(k) for k in range(n)]
    return svg


def show_stack(trees, lam, leaf_depth=None, names=None, links=False,
               path=None, open_browser=True) -> str:
    """HTML s vrstvami stromů; šipkami vlevo/vpravo se listuje jako v kartičkách.

    Vpředu je vždy "aktuální" strom, ostatní jsou za ním v původním pořadí.
    links=True zapne červené spoje (stejná pozice ve více vrstvách).
    """
    import html
    import json
    import tempfile
    import webbrowser
    from pathlib import Path

    n = len(trees)
    names = names or [f"strom {k}" for k in range(n)]
    cards = []
    for f in range(n):  # f = který strom je zrovna vpředu
        order = [(f + i) % n for i in range(n)]
        cards.append(to_svg_stack([trees[o] for o in order], lam, leaf_depth,
                                  [names[o] for o in order], links, ids=order))
    total = to_svg_stack.last_total
    swatches = " &nbsp; ".join(
        f'<span><i style="background:{_layer_color(i, n)}"></i> {html.escape(nm)}</span>'
        for i, nm in enumerate(names)
    )
    figs = "".join(f"<figure class=\"card\">{svg}</figure>" for svg in cards)
    extra = (f" Červená čárkovaná čára = stejná pozice ve více vrstvách. "
             f"Celkem očekávaných spojení: {total:.4f} (λ={lam}).") if links else ""
    page = (
        '<!doctype html><html><head><meta charset="utf-8"><title>frnka stack</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<style>{_CSS}:root{{--lum:78%}}@media (prefers-color-scheme:dark){{:root{{--lum:55%}}}}"
        ".plate{fill:var(--card);fill-opacity:.35;stroke:var(--line)}"
        ".skel{stroke:var(--line);fill:var(--line)}"
        ".link{fill:none;stroke:var(--hot);stroke-width:2;stroke-dasharray:4 3}"
        ".sj{font-size:9px}.legend i{border-radius:3px}"
        ".bar{display:flex;gap:12px;align-items:center;margin:0 0 12px}"
        ".bar button{font:inherit;padding:4px 14px;border-radius:8px;cursor:pointer;"
        "border:1px solid var(--line);background:var(--card);color:var(--fg)}"
        "figure[hidden]{display:none}</style></head><body>"
        f'<p class="legend">{swatches}<br>Vrstvy = stromy nad společným binárním stromem; '
        f"číslo v kruhu = pozice <b>j</b>, řádek = úroveň <b>d</b>.{extra}</p>"
        '<div class="bar"><button id="prev">&#9664;</button>'
        '<b id="title"></b><button id="next">&#9654;</button>'
        '<span class="legend" style="margin:0">šipky ← →</span></div>'
        f"{figs}"
        "<script>const names=" + json.dumps(names, ensure_ascii=False) + ";"
        "const cards=[...document.querySelectorAll('.card')];let i=0;"
        "function show(k){i=(k+cards.length)%cards.length;"
        "cards.forEach((c,x)=>c.hidden=x!==i);"
        "document.getElementById('title').textContent="
        "(i+1)+'/'+cards.length+': '+names[i]+' (vpředu)';}"
        "document.getElementById('prev').onclick=()=>show(i-1);"
        "document.getElementById('next').onclick=()=>show(i+1);"
        "addEventListener('keydown',e=>{"
        "if(e.key==='ArrowRight'||e.key==='ArrowDown')show(i+1);"
        "if(e.key==='ArrowLeft'||e.key==='ArrowUp')show(i-1);});"
        "show(0);</script></body></html>"
    )
    target = Path(path) if path else Path(tempfile.gettempdir()) / "frnka_stack.html"
    target.write_text(page, encoding="utf-8")
    if open_browser:
        webbrowser.open(target.resolve().as_uri())
    return str(target)
