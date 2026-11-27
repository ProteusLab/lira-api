import logging

from python.lira import ir, ir_ser_txt, ir_std

from .context import StmtExecCtx
from .exec import execute_statement_sequence
from .semantics import SemanticRef
from .values import Value


class ProgramError(Exception):
    def __init__(self, line, message):
        super().__init__(message)
        self.line = line
        self.message = message


class Program:
    def __init__(self, stmts, stmt_lines):
        self.stmts = stmts
        self.stmt_lines = stmt_lines


def _parse_statement(line_no: int, text: str) -> ir.Statement:
    try:
        stmt = ir_ser_txt.deserialize_statement(text)
    except ir_ser_txt.DeserializeError as exc:
        raise ProgramError(line_no, f"syntax error: {exc}") from exc
    try:
        stmt.kind = ir_std.StmtKind(stmt.kind)
    except ValueError:
        raise ProgramError(line_no, f"unknown statement kind: {stmt.kind!r}") from None
    return stmt


def parse_program(source: str) -> Program:
    statements, stmt_lines = list(), list()

    for line_no, raw_line in enumerate(source.splitlines(), 1):
        text = raw_line.strip()
        if not text:
            continue
        stmt = _parse_statement(line_no, text)
        kind = stmt.kind
        if kind in SemanticRef.UNSUPPORTED_STANDARD_KINDS:
            logging.warning(
                "line %s: statement kind %r is not supported yet; statement skipped",
                line_no,
                kind.value,
            )
            continue
        assert (
            kind in SemanticRef.SUPPORTED_KINDS
        ), f"unknown statement kind: {kind.value!r}"
        if len(stmt.outputs) != 1:
            raise ProgramError(
                line_no, f"syntax error: expected one output, got {len(stmt.outputs)}"
            )
        statements.append(stmt)
        stmt_lines.append(line_no)
    return Program(statements, stmt_lines)


def execute_program(
    program: Program, inputs: list[list[int]]
) -> dict[int, Value]:
    values = dict()
    outputs = dict()

    for stmt, line in zip(program.stmts, program.stmt_lines):
        try:
            execute_statement_sequence(
                ir.StatementSeq([stmt]),
                inputs,
                outputs,
                values=values,
                check_outputs=False,
            )
        except KeyError as exc:
            raise ProgramError(line, f"unknown value: {exc.args[0]!r}") from exc
        except (AssertionError, ValueError, NotImplementedError, IndexError) as exc:
            raise ProgramError(line, str(exc)) from exc

    return outputs


def format_result(outputs: dict[int, Value]) -> list[str]:
    lines = list()
    for i in sorted(outputs):
        lines.append(f"output[{i}] = {[lane.value for lane in outputs[i].values]}")
    return lines
