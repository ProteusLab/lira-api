"""Debug statements and a standalone textual-snippet runner."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Sequence

from lira import arch, ir, ir_ser_txt

from ..context import Context, State
from ..execute import execute
from ..utils.value import BV, Value

from ..stmt import Statement, register
from ._shared import parse_input


@register("debug.print")
class StatementPrint(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        if not isinstance(context, DebugContext):
            raise ValueError("debug.print requires a debug context")
        signature.require_counts(1, 0)
        if signature.inputs[0].lanes != self.shape:
            raise ValueError("print input lanes must match its shape")
        if self.spec != "dec":
            raise ValueError(f"unsupported numeric format: {self.spec!r}")

    def _execute(self, state, inputs):
        lanes = [lane.bv2s() for lane in inputs[0].values]
        print(">", lanes[0] if len(lanes) == 1 else lanes)
        return []


@register("debug.scan")
class StatementScan(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        if not isinstance(context, DebugContext):
            raise ValueError("debug.scan requires a debug context")
        signature.require_counts(0, 1)
        if self.spec != "dec":
            raise ValueError(f"unsupported numeric format: {self.spec!r}")

    def _execute(self, state, inputs):
        text = input().strip()
        if self.shape == 1:
            tokens = [text]
        elif text.startswith("[") and text.endswith("]"):
            tokens = text[1:-1].split(",")
        else:
            raise ValueError("debug.scan expects a bracketed vector")
        if len(tokens) != self.shape:
            raise ValueError(f"debug.scan expected {self.shape} lanes, got {len(tokens)}")
        width = self.outputs_types[0]
        lanes = []
        for token in tokens:
            number = int(token.strip(), 10)
            if not -(1 << (width - 1)) <= number < (1 << (width - 1)):
                raise ValueError(f"debug.scan value does not fit signed {width}-bit integer")
            lanes.append(BV(width, number & ((1 << width) - 1)))
        return [Value(width, tuple(lanes))]


@dataclass(frozen=True)
class DebugContext(Context):
    ops: Mapping[str, arch.Operation] = field(default_factory=dict)
    snippets: Mapping[str, ir.StatementSeq] = field(default_factory=dict)


def run_program(source: str, inputs: Sequence[Value], *,
                snippets: Mapping[str, ir.StatementSeq] | None = None) -> list[Value]:
    from ..statements import standard

    program = ir_ser_txt.deserialize_statement_seq(source)
    context = DebugContext({}, snippets=dict(snippets or {}))
    return execute(context, State(), program, inputs)


def add_arguments(run):
    run.add_argument("program", type=Path, help="textual .lira program")
    run.add_argument("--inputs", nargs="+", default=[], type=parse_input,
                     metavar="WIDTH:VALUE", help="e.g. 8:42 or '32:[1,2,3]'")
    run.add_argument("--snippet", action="append", default=[], type=Path,
                     metavar="PATH", help="load a snippet under its filename stem; repeatable")
    run.set_defaults(run=run_command)


def run_command(args) -> None:
    snippets = {}
    for path in args.snippet:
        if path.stem in snippets:
            raise ValueError(f"duplicate snippet name: {path.stem!r}")
        snippets[path.stem] = ir_ser_txt.deserialize_statement_seq(path.read_text(encoding="utf-8"))
    outputs = run_program(args.program.read_text(encoding="utf-8"), args.inputs,
                          snippets=snippets)
    for index, value in enumerate(outputs):
        print(f"output[{index}] = {[int(lane) for lane in value.values]}")
