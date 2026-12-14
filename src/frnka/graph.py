from frnka.examples import EXAMPLES
from frnka.node import Node
from frnka.vizual import show, show_all, show_svg

PLAMBDA = 100 # 2**lambda
POWER = 100 # 2**128
SIGMA_SIZE = 10
DEPTH = 3
I = 2**DEPTH

from frnka.examples import EXAMPLES
from frnka.vizual import show_overlay, show_stack

show_overlay(EXAMPLES["balanced"], EXAMPLES["left-heavy"], lam=8,
             leaf_depth=4, names=("balanced", "left-heavy"))

# 3D: x = pozice j, y = úroveň d, z = hodnota h; stromy sdílejí jeden prostor
import random

from frnka.combine import assign_h
from frnka.space import show_space

LAM = 4  # malé, aby se hodnoty h mohly potkat (16 míst na pozici)
rng = random.Random(1)
space_names = ["balanced", "left-heavy", "sub-d2-i2"]
space_trees = [assign_h(EXAMPLES[n], LAM, rng, leaf_depth=4, sigma=SIGMA_SIZE) for n in space_names]
show_space(space_trees, LAM, space_names)

# 3D + kolize: oblouky spojují vrcholy různých stromů na stejné pozici (d, j)
from frnka.space import show_collisions

show_collisions(space_trees, LAM, space_names, leaf_depth=4)

# vrstvy: každý strom jedna vrstva nad společným binárním stromem
names = ["balanced", "left-heavy", "sub-d2-i2"]
show_stack([EXAMPLES[n] for n in names], lam=8, leaf_depth=4, names=names)

# hyperhrany jako rozvidlení: čtvereček = jeden dotaz, červený = kolize (víc hyperhran u báze)
show_all({n: EXAMPLES[n] for n in ["honest-3", "collision-root", "collision-inner"]}, forks=True)

# pohled 2: uzel = hyperhrana (trojúhelník), překryv v rohu = inverze
from frnka.triangles import demo, show_triangles

tri_trees, tri_names = demo(DEPTH)
show_triangles(tri_trees, lam=8, depth=DEPTH, names=tri_names)
