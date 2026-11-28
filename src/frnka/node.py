from dataclasses import dataclass, field


@dataclass
class Node:
    """Vrchol trace graphu (d, j, h).

    depth ... d, úroveň (0 = kořen)
    index ... j, pozice na úrovni (1 .. 2**d); na jedné pozici může být
              víc vrcholů, liší se hodnotou h
    h     ... hodnota vrcholu
    L, R  ... děti: levé mají pozici 2j-1, pravé 2j
    """

    depth: int = 0
    index: int = 1
    h: int = 0
    L: list = field(default_factory=list)
    R: list = field(default_factory=list)

    def edges(self):
        """Hyperhrany tohoto vrcholu jako dvojice (levé, pravé).

        Zatím se páruje podle pořadí: L[k] patří k R[k]. Když je jeden seznam
        kratší, chybí partner a je tam None (neúplná hyperhrana).
        """
        n = max(len(self.L), len(self.R))
        return [
            (self.L[k] if k < len(self.L) else None, self.R[k] if k < len(self.R) else None)
            for k in range(n)
        ]
