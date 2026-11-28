"""Transactional editor state and latest-preview coordination independent of Qt."""
from collections import OrderedDict
from dataclasses import replace
from threading import Event
import json
from PIL import Image
from ..model import CanvasSpec, ProjectState
from ..validation import validate
from ..templates.registry import original, randomize
from ..project.storage import project_dict


def _replace_nested(value, path, new):
    if not path:
        return new
    i, *rest = path
    if not isinstance(value, tuple) or type(i) is not int or not 0 <= i < len(value):
        raise ValueError('Invalid parameter index')
    values = list(value)
    values[i] = _replace_nested(values[i], rest, new)
    return tuple(values)


class Editor:
    def __init__(self, state: ProjectState):
        self.load(state)

    @property
    def state(self):
        return self._state

    @property
    def dirty(self):
        return self._state != self._saved

    def _commit(self, state):
        validate(state)
        self._state = state

    def load(self, state):
        self._commit(state)
        self.mark_saved()

    def mark_saved(self):
        self._saved = self.state

    def set_canvas(self, canvas: CanvasSpec):
        self._commit(replace(self.state, canvas=canvas))

    def set_seed(self, seed: int):
        self._commit(replace(self.state, seed=seed))

    def _index(self, layer_id):
        for index, layer in enumerate(self.state.layers):
            if layer.id == layer_id:
                return index
        raise ValueError('Unknown layer')

    def _set_layer(self, index, layer):
        layers = list(self.state.layers)
        layers[index] = layer
        self._commit(replace(self.state, layers=tuple(layers)))

    def edit_layer(self, layer_id, **changes):
        if set(changes) - {'visible', 'opacity', 'blend'}:
            raise ValueError('Unknown editable layer property')
        i = self._index(layer_id)
        self._set_layer(i, replace(self.state.layers[i], **changes))

    def set_parameter(self, layer_id, name, path, value):
        i = self._index(layer_id)
        layer = self.state.layers[i]
        if name not in layer.params:
            raise ValueError('Unknown parameter')
        params = dict(layer.params)
        params[name] = _replace_nested(params[name], path, value)
        self._set_layer(i, replace(layer, params=params))

    def move_layer(self, layer_id, delta):
        if delta not in (-1, 1):
            raise ValueError('Invalid layer movement')
        i = self._index(layer_id)
        j = i + delta
        layers = list(self.state.layers)
        if 0 <= j < len(layers):
            layers[i], layers[j] = layers[j], layers[i]
            self._commit(replace(self.state, layers=tuple(layers)))

    def reset_layer(self, layer_id):
        i = self._index(layer_id)
        layer = next(l for l in original(self.state.design_id).layers if l.id == layer_id)
        self._set_layer(i, layer)

    def reset_design(self):
        self._commit(replace(self.state, layers=original(self.state.design_id).layers))

    def randomize(self, mode, seed):
        self._commit(randomize(self.state, mode, seed))


class PreviewGate:
    """Main-thread owner: invalidate on edit, before the debounce timer runs."""
    def __init__(self):
        self._id = 0
        self._event = Event()
        self._closed = False

    def invalidate(self):
        self._event.set()
        self._id += 1
        self._event = Event()
        if self._closed:
            self._event.set()
        return self._id, self._event

    def accepts(self, request_id):
        return not self._closed and self._id == request_id and not self._event.is_set()

    def close(self):
        self._closed = True
        self._event.set()


class PreviewCache:
    """Bounded LRU of completed preview images; main-thread ownership only."""
    def __init__(self, max_bytes=32 * 1024 * 1024):
        if type(max_bytes) is not int or max_bytes < 0:
            raise ValueError('Invalid cache budget')
        self.max_bytes = max_bytes
        self.bytes_used = 0
        self._images = OrderedDict()

    @staticmethod
    def _key(state):
        return json.dumps(project_dict(state), sort_keys=True, separators=(',', ':'))

    def get(self, state):
        key = self._key(state)
        if key not in self._images:
            return None
        self._images.move_to_end(key)
        return self._images[key][0].copy()

    def put(self, state, image: Image.Image):
        key = self._key(state)
        size = image.width * image.height * 4
        if key in self._images:
            self.bytes_used -= self._images.pop(key)[1]
        if size > self.max_bytes:
            return
        while self.bytes_used + size > self.max_bytes:
            self.bytes_used -= self._images.popitem(last=False)[1][1]
        self._images[key] = (image.convert('RGBA'), size)
        self.bytes_used += size
