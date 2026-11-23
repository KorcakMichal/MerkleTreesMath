from dataclasses import dataclass, field


@dataclass
class Node:
    index: int = 0
    depth: int = 0
    L: list = field(default_factory=list)
    R: list = field(default_factory=list)
