"""Pohled 2: uzel = hyperhrana (jeden dotaz), kreslí se jako trojúhelník.

Horní roh = výstup dotazu, dolní rohy = sloty L a R. Žádné hodnoty h:
spojení je odkaz (v L / R jsou hyperhrany, které dávají hodnotu daného slotu).

  * vrchol trojúhelníku B v dolním rohu A  ... B je napojené do slotu A
        šedá tečka  = poctivé skládání (útočník si hodnotu zvolil)
        červená     = inverze (B vzniklo později a trefilo existující slot)
  * prázdné kolečko ... volný slot, do kterého se dá trefit
  * dva samostatné stromy se mohou překrýt tam, kde kořen jednoho leží na
    volném slotu druhého; pravděpodobnost = (počet volných slotů) / 2^λ
"""

import html
import tempfile
import webbrowser
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from frnka.vizual import _CSS


@dataclass
class Hyper:
    d: int  # úroveň výstupu
    j: int  # pozice výstupu
    L: list = field(default_factory=list)  # hyperhrany pod levým slotem
    R: list = field(default_factory=list)  # hyperhrany pod pravým slotem
    lucky: bool = False  # do rodiče napojena náhodou (inverze), ne volbou


def honest(d: int, j: int, depth: int) -> Hyper:
    """Poctivý podstrom s výstupem na (d, j); listy jsou na úrovni `depth`."""
    n = Hyper(d, j)
    if d + 1 < depth:
        n.L = [honest(d + 1, 2 * j - 1, depth)]
        n.R = [honest(d + 1, 2 * j, depth)]
    return n


def walk(n: Hyper):
    yield n
    for c in n.L + n.R:
        yield from walk(c)


def open_slots(tree: Hyper, depth: int) -> Counter:
    """Kolik volných slotů míří na každou pozici. Sloty listů se nepočítají,
    protože tam hodnotu (symbol ze Σ) volí útočník."""
    free = Counter()
    for n in walk(tree):
        if n.d + 1 < depth:
            for j, alts in ((2 * n.j - 1, n.L), (2 * n.j, n.R)):
                if not alts:
                    free[(n.d + 1, j)] += 1
    return free


def potential_inversions(trees, lam: int, depth: int):
    """(číslo stromu, pozice jeho kořene, počet volných slotů jinde, p)."""
    rows = []
    for k, t in enumerate(trees):
        count = sum(open_slots(o, depth)[(t.d, t.j)] for i, o in enumerate(trees) if i != k)
        if count:
            rows.append((k, (t.d, t.j), count, count / 2**lam))
    return rows


def to_svg(trees, lam: int, depth: int, names) -> str:
    UNIT, YS, PAD = 96, 110, 44
    W = 2**depth * UNIT
    n_trees = len(trees)

    def x(d, j):
        return PAD + (j - 0.5) * W / 2**d

    def y(d):
        return PAD + d * YS

    def color(k):
        return f"hsl({round(210 + k * 360 / max(n_trees, 1)) % 360},70%,55%)"

    shapes, dots = [], []

    def draw(n: Hyper, ax: float, scale: float, k: int):
        hw = W / 2 ** (n.d + 2) * scale
        top, bot = y(n.d), y(n.d + 1)
        shapes.append(
            f'<g><title>{html.escape(names[k])}: hyperhrana s výstupem (d={n.d}, j={n.j})</title>'
            f'<polygon points="{ax:.1f},{top} {ax - hw:.1f},{bot} {ax + hw:.1f},{bot}" '
            f'style="fill:{color(k)};fill-opacity:.2;stroke:{color(k)};stroke-width:2"/>'
            f'<text class="hv" x="{ax:.1f}" y="{top + 0.64 * YS:.1f}">({n.d},{n.j})</text></g>'
        )
        for alts, cx, j in ((n.L, ax - hw, 2 * n.j - 1), (n.R, ax + hw, 2 * n.j)):
            if not alts and n.d + 1 < depth:
                dots.append(f'<circle class="free" cx="{cx:.1f}" cy="{bot}" r="7">'
                            f'<title>volný slot (d={n.d + 1}, j={j})</title></circle>')
            for i, c in enumerate(alts):  # víc alternativ (kolize) = vnořené trojúhelníky
                draw(c, cx, scale * max(1 - 0.35 * i, 0.3), k)
            if alts:
                lucky = any(c.lucky for c in alts)
                dots.append(
                    f'<circle class="{"lucky" if lucky else "chosen"}" cx="{cx:.1f}" cy="{bot}" r="6">'
                    f'<title>{"inverze (trefa)" if lucky else "napojení volbou"} '
                    f'na (d={n.d + 1}, j={j})</title></circle>'
                )

    roots = Counter()
    for k, t in enumerate(trees):
        i = roots[(t.d, t.j)]
        roots[(t.d, t.j)] += 1
        draw(t, x(t.d, t.j), max(1 - 0.35 * i, 0.3), k)

    marks = []
    for k, (d, j), count, p in potential_inversions(trees, lam, depth):
        marks.append(
            f'<g><title>kořen stromu {html.escape(names[k])} může trefit {count} volný slot(y) '
            f'na (d={d}, j={j}): p = {count}/2^{lam} = {p:.6f}</title>'
            f'<circle class="maybe" cx="{x(d, j):.1f}" cy="{y(d)}" r="14"/>'
            f'<text class="p" x="{x(d, j):.1f}" y="{y(d) - 22}">p = {count}/2^{lam}</text></g>'
        )

    width, height = W + 2 * PAD, depth * YS + 2 * PAD
    guides = "".join(
        f'<line class="guide" x1="30" x2="{width}" y1="{y(d)}" y2="{y(d)}"/>'
        f'<text class="lvl" x="2" y="{y(d)}">d={d}</text>'
        for d in range(depth + 1)
    )
    return (f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}">'
            f'{guides}{"".join(shapes)}{"".join(dots)}{"".join(marks)}</svg>')


def show_triangles(trees, lam: int, depth: int, names=None, path=None, open_browser=True) -> str:
    """Uloží HTML s trojúhelníkovým pohledem a otevře ho v prohlížeči."""
    names = names or [f"strom {k}" for k in range(len(trees))]
    total = sum(r[3] for r in potential_inversions(trees, lam, depth))
    swatches = " &nbsp; ".join(
        f'<span><b style="color:hsl({round(210 + k * 360 / len(trees)) % 360},70%,55%)">&#9650;</b> '
        f'{html.escape(nm)}</span>' for k, nm in enumerate(names)
    )
    page = (
        '<!doctype html><html><head><meta charset="utf-8"><title>frnka hyperhrany</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<style>{_CSS}"
        ".chosen{fill:var(--muted);stroke:var(--fg)}.lucky{fill:var(--hot);stroke:var(--fg)}"
        ".free{fill:var(--card);stroke:var(--fg);stroke-width:2}"
        ".maybe{fill:none;stroke:var(--hot);stroke-width:2;stroke-dasharray:4 3}"
        ".p{fill:var(--hot);font-size:12px}</style></head><body>"
        f'<p class="legend">{swatches}<br>Trojúhelník = hyperhrana. Tečka v rohu: šedá = napojení '
        'volbou, <b style="color:var(--hot)">červená</b> = inverze. Prázdné kolečko = volný slot. '
        'Čárkovaný kruh = kořen jiného stromu leží na volném slotu (možná inverze).</p>'
        f"<figure><figcaption>Hyperhrany <span>součet p možných inverzí: {total:.4f} "
        f"(λ={lam}; platí, když kořen vznikne až po slotu)</span></figcaption>"
        f"{to_svg(trees, lam, depth, names)}</figure></body></html>"
    )
    target = Path(path) if path else Path(tempfile.gettempdir()) / "frnka_triangles.html"
    target.write_text(page, encoding="utf-8")
    if open_browser:
        webbrowser.open(target.resolve().as_uri())
    return str(target)


def demo(depth: int = 3):
    """Hostitel s volnými sloty, dva menší stromy a jedna inverze a kolize."""
    # A: kořen, vlevo (1,1) s volným pravým slotem, vpravo volný slot (1,2)
    left = Hyper(1, 1, L=[honest(2, 1, depth), honest(2, 1, depth)])  # kolize ve slotu L
    left.L[0].lucky = True  # jedna alternativa se do slotu trefila (inverze)
    a = Hyper(0, 1, L=[left])
    b = honest(1, 2, depth)  # může trefit volný slot (1,2)
    c = honest(2, 2, depth)  # může trefit volný slot (2,2)
    return [a, b, c], ["A (hostitel)", "B", "C"]


if __name__ == "__main__":
    trees, names = demo()
    show_triangles(trees, lam=8, depth=3, names=names)
