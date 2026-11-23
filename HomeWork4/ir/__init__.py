"""IR generation, CFG, optimizations and temporary allocation."""
from .builder import lower
from .cfg import cfg, successors
from .optimize import optimize
from .registers import allocate

__all__ = ["lower", "cfg", "successors", "optimize", "allocate"]
