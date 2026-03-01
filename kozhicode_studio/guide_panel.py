from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Callable

from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

import keywords as keyword_store


def _keywords() -> dict[str, str]:
    importlib.reload(keyword_store)
    return dict(keyword_store.KEYWORDS)


@dataclass
class ExampleSnippet:
    title: str
    code: str


class GuidePanel(QWidget):
    def __init__(self, on_copy_to_editor: Callable[[str], None], parent: QWidget | None = None):
        super().__init__(parent)
        self._on_copy_to_editor = on_copy_to_editor
        self._setup_ui()

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        self.guide_view = QTextBrowser(self)
        self.guide_view.setOpenExternalLinks(False)
        self.guide_view.setMarkdown(self._guide_markdown())
        self.guide_view.setFrameShape(QFrame.Shape.NoFrame)
        root.addWidget(self.guide_view, stretch=3)

        snippets_label = QLabel("Example Snippets")
        root.addWidget(snippets_label)

        snippet_scroll = QScrollArea(self)
        snippet_scroll.setWidgetResizable(True)
        snippet_root = QWidget()
        snippet_layout = QVBoxLayout(snippet_root)
        snippet_layout.setContentsMargins(0, 0, 0, 0)
        snippet_layout.setSpacing(6)

        for snippet in self._snippets():
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)

            label = QLabel(snippet.title)
            button = QPushButton("Copy To Editor")
            button.clicked.connect(lambda _, code=snippet.code: self._on_copy_to_editor(code))

            row_layout.addWidget(label, stretch=1)
            row_layout.addWidget(button)
            snippet_layout.addWidget(row)

        snippet_layout.addStretch(1)
        snippet_scroll.setWidget(snippet_root)
        root.addWidget(snippet_scroll, stretch=2)

    def refresh_content(self) -> None:
        self.guide_view.setMarkdown(self._guide_markdown())

    def _guide_markdown(self) -> str:
        kw = _keywords()
        return f"""
# Learn Kozhicode

## Quick Start
1. Create variables with `{kw["VAR"]}`.
2. Print with `{kw["PRINT"]}`.
3. Control flow with `{kw["IF"]}`, `{kw["ELIF"]}`, `{kw["ELSE"]}`, and `{kw["END"]}`.
4. Make functions using `{kw["FUNC"]}` and `{kw["RETURN"]}`.
5. Run with the **Run** button or `F5`.

## Core Syntax
```kozhicode
{kw["VAR"]} x = 10
{kw["PRINT"]} "hello macha"

{kw["IF"]} x > 5
    {kw["PRINT"]} "Big scene"
{kw["ELSE"]}
    {kw["PRINT"]} "Small scene"
{kw["END"]}
```

## Loops
```kozhicode
{kw["FOR"]} i in range(3)
    {kw["PRINT"]} i
{kw["END"]}

{kw["WHILE"]} x > 0
    {kw["VAR"]} x = x - 1
{kw["END"]}
```

## Meme Built-ins
- `adi_poli()` -> prints 🔥
- `kidilan()` -> prints 🚀
- `ayyo("message")` -> prints error style message
- `polikkam()` -> clears console
"""

    def _snippets(self) -> list[ExampleSnippet]:
        kw = _keywords()
        return [
            ExampleSnippet(
                "Hello Kozhicode",
                f'{kw["PRINT"]} "Kozhicode Studio ready!"\nadi_poli()\n',
            ),
            ExampleSnippet(
                "If / Elif / Else",
                (
                    f'{kw["VAR"]} marks = 74\n'
                    f'{kw["IF"]} marks >= 90\n'
                    f'    {kw["PRINT"]} "A+"\n'
                    f'{kw["ELIF"]} marks >= 60\n'
                    f'    {kw["PRINT"]} "Pass aanu"\n'
                    f'{kw["ELSE"]}\n'
                    f'    ayyo("Try again da")\n'
                    f'{kw["END"]}\n'
                ),
            ),
            ExampleSnippet(
                "Function + Call",
                (
                    f'{kw["FUNC"]} add(a, b)\n'
                    f'    {kw["RETURN"]} a + b\n'
                    f'{kw["END"]}\n'
                    f'{kw["VAR"]} total = {kw["CALL"]} add(5, 7)\n'
                    f'{kw["PRINT"]} total\n'
                ),
            ),
            ExampleSnippet(
                "Try / Except",
                (
                    f'{kw["TRY"]}\n'
                    f'    {kw["VAR"]} x = 10 / 0\n'
                    f'{kw["EXCEPT"]} Exception as e\n'
                    f'    ayyo(e)\n'
                    f'{kw["END"]}\n'
                ),
            ),
        ]
