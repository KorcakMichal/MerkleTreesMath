"""Krok 2: očekávaný počet spojení dvou stromů, když je přes sebe položíme.

Dva vrcholy na stejné pozici (d, j) mají stejné h s pravděpodobností 1/2^lam.
Na pozici, kde má strom A `na` vrcholů a strom B `nb`, je dvojic na*nb, takže
očekávaný počet spojení je na*nb / 2^lam (linearita střední hodnoty,
nezávislost netřeba).
"""

from collections import Counter


def walk(node):
    """Všechny vrcholy stromu."""
    yield node
    for c in node.L + node.R:
        yield from walk(c)


def positions(tree) -> Counter:
    """Kolik vrcholů je na každé pozici (d, j)."""
    return Counter((n.depth, n.index) for n in walk(tree))


def expected_joins(a, b, lam, leaf_depth=None):
    """Řádky (pozice, na, nb, očekávání) a součet.

    leaf_depth: úroveň listů; ta se přeskočí, protože v listech nejsou hashe,
    ale symboly z Σ, a tam 1/2^lam neplatí.
    """
    pa, pb = positions(a), positions(b)
    rows = []
    for pos in sorted(pa.keys() & pb.keys()):
        if pos[0] == leaf_depth:
            continue
        rows.append((pos, pa[pos], pb[pos], pa[pos] * pb[pos] / 2**lam))
    return rows, sum(r[3] for r in rows)


if __name__ == "__main__":
    import sys

    from frnka.examples import EXAMPLES

    sys.stdout.reconfigure(encoding="utf-8")
    lam = 8
    A, B = EXAMPLES["balanced"], EXAMPLES["left-heavy"]
    rows, total = expected_joins(A, B, lam, leaf_depth=4)
    print(f"balanced x left-heavy, lam={lam} (p = 1/{2**lam})")
    print(f"{'pozice (d,j)':>13} {'n_A':>4} {'n_B':>4} {'n_A*n_B':>8} {'očekávání':>10}")
    for (d, j), na, nb, e in rows:
        print(f"{f'({d},{j})':>13} {na:>4} {nb:>4} {na * nb:>8} {e:>10.4f}")
    print(f"celkem očekávaných spojení: {total:.4f}")


def assign_h(tree, lam, rng=None, leaf_depth=None, sigma=10):
    """Kopie stromu s hodnotami h losovanými z malého rozsahu.

    Vnitřní vrcholy: h z 0 .. 2^lam - 1 (výstup oracle). Listy (úroveň
    leaf_depth): h ze Σ = 0 .. sigma-1. Vrcholy na stejné pozici (d, j) v
    jednom stromě dostanou různé h (jinak by to byl jeden vrchol).
    """
    import copy
    import random

    rng = rng or random.Random()
    t = copy.deepcopy(tree)
    taken = {}
    for n in walk(t):
        top = sigma if n.depth == leaf_depth else 2**lam
        used = taken.setdefault((n.depth, n.index), set())
        if len(used) >= top:
            raise ValueError(f"pozice (d={n.depth}, j={n.index}) má víc vrcholů než míst ({top})")
        h = rng.randrange(top)
        while h in used:
            h = rng.randrange(top)
        used.add(h)
        n.h = h
    return t
