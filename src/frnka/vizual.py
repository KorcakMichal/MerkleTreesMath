"""Textová vizualizace stromu z Node (bez závislostí).

Použití v graph.py:

    from frnka.vizual import show
    show(root)
"""


def _label(node) -> str:
    return f"[d={node.depth} i={node.index}]"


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
--line:#e7e5e4;--L:#2563eb;--R:#ea580c;--node:#f5f5f4}
@media (prefers-color-scheme:dark){:root{--bg:#1c1917;--card:#292524;--fg:#fafaf9;
--muted:#a8a29e;--line:#44403c;--L:#60a5fa;--R:#fb923c;--node:#3a3532}}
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
.guide{stroke:var(--line);stroke-dasharray:3 4}
"""


def _layout(root):
    """Vrátí (uzly, hrany, počet listů). x = pořadí listů, rodič uprostřed dětí."""
    nodes, edges, leaf = [], [], [0]

    def place(n):
        kids = [("L", c) for c in n.L] + [("R", c) for c in n.R]
        if not kids:
            x = float(leaf[0])
            leaf[0] += 1
            nodes.append((x, n))
            return x
        xs = []
        for side, c in kids:
            cx = place(c)
            xs.append(cx)
            edges.append((n, c, side))
        x = (xs[0] + xs[-1]) / 2
        nodes.append((x, n))
        return x

    place(root)
    return nodes, edges, leaf[0]


def to_svg(root) -> str:
    """Strom jako <svg>. Řádky = depth (absolutní), v kruhu je index."""
    nodes, edges, leaves = _layout(root)
    pos = {id(n): (_GUTTER + _PAD + x * _XS, _PAD + (n.depth - root.depth) * _YS)
           for x, n in nodes}
    levels = {n.depth for _, n in nodes}
    width = _GUTTER + 2 * _PAD + max(leaves - 1, 0) * _XS
    height = 2 * _PAD + (max(levels) - root.depth) * _YS

    out = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}">']
    for d in sorted(levels):
        y = _PAD + (d - root.depth) * _YS
        out.append(f'<line class="guide" x1="{_GUTTER}" x2="{width}" y1="{y}" y2="{y}"/>')
        out.append(f'<text class="lvl" x="2" y="{y}">d={d}</text>')
    for p, c, side in edges:
        (x1, y1), (x2, y2) = pos[id(p)], pos[id(c)]
        out.append(f'<line class="e {side}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')
    for _, n in nodes:
        x, y = pos[id(n)]
        out.append(
            f'<g><title>depth={n.depth}, index={n.index}</title>'
            f'<circle class="n" cx="{x}" cy="{y}" r="{_R}"/>'
            f'<text x="{x}" y="{y}">{n.index}</text></g>'
        )
    out.append("</svg>")
    return "".join(out)


def _count(n) -> int:
    return 1 + sum(_count(c) for c in n.L + n.R)


def _page(trees: dict, title: str) -> str:
    import html

    figs = "".join(
        f"<figure><figcaption>{html.escape(name)} "
        f"<span>d={t.depth} i={t.index} · {_count(t)} uzlů</span></figcaption>"
        f"{to_svg(t)}</figure>"
        for name, t in trees.items()
    )
    return (
        f'<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<style>{_CSS}</style></head><body>"
        '<p class="legend">Číslo v kruhu = <b>index</b>, řádek = <b>depth</b>. '
        'Hrana <b class="L">L</b> modrá, <b class="R">R</b> oranžová.</p>'
        f'<div class="grid">{figs}</div></body></html>'
    )


def show_all(trees: dict, path=None, open_browser: bool = True) -> str:
    """Uloží HTML se všemi stromy (dict jméno -> Node) a otevře ho v prohlížeči."""
    import tempfile
    import webbrowser
    from pathlib import Path

    target = Path(path) if path else Path(tempfile.gettempdir()) / "frnka_trees.html"
    target.write_text(_page(trees, "frnka trees"), encoding="utf-8")
    if open_browser:
        webbrowser.open(target.resolve().as_uri())
    return str(target)


def show_svg(node, path=None, open_browser: bool = True) -> str:
    """Totéž pro jediný strom."""
    import tempfile
    from pathlib import Path

    path = path or Path(tempfile.gettempdir()) / "frnka_tree.html"
    return show_all({"tree": node}, path, open_browser)
