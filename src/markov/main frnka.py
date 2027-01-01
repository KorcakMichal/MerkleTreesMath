# < p(delta t, počet listů),  2 listy, 3 listy, 4 listy ... 100 listů
from collections import Counter


QUERIES = 2**128                # t – kolik dotazů na ROM má útočník

LAMBDA = 200
N = 2**LAMBDA                   # velikost oboru hodnot hashe

DEPTH = 10                      # D
LEAF_SLOTS = 2 ** (DEPTH - 1)   # I – počet listů v hloubce D
GOAL = 4 * LEAF_SLOTS           # 4I – práh, na který se ptá úloha


# hlavní změna asi je, že ztotožnuji všechny vrcholy v daném patře. Důvod je,
# že všechny výpočty jsou deterministické, takže by stejně pro všechny vrcholy
# vycházely stejně. Proto mi stačí počítat jeden vrchol pro patro.

class Level:
    """Jedno patro stromu jako rozdělení, ne jako seznam vrcholů.

    nodes_by_leaves[leaves] = kolik vrcholů v patře má pod sebou `leaves` listů.
    Klíč je vždy počet listů, hodnota vždy počet vrcholů.
    """

    def __init__(self, depth, nodes_by_leaves):
        self.depth = int(depth)
        self.nodes_by_leaves = nodes_by_leaves

    def drop_empty_classes(self):
        # sčítání Counterů zahodí klíče s nekladnou hodnotou
        self.nodes_by_leaves += Counter()

    def best_class(self):
        # vrací (nejvyšší počet napojených listů, kolik vrcholů ho má)
        leaves = max(self.nodes_by_leaves)
        while self.nodes_by_leaves[leaves] == 0:
            leaves -= 2
        return leaves, self.nodes_by_leaves[leaves] #není tady chyba, že může dojít k převýšení queries? (např. 2**128 dotazů, ale 2**129 listů)

    def apply_collisions(self, hash_space):
        """Dva rodiče se stejným hashem jsou tentýž vrchol, takže se listy sečtou.

        Postup je takový, že vždy spočtu jaké hrany se přidají do vyššího levelu
        (do jednoho vrcholu z vyššího levelu) a pak spočtu střední hodnotu počtu
        kolizí. Čte se z původního rozdělení a zapisuje do kopie, takže jsou to
        kolize prvního řádu.
        """
        after = self.nodes_by_leaves.copy()
        for left_leaves, left_nodes in self.nodes_by_leaves.items():
            for right_leaves, right_nodes in self.nodes_by_leaves.items():
                # využívám toho, že všechny vrcholy v daném patře jsou stejné
                # (jeden for je přes levého potomka, druhý přes pravého...
                # jen jsou oba stejní)
                merges = int(left_nodes * right_nodes / (2 * hash_space))
                after[left_leaves + right_leaves] += merges
                after[left_leaves] -= merges
                after[right_leaves] -= merges
        self.nodes_by_leaves = after


def build_parent_level(child_level, budget):
    """Postaví patro o jedno blíž ke kořeni.

    Budu uvažovat, že náš útočník spojuje do páru ty nejlepší možné podvrcholy.
    Když mu dojdou, spojuje ty o trochu horší a tak dál, než mu dojde budget.
    """
    children = child_level.nodes_by_leaves
    parents = Counter()

    max_leaves = max(children)
    target_leaves = 2 * max_leaves      # nejlepší dosažitelný rodič

    while budget > 0:
        # všechny rozklady target_leaves = left_leaves + right_leaves
        for left_leaves in range(max_leaves, target_leaves - max_leaves - 2, -2):
            right_leaves = target_leaves - left_leaves
            if left_leaves == right_leaves:
                pairs = children[left_leaves] * children[right_leaves]
            else:
                # násobím dvěma, protože mám např. 10*8 a 8*10,
                # což odpovídá různým podvrcholům
                pairs = 2 * children[left_leaves] * children[right_leaves]
            parents_made = min(budget, pairs)   # jeden dotaz = jeden rodič
            parents[target_leaves] += parents_made
            budget -= parents_made
        target_leaves -= 2                      # sleva: páruj horší podvrcholy

    return Level(child_level.depth - 1, parents)


def main():
    level = Level(DEPTH - 1, Counter({1: QUERIES}))
    for depth in range(DEPTH - 2, -1, -1):
        level = build_parent_level(level, QUERIES)
        level.drop_empty_classes()
        level.apply_collisions(N)
        level.drop_empty_classes()

        leaves, nodes = level.best_class()
        reached = "  >= 4I" if leaves >= GOAL else ""
        print(f"Depth {depth}: leaves={leaves}  nodes={nodes}{reached}")


if __name__ == "__main__":
    main()
