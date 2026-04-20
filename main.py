"""
Entry point: Multi-Core Load Balancing Scheduler (interactive demo).
"""
from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from src.ui_manager import UIManager


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = UIManager()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
