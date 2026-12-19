from collections import Counter

def scalar_counter(k, counter):
    return Counter({k*v: counter[v] for v in counter})