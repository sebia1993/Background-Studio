"""Design library based on the verified Python-rendered thumbnails."""
from pathlib import Path
from PySide6.QtCore import Qt,QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QListWidget,QListWidgetItem
from ..templates.registry import DESIGN_IDS

NAMES = dict(zip(DESIGN_IDS, ('네이비 시안 · Navy Cyan','화이트 사선 · White Diagonal','발광선 · Glowing Lines','블루 하프톤 · Blue Halftone','파스텔 메시 · Pastel Mesh','블랙 골드 · Black Gold','디지털 격자 · Digital Grid','베이지 종이 · Beige Paper')))

class LibraryPanel(QListWidget):
    def __init__(self):
        super().__init__()
        self.setIconSize(QSize(82,55))
        resources=Path(__file__).resolve().parents[1]/'resources'
        for id in DESIGN_IDS:
            item=QListWidgetItem(QIcon(str(resources/f'{id}-thumb.png')),NAMES[id])
            item.setData(Qt.ItemDataRole.UserRole,id)
            item.setSizeHint(QSize(230,62)); self.addItem(item)
