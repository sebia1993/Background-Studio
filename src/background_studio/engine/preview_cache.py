"""Bounded raw-layer LRU for preview rendering; never used for final output."""
from collections import OrderedDict
from collections.abc import Mapping


def _key_value(value):
    if isinstance(value, Mapping):
        return tuple((k, _key_value(v)) for k, v in sorted(value.items()))
    if isinstance(value, tuple):
        return tuple(_key_value(v) for v in value)
    return value


class LayerPreviewCache:
    """Owned by the single render worker; cached RGBA sources are read-only.

    Layer composition properties are intentionally excluded: an opacity, blend,
    visibility or order edit does not change the underlying source pixels.
    A derived glow depends on its source's rendering parameters as well.
    """
    def __init__(self, max_bytes=24*1024*1024):
        if type(max_bytes) is not int or max_bytes < 0:
            raise ValueError('Invalid cache budget')
        self.max_bytes = max_bytes
        self.bytes_used = self.hits = self.misses = 0
        self._images = OrderedDict()

    def _key(self, layer, state, size):
        seed = state.seed if layer.kind in ('grain', 'fibers') else None
        dependency = None
        if layer.kind == 'glow':
            source = next(l for l in state.layers if l.id == layer.params['source_id'])
            dependency = self._key(source, state, size)
        return (state.design_id, layer.id, layer.kind, size, seed,
                _key_value(layer.params), dependency)

    def get(self, layer, state, size):
        key = self._key(layer, state, size)
        if key not in self._images:
            self.misses += 1
            return None
        self.hits += 1
        self._images.move_to_end(key)
        return self._images[key]

    def put(self, layer, state, size, image):
        key = self._key(layer, state, size)
        cost = image.width * image.height * 4
        if key in self._images:
            old = self._images.pop(key)
            self.bytes_used -= old.width * old.height * 4
        if cost > self.max_bytes:
            return
        while self.bytes_used + cost > self.max_bytes:
            _, old = self._images.popitem(last=False)
            self.bytes_used -= old.width * old.height * 4
        self._images[key] = image
        self.bytes_used += cost
