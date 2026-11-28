"""Canvas controls, reproducible seed and generic validated recipe parameters."""
from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QWidget,QFormLayout,QSpinBox,QDoubleSpinBox,QLineEdit,QPushButton,QComboBox,QHBoxLayout,QVBoxLayout,QLabel,QColorDialog,QGroupBox
from ..model import CanvasSpec

PRESETS=(('원본 정식 6000 × 4000',6000,4000),('원본 테스트 3000 × 2000',3000,2000),('FHD 1920 × 1080',1920,1080),('QHD 2560 × 1440',2560,1440),('4K 3840 × 2160',3840,2160),('8K 7680 × 4320',7680,4320),('SNS 1080 × 1080',1080,1080),('모바일 1440 × 2560',1440,2560),('A4 2480 × 3508',2480,3508))

class SettingsPanel(QWidget):
    canvas_changed=Signal(object)
    seed_changed=Signal(object)
    random_requested=Signal(str)
    reset_requested=Signal()

    def __init__(self):
        super().__init__(); root=QVBoxLayout(self); form=QFormLayout(); root.addLayout(form)
        self.preset=QComboBox(); self.preset.addItem('사용자 지정'); self.preset.addItems([p[0] for p in PRESETS]); form.addRow('프리셋',self.preset)
        self.width=QSpinBox(); self.width.setRange(256,8192); form.addRow('가로 (px)',self.width)
        self.height=QSpinBox(); self.height.setRange(256,8192); form.addRow('세로 (px)',self.height)
        self.ppi=QSpinBox(); self.ppi.setRange(72,600); form.addRow('PPI',self.ppi)
        self.apply_canvas=QPushButton('해상도 적용'); form.addRow(self.apply_canvas)
        self.seed=QLineEdit(); self.seed.setMaxLength(10); form.addRow('Seed',self.seed)
        self.seed_apply=QPushButton('Seed 적용'); form.addRow(self.seed_apply)
        self.mode=QComboBox()
        for label,mode in [('색상만','color'),('효과만','effects'),('전체','all')]: self.mode.addItem(label,mode)
        form.addRow('랜덤 모드',self.mode)
        random=QPushButton('새 랜덤 변형'); random.clicked.connect(lambda:self.random_requested.emit(self.mode.currentData())); form.addRow(random)
        reset=QPushButton('디자인 기본값 복원'); reset.clicked.connect(self.reset_requested.emit); form.addRow(reset)
        self.apply_canvas.clicked.connect(lambda:self.canvas_changed.emit(CanvasSpec(self.width.value(),self.height.value(),self.ppi.value())))
        self.seed_apply.clicked.connect(lambda:self.seed_changed.emit(self.seed.text()))
        self.preset.currentIndexChanged.connect(self._choose)

    def _choose(self,index):
        if index>0:
            _,w,h=PRESETS[index-1]; self.width.setValue(w); self.height.setValue(h)

    def sync(self,state):
        c=state.canvas; self.preset.blockSignals(True)
        self.preset.setCurrentIndex(next((i+1 for i,p in enumerate(PRESETS) if p[1:]==(c.width,c.height)),0)); self.preset.blockSignals(False)
        self.width.setValue(c.width); self.height.setValue(c.height); self.ppi.setValue(c.ppi); self.seed.setText(str(state.seed))

class ParameterPanel(QGroupBox):
    changed=Signal(str,str,object,object)
    def __init__(self):
        super().__init__('선택 레이어 상세 설정'); self.form=QFormLayout(self)

    def sync(self,layer):
        while self.form.rowCount(): self.form.removeRow(0)
        if layer is None: return
        for key,value in layer.params.items(): self._add(layer.id,key,(),value)

    def _add(self,layer_id,key,path,value):
        name=key+''.join(f'[{i+1}]' for i in path)
        is_color=(key=='color' and not path) or (key=='colors' and len(path)==1) or (key=='segments' and len(path)==2 and path[-1]==5)
        if is_color:
            color=QColor(*value); field=QLineEdit(color.name()); field.setMaxLength(7); button=QPushButton('색상')
            def apply():
                c=QColor(field.text());
                if len(field.text())==7 and field.text().startswith('#') and c.isValid(): self.changed.emit(layer_id,key,path,(c.red(),c.green(),c.blue()))
                else: field.setText(color.name())
            def choose():
                c=QColorDialog.getColor(QColor(field.text()),self)
                if c.isValid(): field.setText(c.name()); apply()
            field.editingFinished.connect(apply); button.clicked.connect(choose)
            row=QHBoxLayout(); row.addWidget(field); row.addWidget(button); self.form.addRow(name,row)
        elif isinstance(value,tuple):
            for i,v in enumerate(value): self._add(layer_id,key,(*path,i),v)
        elif type(value) in (float,int):
            ints=key in ('rows','cols','count','counts')
            if ints:
                field=QSpinBox(); field.setRange(1,{'rows':128,'cols':128,'count':1000,'counts':100}[key])
            else:
                field=QDoubleSpinBox(); field.setDecimals(3); field.setSingleStep(0.5)
                lo,hi=-10000,10000
                if key in ('width','width_scale','spacing','radius','falloff','widths','length_base','length_gain','radius_gain','radius_base'): lo,hi=.01,3000
                elif key=='blur': lo,hi=0,300
                elif key in ('amount','alpha_base','alpha_gain'): lo,hi=0,100
                elif key in ('angle','angle_offset'): lo,hi=-360,360
                elif key=='cutoff': lo,hi=0,1; field.setSingleStep(.01)
                elif key=='segments' and len(path)==2:
                    if path[-1]==4: lo,hi=.01,3000
                    elif path[-1]==6: lo,hi=0,100
                field.setRange(lo,hi)
            field.setValue(value); field.setKeyboardTracking(False)
            field.valueChanged.connect(lambda v:self.changed.emit(layer_id,key,path,v)); self.form.addRow(name,field)
        else: self.form.addRow(name,QLabel(str(value)))
