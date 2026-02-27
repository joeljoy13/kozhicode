from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from tkinter import END, BOTH, X, YES, filedialog, messagebox, simpledialog
import tkinter as tk

from runner import run_file

APP_NAME = "Kozhicode Studio"
APP_VERSION = "1.0.0"
DEFAULT_FILENAME = "temp.kozh"


class KozhicodeStudioApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.current_file: Path | None = None
        self._configure_window()
        self._build_layout()
        self._apply_dark_theme()

    def _configure_window(self) -> None:
        self.root.title(f"{APP_NAME} v{APP_VERSION}")
        self.root.geometry("980x680")
        self.root.minsize(760, 520)

    def _build_layout(self) -> None:
        button_frame = tk.Frame(self.root)
        button_frame.pack(fill=X, padx=10, pady=(10, 6))

        self.run_btn = tk.Button(button_frame, text="Run", command=self.run_code, width=10)
        self.open_btn = tk.Button(button_frame, text="Open", command=self.open_file, width=10)
        self.save_btn = tk.Button(button_frame, text="Save", command=self.save_file, width=10)
        self.clear_btn = tk.Button(button_frame, text="Clear", command=self.clear_all, width=10)

        for button in (self.run_btn, self.open_btn, self.save_btn, self.clear_btn):
            button.pack(side=tk.LEFT, padx=(0, 8))

        paned = tk.PanedWindow(self.root, sashrelief=tk.RAISED, orient=tk.VERTICAL)
        paned.pack(fill=BOTH, expand=YES, padx=10, pady=(0, 10))

        editor_container = tk.Frame(paned)
        output_container = tk.Frame(paned)
        paned.add(editor_container, stretch="always")
        paned.add(output_container, stretch="always")

        editor_label = tk.Label(editor_container, text="Editor")
        editor_label.pack(anchor="w", pady=(6, 4), padx=6)
        self.editor = tk.Text(
            editor_container,
            wrap="none",
            undo=True,
            font=("Consolas", 12),
            padx=10,
            pady=10,
        )
        self.editor.pack(fill=BOTH, expand=YES, padx=6, pady=(0, 6))

        output_label = tk.Label(output_container, text="Console")
        output_label.pack(anchor="w", pady=(6, 4), padx=6)
        self.console = tk.Text(
            output_container,
            wrap="word",
            state="disabled",
            font=("Consolas", 11),
            padx=10,
            pady=10,
            height=10,
        )
        self.console.pack(fill=BOTH, expand=YES, padx=6, pady=(0, 6))
        self.console.tag_config("error", foreground="#ff7373")

        self.root.bind("<Control-s>", lambda _: self.save_file())
        self.root.bind("<Control-o>", lambda _: self.open_file())
        self.root.bind("<F5>", lambda _: self.run_code())

    def _apply_dark_theme(self) -> None:
        bg_main = "#16181d"
        bg_panel = "#20232a"
        bg_text = "#11141a"
        fg_text = "#d8dee9"
        button_bg = "#2d323d"
        button_fg = "#dce4ef"
        accent = "#6cb6ff"

        self.root.configure(bg=bg_main)

        def recolor(widget: tk.Widget) -> None:
            try:
                widget.configure(bg=bg_panel, fg=fg_text)
            except tk.TclError:
                pass
            for child in widget.winfo_children():
                recolor(child)

        recolor(self.root)

        for button in (self.run_btn, self.open_btn, self.save_btn, self.clear_btn):
            button.configure(
                bg=button_bg,
                fg=button_fg,
                activebackground=accent,
                activeforeground="#0b0f14",
                relief=tk.FLAT,
            )

        self.editor.configure(
            bg=bg_text,
            fg=fg_text,
            insertbackground=accent,
            selectbackground="#364154",
            relief=tk.FLAT,
        )
        self.console.configure(
            bg=bg_text,
            fg=fg_text,
            insertbackground=fg_text,
            selectbackground="#364154",
            relief=tk.FLAT,
        )

    def _append_console(self, text: str, is_error: bool = False) -> None:
        self.console.configure(state="normal")
        tag = "error" if is_error else None
        self.console.insert(END, text, tag)
        self.console.see(END)
        self.console.configure(state="disabled")

    def _clear_console(self) -> None:
        self.console.configure(state="normal")
        self.console.delete("1.0", END)
        self.console.configure(state="disabled")

    def _input_dialog(self, prompt: str = "") -> str:
        value = simpledialog.askstring(
            "Kozhicode Input",
            prompt if prompt else "Input value:",
            parent=self.root,
        )
        if value is None:
            raise RuntimeError("Input cancelled by user.")
        return value

    def run_code(self) -> None:
        source = self.editor.get("1.0", END).rstrip("\n")
        temp_file = Path(tempfile.gettempdir()) / DEFAULT_FILENAME
        temp_file.write_text(source + "\n", encoding="utf-8")

        self._clear_console()
        stdout, stderr, _ = run_file(temp_file, input_func=self._input_dialog)
        if stdout:
            self._append_console(stdout)
        if stderr:
            self._append_console(stderr, is_error=True)
        if not stdout and not stderr:
            self._append_console("Program finished with no output.\n")

    def open_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Open Kozhicode File",
            filetypes=[("Kozhicode Files", "*.kozh"), ("All Files", "*.*")],
        )
        if not path:
            return

        file_path = Path(path)
        try:
            content = file_path.read_text(encoding="utf-8")
        except OSError as exc:
            messagebox.showerror("Open Failed", str(exc))
            return

        self.editor.delete("1.0", END)
        self.editor.insert("1.0", content)
        self.current_file = file_path
        self.root.title(f"{APP_NAME} v{APP_VERSION} - {file_path.name}")

    def save_file(self) -> None:
        target = self.current_file
        if target is None:
            selected = filedialog.asksaveasfilename(
                title="Save Kozhicode File",
                defaultextension=".kozh",
                filetypes=[("Kozhicode Files", "*.kozh"), ("All Files", "*.*")],
                initialfile="program.kozh",
            )
            if not selected:
                return
            target = Path(selected)

        try:
            target.write_text(self.editor.get("1.0", END), encoding="utf-8")
        except OSError as exc:
            messagebox.showerror("Save Failed", str(exc))
            return

        self.current_file = target
        self.root.title(f"{APP_NAME} v{APP_VERSION} - {target.name}")
        self._append_console(f"Saved: {target}\n")

    def clear_all(self) -> None:
        self.editor.delete("1.0", END)
        self._clear_console()
        self.current_file = None
        self.root.title(f"{APP_NAME} v{APP_VERSION}")

    def load_startup_file(self, path: str) -> None:
        candidate = Path(path)
        if not candidate.exists():
            self._append_console(f"File not found: {candidate}\n", is_error=True)
            return
        try:
            content = candidate.read_text(encoding="utf-8")
        except OSError as exc:
            self._append_console(f"{exc}\n", is_error=True)
            return
        self.editor.delete("1.0", END)
        self.editor.insert("1.0", content)
        self.current_file = candidate
        self.root.title(f"{APP_NAME} v{APP_VERSION} - {candidate.name}")


def main() -> int:
    root = tk.Tk()
    app = KozhicodeStudioApp(root)
    if len(sys.argv) > 1:
        app.load_startup_file(sys.argv[1])
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
