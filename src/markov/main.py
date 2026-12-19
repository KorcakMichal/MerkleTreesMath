# < p(delta t, počet listů),  2 listy, 3 listy, 4 listy ... 100 listů

DEPTH = 5
I = 2 ** (DEPTH-1)
N = 2**10

t = 1000

# v mém modelu nemůže nastat trojkolize, respektive, že napojím 6 dětí na jeden vrchol

def calc_collisions(t, l, p):
    """vypočítá očekávaný počet kolizí kdyby se výpočetní sílou t napojovalo l.n a p.n dětí.

    Disclaimer
    ----------
    Počítá kolize jen pro jeden vrchol a nebere v úvahu kolize pod dětmi.

    Parameters
    ----------
    t
        budget útočníka na konkrétní uzel
    l
        počet vrcholů pod l
    p
        počet vrcholů pod p

    Returns
    -------
        vrací očekávaný počet kolizí a očekávaný počet nekolizních napojení
    """      
    budget = min(t, l*p)
    collisions = (budget ** 2 - budget) / N
    non_collisions = budget - collisions
    return collisions, non_collisions

class Node():
    def __init__(self, depth, index, t, l, p):
        self.depth =int(depth)
        self.index = int(index)
        self.t = t
        self.l = l
        self.p = p
        self.n = self.l.n + self.p.n
        self.collisions, self.non_collisions = calc_collisions(t, l.n, p.n)

    def __str__(self):
        return f"Node(depth={self.depth}, index={self.index}, t={self.t}, l={self.l.n}, p={self.p.n}, collisions={self.collisions}, non_collisions={self.non_collisions})"

    def pos_str(self):
        return f"Node(depth={self.depth}, index={self.index}, t={self.t}, l={self.l.n}, p={self.p.n})"

class Num():
    def __init__(self, n):
        self.n = n


def calc_upper_node(t, l, p):
    assert l.depth  == p.depth
    assert l.index % 2 == 0 and p.index == l.index + 1
    return Node(l.depth-1, l.index/2, t, l, p)

def calc_upper_floor(t, leefs):
    upper = []
    for i in range(int(len(leefs)/2)):
        upper.append(calc_upper_node(t, leefs[2*i], leefs[2*i+1]))
    return calc_upper_floor(t, upper) if len(upper) > 1 else upper[0]

 
def main():
    leefs = []
    for i in range(int(I/2)):
        leefs.append(Node(DEPTH-2, i, t, Num(2), Num(3)))

    print(calc_upper_floor(t, leefs))


if __name__ == "__main__":
    main()