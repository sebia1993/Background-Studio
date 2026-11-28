"""Immutable snapshots passed between the editor and rendering workers."""
from dataclasses import dataclass
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any


def freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({k: freeze(v) for k,v in value.items()})
    if isinstance(value,(list,tuple)):
        return tuple(freeze(v) for v in value)
    return value

@dataclass(frozen=True, slots=True)
class CanvasSpec:
    width: int = 6000
    height: int = 4000
    ppi: int = 300

@dataclass(frozen=True, slots=True)
class LayerState:
    id: str
    name: str
    kind: str
    visible: bool
    opacity: int
    blend: str
    params: Mapping[str, Any]

    def __post_init__(self):
        object.__setattr__(self,'params',freeze(self.params))

@dataclass(frozen=True, slots=True)
class ProjectState:
    design_id: str
    canvas: CanvasSpec
    seed: int
    layers: tuple[LayerState,...]

    def __post_init__(self):
        object.__setattr__(self,'layers',tuple(self.layers))
