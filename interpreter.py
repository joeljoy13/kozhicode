from __future__ import annotations

import re
import traceback
from dataclasses import dataclass
from typing import Callable

from keywords import KEYWORDS

INDENT_WIDTH = 4


class KozhicodeError(Exception):
    """Base exception type for Kozhicode errors."""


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


def _keyword(name: str) -> str:
    return KEYWORDS[name]


def _is_identifier(name: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name))


def _replace_keyword_token(expr: str, kw_value: str, replacement: str) -> str:
    return re.sub(rf"\b{re.escape(kw_value)}\b", replacement, expr)


def _translate_expression(expr: str) -> str:
    result = expr
    result = _replace_keyword_token(result, _keyword("TRUE"), "True")
    result = _replace_keyword_token(result, _keyword("FALSE"), "False")
    # CALL is expression sugar and should disappear during translation.
    result = _replace_keyword_token(result, _keyword("CALL"), "")
    return result.strip()


def _translate_statement(stripped_line: str, line_number: int) -> tuple[str, str | None]:
    kw = KEYWORDS

    if stripped_line == kw["BREAK"]:
        return "break", None

    if stripped_line.startswith(f'{kw["VAR"]} '):
        remainder = stripped_line[len(kw["VAR"]) + 1 :].strip()
        if "=" not in remainder:
            raise KozhicodeSyntaxError(line_number, "pani statement needs '='.")
        name, expr = remainder.split("=", 1)
        name = name.strip()
        expr = _translate_expression(expr.strip())
        if not _is_identifier(name):
            raise KozhicodeSyntaxError(line_number, f"Invalid variable name '{name}'.")
        if not expr:
            raise KozhicodeSyntaxError(line_number, "Missing value in pani statement.")
        return f"{name} = {expr}", None

    if stripped_line.startswith(f'{kw["PRINT"]} '):
        expr = _translate_expression(stripped_line[len(kw["PRINT"]) + 1 :].strip())
        if not expr:
            raise KozhicodeSyntaxError(line_number, "parayeda needs something to print.")
        return f"print({expr})", None
    if stripped_line == kw["PRINT"]:
        return "print()", None

    if stripped_line.startswith(f'{kw["INPUT"]} '):
        name = stripped_line[len(kw["INPUT"]) + 1 :].strip()
        if not _is_identifier(name):
            raise KozhicodeSyntaxError(line_number, "ketto needs a valid variable name.")
        return f'{name} = input("{name}: ")', None

    if stripped_line.startswith(f'{kw["IF"]} '):
        condition = _translate_expression(stripped_line[len(kw["IF"]) + 1 :].strip())
        if not condition:
            raise KozhicodeSyntaxError(line_number, "aada needs a condition.")
        return f"if {condition}:", "if"

    if stripped_line.startswith(f'{kw["WHILE"]} '):
        condition = _translate_expression(stripped_line[len(kw["WHILE"]) + 1 :].strip())
        if not condition:
            raise KozhicodeSyntaxError(line_number, "loop_adi needs a condition.")
        return f"while {condition}:", "while"

    if stripped_line.startswith(f'{kw["FUNC"]} '):
        signature = stripped_line[len(kw["FUNC"]) + 1 :].strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*\s*\((.*)\)", signature):
            raise KozhicodeSyntaxError(line_number, "cheyyu needs a valid function signature.")
        return f"def {signature}:", "func"

    if stripped_line.startswith(f'{kw["RETURN"]} '):
        expr = _translate_expression(stripped_line[len(kw["RETURN"]) + 1 :].strip())
        if not expr:
            raise KozhicodeSyntaxError(line_number, "thirichu_kodu needs a return value.")
        return f"return {expr}", None
    if stripped_line == kw["RETURN"]:
        return "return", None

    if stripped_line.startswith(f'{kw["CALL"]} '):
        expr = _translate_expression(stripped_line[len(kw["CALL"]) + 1 :].strip())
        if not expr:
            raise KozhicodeSyntaxError(line_number, "poyi_nokku needs a function call.")
        return expr, None

    raise KozhicodeSyntaxError(line_number, f"Unknown statement: '{stripped_line}'.")


def translate_to_python(source: str) -> TranslationResult:
    if source.startswith("\ufeff"):
        source = source.lstrip("\ufeff")

    python_lines: list[str] = []
    line_map: dict[int, int] = {}
    block_stack: list[str] = []

    for line_number, raw_line in enumerate(source.splitlines(), start=1):
        raw_line = raw_line.replace("\t", " " * INDENT_WIDTH)
        trimmed_right = raw_line.rstrip()
        stripped = trimmed_right.lstrip(" ")

        if not stripped:
            python_lines.append("")
            line_map[len(python_lines)] = line_number
            continue

        leading_spaces = len(trimmed_right) - len(stripped)
        if leading_spaces % INDENT_WIDTH != 0:
            raise KozhicodeSyntaxError(
                line_number, f"Indentation must be multiples of {INDENT_WIDTH} spaces."
            )
        indent_level = leading_spaces // INDENT_WIDTH

        if stripped == _keyword("END"):
            if not block_stack:
                raise KozhicodeSyntaxError(line_number, "Unexpected vere_onnum_illa.")
            expected_end_indent = len(block_stack) - 1
            if indent_level != expected_end_indent:
                raise KozhicodeSyntaxError(
                    line_number,
                    f"vere_onnum_illa indentation mismatch; expected level {expected_end_indent}.",
                )
            block_stack.pop()
            continue

        if stripped == _keyword("ELSE"):
            if not block_stack:
                raise KozhicodeSyntaxError(line_number, "allenkil without matching aada.")
            if block_stack[-1] != "if":
                raise KozhicodeSyntaxError(line_number, "allenkil only allowed after aada block.")
            expected_else_indent = len(block_stack) - 1
            if indent_level != expected_else_indent:
                raise KozhicodeSyntaxError(
                    line_number, f"allenkil indentation mismatch; expected level {expected_else_indent}."
                )
            python_lines.append((" " * INDENT_WIDTH * indent_level) + "else:")
            line_map[len(python_lines)] = line_number
            block_stack[-1] = "else"
            continue

        expected_indent = len(block_stack)
        if indent_level != expected_indent:
            raise KozhicodeSyntaxError(
                line_number,
                f"Expected indentation level {expected_indent}, found {indent_level}.",
            )

        py_statement, opens_block = _translate_statement(stripped, line_number)
        python_lines.append((" " * INDENT_WIDTH * indent_level) + py_statement)
        line_map[len(python_lines)] = line_number

        if opens_block is not None:
            block_stack.append(opens_block)

    if block_stack:
        raise KozhicodeSyntaxError(
            len(source.splitlines()) or 1,
            f"Missing {_keyword('END')} for {len(block_stack)} block(s).",
        )

    return TranslationResult(python_code="\n".join(python_lines), line_map=line_map)


def _build_safe_builtins(input_func: Callable[[str], str]) -> dict:
    return {
        "print": print,
        "input": input_func,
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
    }


def execute_kozhicode(
    source: str, filename: str = "<kozhicode>", input_func: Callable[[str], str] = input
) -> dict:
    translation = translate_to_python(source)

    try:
        compiled = compile(translation.python_code, filename, "exec")
    except SyntaxError as exc:
        kozh_line = translation.line_map.get(exc.lineno or 0, exc.lineno or 1)
        raise KozhicodeSyntaxError(kozh_line, exc.msg) from exc

    safe_globals = {"__builtins__": _build_safe_builtins(input_func)}

    try:
        exec(compiled, safe_globals, safe_globals)
    except Exception as exc:  # pragma: no cover - behavior tested by running code paths
        tb_entries = traceback.extract_tb(exc.__traceback__)
        line = None
        for entry in reversed(tb_entries):
            if entry.filename == filename:
                line = translation.line_map.get(entry.lineno, entry.lineno)
                break
        raise KozhicodeRuntimeError(line, str(exc)) from exc

    return safe_globals
