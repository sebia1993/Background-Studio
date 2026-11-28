"""Validate the batch request before dispatching it to the single job queue."""
from pathlib import Path
import shutil
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QListWidget,QListWidgetItem,QSpinBox,QComboBox,QLineEdit,QPushButton,QFileDialog,QDialogButtonBox,QMessageBox,QLabel,QHBoxLayout)
from ..model import CanvasSpec
from ..export.batch import BatchRequest,validate_request
from .library_panel import NAMES
from .settings_panel import PRESETS

class BatchDialog(QDialog):
    def __init__(self,state,parent=None):
        super().__init__(parent); self.setWindowTitle('일괄 이미지 생성'); self.resize(570,650); self.request=None
        root=QVBoxLayout(self); form=QFormLayout(); root.addLayout(form)
        self.designs=QListWidget()
        for id,name in NAMES.items(): self._item(self.designs,name,id,id==state.design_id)
        form.addRow('디자인',self.designs)
        self.sizes=QListWidget(); canvases=[state.canvas]+[CanvasSpec(w,h,state.canvas.ppi) for _,w,h in PRESETS]
        for c in dict.fromkeys(canvases): self._item(self.sizes,f'{c.width} × {c.height} · {c.ppi} PPI',c,c==state.canvas)
        form.addRow('해상도 (최대 5)',self.sizes)
        self.variations=QSpinBox(); self.variations.setRange(1,100); form.addRow('변형 수',self.variations)
        self.format=QComboBox(); self.format.addItems(['png','jpg','webp']); form.addRow('형식',self.format)
        self.seed=QLineEdit(str(state.seed)); self.seed.setMaxLength(10); form.addRow('Seed',self.seed)
        self.mode=QComboBox(); self.mode.addItems(['all','color','effects']); form.addRow('변형 모드',self.mode)
        self.quality=QSpinBox(); self.quality.setRange(1,100); self.quality.setValue(95); form.addRow('압축 품질',self.quality)
        self.webp=QComboBox(); self.webp.addItems(['무손실','손실']); form.addRow('WebP',self.webp)
        self.collision=QComboBox(); self.collision.addItems(['새 번호','건너뛰기']); form.addRow('이름 충돌',self.collision)
        self.directory=QLineEdit(); button=QPushButton('폴더 선택'); button.clicked.connect(self._browse); row=QHBoxLayout(); row.addWidget(self.directory); row.addWidget(button); form.addRow('저장 폴더',row)
        self.summary=QLabel(); self.summary.setWordWrap(True); root.addWidget(self.summary)
        self.designs.itemChanged.connect(self._count); self.sizes.itemChanged.connect(self._count); self.variations.valueChanged.connect(self._count); self._count()
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); buttons.accepted.connect(self._submit); buttons.rejected.connect(self.reject); root.addWidget(buttons)

    def _item(self,list_,label,value,checked):
        item=QListWidgetItem(label); item.setData(Qt.ItemDataRole.UserRole,value); item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable); item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked); list_.addItem(item)

    def _selected(self,list_):
        return tuple(list_.item(i).data(Qt.ItemDataRole.UserRole) for i in range(list_.count()) if list_.item(i).checkState()==Qt.CheckState.Checked)

    def _count(self,*_):
        d,c=self._selected(self.designs),self._selected(self.sizes); total=len(d)*len(c)*self.variations.value()
        self.summary.setText(f'총 {total:,}장 · 해상도 {len(c)}종 · 100장 초과 시 추가 확인')

    def _browse(self):
        value=QFileDialog.getExistingDirectory(self,'출력 폴더')
        if value: self.directory.setText(value)

    def _submit(self):
        from dataclasses import replace
        try:
            if not self.directory.text().strip(): raise ValueError('출력 폴더를 지정하세요.')
            r=BatchRequest(self._selected(self.designs),self.variations.value(),self._selected(self.sizes),self.format.currentText(),Path(self.directory.text()),int(self.seed.text()),self.mode.currentText(),collision=('number','skip')[self.collision.currentIndex()],quality=self.quality.value(),lossless=self.webp.currentIndex()==0)
            total=validate_request(r)
            if total>100:
                raw=sum(c.width*c.height*4 for c in r.canvases)*len(r.design_ids)*r.variations
                free=shutil.disk_usage(r.directory).free
                answer=QMessageBox.question(self,'대량 생성 확인',f'{total:,}장 생성\n비압축 RGBA 기준 {raw/1024**3:.2f} GiB, 여유 공간 {free/1024**3:.2f} GiB\n실제 저장 용량은 형식과 디자인에 따라 다릅니다. 계속할까요?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
                if answer!=QMessageBox.StandardButton.Yes: return
                r=replace(r,confirmed=True)
            self.request=r; self.accept()
        except (OSError,ValueError) as exc: self.summary.setText(f'입력 오류: {exc}')
