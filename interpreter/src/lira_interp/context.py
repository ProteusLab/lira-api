"""Shared metadata and mutable machine state.

Dynamic constants also belong here because shapes must resolve before statements
can validate their signatures.
"""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from .utils.value import BV

@dataclass(frozen=True)
class Context:
    dyn_consts: Mapping[str, BV]

    def __post_init__(self):
        object.__setattr__(self, "dyn_consts", MappingProxyType(dict(self.dyn_consts)))


class State:
    pass
