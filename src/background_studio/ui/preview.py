"""Bounded raster preview with a checkerboard alpha background and zoom."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage,QPixmap,QPainter,QColor
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QScrollArea,QLabel,QComboBox

class PreviewPanel(QWidget):
    def __init__(self):
        super().__init__(); self.image=None
        root=QVBoxLayout(self); bar=QHBoxLayout(); self.status=QLabel('미리보기 준비 중')
        self.zoom=QComboBox(); self.zoom.addItems(['화면 맞춤','50%','100%','150%','200%'])
        bar.addWidget(self.status,1); bar.addWidget(self.zoom); root.addLayout(bar)
        self.scroll=QScrollArea(); self.scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label=QLabel(); self.scroll.setWidget(self.label); root.addWidget(self.scroll,1)
        self.zoom.currentIndexChanged.connect(self.refresh)

    def set_image(self,image):
        self.image=image; self.refresh()

    def resizeEvent(self,event):
        super().resizeEvent(event); self.refresh()

    def refresh(self,*_):
        if self.image is None: return
        image=self.image.convert('RGBA'); w,h=image.size
        q=QImage(image.tobytes(),w,h,w*4,QImage.Format.Format_RGBA8888).copy()
        scale=min(self.scroll.viewport().width()/w,self.scroll.viewport().height()/h,1.0) if self.zoom.currentIndex()==0 else (0.5,1,1.5,2)[self.zoom.currentIndex()-1]
        width,height=max(1,int(w*scale)),max(1,int(h*scale))
        pix=QPixmap(width,height); pix.fill(QColor('#e4e7eb'))
        painter=QPainter(pix)
        try:
            for y in range(0,height,12):
                for x in range(0,width,12):
                    if (x//12+y//12)%2: painter.fillRect(x,y,12,12,QColor('#c4cbd3'))
            painter.drawImage(pix.rect(),q)
        finally: painter.end()
        self.label.setPixmap(pix); self.label.resize(width,height)
