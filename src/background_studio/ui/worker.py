"""One cooperative QThread per render/export/batch job. No widgets in worker."""
from threading import Event
from PySide6.QtCore import QThread,Signal
from ..engine.renderer import render,RenderCancelled

class JobThread(QThread):
    result=Signal(object,object)
    error=Signal(object,str)
    progress=Signal(object,object)
    cancelled=Signal(object)

    def __init__(self,request_id,operation,event=None,parent=None):
        super().__init__(parent); self.request_id=request_id; self.operation=operation; self._cancel_event=event if event is not None else Event()

    def cancel(self): self._cancel_event.set()

    def run(self):
        try:
            result=self.operation(self._cancel_event.is_set,lambda p:self.progress.emit(self.request_id,p))
            # A successful return may already have committed files.
            self.result.emit(self.request_id,result)
        except RenderCancelled: self.cancelled.emit(self.request_id)
        except Exception as exc: self.error.emit(self.request_id,str(exc))

class RenderWorker(JobThread):
    def __init__(self,request_id,state,preview=True,event=None,parent=None,layer_cache=None):
        super().__init__(request_id,lambda cancel,progress:render(state,preview=preview,cancel=cancel,progress=lambda a,b:progress((a,b)),layer_cache=layer_cache),event,parent)
