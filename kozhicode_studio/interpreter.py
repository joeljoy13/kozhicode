from __future__ import annotations

import importlib
import re
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import keywords as keyword_store

INDENT_WIDTH = 4
ALLOWED_IMPORTS = {"math", "random", "datetime"}


def _language() -> tuple[dict[str, str], dict[str, str]]:
    """Reload keyword registry so edits in keywords.py are picked up automatically."""
    importlib.reload(keyword_store)
    return dict(keyword_store.KEYWORDS), dict(keyword_store.MEME_BUILTINS)


class KozhicodeError(Exception):
    """Base Kozhicode exception."""


class KozhicodeSyntaxError(KozhicodeError):
    def __init__(self, line: int, message: str):
        self.line = line
        self.message = message
        super().__init__(f"KozhiSyntaxError line {line}: {message}")


class KozhicodeRuntimeError(KozhicodeError):
    def __init__(self, line: int | None, message: str):
        self.line = line
        self.message = message
        where = f" line {line}" if line is not None else ""
        super().__init__(f"KozhiRuntimeError{where}: {message}")


@dataclass
class TranslationResult:
    python_code: str
    line_map: dict[int, int]
    keywords: dict[str, str]


@dataclass
class RunResult:
    stdout: str
    stderr: str
    exit_code: int
    console_was_cleared: bool = False


@dataclass
class ExecutionHooks:
    input_func: Callable[[str], str]
    stdout_func: Callable[[str], None]
    stderr_func: Callable[[str], None]
    clear_func: Callable[[], None]


def _is_identifier(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value))


def _replace_word_token(expr: str, old: str, new: str) -> str:
    return re.sub(rf"\b{re.escape(old)}\b", new, expr)


def _translate_expression(expr: str, kw: dict[str, str]) -> str:
    text = expr
    text = _replace_word_token(text, kw["TRUE"], "True")
    text = _replace_word_token(text, kw["FALSE"], "False")
    text = _replace_word_token(text, kw["CALL"], "")
    return text.strip()


def _translate_statement(stripped: str, line_number: int, kw: dict[str, str]) -> tuple[str, str | None]:
    if stripped == kw["BREAK"]:
        return "break", None

    if stripped == kw["CONTINUE"]:
        return "continue", None

    if stripped == kw["PASS"]:
        return "pass", None

    if stripped.startswith(f'{kw["VAR"]} '):
        remainder = stripped[len(kw["VAR"]) + 1 :].strip()
        if "=" not in remainder:
            raise KozhicodeSyntaxError(line_number, f"{kw['VAR']} statement needs '='.")
        name, expr = remainder.split("=", 1)
        name = name.strip()
        expr = _translate_expression(expr.strip(), kw)
        if not _is_identifier(name):
            raise KozhicodeSyntaxError(line_number, f"Invalid variable name '{name}'.")
        if not expr:
            raise KozhicodeSyntaxError(line_number, f"Missing value in {kw['VAR']} statement.")
        return f"{name} = {expr}", None

    if stripped.startswith(f'{kw["PRINT"]} '):
        expr = _translate_expression(stripped[len(kw["PRINT"]) + 1 :].strip(), kw)
        if not expr:
            raise KozhicodeSyntaxError(line_number, f"{kw['PRINT']} needs an expression.")
        return f"print({expr})", None
    if stripped == kw["PRINT"]:
        return "print()", None

    if stripped.startswith(f'{kw["INPUT"]} '):
        var_name = stripped[len(kw["INPUT"]) + 1 :].strip()
        if not _is_identifier(var_name):
            raise KozhicodeSyntaxError(line_number, f"{kw['INPUT']} needs a valid variable name.")
        return f'{var_name} = input("{var_name}: ")', None

    if stripped.startswith(f'{kw["IF"]} '):
        condition = _translate_expression(stripped[len(kw["IF"]) + 1 :].strip(), kw)
        if not condition:
            raise KozhicodeSyntaxError(line_number, f"{kw['IF']} needs a condition.")
        return f"if {condition}:", "if_chain"

    if stripped.startswith(f'{kw["WHILE"]} '):
        condition = _translate_expression(stripped[len(kw["WHILE"]) + 1 :].strip(), kw)
        if not condition:
            raise KozhicodeSyntaxError(line_number, f"{kw['WHILE']} needs a condition.")
        return f"while {condition}:", "block"

    if stripped.startswith(f'{kw["FOR"]} '):
        clause = _translate_expression(stripped[len(kw["FOR"]) + 1 :].strip(), kw)
        if not clause or " in " not in f" {clause} ":
            raise KozhicodeSyntaxError(line_number, f"{kw['FOR']} needs syntax: <name> in <iterable>.")
        return f"for {clause}:", "block"

    if stripped.startswith(f'{kw["FUNC"]} '):
        signature = stripped[len(kw["FUNC"]) + 1 :].strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*\s*\(.*\)", signature):
            raise KozhicodeSyntaxError(line_number, f"{kw['FUNC']} needs a valid signature.")
        return f"def {signature}:", "block"

    if stripped.startswith(f'{kw["RETURN"]} '):
        expr = _translate_expression(stripped[len(kw["RETURN"]) + 1 :].strip(), kw)
        return f"return {expr}", None
    if stripped == kw["RETURN"]:
        return "return", None

    if stripped.startswith(f'{kw["CALL"]} '):
        expr = _translate_expression(stripped[len(kw["CALL"]) + 1 :].strip(), kw)
        if not expr:
            raise KozhicodeSyntaxError(line_number, f"{kw['CALL']} needs a function call.")
        return expr, None

    if stripped.startswith(f'{kw["IMPORT"]} '):
        import_expr = stripped[len(kw["IMPORT"]) + 1 :].strip()
        if not import_expr:
            raise KozhicodeSyntaxError(line_number, f"{kw['IMPORT']} needs a module name.")
        return f"import {import_expr}", None

    if stripped.startswith(f'{kw["CLASS"]} '):
        header = stripped[len(kw["CLASS"]) + 1 :].strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(\s*\(.*\))?", header):
            raise KozhicodeSyntaxError(line_number, f"{kw['CLASS']} needs a valid class header.")
        if "(" not in header:
            header = f"{header}(object)"
        return f"class {header}:", "block"

    if stripped == kw["TRY"]:
        return "try:", "try_chain"

    if "=" in stripped and not stripped.startswith("#"):
        left_side = stripped.split("=", 1)[0].strip()
        if _is_identifier(left_side):
            return _translate_expression(stripped, kw), None

    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*\s*\(.*\)", stripped):
        return _translate_expression(stripped, kw), None

    raise KozhicodeSyntaxError(line_number, f"Unknown statement: '{stripped}'.")


def _translate_special_chain(
    stripped: str, indent_level: int, block_stack: list[str], line_number: int, kw: dict[str, str]
) -> str | None:
    if stripped.startswith(f'{kw["ELIF"]} '):
        if not block_stack or block_stack[-1] != "if_chain":
            raise KozhicodeSyntaxError(line_number, f"{kw['ELIF']} without matching {kw['IF']}.")
        expected_indent = len(block_stack) - 1
        if indent_level != expected_indent:
            raise KozhicodeSyntaxError(
                line_number, f"{kw['ELIF']} indentation mismatch; expected level {expected_indent}."
            )
        condition = _translate_expression(stripped[len(kw["ELIF"]) + 1 :].strip(), kw)
        if not condition:
            raise KozhicodeSyntaxError(line_number, f"{kw['ELIF']} needs a condition.")
        return f"elif {condition}:"

    if stripped == kw["ELSE"]:
        if not block_stack or block_stack[-1] != "if_chain":
            raise KozhicodeSyntaxError(line_number, f"{kw['ELSE']} without matching {kw['IF']}.")
        expected_indent = len(block_stack) - 1
        if indent_level != expected_indent:
            raise KozhicodeSyntaxError(
                line_number, f"{kw['ELSE']} indentation mismatch; expected level {expected_indent}."
            )
        return "else:"

    if stripped.startswith(f'{kw["EXCEPT"]}'):
        if not block_stack or block_stack[-1] != "try_chain":
            raise KozhicodeSyntaxError(line_number, f"{kw['EXCEPT']} without matching {kw['TRY']}.")
        expected_indent = len(block_stack) - 1
        if indent_level != expected_indent:
            raise KozhicodeSyntaxError(
                line_number, f"{kw['EXCEPT']} indentation mismatch; expected level {expected_indent}."
            )
        remainder = stripped[len(kw["EXCEPT"]) :].strip()
        if remainder:
            return f"except {remainder}:"
        return "except Exception:"

    return None


def translate_to_python(source: str) -> TranslationResult:
    kw, _ = _language()

    if source.startswith("\ufeff"):
        source = source.lstrip("\ufeff")

    py_lines: list[str] = []
    line_map: dict[int, int] = {}
    block_stack: list[str] = []

    for line_number, raw_line in enumerate(source.splitlines(), start=1):
        expanded = raw_line.replace("\t", " " * INDENT_WIDTH)
        trimmed_right = expanded.rstrip()
        stripped = trimmed_right.lstrip(" ")

        if not stripped or stripped.startswith("#"):
            py_lines.append("")
            line_map[len(py_lines)] = line_number
            continue

        leading_spaces = len(trimmed_right) - len(stripped)
        if leading_spaces % INDENT_WIDTH != 0:
            raise KozhicodeSyntaxError(
                line_number, f"Indentation must be multiples of {INDENT_WIDTH} spaces."
            )
        indent_level = leading_spaces // INDENT_WIDTH

        if stripped == kw["END"]:
            if not block_stack:
                raise KozhicodeSyntaxError(line_number, f"Unexpected {kw['END']}.")
            expected_indent = len(block_stack) - 1
            if indent_level != expected_indent:
                raise KozhicodeSyntaxError(
                    line_number, f"{kw['END']} indentation mismatch; expected level {expected_indent}."
                )
            block_stack.pop()
            continue

        special = _translate_special_chain(stripped, indent_level, block_stack, line_number, kw)
        if special is not None:
            py_lines.append((" " * INDENT_WIDTH * indent_level) + special)
            line_map[len(py_lines)] = line_number
            continue

        expected_indent = len(block_stack)
        if indent_level != expected_indent:
            raise KozhicodeSyntaxError(
                line_number, f"Expected indentation level {expected_indent}, found {indent_level}."
            )

        py_statement, opens_block = _translate_statement(stripped, line_number, kw)
        py_lines.append((" " * INDENT_WIDTH * indent_level) + py_statement)
        line_map[len(py_lines)] = line_number

        if opens_block:
            block_stack.append(opens_block)

    if block_stack:
        raise KozhicodeSyntaxError(
            len(source.splitlines()) or 1, f"Missing {kw['END']} for {len(block_stack)} block(s)."
        )

    return TranslationResult("\n".join(py_lines), line_map, kw)


def _restricted_import(name: str, globals_dict=None, locals_dict=None, fromlist=(), level=0):
    base_name = name.split(".", 1)[0]
    if base_name not in ALLOWED_IMPORTS:
        raise ImportError(f"eduthu_vaa blocked for module '{name}'.")
    return __import__(name, globals_dict, locals_dict, fromlist, level)


def _build_builtins(hooks: ExecutionHooks) -> dict:
    def out_print(*args, sep=" ", end="\n"):
        hooks.stdout_func(sep.join(str(arg) for arg in args) + end)

    def err_print(*args, sep=" ", end="\n"):
        hooks.stderr_func(sep.join(str(arg) for arg in args) + end)

    def adi_poli():
        out_print("🔥")

    def kidilan():
        out_print("🚀")

    def ayyo(message: str = "Ayyo! entho prashnam undu"):
        err_print(f"AYYO: {message}")

    def polikkam():
        hooks.clear_func()

    return {
        "print": out_print,
        "input": hooks.input_func,
        "len": len,
        "range": range,
        "int": int,
        "float": float,
        "str": str,
        "bool": bool,
        "abs": abs,
        "min": min,
        "max": max,
        "sum": sum,
        "list": list,
        "dict": dict,
        "set": set,
        "tuple": tuple,
        "enumerate": enumerate,
        "Exception": Exception,
        "ValueError": ValueError,
        "TypeError": TypeError,
        "__build_class__": __build_class__,
        "__import__": _restricted_import,
        "adi_poli": adi_poli,
        "kidilan": kidilan,
        "ayyo": ayyo,
        "polikkam": polikkam,
    }


def execute_kozhicode(source: str, filename: str = "<kozhicode>", hooks: ExecutionHooks | None = None) -> dict:
    if hooks is None:
        hooks = ExecutionHooks(input, lambda text: None, lambda text: None, lambda: None)

    translation = translate_to_python(source)

    try:
        compiled = compile(translation.python_code, filename, "exec")
    except SyntaxError as exc:
        kozh_line = translation.line_map.get(exc.lineno or 0, exc.lineno or 1)
        raise KozhicodeSyntaxError(kozh_line, exc.msg) from exc

    safe_globals = {"__builtins__": _build_builtins(hooks), "__name__": "__main__"}

    try:
        exec(compiled, safe_globals, safe_globals)
    except Exception as exc:
        tb_entries = traceback.extract_tb(exc.__traceback__)
        line = None
        for entry in reversed(tb_entries):
            if entry.filename == filename:
                line = translation.line_map.get(entry.lineno, entry.lineno)
                break
        raise KozhicodeRuntimeError(line, str(exc)) from exc

    return safe_globals


def run_source(source: str, filename: str = "<kozhicode>", input_func: Callable[[str], str] = input) -> RunResult:
    stdout_chunks: list[str] = []
    stderr_chunks: list[str] = []
    cleared = False

    def _out(text: str):
        stdout_chunks.append(text)

    def _err(text: str):
        stderr_chunks.append(text)

    def _clear():
        nonlocal cleared
        cleared = True
        stdout_chunks.clear()
        stderr_chunks.clear()

    hooks = ExecutionHooks(input_func=input_func, stdout_func=_out, stderr_func=_err, clear_func=_clear)

    try:
        execute_kozhicode(source, filename=filename, hooks=hooks)
    except KozhicodeError as exc:
        stderr_chunks.append(str(exc) + "\n")
        return RunResult("".join(stdout_chunks), "".join(stderr_chunks), 1, cleared)
    except Exception as exc:  # pragma: no cover
        stderr_chunks.append(f"KozhiRuntimeError: {type(exc).__name__}: {exc}\n")
        return RunResult("".join(stdout_chunks), "".join(stderr_chunks), 1, cleared)

    return RunResult("".join(stdout_chunks), "".join(stderr_chunks), 0, cleared)


def run_file(path: str | Path, input_func: Callable[[str], str] = input) -> RunResult:
    source = Path(path).read_text(encoding="utf-8")
    return run_source(source, filename=str(path), input_func=input_func)


def to_python_preview(source: str) -> str:
    """Useful for debugging/transpilation preview."""
    return translate_to_python(source).python_code


def run_cli(path: str) -> int:
    result = run_file(path)
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="")
    return result.exit_code
