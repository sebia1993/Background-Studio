"""Main-thread editor, newest-only preview, and a single cooperative job queue."""
from pathlib import Path
import secrets
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QAction,QPalette,QColor
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QSplitter,QScrollArea,QLabel,QProgressBar,QPushButton,QFileDialog,QMessageBox,QDialog,QFormLayout,QComboBox,QSpinBox,QDialogButtonBox)
from ..templates.registry import original,DESIGN_IDS
from ..project.storage import load_project,save_project
from ..export.image_writer import write_image
from ..export.batch import run_batch,BatchProgress
from ..engine.renderer import render
from ..engine.preview_cache import LayerPreviewCache
from .editor import Editor,PreviewGate,PreviewCache
from .worker import RenderWorker,JobThread
from .library_panel import LibraryPanel,NAMES
from .preview import PreviewPanel
from .settings_panel import SettingsPanel
from .layer_panel import LayerPanel
from .batch_dialog import BatchDialog

class MainWindow(QMainWindow):
    def __init__(self,state=None):
        super().__init__(); self.resize(1440,900); self.editor=Editor(state or original(DESIGN_IDS[0])); self.gate=PreviewGate(); self.cache=PreviewCache(max_bytes=8*1024*1024); self.layer_cache=LayerPreviewCache(max_bytes=24*1024*1024)
        self.active_job=None; self.pending_final=None; self.final_active=False; self.pending_preview=False; self.preview_request=None; self.closing=False; self._syncing=False
        self.system_palette=QApplication.palette(); self.system_style=QApplication.instance().style().objectName()
        self.timer=QTimer(self); self.timer.setSingleShot(True); self.timer.setInterval(200); self.timer.timeout.connect(self.start_preview)
        center=QWidget(); self.setCentralWidget(center); root=QVBoxLayout(center)
        heading=QLabel('Background Studio   ·   배경 디자인 제작'); heading.setStyleSheet('font-size: 20px; font-weight: 600; padding: 6px;'); root.addWidget(heading)
        toolbar=QHBoxLayout(); self.buttons=[]
        for title,callback in [('새 프로젝트',self.new_project),('열기',self.open_project),('저장',self.save),('이미지 내보내기',self.export),('일괄 생성',self.batch)]:
            b=QPushButton(title); b.clicked.connect(callback); toolbar.addWidget(b); self.buttons.append(b)
        toolbar.addStretch(); self.theme=QComboBox(); self.theme.addItems(['시스템 테마','라이트','다크']); self.theme.currentIndexChanged.connect(self.set_theme); toolbar.addWidget(self.theme); root.addLayout(toolbar)
        self.splitter=QSplitter(Qt.Orientation.Horizontal); root.addWidget(self.splitter,1)
        self.library=LibraryPanel(); self.preview=PreviewPanel(); self.settings=SettingsPanel(); self.layer_panel=LayerPanel()
        right=QWidget(); right_layout=QVBoxLayout(right); right_layout.addWidget(QLabel('캔버스 / 랜덤 설정')); right_layout.addWidget(self.settings); right_layout.addWidget(QLabel('레이어 (위에서 아래 순서)')); right_layout.addWidget(self.layer_panel); right_layout.addStretch()
        scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(right); self.splitter.addWidget(self.library); self.splitter.addWidget(self.preview); self.splitter.addWidget(scroll); self.splitter.setSizes([260,820,360]); self.splitter.setStretchFactor(1,1)
        bottom=QHBoxLayout(); self.message=QLabel('준비'); self.message.setWordWrap(True); self.progress=QProgressBar(); self.progress.setRange(0,100); self.progress.setValue(0); self.cancel_button=QPushButton('작업 취소'); self.cancel_button.setEnabled(False); self.cancel_button.clicked.connect(self.cancel_final)
        bottom.addWidget(self.message,1); bottom.addWidget(self.progress); bottom.addWidget(self.cancel_button); root.addLayout(bottom)
        self.library.currentItemChanged.connect(self.select_design)
        self.settings.canvas_changed.connect(lambda c:self.edit(lambda:self.editor.set_canvas(c),sync=True)); self.settings.seed_changed.connect(lambda s:self.edit(lambda:self.editor.set_seed(int(s)),sync=True))
        self.settings.random_requested.connect(lambda mode:self.edit(lambda:self.editor.randomize(mode,secrets.randbits(32)),sync=True)); self.settings.reset_requested.connect(lambda:self.edit(self.editor.reset_design,sync=True))
        self.layer_panel.edited.connect(lambda id,kw:self.edit(lambda:self.editor.edit_layer(id,**kw),layers=True)); self.layer_panel.moved.connect(lambda id,d:self.edit(lambda:self.editor.move_layer(id,d),layers=True)); self.layer_panel.reset_layer.connect(lambda id:self.edit(lambda:self.editor.reset_layer(id),layers=True))
        self.layer_panel.parameter.connect(lambda id,key,path,value:self.edit(lambda:self.editor.set_parameter(id,key,path,value)))
        self.sync(); self.changed()

    def set_theme(self,index):
        app=QApplication.instance()
        if index==0: app.setStyle(self.system_style); app.setPalette(self.system_palette); return
        app.setStyle('Fusion'); palette=QPalette()
        for role,color in ([(QPalette.ColorRole.Window,'#242832'),(QPalette.ColorRole.WindowText,'#f0f2f5'),(QPalette.ColorRole.Base,'#171b24'),(QPalette.ColorRole.AlternateBase,'#292e38'),(QPalette.ColorRole.Text,'#f0f2f5'),(QPalette.ColorRole.Button,'#343b48'),(QPalette.ColorRole.ButtonText,'#f0f2f5'),(QPalette.ColorRole.Highlight,'#376fc1'),(QPalette.ColorRole.HighlightedText,'#ffffff')] if index==2 else [(QPalette.ColorRole.Window,'#f0f3f7'),(QPalette.ColorRole.Base,'#ffffff'),(QPalette.ColorRole.Text,'#151b25'),(QPalette.ColorRole.WindowText,'#151b25'),(QPalette.ColorRole.Button,'#e6ebf2'),(QPalette.ColorRole.ButtonText,'#151b25'),(QPalette.ColorRole.Highlight,'#376fc1'),(QPalette.ColorRole.HighlightedText,'#ffffff')]): palette.setColor(role,QColor(color))
        app.setPalette(palette)

    def sync(self):
        self._syncing=True; self.library.setCurrentRow(DESIGN_IDS.index(self.editor.state.design_id)); self.settings.sync(self.editor.state); self.layer_panel.sync(self.editor.state); self._syncing=False

    def edit(self,operation,sync=False,layers=False):
        if self._syncing or self.final_active or self.closing:return
        try: operation()
        except (ValueError,TypeError) as exc:
            self.message.setText(f'설정 오류: {exc}'); return
        if sync:self.sync()
        elif layers:self.layer_panel.sync(self.editor.state)
        self.changed()

    def changed(self):
        if self.closing:return
        self.setWindowTitle(f'Background Studio — {NAMES[self.editor.state.design_id]}'+(' *' if self.editor.dirty else ''))
        id,event=self.gate.invalidate(); self.preview_request=(id,event,self.editor.state); self.pending_preview=True
        self.preview.status.setText('미리보기 갱신 중 · 이전 결과 표시'); self.timer.start()

    def start_preview(self):
        if self.closing or self.final_active or self.active_job is not None or self.preview_request is None or not self.pending_preview:return
        self.pending_preview=False; id,event,state=self.preview_request
        cached=self.cache.get(state)
        if cached is not None:self.accept_preview(id,cached); return
        self._launch(RenderWorker(id,state,True,event,self,layer_cache=self.layer_cache))

    def accept_preview(self,id,image):
        if self.gate.accepts(id) and not self.final_active:
            self.cache.put(self.preview_request[2],image); self.preview.set_image(image)
            c=self.editor.state.canvas; self.preview.status.setText(f'{c.width} × {c.height} px · 미리보기 {image.width} × {image.height} · {c.ppi} PPI')

    def _launch(self,job):
        self.active_job=job; job.result.connect(self._result); job.error.connect(self._error); job.progress.connect(self._progress); job.cancelled.connect(self._cancelled); job.finished.connect(self._finished); job.start()

    def _result(self,id,result):
        if isinstance(id,int): self.accept_preview(id,result)
        elif id=='batch': self.message.setText(f'일괄 결과: 성공 {result.success} / 실패 {result.failed} / 취소 {result.cancelled} · {result.manifest.name}')
        else:
            self.progress.setValue(100); self.message.setText(f'저장 완료: {result.name}')

    def _error(self,id,error):
        if not isinstance(id,int) or self.gate.accepts(id): self.message.setText(f'작업 오류: {error}')
        if isinstance(id,int) and self.gate.accepts(id):self.preview.status.setText('미리보기 오류')

    def _cancelled(self,id):
        if not isinstance(id,int):self.message.setText('작업 취소 완료')

    def _progress(self,id,value):
        if isinstance(id,int):return
        if isinstance(value,BatchProgress):
            self.progress.setValue(int(value.completed/value.total*100)); eta='—' if value.eta_seconds is None else f'{value.eta_seconds:.0f}초'
            self.message.setText(f'{value.completed}/{value.total} · 성공 {value.success} / 실패 {value.failed} / 취소 {value.cancelled} · 경과 {value.elapsed_seconds:.0f}초 · 남은 시간(추정) {eta} · {value.current or ""}')
        else:
            a,b=value; self.progress.setValue(int(a/b*90))

    def _finished(self):
        job=self.active_job
        if job is None:return
        self.active_job=None; job.deleteLater()
        if self.closing: self.close(); return
        if self.pending_final is not None:
            pending=self.pending_final; self.pending_final=None; self._launch(pending); return
        if self.final_active and not isinstance(job.request_id,int):
            self._set_final(False); self.changed()
        if self.pending_preview and not self.timer.isActive(): self.start_preview()

    def _set_final(self,active):
        self.final_active=active; self.library.setEnabled(not active); self.settings.setEnabled(not active); self.layer_panel.setEnabled(not active)
        for button in self.buttons:button.setEnabled(not active)
        self.cancel_button.setEnabled(active)

    def _start_final(self,job):
        if self.final_active or self.closing:return
        self._set_final(True); self.timer.stop(); self.gate.invalidate(); self.pending_preview=False; self.progress.setValue(0); self.message.setText('작업 준비 중')
        if self.active_job is not None: self.active_job.cancel(); self.pending_final=job
        else:self._launch(job)

    def cancel_final(self):
        if self.pending_final:
            self.pending_final.cancel(); self.pending_final.deleteLater(); self.pending_final=None; self._set_final(False); self.message.setText('작업 취소 완료'); self.changed()
        elif self.final_active and self.active_job:
            self.active_job.cancel(); self.message.setText('취소 요청 · 안전하게 정리 중')

    def can_discard(self):
        if not self.editor.dirty:return True
        b=QMessageBox.StandardButton
        result=QMessageBox.question(self,'저장하지 않은 변경','변경 사항을 저장할까요?',b.Save|b.Discard|b.Cancel,b.Cancel)
        return result==b.Discard or (result==b.Save and self.save())

    def select_design(self,item,previous=None):
        if self._syncing or not item:return
        id=item.data(Qt.ItemDataRole.UserRole)
        if id==self.editor.state.design_id:return
        if not self.can_discard(): self.sync(); return
        self.editor.load(original(id)); self.sync(); self.changed()

    def new_project(self):
        if self.can_discard():self.editor.load(original(self.editor.state.design_id)); self.sync(); self.changed()

    def open_project(self):
        if not self.can_discard():return
        name,_=QFileDialog.getOpenFileName(self,'프로젝트 열기','','Background Studio (*.bgstudio.json)')
        if not name:return
        try:self.editor.load(load_project(Path(name))); self.sync(); self.changed()
        except (ValueError,OSError) as exc:self.message.setText(f'열기 실패: {exc}')

    def save(self):
        name,_=QFileDialog.getSaveFileName(self,'새 프로젝트 파일로 저장',f'{self.editor.state.design_id}.bgstudio.json','Background Studio (*.bgstudio.json)')
        if not name:return False
        if not name.lower().endswith('.bgstudio.json'):name+='.bgstudio.json'
        try:save_project(self.editor.state,Path(name)); self.editor.mark_saved(); self.changed(); self.message.setText('프로젝트 저장 완료'); return True
        except (OSError,ValueError) as exc:self.message.setText(f'저장 실패: {exc}'); return False

    def export(self):
        dialog=QDialog(self); dialog.setWindowTitle('이미지 내보내기'); form=QFormLayout(dialog); quality=QSpinBox(); quality.setRange(1,100); quality.setValue(95); form.addRow('압축 품질',quality)
        mode=QComboBox(); mode.addItems(['무손실 WebP','손실 WebP']); form.addRow('WebP',mode); buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); form.addRow(buttons)
        if not dialog.exec():return
        name,filter_=QFileDialog.getSaveFileName(self,'이미지 내보내기',f'{self.editor.state.design_id}.png','PNG (*.png);;JPEG (*.jpg);;WebP (*.webp)')
        if not name:return
        path=Path(name); ext={'PNG (*.png)':'.png','JPEG (*.jpg)':'.jpg','WebP (*.webp)':'.webp'}.get(filter_,'.png')
        if not path.suffix:path=path.with_suffix(ext)
        state=self.editor.state; q=quality.value(); lossless=mode.currentIndex()==0
        def operation(cancel,progress):
            image=render(state,cancel=cancel,progress=lambda a,b:progress((a,b))); return write_image(image,path,ppi=state.canvas.ppi,quality=q,lossless=lossless,cancel=cancel)
        self._start_final(JobThread('export',operation,parent=self))

    def batch(self):
        dialog=BatchDialog(self.editor.state,self)
        if dialog.exec() and dialog.request:
            request=dialog.request; self._start_final(JobThread('batch',lambda cancel,progress:run_batch(request,cancel=cancel,progress=progress),parent=self))

    def closeEvent(self,event):
        if not self.closing and not self.can_discard():event.ignore(); return
        self.closing=True; self.timer.stop(); self.gate.close(); self.pending_preview=False
        if self.pending_final:self.pending_final.cancel(); self.pending_final.deleteLater(); self.pending_final=None
        if self.active_job:
            self.active_job.cancel(); self.message.setText('작업 종료 대기 중'); event.ignore(); return
        event.accept()
