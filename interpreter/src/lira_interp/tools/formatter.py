"""Execute architecture syntax snippets into a string."""

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Mapping, Sequence

from lira import arch, ir

from ..context import Context, State
from ..execute import execute
from ..utils.extensions import context_requirements, state_requirements
from ..utils.signatures import Signature
from ..stmt import Statement, register
from ..utils.value import Value
from ._shared import instruction_inputs, load_arch, parse_dyn_const


@state_requirements
class StateFormat:
    output_string: str


@context_requirements
class ContextDynString:
    dyn_strings: Mapping[str, str]


@context_requirements
class ContextTableStr:
    string_tables: Mapping[str, Sequence[str]]


class _StatementText(Statement):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_lanes(1)
        if self.shape != 1:
            raise ValueError(f"{self.kind} requires scalar shape")

    def verify_state(self, state):
        StateFormat.verify(state)


@register("string")
class StatementString(_StatementText):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_counts(0, 0)

    def _execute(self, state, inputs):
        state.output_string += self.spec
        return []


@register("whitespace")
class StatementWhitespace(_StatementText):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_counts(0, 0)
        if self.spec != "_":
            raise ValueError("whitespace requires specifier '_'")

    def _execute(self, state, inputs):
        state.output_string += " "
        return []


@register("dyn_string")
class StatementDynString(_StatementText):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_counts(0, 0)
        ContextDynString.verify(context)
        self.text = context.dyn_strings[self.spec]

    def _execute(self, state, inputs):
        state.output_string += self.text
        return []


@register("table_str")
class StatementTableStr(_StatementText):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_counts(1, 0)
        ContextTableStr.verify(context)
        self.table = context.string_tables[self.spec]

    def _execute(self, state, inputs):
        state.output_string += self.table[int(inputs[0][0])]
        return []


@register("format")
class StatementFormat(_StatementText):
    def __init__(self, context, stmt, signature):
        super().__init__(context, stmt, signature)
        signature.require_counts(1, 0)
        if self.spec != "dec":
            raise ValueError(f"unsupported numeric format: {self.spec!r}")

    def _execute(self, state, inputs):
        state.output_string += str(inputs[0][0].bv2s())
        return []


@dataclass(frozen=True)
class FormatterContext(Context):
    ops: Mapping[str, arch.Operation] = field(default_factory=dict)
    snippets: Mapping[str, ir.StatementSeq] = field(default_factory=dict)
    dyn_strings: Mapping[str, str] = field(default_factory=dict)
    string_tables: Mapping[str, Sequence[str]] = field(default_factory=dict)


@dataclass
class FormatterState(State):
    output_string: str = ""


def format_instruction(context: FormatterContext, instruction: arch.Instruction,
                       state: FormatterState, inputs: Sequence[Value] = ()) -> None:
    from ..statements import standard

    Signature.lanewise(instruction.operand_sizes, (), 1).check_inputs(inputs)
    for syntax in instruction.syntaxes:
        candidate_context = replace(context, dyn_strings={**context.dyn_strings,
                                                         "mnemonic": syntax.mnemonic})
        condition = execute(candidate_context, State(), context.snippets[syntax.condition], inputs)
        Signature.lanewise((), (1,), 1).check_outputs(condition)
        if not int(condition[0][0]):
            continue
        result = FormatterState()
        outputs = execute(candidate_context, result, context.snippets[syntax.syntax], inputs)
        if outputs:
            raise ValueError("formatting snippet must produce zero outputs")
        state.output_string = result.output_string
        return
    raise ValueError(f"no matching syntax for instruction {instruction.name!r}")


def add_arguments(parser):
    parser.add_argument("arch", type=Path, help="architecture YAML file")
    parser.add_argument("instruction", help="instruction name")
    parser.add_argument("--inputs", nargs="+", default=[], type=lambda text: int(text, 0),
                        metavar="INTEGER", help="scalar operands; widths come from the instruction")
    parser.add_argument("--dyn-const", action="append", default=[], type=parse_dyn_const,
                        metavar="NAME=WIDTH:VALUE", help="runtime constant; repeatable")
    parser.set_defaults(run=run_command)


def run_command(args) -> None:
    architecture = load_arch(args.arch)
    instructions = {instruction.name: instruction for instruction in architecture.instructions}
    instruction = instructions[args.instruction]
    constants = {}
    for name, value in args.dyn_const:
        if name in constants:
            raise ValueError(f"duplicate dynamic constant: {name!r}")
        constants[name] = value
    context = FormatterContext(constants,
                               {operation.name: operation for operation in architecture.operations},
                               snippets={snippet.name: snippet.seq for snippet in architecture.snippets},
                               string_tables={table.name: table.values for table in architecture.tables_str})
    state = FormatterState()
    format_instruction(context, instruction, state, instruction_inputs(instruction, args.inputs))
    print(state.output_string)
