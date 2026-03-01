from __future__ import annotations

import importlib
import re
from dataclasses import dataclass

from PyQt6.QtCore import Qt, QStringListModel
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QCompleter, QPlainTextEdit

import keywords as keyword_store


def _language() -> tuple[dict[str, str], dict[str, str]]:
    importlib.reload(keyword_store)
    return dict(keyword_store.KEYWORDS), dict(keyword_store.MEME_BUILTINS)


def _word_before_cursor(editor: QPlainTextEdit) -> tuple[str, QTextCursor]:
    cursor = editor.textCursor()
    cursor.select(QTextCursor.SelectionType.WordUnderCursor)
    return cursor.selectedText(), cursor


@dataclass
class SymbolIndex:
    variables: set[str]
    functions: set[str]


class CompletionEngine:
    def __init__(self) -> None:
        self.keywords, self.meme_builtins = _language()
        self.symbols = SymbolIndex(variables=set(), functions=set())

    def reload_language(self) -> None:
        self.keywords, self.meme_builtins = _language()

    def reindex(self, source: str) -> None:
        var_pattern = re.compile(
            rf"^\s*{re.escape(self.keywords['VAR'])}\s+([A-Za-z_][A-Za-z0-9_]*)\b", re.MULTILINE
        )
        func_pattern = re.compile(
            rf"^\s*{re.escape(self.keywords['FUNC'])}\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(",
            re.MULTILINE,
        )
        loop_pattern = re.compile(
            rf"^\s*{re.escape(self.keywords['FOR'])}\s+([A-Za-z_][A-Za-z0-9_]*)\s+in\b",
            re.MULTILINE,
        )
        self.symbols.variables = set(var_pattern.findall(source)).union(loop_pattern.findall(source))
        self.symbols.functions = set(func_pattern.findall(source))

    def suggestions(self, prefix: str) -> list[str]:
        prefix_lower = prefix.lower()
        base_items = set(self.keywords.values())
        base_items.update(self.symbols.variables)
        base_items.update(self.symbols.functions)
        base_items.update(f"{name}()" for name in self.meme_builtins.keys())

        filtered = [item for item in base_items if item.lower().startswith(prefix_lower)]
        return sorted(filtered, key=lambda x: (0 if x in self.keywords.values() else 1, x.lower()))


class EditorCompleter:
    def __init__(self, editor: QPlainTextEdit) -> None:
        self.editor = editor
        self.engine = CompletionEngine()
        self.model = QStringListModel()
        self.completer = QCompleter(self.model, self.editor)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchFlag.MatchStartsWith)
        self.completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.completer.activated.connect(self._insert_completion)

    def reload_language(self) -> None:
        self.engine.reload_language()

    def reindex_document(self) -> None:
        self.engine.reindex(self.editor.toPlainText())

    def is_manual_trigger(self, event) -> bool:
        return bool(
            event.modifiers() & Qt.KeyboardModifier.ControlModifier
            and event.key() == Qt.Key.Key_Space
        )

    def maybe_auto_trigger(self, inserted_text: str) -> None:
        if not inserted_text:
            return
        if inserted_text[-1].isalnum() or inserted_text[-1] == "_":
            self.trigger()

    def trigger(self, force: bool = False) -> None:
        self.reindex_document()
        prefix, cursor = _word_before_cursor(self.editor)
        if not force and len(prefix) < 1:
            self.completer.popup().hide()
            return

        suggestions = self.engine.suggestions(prefix)
        if not suggestions:
            self.completer.popup().hide()
            return

        self.model.setStringList(suggestions)
        self.completer.setCompletionPrefix(prefix)
        completion_rect = self.editor.cursorRect()
        completion_rect.setWidth(
            self.completer.popup().sizeHintForColumn(0)
            + self.completer.popup().verticalScrollBar().sizeHint().width()
        )
        self.completer.complete(completion_rect)
        self._active_cursor = cursor

    def _insert_completion(self, completion: str) -> None:
        prefix, cursor = _word_before_cursor(self.editor)
        if not completion:
            return
        cursor.beginEditBlock()
        cursor.removeSelectedText()
        cursor.insertText(completion)
        cursor.endEditBlock()
        self.editor.setTextCursor(cursor)
