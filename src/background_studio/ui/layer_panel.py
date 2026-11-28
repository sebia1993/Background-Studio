"""Reverse-order layer stack controls (top visual layer first)."""
from PySide6.QtCore import Qt,Signal
from PySide6.QtWidgets import QWidget,QVBoxLayout,QListWidget,QListWidgetItem,QCheckBox,QSpinBox,QComboBox,QPushButton,QHBoxLayout,QFormLayout
from .settings_panel import ParameterPanel
from ..validation import BLENDS

class LayerPanel(QWidget):
    edited=Signal(str,object)
    moved=Signal(str,int)
    reset_layer=Signal(str)
    parameter=Signal(str,str,object,object)
    def __init__(self):
        super().__init__(); self.layers=(); self._syncing=False
        root=QVBoxLayout(self); self.list=QListWidget(); self.list.setMinimumHeight(145); root.addWidget(self.list)
        form=QFormLayout(); root.addLayout(form); self.visible=QCheckBox('표시'); form.addRow(self.visible)
        self.opacity=QSpinBox(); self.opacity.setRange(0,100); self.opacity.setSuffix('%'); form.addRow('불투명도',self.opacity)
        self.blend=QComboBox(); self.blend.addItems(BLENDS); form.addRow('블렌딩',self.blend)
        bar=QHBoxLayout(); self.up=QPushButton('위로'); self.down=QPushButton('아래로'); self.reset=QPushButton('초기화')
        for button in (self.up,self.down,self.reset): bar.addWidget(button)
        root.addLayout(bar); self.params=ParameterPanel(); root.addWidget(self.params)
        self.list.currentRowChanged.connect(self._selection)
        self.visible.toggled.connect(lambda v:self._edit(visible=v)); self.opacity.valueChanged.connect(lambda v:self._edit(opacity=v)); self.blend.currentTextChanged.connect(lambda v:self._edit(blend=v))
        self.up.clicked.connect(lambda:self._move(1)); self.down.clicked.connect(lambda:self._move(-1))
        self.reset.clicked.connect(lambda:self.reset_layer.emit(self.selected_id()) if self.selected_id() else None)
        self.params.changed.connect(self.parameter.emit)

    def selected_id(self):
        item=self.list.currentItem(); return item.data(Qt.ItemDataRole.UserRole) if item else None

    def sync(self,state,selected=None):
        selected=selected or self.selected_id(); self._syncing=True; self.layers=state.layers
        self.list.clear()
        for layer in reversed(self.layers):
            item=QListWidgetItem(('● ' if layer.visible else '○ ')+layer.name); item.setData(Qt.ItemDataRole.UserRole,layer.id); self.list.addItem(item)
        self.list.setCurrentRow(next((i for i in range(self.list.count()) if self.list.item(i).data(Qt.ItemDataRole.UserRole)==selected),0))
        self._syncing=False; self._selection()

    def _selection(self,*_):
        if self._syncing: return
        layer=next((l for l in self.layers if l.id==self.selected_id()),None)
        if layer is None: return
        self._syncing=True
        self.visible.setChecked(layer.visible); self.opacity.setValue(layer.opacity); self.blend.setCurrentText(layer.blend)
        self.params.sync(layer); self._syncing=False

    def _edit(self,**changes):
        if not self._syncing and self.selected_id(): self.edited.emit(self.selected_id(),changes)

    def _move(self,delta):
        if self.selected_id(): self.moved.emit(self.selected_id(),delta)
