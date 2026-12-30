# < p(delta t, počet listů),  2 listy, 3 listy, 4 listy ... 100 listů
from collections import Counter



T = 2**128

LAMDBA = 200 
N= 2**LAMDBA

DEPTH = 10
I = 2 ** (DEPTH-1)

t = T

"""hlavní změna asi je, že ztotožnuji všechny vrcholy v daném patře. Důvod je, že všechny výpočty jsou deterministické,
takže by stejně pro všechny vrcholy vycházely stejně. Proto mi stačí počítat jeden vrchol pro patro."""

class Level():
    def __init__(self, depth, level_below, counts):
        self.depth = int(depth)
        self.level_below = level_below
        self.counts_of_subnodes = counts

    def clear_zeroes(self):
        # odstraní všechny klíče s hodnotou 0
        self.counts_of_subnodes += Counter()

    def highest_count(self):
        # vrací nejvyšší počet napojených listů (trochu zbytečně komplikovaně, vzhledem k tomu, že budu pročištovat nuly)
        highest_count = max(self.counts_of_subnodes.keys())
        while self.counts_of_subnodes[highest_count] == 0:
            highest_count -= 2
        return highest_count, self.counts_of_subnodes[highest_count]
    
    """postup je takový, že vždy spočtu jaké hrany se přidají do vyššího levelu (do jednoho vrcholu z vyššího levelu)
    a pak spočtu střední hodnotu počtu kolizí. Následující funkce počíta ty kolize."""
    def calculate_collisions(self,N):

        new_counts = self.counts_of_subnodes.copy()  #sem budu zapisovat počty vrcholů s daným počtem napojených listů po vyhodnocení kolizí
        for subnode1 in self.counts_of_subnodes.keys():
            for subnode2 in self.counts_of_subnodes.keys():  
                """využívám toho, že všechny vrcholy v daném patře jsou stejné 
                (jeden for je přes levého potomka, druhý for přes pravého... jen jsou oba stejní)"""
                num_of_collisions = int(self.counts_of_subnodes[subnode1]*self.counts_of_subnodes[subnode2]/(2*N))
                new_counts[subnode1+subnode2] += num_of_collisions
                new_counts[subnode1] -= num_of_collisions
                new_counts[subnode2] -= num_of_collisions
        self.counts_of_subnodes = new_counts
        

def compute_higher_level(level_below, t):
    counts_below = level_below.counts_of_subnodes
    new_counts = Counter()
    budget = t
    """budu uvažovat, že náš útočník spojuje do páru ty nejlepší možné podvrcholy. 
    Když mu dojdou, spojuje ty o trochu horší a tak dál než mu dojde budget"""
    max_value = max(counts_below.keys())
    current_pair_value = max_value * 2  #toto je hodnota výsledného podvrcholu při spojení nejlepších podvrcholů
    #Jakmile se využíjí všechny nejlepší podvrcholy, tato hodnota se sníží a budou se tak spojovat trcohu horší podvrcholy
    
    while budget > 0:
        for value in range(max_value,current_pair_value-max_value-2,-2):
            if value == current_pair_value-value:
                added_value = min(budget, counts_below[value]*counts_below[current_pair_value-value])
            else:
                added_value = min(budget, 2*counts_below[value]*counts_below[current_pair_value-value])    
                # násobím to dvěma protože mám např 10*8 a 8*10, což odpovídá různým podvrcholům
            new_counts[current_pair_value] += added_value
            budget -= added_value
        current_pair_value -= 2

    higher_level = Level(level_below.depth-1, level_below, new_counts)
    return higher_level

def main():
    level = Level(DEPTH-1, None, Counter({1:t}))
    for depth in range(DEPTH-2, -1, -1):
        level = compute_higher_level(level, t)
        level.clear_zeroes()
        level.calculate_collisions(N)
        level.clear_zeroes()
        view = list(level.counts_of_subnodes.most_common())
        print(f"Depth {depth}: {level.highest_count()}")


main()
