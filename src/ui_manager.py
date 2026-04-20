"""
PyQt6 UI: landing page, configuration, animated simulation, and results with Gantt chart.
Uses optional pyttsx3 text-to-speech for the spoken explanation.
"""
from __future__ import annotations

import csv
import threading
from typing import List, Optional

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
    QFileDialog,
)

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from .models import Process
from .scheduler import Scheduler, SimulationResult


LANDING_INTRO = (
    "Imagine you have multiple workers and many tasks. Instead of overloading one worker "
    "while others stand idle, tasks are spread out so everyone stays busy and the job gets done sooner."
)

CONCEPT_BULLETS = (
    "A CPU core is like one worker: it can do one piece of work at a time in this simple model.\n"
    "A process is like a task: it takes a certain amount of work time, called burst time.\n"
    "Load balancing matters because fair sharing avoids bottlenecks, shortens waiting, "
    "and helps the whole system finish faster."
)

FULL_SPOKEN_EXPLANATION = (
    "Welcome to the Multi-Core Load Balancing Scheduler demo. "
    + LANDING_INTRO
    + " Think of each CPU core as a worker, and each process as a task with arrival time and burst time. "
    "The scheduler places new tasks on the least busy core. If one core’s waiting line grows much larger "
    "than another’s, a waiting task may move to a lighter core—that is migration. "
    "The animation uses discrete time steps, like slicing real CPU time into small equal slots. "
    "Click Start Simulation when you are ready."
)

LIGHT_THEME = """
QMainWindow {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #f8fafc, stop:1 #eef2ff);
}
QWidget {
    font-family: "Segoe UI", "Inter", "Helvetica Neue", sans-serif;
    color: #0f172a;
}
QFrame#card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 16px;
}
QLabel#sectionTitle {
    font-size: 24px;
    font-weight: 700;
    color: #0f172a;
}
QLabel#subtleText {
    color: #64748b;
}
QPushButton {
    border: none;
    border-radius: 12px;
    padding: 10px 18px;
    background: #e2e8f0;
    color: #0f172a;
    font-weight: 600;
}
QPushButton:hover {
    background: #cbd5e1;
}
QPushButton:pressed {
    padding-top: 11px;
}
QPushButton#primaryButton {
    color: white;
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #6366F1, stop:1 #4f46e5);
}
QPushButton#primaryButton:hover {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #575ade, stop:1 #4338ca);
}
QPushButton#secondaryButton {
    color: white;
    background: #22C55E;
}
QPushButton#secondaryButton:hover {
    background: #16a34a;
}
QLineEdit, QSpinBox, QTableWidget, QTextEdit, QSlider, QScrollArea {
    border-radius: 12px;
}
QSpinBox, QLineEdit {
    border: 1px solid #cbd5e1;
    background: #ffffff;
    min-height: 34px;
    padding: 2px 8px;
}
QSpinBox:focus, QLineEdit:focus {
    border: 1px solid #6366F1;
}
QTableWidget {
    border: 1px solid #dbe3f0;
    gridline-color: #eef2f7;
    background: #ffffff;
    alternate-background-color: #f8fafc;
    selection-background-color: #e0e7ff;
    selection-color: #312e81;
}
QHeaderView::section {
    background: #f1f5f9;
    border: none;
    border-bottom: 1px solid #e2e8f0;
    padding: 8px;
    color: #334155;
    font-weight: 600;
}
QTextEdit {
    border: 1px solid #dbe3f0;
    background: #ffffff;
    padding: 8px;
}
QProgressBar {
    border: 1px solid #dbe3f0;
    border-radius: 9px;
    text-align: center;
    background: #f8fafc;
    min-height: 18px;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #6366F1, stop:1 #22C55E);
    border-radius: 8px;
}
QToolTip {
    background: #0f172a;
    color: #f8fafc;
    border: 1px solid #1e293b;
    padding: 6px;
}
"""

DARK_THEME = """
QMainWindow { background: #0b1220; }
QWidget { font-family: "Segoe UI", "Inter", sans-serif; color: #e2e8f0; }
QFrame#card { background: #111827; border: 1px solid #273449; border-radius: 16px; }
QLabel#sectionTitle { color: #f8fafc; font-size: 24px; font-weight: 700; }
QLabel#subtleText { color: #94a3b8; }
QPushButton { border: none; border-radius: 12px; padding: 10px 18px; background: #1f2937; color: #e2e8f0; font-weight: 600; }
QPushButton:hover { background: #374151; }
QPushButton#primaryButton { color: white; background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #6366F1, stop:1 #4338ca); }
QPushButton#secondaryButton { color: white; background: #16a34a; }
QSpinBox, QLineEdit { border: 1px solid #334155; background: #0f172a; min-height: 34px; padding: 2px 8px; color: #e2e8f0; }
QTableWidget { border: 1px solid #334155; gridline-color: #1e293b; background: #0f172a; alternate-background-color: #0b1424; selection-background-color: #312e81; selection-color: #e0e7ff; }
QHeaderView::section { background: #111827; border: none; border-bottom: 1px solid #334155; padding: 8px; color: #cbd5e1; font-weight: 600; }
QTextEdit { border: 1px solid #334155; background: #0f172a; color: #dbeafe; padding: 8px; }
QProgressBar { border: 1px solid #334155; border-radius: 9px; text-align: center; background: #0f172a; min-height: 18px; color: #e2e8f0; }
QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #6366F1, stop:1 #22C55E); border-radius: 8px; }
"""


def _process_color(pid: int) -> QColor:
    palette = [
        "#2563eb",
        "#dc2626",
        "#16a34a",
        "#ca8a04",
        "#9333ea",
        "#db2777",
        "#0891b2",
        "#ea580c",
        "#4f46e5",
        "#059669",
    ]
    return QColor(palette[(pid - 1) % len(palette)])


class AnimatedStackedWidget(QStackedWidget):
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._anim: Optional[QPropertyAnimation] = None

    def fade_to(self, index: int) -> None:
        if index == self.currentIndex():
            return
        self.setCurrentIndex(index)
        page = self.currentWidget()
        if page is None:
            return
        effect = QGraphicsOpacityEffect(page)
        page.setGraphicsEffect(effect)
        self._anim = QPropertyAnimation(effect, b"opacity", self)
        self._anim.setDuration(260)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._anim.finished.connect(lambda: page.setGraphicsEffect(None))
        self._anim.start()


class _MiniPreviewBars(QWidget):
    """Small animated bars for landing quick demo preview."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(72)
        self._phase = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(260)

    def _tick(self) -> None:
        self._phase = (self._phase + 1) % 24
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ANN001
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#f8fafc"))
        widths = [20, 30, 42, 28, 36, 24]
        x = 12
        for i, w in enumerate(widths):
            h = 14 + ((self._phase + i * 3) % 14)
            y = self.height() - h - 10
            col = QColor("#6366F1") if i % 2 == 0 else QColor("#22C55E")
            painter.setBrush(col)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(x, y, w, h, 7, 7)
            x += w + 10


class _DistributionPreviewWidget(QWidget):
    """Live visual preview of process to core assignment from current inputs."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(260)
        self._cores = 1
        self._items: List[tuple[int, int, int]] = []

    def set_preview_data(self, cores: int, items: List[tuple[int, int, int]]) -> None:
        self._cores = max(1, cores)
        self._items = items
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ANN001
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#f8fafc"))
        if self._cores < 1:
            return
        lane_h = max(30, int((self.height() - 24) / self._cores))
        max_burst = max([b for _, _, b in self._items], default=1)
        core_loads = [0] * self._cores
        mapped: List[tuple[int, int, int]] = []
        for pid, arr, burst in sorted(self._items, key=lambda x: (x[1], x[0])):
            idx = min(range(self._cores), key=lambda i: core_loads[i])
            mapped.append((pid, idx, burst))
            core_loads[idx] += burst

        for c in range(self._cores):
            top = 8 + c * lane_h
            painter.setPen(QColor("#cbd5e1"))
            painter.setBrush(QColor("#ffffff"))
            painter.drawRoundedRect(8, top, self.width() - 16, lane_h - 8, 9, 9)
            painter.setPen(QColor("#64748b"))
            painter.drawText(16, top + 18, f"Core {c}")

        for pid, cid, burst in mapped:
            top = 8 + cid * lane_h + 8
            start_x = 84 + int((self.width() - 120) * (sum(1 for x in mapped if x[1] == cid and x[0] < pid) * 0.08))
            width = max(26, int((self.width() - 140) * (burst / max_burst) * 0.5))
            col = _process_color(pid)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(col)
            painter.drawRoundedRect(start_x, top, width, lane_h - 24, 7, 7)
            painter.setPen(QColor("#ffffff"))
            painter.drawText(start_x + 7, top + 16, f"P{pid}")

class _LaneWidget(QWidget):
    """One horizontal lane per core: queue chips + executing block + load meter."""

    def __init__(self, core_id: int, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.core_id = core_id
        self.setMinimumHeight(72)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._frame: dict = {}
        self._highlight = False

    def set_frame_data(self, data: dict) -> None:
        self._frame = data
        self.update()

    def set_migration_highlight(self, enabled: bool) -> None:
        self._highlight = enabled
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ANN001
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        grad = QLinearGradient(0, 0, w, 0)
        grad.setColorAt(0.0, QColor("#f8fafc"))
        grad.setColorAt(1.0, QColor("#e2e8f0"))
        painter.fillRect(0, 0, w, h, grad)
        border_color = QColor("#f59e0b") if self._highlight else QColor("#cbd5e1")
        pen_w = 2 if self._highlight else 1
        painter.setPen(QPen(border_color, pen_w))
        painter.drawRoundedRect(4, 4, w - 8, h - 8, 8, 8)

        status = "Active" if self._frame.get("running_pid") is not None else "Idle"
        painter.setPen(QColor("#0f172a"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        painter.drawText(16, 26, f"Core {self.core_id} ({status})")

        lane_y = 34
        lane_h = 28
        x = 96
        q = self._frame.get("queue") or []
        for pid in q[:8]:
            col = _process_color(pid)
            painter.setBrush(col)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(x, lane_y, 36, lane_h, 6, 6)
            painter.setPen(QColor("#ffffff"))
            painter.drawText(x + 6, lane_y + 19, f"P{pid}")
            x += 44
        if len(q) > 8:
            painter.setPen(QColor("#64748b"))
            painter.drawText(x + 4, lane_y + 19, f"+{len(q) - 8} more")

        run = self._frame.get("running_pid")
        if run is not None:
            col = _process_color(int(run))
            bx = max(x + 12, 220)
            painter.setBrush(col.lighter(108))
            painter.setPen(QPen(col.darker(120), 2))
            painter.drawRoundedRect(bx, lane_y - 2, 160, lane_h + 4, 8, 8)
            painter.setPen(QColor("#0f172a"))
            painter.drawText(bx + 10, lane_y + 17, f"RUN P{run}")
            rem = self._frame.get("running_remaining")
            if rem is not None:
                painter.drawText(bx + 88, lane_y + 17, f"left: {rem}")

        load = int(self._frame.get("load") or 0)
        painter.setPen(QColor("#64748b"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(w - 160, 26, f"Load (remaining work): {load}")


class UIManager(QMainWindow):
    """Owns all pages: landing, setup table, animation, and matplotlib results."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Multi-Core Load Balancing Scheduler")
        self.resize(1200, 780)
        self._dark_mode = False
        self.setStyleSheet(LIGHT_THEME)
        self._result: Optional[SimulationResult] = None
        self._lane_widgets: List[_LaneWidget] = []
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._animation_step)
        self._frame_index = 0
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._tts_lock = threading.Lock()
        self._metric_bars: List[QProgressBar] = []
        self._gantt_hover = None
        self._gantt_conn_id: Optional[int] = None
        self._speed_to_interval = {"1x": 140, "2x": 80, "4x": 45}
        self._last_hovered_row = -1

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._build_navbar()
        layout.addWidget(self.navbar)

        self.stack = AnimatedStackedWidget()
        layout.addWidget(self.stack)

        self._build_landing()
        self._build_config()
        self._build_animation()
        self._build_results()

        self.stack.setCurrentIndex(0)
        self.stack.currentChanged.connect(self._update_navbar)
        self._update_navbar(0)
        QTimer.singleShot(700, self._show_onboarding_tip)

    def _build_navbar(self) -> None:
        self.navbar = QFrame()
        self.navbar.setStyleSheet("background: rgba(255,255,255,0.96); border-bottom: 1px solid #dbe3f0;")
        self.navbar.setFixedHeight(58)
        nav = QHBoxLayout(self.navbar)
        nav.setContentsMargins(18, 8, 18, 8)
        nav.setSpacing(10)
        title = QLabel("Multi-Core Load Balancing Scheduler")
        title.setStyleSheet("font-weight: 700;")
        self.lbl_nav_step = QLabel("Step 1 / 4")
        self.lbl_nav_step.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.btn_nav_back = QPushButton("Back")
        self.btn_nav_next = QPushButton("Next")
        self.btn_nav_home = QPushButton("Home")
        self.btn_nav_back.clicked.connect(self._go_back)
        self.btn_nav_next.clicked.connect(self._go_next)
        self.btn_nav_home.clicked.connect(self._go_home)
        nav.addWidget(title, stretch=2)
        nav.addWidget(self.lbl_nav_step, stretch=2)
        nav.addStretch()
        nav.addWidget(self.btn_nav_back)
        nav.addWidget(self.btn_nav_next)
        nav.addWidget(self.btn_nav_home)

    def _update_navbar(self, idx: int) -> None:
        self.lbl_nav_step.setText(f"Step {idx + 1} / 4")
        self.btn_nav_back.setEnabled(idx > 0)
        self.btn_nav_next.setEnabled(idx < self.stack.count() - 1)

    def _go_back(self) -> None:
        idx = max(0, self.stack.currentIndex() - 1)
        self.stack.fade_to(idx)

    def _go_next(self) -> None:
        idx = min(self.stack.count() - 1, self.stack.currentIndex() + 1)
        self.stack.fade_to(idx)

    def _go_home(self) -> None:
        self.stack.fade_to(0)

    def _card(self, inner: QWidget) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        shadow = QGraphicsDropShadowEffect(blurRadius=28, xOffset=0, yOffset=8)
        shadow.setColor(QColor(15, 23, 42, 40))
        card.setGraphicsEffect(shadow)
        v = QVBoxLayout(card)
        v.setContentsMargins(24, 24, 24, 24)
        v.addWidget(inner)
        return card

    def _build_landing(self) -> None:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page_layout.addWidget(scroll)
        content = QWidget()
        scroll.setWidget(content)

        v = QVBoxLayout(content)
        v.setContentsMargins(64, 52, 64, 52)
        v.setSpacing(18)

        step = QLabel("Step 1 of 4  •  Introduction")
        step.setObjectName("subtleText")
        step.setAlignment(Qt.AlignmentFlag.AlignLeft)

        title = QLabel("Multi-Core Load Balancing Scheduler")
        title.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        title.setObjectName("sectionTitle")
        title.setWordWrap(True)
        title.setAlignment(Qt.AlignmentFlag.AlignLeft)

        subtitle = QLabel(LANDING_INTRO)
        subtitle.setFont(QFont("Segoe UI", 12))
        subtitle.setWordWrap(True)
        subtitle.setObjectName("subtleText")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignLeft)

        hero_bullets = QLabel(
            "• ⚙ CPU cores run in parallel to process tasks faster<br>"
            "• 🔀 Smart balancing keeps workloads fair across cores<br>"
            "• 📈 Live visuals show execution, migration, and outcomes"
        )
        hero_bullets.setWordWrap(True)
        hero_bullets.setObjectName("subtleText")
        hero_bullets.setStyleSheet("background: rgba(99, 102, 241, 0.08); padding: 14px; border-radius: 12px;")

        self.demo_preview = _MiniPreviewBars()
        self.demo_preview.setToolTip("Quick demo preview: bars represent running tasks over time.")
        hero_illustration = QLabel(
            "🧠 CPU Cores\n\nCore 1  ▮▮▮▯\nCore 2  ▮▮▯▯\nCore 3  ▮▮▮▮\n\nTasks are distributed for balanced execution."
        )
        hero_illustration.setMinimumHeight(230)
        hero_illustration.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero_illustration.setStyleSheet(
            "background: rgba(34,197,94,0.10); border: 1px solid #c9efd7; border-radius: 14px; font-weight: 600;"
        )

        features = QHBoxLayout()
        for txt in ("Parallel Processing", "Smart Load Balancing", "Faster Execution"):
            label = QLabel(txt)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setMinimumHeight(72)
            label.setStyleSheet(
                "background: #ffffff; border: 1px solid #dbe3f0; border-radius: 14px; font-weight: 600;"
            )
            features.addWidget(label)

        how_steps = QLabel(
            "<b>How it works (3 steps)</b><br>"
            "1) Configure cores and processes.<br>"
            "2) Run and watch live execution.<br>"
            "3) Analyze utilization, migration, and timing metrics."
        )
        how_steps.setWordWrap(True)
        how_steps.setStyleSheet("background: #f8fafc; border: 1px solid #dbe3f0; border-radius: 12px; padding: 12px;")

        why = QLabel(
            "<b>Why this matters</b><br>"
            "Balanced scheduling improves responsiveness, minimizes wait time, and demonstrates how modern multicore systems improve throughput."
        )
        why.setWordWrap(True)
        why.setObjectName("subtleText")
        why.setStyleSheet("background: #fff7ed; border: 1px solid #fed7aa; border-radius: 12px; padding: 12px;")

        btn_row = QHBoxLayout()
        self.btn_start = QPushButton("Start Simulation")
        self.btn_start.setObjectName("primaryButton")
        self.btn_start.setMinimumHeight(48)
        self.btn_start.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_start.clicked.connect(lambda: self.stack.fade_to(1))

        self.btn_listen = QPushButton("Listen Explanation")
        self.btn_listen.setMinimumHeight(48)
        self.btn_listen.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_listen.clicked.connect(self._speak_explanation)

        self.chk_dark = QCheckBox("Dark mode")
        self.chk_dark.toggled.connect(self._toggle_dark_mode)

        btn_row.addWidget(self.btn_start)
        btn_row.addWidget(self.btn_listen)
        btn_row.addWidget(self.chk_dark)
        btn_row.addStretch()

        inner = QWidget()
        inner_l = QVBoxLayout(inner)
        inner_l.setSpacing(14)
        inner_l.addWidget(step)
        split = QHBoxLayout()
        left = QVBoxLayout()
        left.addWidget(title)
        left.addWidget(subtitle)
        left.addWidget(hero_bullets)
        split.addLayout(left, stretch=3)
        right = QVBoxLayout()
        right.addWidget(hero_illustration)
        right.addWidget(QLabel("<b>Quick Demo Preview</b>"))
        right.addWidget(self.demo_preview)
        split.addLayout(right, stretch=2)
        inner_l.addLayout(split)
        inner_l.addLayout(features)
        inner_l.addWidget(how_steps)
        inner_l.addWidget(why)
        inner_l.addLayout(btn_row)

        v.addWidget(self._card(inner))
        v.addStretch()
        self.stack.addWidget(page)

    def _build_config(self) -> None:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page_layout.addWidget(scroll)
        content_widget = QWidget()
        scroll.setWidget(content_widget)

        v = QVBoxLayout(content_widget)
        v.setContentsMargins(40, 32, 40, 32)
        v.setSpacing(14)

        step = QLabel("Step 2 of 4  •  Configure simulation")
        step.setObjectName("subtleText")

        head = QLabel("Simulation setup")
        head.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        head.setObjectName("sectionTitle")

        hint = QLabel(
            "Choose how many cores and processes to simulate. "
            "Set each process arrival time and burst time (CPU work units)."
        )
        hint.setWordWrap(True)
        hint.setObjectName("subtleText")
        hint.setText(
            "What to do on this page:\n"
            "• Select number of cores and processes.\n"
            "• Fill Arrival time (when process enters) and Burst time (execution time).\n"
            "• Review distribution preview before running."
        )
        hint.setStyleSheet("background: #eef2ff; border: 1px solid #c7d2fe; border-radius: 12px; padding: 10px;")

        form = QHBoxLayout()
        self.spin_cores = QSpinBox()
        self.spin_cores.setRange(1, 8)
        self.spin_cores.setValue(3)
        self.spin_cores.setToolTip("How many CPU cores are available.")
        self.spin_cores.valueChanged.connect(self._update_setup_preview)
        self.spin_procs = QSpinBox()
        self.spin_procs.setRange(1, 16)
        self.spin_procs.setValue(5)
        self.spin_procs.valueChanged.connect(self._resize_table)
        self.spin_procs.setToolTip("How many processes to schedule.")

        form.addWidget(QLabel("Cores:"))
        form.addWidget(self.spin_cores)
        form.addSpacing(24)
        form.addWidget(QLabel("Processes:"))
        form.addWidget(self.spin_procs)
        form.addStretch()

        self.table = QTableWidget(5, 2)
        self.table.setHorizontalHeaderLabels(["Arrival time", "Burst time"])
        self.table.setAlternatingRowColors(True)
        self.table.setMouseTracking(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setToolTip("Arrival Time: when a process enters the system.\nBurst Time: CPU work units needed.")
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.itemChanged.connect(self._update_setup_preview)
        self.table.currentCellChanged.connect(self._highlight_active_row)
        self.table.setStyleSheet(
            "QTableWidget::item:hover { background: #e2e8f0; }"
            "QTableWidget::item:selected { border: 1px solid #6366F1; }"
        )
        self._fill_demo_table()
        self.table.horizontalHeaderItem(0).setToolTip("Arrival time = entry time into ready queue")
        self.table.horizontalHeaderItem(1).setToolTip("Burst time = total CPU units required")

        self.btn_autofill = QPushButton("Auto-fill sample data")
        self.btn_autofill.clicked.connect(self._autofill_sample_data)
        self.btn_reset = QPushButton("Reset")
        self.btn_reset.clicked.connect(self._reset_setup_values)

        self.btn_run = QPushButton("Run load-balanced simulation")
        self.btn_run.setObjectName("secondaryButton")
        self.btn_run.setMinimumHeight(44)
        self.btn_run.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_run.clicked.connect(self._run_simulation)

        back = QPushButton("← Back to introduction")
        back.setFlat(True)
        back.setCursor(Qt.CursorShape.PointingHandCursor)
        back.clicked.connect(lambda: self.stack.fade_to(0))

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setSpacing(10)
        left_layout.addLayout(form)
        util_row = QHBoxLayout()
        util_row.addWidget(self.btn_autofill)
        util_row.addWidget(self.btn_reset)
        util_row.addStretch()
        left_layout.addLayout(util_row)
        left_layout.addWidget(self.table)

        self.setup_preview = _DistributionPreviewWidget()
        preview_panel = QWidget()
        preview_layout = QVBoxLayout(preview_panel)
        preview_layout.addWidget(QLabel("<b>How tasks will be distributed</b>"))
        preview_hint = QLabel("Preview of estimated process spread across cores based on current inputs.")
        preview_hint.setObjectName("subtleText")
        preview_hint.setWordWrap(True)
        preview_layout.addWidget(preview_hint)
        preview_layout.addWidget(self.setup_preview, stretch=1)

        scenario = QLabel(
            "<b>Example scenario</b><br>"
            "If multiple tasks arrive at t=0, scheduler spreads them to lighter cores first. "
            "Long burst tasks may trigger migration to improve balance."
        )
        scenario.setWordWrap(True)
        scenario.setStyleSheet("background: #ecfeff; border: 1px solid #a5f3fc; border-radius: 12px; padding: 10px;")
        preview_layout.addWidget(scenario)

        content = QHBoxLayout()
        content.addWidget(left_panel, stretch=3)
        content.addWidget(preview_panel, stretch=2)

        inner = QWidget()
        vl = QVBoxLayout(inner)
        vl.addWidget(step)
        vl.addWidget(head)
        vl.addWidget(hint)
        vl.addLayout(content)
        row = QHBoxLayout()
        row.addWidget(back)
        row.addStretch()
        row.addWidget(self.btn_run)
        vl.addLayout(row)

        v.addWidget(self._card(inner))
        v.addStretch()
        self.stack.addWidget(page)
        self._update_setup_preview()

    def _fill_demo_table(self) -> None:
        demo = [(0, 5), (0, 3), (1, 8), (2, 2), (3, 4)]
        for i, (a, b) in enumerate(demo):
            a_item = QTableWidgetItem(str(a))
            a_item.setToolTip("Arrival time (>=0)")
            b_item = QTableWidgetItem(str(b))
            b_item.setToolTip("Burst time (>=1)")
            self.table.setItem(i, 0, a_item)
            self.table.setItem(i, 1, b_item)

    def _resize_table(self) -> None:
        n = self.spin_procs.value()
        self.table.setRowCount(n)
        for r in range(n):
            if self.table.item(r, 0) is None:
                item = QTableWidgetItem(str(r))
                item.setToolTip("Arrival time (>=0)")
                self.table.setItem(r, 0, item)
            if self.table.item(r, 1) is None:
                item = QTableWidgetItem(str(3 + (r % 4)))
                item.setToolTip("Burst time (>=1)")
                self.table.setItem(r, 1, item)
        self._update_setup_preview()

    def _update_setup_preview(self) -> None:
        if not hasattr(self, "setup_preview"):
            return
        items: List[tuple[int, int, int]] = []
        for r in range(self.table.rowCount()):
            a_item = self.table.item(r, 0)
            b_item = self.table.item(r, 1)
            try:
                arr = int(a_item.text().strip()) if a_item else r
                burst = int(b_item.text().strip()) if b_item else 1
            except ValueError:
                continue
            items.append((r + 1, max(0, arr), max(1, burst)))
        self.setup_preview.set_preview_data(self.spin_cores.value(), items)

    def _highlight_active_row(self, row: int, col: int, prev_row: int, prev_col: int) -> None:  # noqa: ARG002
        for r in range(self.table.rowCount()):
            for c in range(self.table.columnCount()):
                item = self.table.item(r, c)
                if item is None:
                    continue
                if r == row:
                    item.setBackground(QColor("#dbeafe" if not self._dark_mode else "#1e293b"))
                else:
                    if self._dark_mode:
                        item.setBackground(QColor("#0f172a"))
                    else:
                        item.setBackground(QColor("#ffffff" if r % 2 == 0 else "#f8fafc"))
        self._last_hovered_row = row

    def _autofill_sample_data(self) -> None:
        self.spin_procs.setValue(6)
        sample = [(0, 4), (1, 5), (1, 2), (2, 8), (3, 3), (4, 6)]
        self.table.setRowCount(len(sample))
        for i, (a, b) in enumerate(sample):
            self.table.setItem(i, 0, QTableWidgetItem(str(a)))
            self.table.setItem(i, 1, QTableWidgetItem(str(b)))
        self._update_setup_preview()

    def _reset_setup_values(self) -> None:
        self.spin_cores.setValue(3)
        self.spin_procs.setValue(5)
        self.table.setRowCount(5)
        self._fill_demo_table()
        self._update_setup_preview()

    def _build_animation(self) -> None:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        outer_scroll = QScrollArea()
        outer_scroll.setWidgetResizable(True)
        page_layout.addWidget(outer_scroll)
        content_widget = QWidget()
        outer_scroll.setWidget(content_widget)

        v = QVBoxLayout(content_widget)
        v.setContentsMargins(32, 24, 32, 24)
        v.setSpacing(12)

        step = QLabel("Step 3 of 4  •  Live simulation")
        step.setObjectName("subtleText")

        self.lbl_anim_title = QLabel("Simulation replay")
        self.lbl_anim_title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))

        self.lbl_clock = QLabel("Time: 0")
        self.lbl_clock.setStyleSheet("font-size: 20px; font-weight: 700; color: #0f172a;")
        self.lbl_active_process = QLabel("Active process: -")
        self.lbl_completed = QLabel("Completed: 0")
        self.lbl_status = QLabel("Status: Running")
        self.lbl_legend_anim = QLabel("Legend: process colors map to P1, P2, ...")
        self.lbl_legend_anim.setObjectName("subtleText")

        status_row = QHBoxLayout()
        for w in (self.lbl_clock, self.lbl_active_process, self.lbl_completed, self.lbl_status):
            box = QLabel(w.text())
            box.setObjectName("subtleText")
            box.setAlignment(Qt.AlignmentFlag.AlignCenter)
            box.setMinimumHeight(56)
            box.setStyleSheet(
                "background: rgba(99, 102, 241, 0.1); border: 1px solid #dbe3f0; border-radius: 12px; font-weight: 600;"
            )
            status_row.addWidget(box)
            if w is self.lbl_clock:
                self._clock_card = box
            elif w is self.lbl_active_process:
                self._active_card = box
            elif w is self.lbl_completed:
                self._done_card = box
            else:
                self._status_card = box

        self.anim_area = QWidget()
        self.anim_layout = QVBoxLayout(self.anim_area)
        self.anim_layout.setSpacing(10)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.anim_area)

        ctrl = QHBoxLayout()
        self.slider_frame = QSlider(Qt.Orientation.Horizontal)
        self.slider_frame.setMinimum(0)
        self.slider_frame.setMaximum(0)
        self.slider_frame.valueChanged.connect(self._seek_frame)

        self.btn_play = QPushButton("Pause")
        self.btn_play.setCheckable(True)
        self.btn_play.setChecked(False)
        self.btn_play.clicked.connect(self._toggle_play)

        self.btn_skip = QPushButton("Skip to results")
        self.btn_skip.clicked.connect(lambda: self.stack.fade_to(3))
        self.btn_back_setup = QPushButton("Back to setup")
        self.btn_back_setup.clicked.connect(lambda: self.stack.fade_to(1))
        self.btn_restart_anim = QPushButton("Restart replay")
        self.btn_restart_anim.clicked.connect(self._restart_animation_replay)

        speed_label = QLabel("Speed:")
        self.btn_speed_1x = QToolButton()
        self.btn_speed_2x = QToolButton()
        self.btn_speed_4x = QToolButton()
        for b, txt in ((self.btn_speed_1x, "1x"), (self.btn_speed_2x, "2x"), (self.btn_speed_4x, "4x")):
            b.setText(txt)
            b.setCheckable(True)
            b.clicked.connect(lambda checked=False, speed=txt: self._set_playback_speed(speed))
        self.btn_speed_1x.setChecked(True)

        ctrl.addWidget(QLabel("Timeline:"))
        ctrl.addWidget(self.slider_frame, stretch=1)
        ctrl.addWidget(self.btn_play)
        ctrl.addWidget(speed_label)
        ctrl.addWidget(self.btn_speed_1x)
        ctrl.addWidget(self.btn_speed_2x)
        ctrl.addWidget(self.btn_speed_4x)
        ctrl.addWidget(self.btn_restart_anim)
        ctrl.addWidget(self.btn_back_setup)
        ctrl.addWidget(self.btn_skip)

        self.explainer_now = QTextEdit()
        self.explainer_now.setReadOnly(True)
        self.explainer_now.setMaximumHeight(96)
        self.explainer_now.setPlaceholderText("What is happening now will be explained here.")

        v.addWidget(step)
        v.addWidget(self.lbl_anim_title)
        v.addLayout(status_row)
        helper = QLabel("Watch each core lane: colored chips are queued tasks, highlighted block is currently running process.")
        helper.setObjectName("subtleText")
        helper.setWordWrap(True)
        v.addWidget(helper)
        v.addWidget(self.lbl_legend_anim)
        v.addWidget(scroll, stretch=1)
        v.addWidget(QLabel("<b>What is happening now?</b>"))
        v.addWidget(self.explainer_now)
        v.addLayout(ctrl)

        self.stack.addWidget(page)

    def _build_results(self) -> None:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page_layout.addWidget(scroll)
        content_widget = QWidget()
        scroll.setWidget(content_widget)

        v = QVBoxLayout(content_widget)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(14)

        step = QLabel("Step 4 of 4  •  Performance dashboard")
        step.setObjectName("subtleText")

        head = QLabel("Results & Gantt chart")
        head.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        head.setObjectName("sectionTitle")

        self.metrics_label = QLabel()
        self.metrics_label.setWordWrap(True)
        self.metrics_label.setObjectName("subtleText")

        cards_row = QHBoxLayout()
        self.card_wait = QLabel("Avg Waiting\n0.00")
        self.card_turn = QLabel("Avg Turnaround\n0.00")
        self.card_cpu = QLabel("CPU Utilization\n0.0%")
        for card in (self.card_wait, self.card_turn, self.card_cpu):
            card.setAlignment(Qt.AlignmentFlag.AlignCenter)
            card.setMinimumHeight(88)
            card.setStyleSheet(
                "background: rgba(99, 102, 241, 0.1); border: 1px solid #dbe3f0; border-radius: 14px; font-weight: 600;"
            )
            cards_row.addWidget(card)

        self.legend_label = QLabel("Legend: process colors shown directly on chart")
        self.legend_label.setObjectName("subtleText")

        self.core_util_wrap = QWidget()
        self.core_util_layout = QVBoxLayout(self.core_util_wrap)
        self.core_util_layout.setContentsMargins(0, 0, 0, 0)
        self.core_util_layout.setSpacing(6)

        self.migration_log = QTextEdit()
        self.migration_log.setReadOnly(True)
        self.migration_log.setMaximumHeight(140)
        self.migration_log.setPlaceholderText("Migration events will appear here…")
        self.migration_log.setStyleSheet("font-family: Consolas, 'Courier New', monospace;")

        self.figure = Figure(figsize=(10, 4), layout="tight")
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setMinimumSize(980, 520)
        self.chart_scroll = QScrollArea()
        self.chart_scroll.setWidgetResizable(True)
        self.chart_scroll.setWidget(self.canvas)
        self.chart_scroll.setMinimumHeight(360)

        self.final_expl = QTextEdit()
        self.final_expl.setReadOnly(True)
        self.insights = QTextEdit()
        self.insights.setReadOnly(True)
        self.insights.setMaximumHeight(94)
        self.insights.setPlaceholderText("Insights will be generated after simulation.")

        btn_row = QHBoxLayout()
        again = QPushButton("New simulation")
        again.clicked.connect(self._restart_to_config)
        back_sim = QPushButton("Back to simulation")
        back_sim.clicked.connect(lambda: self.stack.fade_to(2))
        home = QPushButton("Back to introduction")
        home.clicked.connect(self._restart_to_landing)
        export = QPushButton("Export Results (CSV)")
        export.clicked.connect(self._export_results_csv)
        export_img = QPushButton("Export Dashboard Image")
        export_img.clicked.connect(self._export_results_image)
        btn_row.addWidget(again)
        btn_row.addWidget(back_sim)
        btn_row.addWidget(home)
        btn_row.addWidget(export)
        btn_row.addWidget(export_img)
        btn_row.addStretch()

        v.addWidget(QLabel("<b>Performance Summary</b>"))
        v.addWidget(step)
        v.addWidget(head)
        v.addLayout(cards_row)
        v.addWidget(self.metrics_label)
        v.addWidget(QLabel("<b>Core Utilization</b>"))
        v.addWidget(QLabel("<b>Core utilization</b>"))
        v.addWidget(self.core_util_wrap)
        v.addWidget(self.legend_label)
        v.addWidget(QLabel("<b>Migration Activity</b>"))
        v.addWidget(self.migration_log)
        how_read = QLabel("How to read this chart: horizontal bars show which process ran on each core over time.")
        how_read.setObjectName("subtleText")
        v.addWidget(how_read)
        v.addWidget(self.chart_scroll, stretch=1)
        v.addWidget(QLabel("<b>Insights</b>"))
        v.addWidget(self.insights)
        v.addWidget(QLabel("<b>How it works (for your viva)</b>"))
        v.addWidget(self.final_expl)
        v.addLayout(btn_row)

        self.stack.addWidget(page)

    def _speak_explanation(self) -> None:
        text = FULL_SPOKEN_EXPLANATION + " " + CONCEPT_BULLETS.replace("\n", " ")

        def job() -> None:
            if not self._tts_lock.acquire(blocking=False):
                return
            try:
                import pyttsx3  # type: ignore

                engine = pyttsx3.init()
                engine.setProperty("rate", 178)
                engine.say(text)
                engine.runAndWait()
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(
                    self,
                    "Audio",
                    f"Could not play speech ({exc}).\nInstall pyttsx3 and a system voice, then try again.",
                )
            finally:
                self._tts_lock.release()

        threading.Thread(target=job, daemon=True).start()

    def _show_onboarding_tip(self) -> None:
        QMessageBox.information(
            self,
            "Quick guide",
            "1) Configure cores/processes on Step 2.\n"
            "2) Run simulation and watch live state on Step 3.\n"
            "3) Review dashboard analytics and insights on Step 4.",
        )

    def _toggle_dark_mode(self, enabled: bool) -> None:
        self._dark_mode = enabled
        self.setStyleSheet(DARK_THEME if enabled else LIGHT_THEME)
        self._update_setup_preview()

    def _set_cell_state(self, row: int, col: int, valid: bool) -> None:
        item = self.table.item(row, col)
        if item is None:
            return
        bg = QColor("#fef2f2") if not valid else QColor("#ffffff")
        if self._dark_mode and valid:
            bg = QColor("#0f172a")
        item.setBackground(bg)
        if not valid:
            item.setForeground(QColor("#dc2626"))
        else:
            item.setForeground(QColor("#e2e8f0") if self._dark_mode else QColor("#0f172a"))

    def _run_simulation(self) -> None:
        self.btn_run.setText("Running simulation...")
        self.btn_run.setEnabled(False)
        QApplication.processEvents()
        n = self.spin_procs.value()
        cores = self.spin_cores.value()
        processes: List[Process] = []
        try:
            for r in range(n):
                a_item = self.table.item(r, 0)
                b_item = self.table.item(r, 1)
                if a_item is None or b_item is None:
                    raise ValueError("Fill every row.")
                a = int(a_item.text().strip())
                b = int(b_item.text().strip())
                if b < 1:
                    self._set_cell_state(r, 1, False)
                    raise ValueError("Burst time must be at least 1.")
                if a < 0:
                    self._set_cell_state(r, 0, False)
                    raise ValueError("Arrival time cannot be negative.")
                self._set_cell_state(r, 0, True)
                self._set_cell_state(r, 1, True)
                processes.append(Process(pid=r + 1, arrival_time=a, burst_time=b))
        except ValueError as e:
            QMessageBox.warning(self, "Invalid input", str(e))
            self.btn_run.setText("Run load-balanced simulation")
            self.btn_run.setEnabled(True)
            return

        sch = Scheduler(processes, cores)
        self._result = sch.run()

        for w in self._lane_widgets:
            w.deleteLater()
        self._lane_widgets.clear()
        while self.anim_layout.count():
            item = self.anim_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for i in range(cores):
            lane = _LaneWidget(i)
            self._lane_widgets.append(lane)
            self.anim_layout.addWidget(lane)

        self.slider_frame.setMaximum(max(0, len(self._result.frames) - 1))
        self.slider_frame.setValue(0)
        self._frame_index = 0
        self._apply_frame(0)

        self._populate_results()

        self.stack.fade_to(2)
        self.btn_play.setChecked(False)
        self.btn_play.setText("Pause")
        self.lbl_status.setText("Status: Running")
        self._anim_timer.start(self._speed_to_interval["1x"])
        self.btn_run.setText("Run load-balanced simulation")
        self.btn_run.setEnabled(True)

    def _populate_results(self) -> None:
        if self._result is None:
            return
        r = self._result
        lines = [
            f"<b>Average waiting time:</b> {r.avg_waiting_time:.2f} time units",
            f"<b>Average turnaround time:</b> {r.avg_turnaround_time:.2f} time units",
            f"<b>CPU utilization:</b> {r.cpu_utilization_percent:.1f}% "
            f"(busy time / {r.num_cores} cores × makespan {r.makespan})",
            "<b>Load per core (fraction of time busy):</b> "
            + ", ".join(f"Core-{i}: {r.load_per_core[i]*100:.1f}%" for i in range(r.num_cores)),
        ]
        self.metrics_label.setText("<br>".join(lines))
        self.card_wait.setText(f"Average Waiting Time\n{r.avg_waiting_time:.2f}")
        self.card_turn.setText(f"Average Turnaround Time\n{r.avg_turnaround_time:.2f}")
        self.card_cpu.setText(f"CPU Utilization\n{r.cpu_utilization_percent:.1f}%")

        while self.core_util_layout.count():
            item = self.core_util_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._metric_bars.clear()
        for i in range(r.num_cores):
            row = QHBoxLayout()
            row.addWidget(QLabel(f"Core {i}"))
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setFormat(f"{r.load_per_core[i] * 100:.1f}%")
            row.addWidget(bar, stretch=1)
            self.core_util_layout.addLayout(row)
            self._metric_bars.append(bar)
            target = int(r.load_per_core[i] * 100)
            bar.setValue(0)
            anim = QPropertyAnimation(bar, b"value", self)
            anim.setDuration(480)
            anim.setStartValue(0)
            anim.setEndValue(target)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.start()
            bar._anim = anim  # type: ignore[attr-defined]

        migration_lines = [f"⟶ {m}" for m in r.migration_events] if r.migration_events else ["No migrations in this run."]
        self.migration_log.setPlainText("\n".join(migration_lines))
        self.final_expl.setPlainText(r.final_explanation)

        peak_core = max(range(r.num_cores), key=lambda i: r.load_per_core[i]) if r.num_cores else 0
        imbalance = (max(r.load_per_core) - min(r.load_per_core)) * 100 if r.load_per_core else 0
        self.insights.setPlainText(
            f"• Core {peak_core} handled the highest load.\n"
            f"• Load spread difference across cores: {imbalance:.1f}%.\n"
            f"• Migration events observed: {len(r.migration_events)}.\n"
            f"• CPU utilization reached {r.cpu_utilization_percent:.1f}% across {r.num_cores} cores."
        )

        self.figure.clear()
        gs = self.figure.add_gridspec(2, 2, height_ratios=[2.0, 1.2])
        ax = self.figure.add_subplot(gs[0, :])
        ax_pie = self.figure.add_subplot(gs[1, 0])
        ax_bar = self.figure.add_subplot(gs[1, 1])
        self._gantt_hover = ax.annotate(
            "",
            xy=(0, 0),
            xytext=(12, 12),
            textcoords="offset points",
            bbox=dict(boxstyle="round,pad=0.35", fc="#0f172a", ec="#334155"),
            color="white",
            fontsize=8,
        )
        self._gantt_hover.set_visible(False)
        gantt_bars = []
        if not r.gantt_segments:
            ax.text(0.5, 0.5, "No CPU activity recorded.", ha="center", va="center")
        else:
            seen = set()
            for pid, cid, st, en in r.gantt_segments:
                width = en - st
                col = _process_color(pid).name()
                label = f"P{pid}" if pid not in seen else "_"
                seen.add(pid)
                bars = ax.barh(
                    cid,
                    width,
                    left=st,
                    height=0.55,
                    color=col,
                    edgecolor="#0f172a",
                    linewidth=0.4,
                    label=label,
                )
                gantt_bars.append((bars[0], pid, cid, st, en))
            ax.set_xlabel("Time")
            ax.set_ylabel("Core")
            ax.set_yticks(list(range(r.num_cores)))
            ax.set_yticklabels([f"Core {i}" for i in range(r.num_cores)])
            ax.set_title("Gantt chart — who runs on which core over time")
            handles, labels = ax.get_legend_handles_labels()
            by_label = dict(zip(labels, handles))
            ax.legend(by_label.values(), by_label.keys(), loc="upper right", fontsize=8, ncol=2)
            ax.grid(True, axis="x", linestyle="--", alpha=0.35)
            self.legend_label.setText("Legend: " + "  ".join(f"P{i}" for i in sorted(seen)))
            ax.set_xlim(0, max(en for _, _, _, en in r.gantt_segments) + 1)

        load_vals = [max(0.001, x) for x in r.load_per_core] if r.load_per_core else [1]
        load_labels = [f"Core {i}" for i in range(r.num_cores)] if r.load_per_core else ["Core 0"]
        colors = [_process_color(i + 1).name() for i in range(len(load_vals))]
        ax_pie.pie(load_vals, labels=load_labels, autopct="%1.1f%%", colors=colors, textprops={"fontsize": 7})
        ax_pie.set_title("CPU usage per core", fontsize=9)

        comp_labels = [f"P{m.pid}" for m in r.process_metrics]
        comp_vals = [m.completion_time for m in r.process_metrics]
        ax_bar.bar(comp_labels, comp_vals, color="#6366F1", alpha=0.85)
        ax_bar.set_title("Process completion times", fontsize=9)
        ax_bar.tick_params(axis="x", labelrotation=40, labelsize=7)
        ax_bar.grid(True, axis="y", linestyle="--", alpha=0.3)

        def on_hover(event) -> None:  # noqa: ANN001
            if event.inaxes != ax:
                if self._gantt_hover:
                    self._gantt_hover.set_visible(False)
                    self.canvas.draw_idle()
                return
            for rect, pid, cid, st, en in gantt_bars:
                contains, _ = rect.contains(event)
                if not contains:
                    continue
                if self._gantt_hover:
                    self._gantt_hover.xy = (event.xdata, event.ydata)
                    self._gantt_hover.set_text(
                        f"P{pid}\nCore {cid}\nStart {st}\nEnd {en}\nDuration {en-st}"
                    )
                    self._gantt_hover.set_visible(True)
                    self.canvas.draw_idle()
                return
            if self._gantt_hover:
                self._gantt_hover.set_visible(False)
                self.canvas.draw_idle()

        if self._gantt_conn_id is not None:
            self.canvas.mpl_disconnect(self._gantt_conn_id)
        self._gantt_conn_id = self.canvas.mpl_connect("motion_notify_event", on_hover)
        self.canvas.draw()

    def _apply_frame(self, idx: int) -> None:
        if self._result is None or not self._lane_widgets:
            return
        frames = self._result.frames
        if not frames:
            return
        idx = max(0, min(idx, len(frames) - 1))
        fr = frames[idx]
        self.lbl_clock.setText(f"Time: {fr['time']}")
        active = [row["running_pid"] for row in fr["cores"] if row["running_pid"] is not None]
        active_txt = ", ".join(f"P{p}" for p in active) if active else "None"
        self.lbl_active_process.setText(f"Active process: {active_txt}")
        completed = 0
        if self._result is not None:
            completed = sum(1 for m in self._result.process_metrics if m.completion_time <= fr["time"])
        self.lbl_completed.setText(f"Completed: {completed}")
        if hasattr(self, "_clock_card"):
            self._clock_card.setText(self.lbl_clock.text())
            self._active_card.setText(self.lbl_active_process.text())
            self._done_card.setText(self.lbl_completed.text())
            self._status_card.setText(self.lbl_status.text())

        explain = "Scheduler dispatching ready tasks to least loaded cores."
        hot_cores = set()
        for ev in (self._result.migration_events if self._result else []):
            if ev.startswith(f"t={fr['time']}:"):
                explain = ev
                if "Core-" in ev:
                    parts = ev.replace("(", "").replace(")", "").replace("→", " ").split()
                    for token in parts:
                        if token.startswith("Core-"):
                            try:
                                hot_cores.add(int(token.split("-")[1]))
                            except (IndexError, ValueError):
                                pass
        if hasattr(self, "explainer_now"):
            self.explainer_now.setPlainText(f"→ {explain}")

        for lw in self._lane_widgets:
            cid = lw.core_id
            row = fr["cores"][cid]
            lw.set_frame_data(row)
            lw.set_migration_highlight(cid in hot_cores)

    def _animation_step(self) -> None:
        if self._result is None:
            return
        if self.btn_play.isChecked():
            return
        n = len(self._result.frames)
        if n == 0:
            return
        self._frame_index += 1
        if self._frame_index >= n:
            self._frame_index = n - 1
            self._anim_timer.stop()
            self.lbl_status.setText("Status: Completed")
            self.stack.fade_to(3)
            return
        self.slider_frame.blockSignals(True)
        self.slider_frame.setValue(self._frame_index)
        self.slider_frame.blockSignals(False)
        self._apply_frame(self._frame_index)

    def _seek_frame(self, v: int) -> None:
        self._frame_index = v
        self._apply_frame(v)

    def _toggle_play(self) -> None:
        if self.btn_play.isChecked():
            self.btn_play.setText("Resume")
            self.lbl_status.setText("Status: Paused")
            if hasattr(self, "_status_card"):
                self._status_card.setText(self.lbl_status.text())
            self._anim_timer.stop()
        else:
            self.btn_play.setText("Pause")
            self.lbl_status.setText("Status: Running")
            if hasattr(self, "_status_card"):
                self._status_card.setText(self.lbl_status.text())
            if self._result and self._frame_index < len(self._result.frames) - 1:
                active_speed = "1x"
                for b, txt in ((self.btn_speed_2x, "2x"), (self.btn_speed_4x, "4x")):
                    if b.isChecked():
                        active_speed = txt
                self._anim_timer.start(self._speed_to_interval[active_speed])

    def _set_playback_speed(self, speed: str) -> None:
        self.btn_speed_1x.setChecked(speed == "1x")
        self.btn_speed_2x.setChecked(speed == "2x")
        self.btn_speed_4x.setChecked(speed == "4x")
        if not self.btn_play.isChecked() and self._anim_timer.isActive():
            self._anim_timer.start(self._speed_to_interval[speed])

    def _restart_animation_replay(self) -> None:
        if self._result is None:
            return
        self._frame_index = 0
        self.slider_frame.blockSignals(True)
        self.slider_frame.setValue(0)
        self.slider_frame.blockSignals(False)
        self._apply_frame(0)
        self.btn_play.setChecked(False)
        self.btn_play.setText("Pause")
        self.lbl_status.setText("Status: Running")
        if hasattr(self, "_status_card"):
            self._status_card.setText(self.lbl_status.text())
        self._anim_timer.start(self._speed_to_interval["1x"])

    def _restart_to_config(self) -> None:
        self.stack.fade_to(1)

    def _restart_to_landing(self) -> None:
        self.stack.fade_to(0)

    def _export_results_csv(self) -> None:
        if self._result is None:
            QMessageBox.information(self, "Export", "Run a simulation first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Results", "scheduler_results.csv", "CSV Files (*.csv)")
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["PID", "Arrival", "Burst", "Completion", "Turnaround", "Waiting"])
                for p in self._result.process_metrics:
                    writer.writerow(
                        [
                            p.pid,
                            p.arrival_time,
                            p.burst_time,
                            p.completion_time,
                            p.turnaround_time,
                            p.waiting_time,
                        ]
                    )
            QMessageBox.information(self, "Export", "Results exported successfully.")
        except OSError as exc:
            QMessageBox.warning(self, "Export failed", str(exc))

    def _export_results_image(self) -> None:
        if self._result is None:
            QMessageBox.information(self, "Export", "Run a simulation first.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Dashboard Image",
            "scheduler_dashboard.png",
            "PNG Files (*.png)",
        )
        if not path:
            return
        try:
            self.figure.savefig(path, dpi=170, bbox_inches="tight")
            QMessageBox.information(self, "Export", "Dashboard image exported successfully.")
        except OSError as exc:
            QMessageBox.warning(self, "Export failed", str(exc))

