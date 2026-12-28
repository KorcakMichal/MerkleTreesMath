# < p(delta t, počet listů),  2 listy, 3 listy, 4 listy ... 100 listů
from collections import Counter
from markov.util import scalar_counter

T = 2*128

LAMDBA = 2*32+10 # lambda >= 2*logt + 10, podle CY
N= 2**LAMDBA

DEPTH = 10
I = 2 ** (DEPTH-1)

t = T

# v mém modelu nemůže nastat trojkolize, respektive, že napojím 6 dětí na jeden vrchol

def calc_connected_no_collisions(l, p):
    """Vypočítá počet možností na napojení, každého možného počtu listů.

    Parameters
    ----------
    l
        Counter: key: počet listů, val:počet možností
    p
        viz l
    """    
    res = Counter()
    for kl, vl in l.items():
        for kp, vp in p.items():
            res[kl+kp] += vl*vp
    return Counter({k:v/2 for k, v in res.items()})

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

    def backpropagate(self):
        L_down = self.l.backpropagate()
        P_down = self.p.backpropagate()
        
        non_collisions = calc_connected_no_collisions(L_down, P_down)
        key, val = max(non_collisions.items())
        non_collisions[2*key] += self.collisions*2*key #beru, že se mu podaří udělat jeho max kolizí na nejlepších nodes.
        return non_collisions #již se započtenými kolizemi
            

class Num():
    def __init__(self, n):
        self.n = n
        self.k = 0

    def backpropagate(self):
        return Counter({1: self.n})


def calc_upper_node(t, l, p):
    assert l.depth  == p.depth
    assert l.index % 2 == 0 and p.index == l.index + 1
    return Node(l.depth-1, l.index/2, t, l, p)

def calc_upper_floor(t, leefs):
    upper = []
    for i in range(int(len(leefs)/2)):
        upper.append(calc_upper_node(t, leefs[2*i], leefs[2*i+1]))
    return calc_upper_floor(t, upper) if len(upper) > 1 else upper[0]


def describe_result(res):
    probabilities = scalar_counter(1/sum(res.values()), res)
    print(f"Expected number of leaves: {sum(l*v for l, v in probabilities.items())/I}*I")
    probabilities = Counter({k: v for k, v in probabilities.items() if k > 4*I})
    print(f"Probabilities for > 4I: {sum(v for k, v in probabilities.items())}")

def main():
    leefs = []
    for i in range(int(I/2)):
        leefs.append(Node(DEPTH-2, i, t, Num(2), Num(3)))

    root = calc_upper_floor(t, leefs)
    back = root.backpropagate()
    describe_result(back)




if __name__ == "__main__":
    main()