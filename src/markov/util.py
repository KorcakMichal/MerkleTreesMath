from collections import Counter


def scalar_counter(k, counter):
    """Vynásobí HODNOTY counteru skalárem k (klíče nechá být)."""
    return Counter({key: k * val for key, val in counter.items()})
