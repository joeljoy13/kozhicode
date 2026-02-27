from __future__ import annotations

import io
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Callable

from interpreter import KozhicodeError, execute_kozhicode


def run_source(
    source: str, filename: str = "<kozhicode>", input_func: Callable[[str], str] = input
) -> tuple[str, str, int]:
    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    exit_code = 0

    with redirect_stdout(stdout_buffer), redirect_stderr(stderr_buffer):
        try:
            execute_kozhicode(source, filename=filename, input_func=input_func)
        except KozhicodeError as exc:
            print(str(exc), file=sys.stderr)
            exit_code = 1
        except Exception as exc:  # pragma: no cover
            print(f"KozhiRuntimeError: {type(exc).__name__}: {exc}", file=sys.stderr)
            exit_code = 1

    return stdout_buffer.getvalue(), stderr_buffer.getvalue(), exit_code


def run_file(path: str | Path, input_func: Callable[[str], str] = input) -> tuple[str, str, int]:
    file_path = Path(path)
    source = file_path.read_text(encoding="utf-8")
    return run_source(source, filename=str(file_path), input_func=input_func)


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python runner.py <file.kozh>")
        return 1

    stdout, stderr, exit_code = run_file(sys.argv[1])
    if stdout:
        print(stdout, end="")
    if stderr:
        print(stderr, end="", file=sys.stderr)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
