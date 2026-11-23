"""Ukázkové stromy hloubky 4 (kořen má depth=0, nejhlubší list depth=4).

Strom se zapisuje zkráceně: uzel = (L, R), kde L a R jsou seznamy dětí.
`index` se dopočítá z větve: děti v L mají index 0, děti v R index 1
(sourozenci tedy sdílejí stejný index), `depth` z úrovně.
"""

from frnka.node import Node

_ = ([], [])  # list


def build(spec, index: int = 0, depth: int = 0) -> Node:
    left, right = spec
    return Node(
        index=index,
        depth=depth,
        L=[build(c, 0, depth + 1) for c in left],
        R=[build(c, 1, depth + 1) for c in right],
    )


EXAMPLES = {
    # vyvážený, široký
    "balanced": build((
        [([_, _], [_]), ([_], [([_], [_])])],
        [([_], [_, _]), ([_, _], [([([_], [])], [])])],
    )),
    # hluboká větev vlevo, ostatní mělké
    "left-heavy": build((
        [([([([_, _], [_])], [_])], [_, _]), ([_], [_])],
        [([_, _], [_]), _, ([_, _], [])],
    )),
    # hluboká větev vpravo
    "right-heavy": build((
        [([_, _], [_]), ([_], []), _],
        [([_], [([_], [([_], [_, _])])]), ([_, _], [_])],
    )),
    # kořen s jedním L a jedním R, každý se rozvětvuje
    "two-branches": build((
        [([([([_], [])], [_])], [([_], [_, _])]), _],
        [([([([_], [])], [_])], [([_, _], [_])]), _],
    )),
    # hodně dětí na jedné úrovni (široký střed)
    "wide-middle": build((
        [([([_], [_]), ([_], [_]), ([([_], [])], [_])], [])],
        [([], [([_], [_]), ([_], [_, _])]), _],
    )),
    # klikatá cesta s odbočkami
    "zigzag": build((
        [([], [([([_], [_])], [_]), _]), ([_, _], [_])],
        [([([], [([_], [])]), _], [_]), ([_], [_, _])],
    )),
}


# --- neúplné stromy ---------------------------------------------------------
# build(spec, index, depth): kořen nemusí být d=0 i=0, děti se dopočítají dál.
PARTIAL = {
    # podstrom začínající uprostřed: kořen d=2 i=2, končí na depth 4
    "sub-d2-i2": build(
        ([([_, _], [_]), ([_], [_, _])], [([_], [_]), _]),
        index=2, depth=2,
    ),
    # začíná u d=1 i=1, končí na depth 4
    "sub-d1-i1": build(
        ([([([_], [_])], [_]), _], [([_, _], [([_], [])])]),
        index=1, depth=1,
    ),
    # kořen hluboko: d=3 i=5, jen krátký výběžek
    "sub-d3-i5": build(([_, _], [_]), index=5, depth=3),
    # bez spodní vrstvy: končí na depth 3, nejhlubší listy (d=4) chybí
    "no-bottom": build((
        [([([_], []), ([_], [])], [_]), ([_], [([_], [])])],
        [([_], [([_], []), _]), ([([_], [])], [_])],
    )),
    # řídký strom: chybí celé větve (žádné R u kořene, díry v hloubce)
    "sparse": build((
        [([([_], [])], []), ([], [([], [_])])],
        [],
    )),
}
EXAMPLES.update(PARTIAL)


def size(n: Node) -> int:
    return 1 + sum(size(c) for c in n.L + n.R)


def height(n: Node) -> int:
    return max((height(c) + 1 for c in n.L + n.R), default=0)


if __name__ == "__main__":
    from frnka.vizual import show

    for name, tree in EXAMPLES.items():
        print(f"\n=== {name}  (nodes={size(tree)}, height={height(tree)}) ===")
        show(tree)
