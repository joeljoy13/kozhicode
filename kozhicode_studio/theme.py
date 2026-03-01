from __future__ import annotations

from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication

EDITOR_FONT = "Consolas"
EDITOR_FONT_SIZE = 11

COLORS = {
    "bg_window": "#1E232B",
    "bg_sidebar": "#222833",
    "bg_editor": "#1A1F27",
    "bg_console": "#161B22",
    "bg_panel": "#2A313D",
    "fg_primary": "#E4EAF4",
    "fg_muted": "#9AA7BA",
    "accent": "#56A8FF",
    "error": "#FF7B72",
    "success": "#8BD17C",
    "line_highlight": "#242B35",
}

APP_STYLESHEET = f"""
QMainWindow {{
    background: {COLORS["bg_window"]};
    color: {COLORS["fg_primary"]};
}}
QWidget {{
    color: {COLORS["fg_primary"]};
    font-size: 12px;
}}
QTabWidget::pane {{
    border: 1px solid #2f3745;
    background: {COLORS["bg_sidebar"]};
    border-radius: 8px;
}}
QTabBar::tab {{
    background: #2a303b;
    color: {COLORS["fg_muted"]};
    border: 1px solid #374051;
    border-bottom: none;
    padding: 7px 12px;
    margin-right: 4px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}}
QTabBar::tab:selected {{
    background: {COLORS["bg_sidebar"]};
    color: {COLORS["fg_primary"]};
}}
QTreeView, QTextBrowser, QTextEdit, QPlainTextEdit {{
    background: {COLORS["bg_editor"]};
    border: 1px solid #323a48;
    border-radius: 6px;
    selection-background-color: #39506E;
    color: {COLORS["fg_primary"]};
}}
QPushButton {{
    background: #2C3442;
    border: 1px solid #3A4455;
    border-radius: 6px;
    padding: 6px 12px;
}}
QPushButton:hover {{
    background: #364154;
}}
QPushButton:pressed {{
    background: #415067;
}}
QSplitter::handle {{
    background: #303844;
}}
QToolBar {{
    background: {COLORS["bg_panel"]};
    border-bottom: 1px solid #3A4455;
    spacing: 8px;
    padding: 4px;
}}
QScrollBar:vertical {{
    background: #1f2530;
    width: 11px;
    margin: 0px;
}}
QScrollBar::handle:vertical {{
    background: #465063;
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
"""


def apply_theme(app: QApplication) -> None:
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(COLORS["bg_window"]))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(COLORS["fg_primary"]))
    palette.setColor(QPalette.ColorRole.Base, QColor(COLORS["bg_editor"]))
    palette.setColor(QPalette.ColorRole.Text, QColor(COLORS["fg_primary"]))
    palette.setColor(QPalette.ColorRole.Button, QColor(COLORS["bg_panel"]))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(COLORS["fg_primary"]))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(COLORS["accent"]))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#0B1118"))

    app.setPalette(palette)
    app.setStyleSheet(APP_STYLESHEET)
