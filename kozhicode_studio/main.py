from __future__ import annotations

import importlib
import sys
import tempfile
from pathlib import Path

from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import (
    QAction,
    QColor,
    QFileSystemModel,
    QFont,
    QKeyEvent,
    QPainter,
    QTextCharFormat,
    QTextCursor,
    QSyntaxHighlighter,
)
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTextBrowser,
    QTextEdit,
    QToolBar,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

import keywords as keyword_store
from autocomplete import EditorCompleter
from guide_panel import GuidePanel
from interpreter import INDENT_WIDTH, run_source
from theme import COLORS, EDITOR_FONT, EDITOR_FONT_SIZE, apply_theme

APP_NAME = "Kozhicode Studio"
TEMP_FILENAME = "temp.kozh"


def _language() -> tuple[dict[str, str], dict[str, str], str]:
    importlib.reload(keyword_store)
    return (
        dict(keyword_store.KEYWORDS),
        dict(keyword_store.MEME_BUILTINS),
        str(getattr(keyword_store, "APP_VERSION", "2.0.0")),
    )


class KozhiSyntaxHighlighter(QSyntaxHighlighter):
    def __init__(self, document):
        super().__init__(document)
        self.keywords, _, _ = _language()

        self.keyword_format = QTextCharFormat()
        self.keyword_format.setForeground(QColor("#8FB6FF"))
        self.keyword_format.setFontWeight(QFont.Weight.Bold)

        self.string_format = QTextCharFormat()
        self.string_format.setForeground(QColor("#B6D97A"))

        self.comment_format = QTextCharFormat()
        self.comment_format.setForeground(QColor("#6C7A90"))

        self.number_format = QTextCharFormat()
        self.number_format.setForeground(QColor("#F7C17A"))

    def refresh_keywords(self) -> None:
        self.keywords, _, _ = _language()
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:  # noqa: N802 (Qt API)
        import re

        for token in self.keywords.values():
            for match in re.finditer(rf"\b{re.escape(token)}\b", text):
                self.setFormat(match.start(), len(token), self.keyword_format)

        for match in re.finditer(r'"([^"\\]|\\.)*"|\'([^\'\\]|\\.)*\'', text):
            self.setFormat(match.start(), len(match.group(0)), self.string_format)

        for match in re.finditer(r"\b\d+(\.\d+)?\b", text):
            self.setFormat(match.start(), len(match.group(0)), self.number_format)

        comment_index = text.find("#")
        if comment_index != -1:
            self.setFormat(comment_index, len(text) - comment_index, self.comment_format)


class LineNumberArea(QWidget):
    def __init__(self, editor: "KozhiEditor"):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self):
        return self.editor.line_number_area_size()

    def paintEvent(self, event):
        self.editor.paint_line_number_area(event)


class KozhiEditor(QPlainTextEdit):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFont(QFont(EDITOR_FONT, EDITOR_FONT_SIZE))
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setTabStopDistance(INDENT_WIDTH * self.fontMetrics().horizontalAdvance(" "))

        self.line_number_area = LineNumberArea(self)
        self.highlighter = KozhiSyntaxHighlighter(self.document())
        self.completion = EditorCompleter(self)

        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self._highlight_editor_context)
        self.textChanged.connect(self.completion.reindex_document)

        self.update_line_number_area_width(0)
        self._highlight_editor_context()

    def refresh_language(self) -> None:
        self.highlighter.refresh_keywords()
        self.completion.reload_language()

    def line_number_area_size(self):
        digits = len(str(max(1, self.blockCount())))
        width = 12 + self.fontMetrics().horizontalAdvance("9") * digits
        return QRect(0, 0, width, 0).size()

    def update_line_number_area_width(self, _):
        self.setViewportMargins(self.line_number_area_size().width(), 0, 0, 0)

    def update_line_number_area(self, rect, dy):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(
            QRect(cr.left(), cr.top(), self.line_number_area_size().width(), cr.height())
        )

    def paint_line_number_area(self, event) -> None:
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor("#202631"))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.setPen(QColor("#6A768A"))
                painter.drawText(
                    0,
                    top,
                    self.line_number_area.width() - 6,
                    self.fontMetrics().height(),
                    Qt.AlignmentFlag.AlignRight,
                    number,
                )
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            block_number += 1

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if self.completion.is_manual_trigger(event):
            self.completion.trigger(force=True)
            return

        if event.key() == Qt.Key.Key_Tab and not event.modifiers():
            self.insertPlainText(" " * INDENT_WIDTH)
            return

        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            current_line = self._current_line_text()
            base_indent = len(current_line) - len(current_line.lstrip(" "))
            next_indent = base_indent + (INDENT_WIDTH if self._line_opens_block(current_line) else 0)
            super().keyPressEvent(event)
            self.insertPlainText(" " * next_indent)
            return

        super().keyPressEvent(event)
        self.completion.maybe_auto_trigger(event.text())

    def _current_line_text(self) -> str:
        cursor = self.textCursor()
        cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        return cursor.selectedText()

    def _line_opens_block(self, line_text: str) -> bool:
        kw, _, _ = _language()
        stripped = line_text.strip()
        if not stripped:
            return False
        if stripped in {kw["ELSE"], kw["TRY"]}:
            return True
        if stripped.startswith(f'{kw["ELIF"]} '):
            return True
        if stripped.startswith(kw["EXCEPT"]):
            return True
        starters = ["IF", "WHILE", "FOR", "FUNC", "CLASS"]
        return any(stripped.startswith(f'{kw[name]} ') for name in starters)

    def _highlight_editor_context(self) -> None:
        selections = []

        line_selection = QTextEdit.ExtraSelection()
        line_selection.format.setBackground(QColor(COLORS["line_highlight"]))
        line_selection.format.setProperty(QTextCharFormat.Property.FullWidthSelection, True)
        line_selection.cursor = self.textCursor()
        line_selection.cursor.clearSelection()
        selections.append(line_selection)

        pair = self._find_bracket_pair()
        if pair is not None:
            for index in pair:
                cursor = self.textCursor()
                cursor.setPosition(index)
                cursor.movePosition(QTextCursor.MoveOperation.NextCharacter, QTextCursor.MoveMode.KeepAnchor)
                sel = QTextEdit.ExtraSelection()
                sel.cursor = cursor
                sel.format.setBackground(QColor("#375A7F"))
                sel.format.setForeground(QColor("#F4F8FF"))
                selections.append(sel)

        self.setExtraSelections(selections)

    def _find_bracket_pair(self) -> tuple[int, int] | None:
        text = self.toPlainText()
        if not text:
            return None

        cursor_pos = self.textCursor().position()
        pairs = {"(": ")", "[": "]", "{": "}"}
        reverse_pairs = {value: key for key, value in pairs.items()}

        for check_pos in (cursor_pos - 1, cursor_pos):
            if check_pos < 0 or check_pos >= len(text):
                continue
            char = text[check_pos]
            if char in pairs:
                target = pairs[char]
                depth = 1
                for idx in range(check_pos + 1, len(text)):
                    if text[idx] == char:
                        depth += 1
                    elif text[idx] == target:
                        depth -= 1
                        if depth == 0:
                            return check_pos, idx
            elif char in reverse_pairs:
                target = reverse_pairs[char]
                depth = 1
                for idx in range(check_pos - 1, -1, -1):
                    if text[idx] == char:
                        depth += 1
                    elif text[idx] == target:
                        depth -= 1
                        if depth == 0:
                            return idx, check_pos
        return None


class KeywordReferenceTab(QWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        self.refresh_button = QPushButton("Refresh")
        self.viewer = QTextBrowser()
        self.viewer.setOpenExternalLinks(False)

        layout.addWidget(self.refresh_button)
        layout.addWidget(self.viewer, stretch=1)

        self.refresh_button.clicked.connect(self.refresh_content)
        self.refresh_content()

    def refresh_content(self) -> None:
        kw, meme_builtins, _ = _language()
        keyword_lines = "\n".join(f"- `{name}` -> `{value}`" for name, value in sorted(kw.items()))
        builtins_lines = "\n".join(
            f"- `{name}()` -> {description}" for name, description in sorted(meme_builtins.items())
        )
        self.viewer.setMarkdown(
            f"""
# Keyword Reference

## Core Keywords
{keyword_lines}

## Meme Built-ins
{builtins_lines}
"""
        )


class KozhicodeStudioWindow(QMainWindow):
    def __init__(self, project_root: Path):
        super().__init__()
        self.project_root = project_root
        self.current_file: Path | None = None

        _, _, app_version = _language()
        self.setWindowTitle(f"{APP_NAME} v{app_version}")
        self.resize(1400, 860)
        self._build_ui()

    def _build_ui(self) -> None:
        self._build_toolbar()

        root = QWidget(self)
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(8, 8, 8, 8)
        root_layout.setSpacing(8)
        self.setCentralWidget(root)

        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        root_layout.addWidget(main_splitter)

        self.sidebar_tabs = QTabWidget()
        self.sidebar_tabs.setMinimumWidth(340)
        self.sidebar_tabs.setMaximumWidth(420)
        main_splitter.addWidget(self.sidebar_tabs)

        self._build_explorer_tab()
        self.guide_tab = GuidePanel(self.copy_snippet_to_editor)
        self.sidebar_tabs.addTab(self.guide_tab, "Learn Kozhicode")
        self.keyword_tab = KeywordReferenceTab()
        self.sidebar_tabs.addTab(self.keyword_tab, "Keywords")

        right_splitter = QSplitter(Qt.Orientation.Vertical)
        main_splitter.addWidget(right_splitter)

        self.editor = KozhiEditor()
        right_splitter.addWidget(self.editor)

        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setFont(QFont(EDITOR_FONT, 10))
        self.console.setStyleSheet(f"QTextEdit {{ background: {COLORS['bg_console']}; }}")
        right_splitter.addWidget(self.console)

        main_splitter.setStretchFactor(0, 0)
        main_splitter.setStretchFactor(1, 1)
        right_splitter.setStretchFactor(0, 3)
        right_splitter.setStretchFactor(1, 1)

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Main")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        run_action = QAction("Run", self)
        run_action.setShortcut("F5")
        run_action.triggered.connect(self.run_code)
        toolbar.addAction(run_action)

        open_action = QAction("Open", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_file)
        toolbar.addAction(open_action)

        save_action = QAction("Save", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.save_file)
        toolbar.addAction(save_action)

        clear_action = QAction("Clear Console", self)
        clear_action.setShortcut("Ctrl+L")
        clear_action.triggered.connect(self.clear_console)
        toolbar.addAction(clear_action)

    def _build_explorer_tab(self) -> None:
        explorer_root = QWidget()
        explorer_layout = QVBoxLayout(explorer_root)
        explorer_layout.setContentsMargins(8, 8, 8, 8)
        explorer_layout.setSpacing(8)

        self.fs_model = QFileSystemModel(self)
        self.fs_model.setRootPath(str(self.project_root))
        self.explorer_tree = QTreeView()
        self.explorer_tree.setModel(self.fs_model)
        self.explorer_tree.setRootIndex(self.fs_model.index(str(self.project_root)))
        self.explorer_tree.doubleClicked.connect(self._open_from_explorer)
        self.explorer_tree.setAlternatingRowColors(True)
        self.explorer_tree.setHeaderHidden(False)
        self.explorer_tree.setColumnWidth(0, 240)
        self.explorer_tree.hideColumn(2)
        self.explorer_tree.hideColumn(3)
        explorer_layout.addWidget(self.explorer_tree)

        self.sidebar_tabs.addTab(explorer_root, "Explorer")

    def _open_from_explorer(self, index) -> None:
        path = Path(self.fs_model.filePath(index))
        if path.is_dir():
            return
        self._load_file(path)

    def _load_file(self, file_path: Path) -> None:
        try:
            content = file_path.read_text(encoding="utf-8")
        except OSError as exc:
            QMessageBox.critical(self, "Open Failed", str(exc))
            return

        self.editor.setPlainText(content)
        self.current_file = file_path
        _, _, version = _language()
        self.setWindowTitle(f"{APP_NAME} v{version} - {file_path.name}")

    def open_file(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Open Kozhicode File",
            str(self.project_root),
            "Kozhicode Files (*.kozh);;All Files (*.*)",
        )
        if not selected:
            return
        self._load_file(Path(selected))

    def save_file(self) -> None:
        target = self.current_file
        if target is None:
            selected, _ = QFileDialog.getSaveFileName(
                self,
                "Save Kozhicode File",
                str(self.project_root / "program.kozh"),
                "Kozhicode Files (*.kozh);;All Files (*.*)",
            )
            if not selected:
                return
            target = Path(selected)

        try:
            target.write_text(self.editor.toPlainText(), encoding="utf-8")
        except OSError as exc:
            QMessageBox.critical(self, "Save Failed", str(exc))
            return

        self.current_file = target
        _, _, version = _language()
        self.setWindowTitle(f"{APP_NAME} v{version} - {target.name}")
        self._append_stdout(f"Saved: {target}\n")

    def clear_console(self) -> None:
        self.console.clear()

    def _append_stdout(self, text: str) -> None:
        self._append_console(text, QColor(COLORS["fg_primary"]))

    def _append_stderr(self, text: str) -> None:
        self._append_console(text, QColor(COLORS["error"]))

    def _append_console(self, text: str, color: QColor) -> None:
        if not text:
            return
        cursor = self.console.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        fmt.setForeground(color)
        cursor.insertText(text, fmt)
        self.console.setTextCursor(cursor)
        self.console.ensureCursorVisible()

    def _input_dialog(self, prompt: str = "") -> str:
        value, ok = QInputDialog.getText(self, "Kozhicode Input", prompt or "Input:")
        if not ok:
            raise RuntimeError("Input cancelled by user.")
        return value

    def run_code(self) -> None:
        self.editor.refresh_language()
        self.keyword_tab.refresh_content()
        self.guide_tab.refresh_content()

        source = self.editor.toPlainText()
        temp_file = Path(tempfile.gettempdir()) / TEMP_FILENAME
        try:
            temp_file.write_text(source, encoding="utf-8")
        except OSError as exc:
            self._append_stderr(f"Could not write temp file: {exc}\n")
            return

        result = run_source(source, filename=str(temp_file), input_func=self._input_dialog)
        if result.console_was_cleared:
            self.clear_console()
        if result.stdout:
            self._append_stdout(result.stdout)
        if result.stderr:
            self._append_stderr(result.stderr)
        if not result.stdout and not result.stderr:
            self._append_stdout("Program finished with no output.\n")

    def copy_snippet_to_editor(self, code: str) -> None:
        cursor = self.editor.textCursor()
        if cursor.hasSelection():
            cursor.removeSelectedText()
        if self.editor.toPlainText().strip():
            if not self.editor.toPlainText().endswith("\n"):
                cursor.movePosition(QTextCursor.MoveOperation.End)
                cursor.insertText("\n")
            else:
                cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(code)
        self.editor.setFocus()


def main() -> int:
    app = QApplication(sys.argv)
    apply_theme(app)

    project_root = Path.cwd()
    window = KozhicodeStudioWindow(project_root=project_root)

    if len(sys.argv) > 1:
        startup_file = Path(sys.argv[1])
        if startup_file.exists():
            window._load_file(startup_file)

    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
